"""Cloudinary connector adapter — pure business logic, no gRPC/proto.

Cloudinary exposes two API surfaces:

- **Upload API** (``/{resource_type}/upload``, ``/rename``, ``/tags``,
  ``/context``, ``/generate_archive``) accepts ``multipart/form-data`` and
  requires signature on every request: ``signature = sha1_hex(sorted_params + api_secret)``
  where ``sorted_params`` is the alphabetically-sorted ``k=v&k=v`` of all
  non-file params with ``api_key`` and ``timestamp`` mixed in.
- **Admin API** (``/resources``, ``/folders``, ``/tags``, ``/usage``, ``/ping``)
  takes params as query string or JSON. We use HTTP Basic
  (``api_key:api_secret``) for these — simpler and equivalent. Admin API uses
  ``api.cloudinary.com/v1_1/{cloud_name}/...``.

Delivery URLs (``cloudinary.transform_url``) hit ``res.cloudinary.com`` — no
HTTP call at construction; we just assemble the string.

Docs: https://cloudinary.com/documentation/admin_api,
https://cloudinary.com/documentation/image_upload_api_reference.

Scrubbing: Cloudinary doesn't currently echo ``api_secret`` in any response
body — the per-asset ``signature`` returned by Upload is a SHA-1 derived
from upload params and is the documented integrity check, not the account
credential. Signed delivery URLs (``secure_url`` on private/authenticated
assets) embed a short SHA-1-derived token that grants access to *that*
asset only; we treat that as the legitimate product. As a defensive
measure we drop any literal ``api_secret`` / ``api_key`` field from
upstream payloads anyway — cheap and greppable. See
``specs/connector-response-scrubbing.md`` and the SCHEMA.md table.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from typing import Any, Optional
from urllib.parse import quote, urlencode

import requests
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://api.cloudinary.com/v1_1"
API_V2_BASE = "https://api.cloudinary.com/v2"
DELIVERY_BASE = "https://res.cloudinary.com"

# Defensive scrub list: Cloudinary doesn't documentably echo these, but if a
# future API surface ever did, the secret would let an agent call Cloudinary
# outside the gateway. See specs/connector-response-scrubbing.md.
_CRED_FIELDS = ["api_secret", "api_key"]


class CloudinaryAdapter:
    def __init__(self) -> None:
        # Test seam — lets unit tests pin a requests.Session covering both the
        # Admin API client and the Upload API client.
        self._session_factory: Optional[Any] = None

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "cloudinary.ping", credentials)

    # -- Dispatch ------------------------------------------------------------

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "cloudinary.upload": self._upload,
            "cloudinary.get_asset": self._get_asset,
            "cloudinary.list_resources": self._list_resources,
            "cloudinary.search": self._search,
            "cloudinary.delete_asset": self._delete_asset,
            "cloudinary.delete_by_tag": self._delete_by_tag,
            "cloudinary.rename": self._rename,
            "cloudinary.update_tags": self._update_tags,
            "cloudinary.update_context": self._update_context,
            "cloudinary.list_folders": self._list_folders,
            "cloudinary.create_folder": self._create_folder,
            "cloudinary.transform_url": self._transform_url,
            "cloudinary.list_tags": self._list_tags,
            "cloudinary.generate_archive": self._generate_archive,
            "cloudinary.get_usage": self._get_usage,
            "cloudinary.ping": self._ping,
            "cloudinary.get_config": self._get_config,
            "cloudinary.list_resources_by_asset_ids": self._list_resources_by_asset_ids,
            "cloudinary.list_resources_by_tag": self._list_resources_by_tag,
            "cloudinary.list_resources_by_context": self._list_resources_by_context,
            "cloudinary.list_resources_in_moderation": self._list_resources_in_moderation,
            "cloudinary.get_asset_by_asset_id": self._get_asset_by_asset_id,
            "cloudinary.visual_search": self._visual_search,
            "cloudinary.update_asset": self._update_asset,
            "cloudinary.update_asset_by_asset_id": self._update_asset_by_asset_id,
            "cloudinary.restore_assets": self._restore_assets,
            "cloudinary.restore_assets_by_asset_id": self._restore_assets_by_asset_id,
            "cloudinary.add_related_assets": self._add_related_assets,
            "cloudinary.delete_related_assets": self._delete_related_assets,
            "cloudinary.delete_assets_by_asset_id": self._delete_assets_by_asset_id,
            "cloudinary.delete_by_prefix": self._delete_by_prefix,
            "cloudinary.delete_derived_resources": self._delete_derived_resources,
            "cloudinary.delete_backed_up_versions": self._delete_backed_up_versions,
            "cloudinary.search_folders": self._search_folders,
            "cloudinary.rename_folder": self._rename_folder,
            "cloudinary.delete_folder": self._delete_folder,
            "cloudinary.list_metadata_fields": self._list_metadata_fields,
            "cloudinary.get_metadata_field": self._get_metadata_field,
            "cloudinary.create_metadata_field": self._create_metadata_field,
            "cloudinary.update_metadata_field": self._update_metadata_field,
            "cloudinary.delete_metadata_field": self._delete_metadata_field,
            "cloudinary.update_metadata_datasource": self._update_metadata_datasource,
            "cloudinary.reorder_metadata_datasource": self._reorder_metadata_datasource,
            "cloudinary.search_metadata_datasource": self._search_metadata_datasource,
            "cloudinary.list_metadata_rules": self._list_metadata_rules,
            "cloudinary.create_metadata_rule": self._create_metadata_rule,
            "cloudinary.update_metadata_rule": self._update_metadata_rule,
            "cloudinary.delete_metadata_rule": self._delete_metadata_rule,
            "cloudinary.list_upload_presets": self._list_upload_presets,
            "cloudinary.get_upload_preset": self._get_upload_preset,
            "cloudinary.create_upload_preset": self._create_upload_preset,
            "cloudinary.update_upload_preset": self._update_upload_preset,
            "cloudinary.delete_upload_preset": self._delete_upload_preset,
            "cloudinary.list_upload_mappings": self._list_upload_mappings,
            "cloudinary.get_upload_mapping": self._get_upload_mapping,
            "cloudinary.create_upload_mapping": self._create_upload_mapping,
            "cloudinary.update_upload_mapping": self._update_upload_mapping,
            "cloudinary.delete_upload_mapping": self._delete_upload_mapping,
            "cloudinary.list_transformations": self._list_transformations,
            "cloudinary.get_transformation": self._get_transformation,
            "cloudinary.create_transformation": self._create_transformation,
            "cloudinary.update_transformation": self._update_transformation,
            "cloudinary.delete_transformation": self._delete_transformation,
            "cloudinary.list_streaming_profiles": self._list_streaming_profiles,
            "cloudinary.get_streaming_profile": self._get_streaming_profile,
            "cloudinary.create_streaming_profile": self._create_streaming_profile,
            "cloudinary.update_streaming_profile": self._update_streaming_profile,
            "cloudinary.delete_streaming_profile": self._delete_streaming_profile,
            "cloudinary.list_triggers": self._list_triggers,
            "cloudinary.create_trigger": self._create_trigger,
            "cloudinary.update_trigger": self._update_trigger,
            "cloudinary.delete_trigger": self._delete_trigger,
            "cloudinary.test_trigger": self._test_trigger,
            "cloudinary.destroy_asset": self._destroy_asset,
            "cloudinary.explicit": self._explicit,
            "cloudinary.explode": self._explode,
            "cloudinary.create_multi": self._create_multi,
            "cloudinary.create_text_image": self._create_text_image,
            "cloudinary.update_metadata": self._update_metadata,
            "cloudinary.list_resources_by_asset_folder": self._list_resources_by_asset_folder,
            "cloudinary.add_related_assets_by_asset_id": self._add_related_assets_by_asset_id,
            "cloudinary.delete_related_assets_by_asset_id": self._delete_related_assets_by_asset_id,
            "cloudinary.delete_metadata_datasource_entries": self._delete_metadata_datasource_entries,
            "cloudinary.restore_metadata_datasource_entries": self._restore_metadata_datasource_entries,
            "cloudinary.delete_all_resources": self._delete_all_resources,
            "cloudinary.create_last_access_report": self._create_last_access_report,
            "cloudinary.list_last_access_reports": self._list_last_access_reports,
            "cloudinary.get_last_access_report": self._get_last_access_report,
            "cloudinary.list_last_access_report_resources": self._list_last_access_report_resources,
            "cloudinary.destroy_asset_by_asset_id": self._destroy_asset_by_asset_id,
            "cloudinary.create_slideshow": self._create_slideshow,
            "cloudinary.private_download_url": self._private_download_url,
            "cloudinary.download_by_asset_id_url": self._download_by_asset_id_url,
            "cloudinary.download_backup_url": self._download_backup_url,
            "cloudinary.download_archive_url": self._download_archive_url,
            "cloudinary.list_people": self._list_people,
            "cloudinary.get_person": self._get_person,
            "cloudinary.list_person_assets": self._list_person_assets,
            "cloudinary.update_person": self._update_person,
            "cloudinary.list_folder_roles": self._list_folder_roles,
            "cloudinary.update_folder_roles": self._update_folder_roles,
            "cloudinary.analyze_asset": self._analyze_asset,
            "cloudinary.get_analysis_task": self._get_analysis_task,
            "cloudinary.generate_image": self._generate_image,
            "cloudinary.generate_image_from_references": self._generate_image_from_references,
            "cloudinary.get_generation_task": self._get_generation_task,
            "cloudinary.list_live_streams": self._list_live_streams,
            "cloudinary.get_live_stream": self._get_live_stream,
            "cloudinary.create_live_stream": self._create_live_stream,
            "cloudinary.update_live_stream": self._update_live_stream,
            "cloudinary.delete_live_stream": self._delete_live_stream,
            "cloudinary.activate_live_stream": self._activate_live_stream,
            "cloudinary.idle_live_stream": self._idle_live_stream,
            "cloudinary.list_live_stream_outputs": self._list_live_stream_outputs,
            "cloudinary.get_live_stream_output": self._get_live_stream_output,
            "cloudinary.create_live_stream_output": self._create_live_stream_output,
            "cloudinary.update_live_stream_output": self._update_live_stream_output,
            "cloudinary.delete_live_stream_output": self._delete_live_stream_output,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- Credentials / clients ----------------------------------------------

    def _creds(self, credentials: dict) -> tuple[str, str, str]:
        cloud_name = credentials.get("cloud_name")
        api_key = credentials.get("api_key")
        api_secret = credentials.get("api_secret")
        if not cloud_name or not api_key or not api_secret:
            raise ExecutionError(
                BAD_REQUEST,
                "missing cloud_name, api_key, or api_secret in credentials",
            )
        return cloud_name, api_key, api_secret

    def _http(self, base_url: str) -> HTTPClient:
        sess = self._session_factory() if self._session_factory else None
        return HTTPClient(base_url=base_url, session=sess)

    def _admin_base(self, cloud_name: str) -> str:
        return f"{API_BASE}/{cloud_name}"

    # -- Signing -------------------------------------------------------------

    def _sign(self, params: dict, api_secret: str) -> str:
        """Compute Cloudinary's signature for Upload API params.

        Rules (per Cloudinary docs):
        - Sort params alphabetically by key.
        - Exclude ``file``, ``cloud_name``, ``resource_type``, ``api_key``,
          and ``signature`` itself from the signed payload.
        - Each value is rendered as the raw string the wire receives
          (booleans lowercased, arrays comma-joined).
        - Concatenate ``k=v&k=v`` then append ``api_secret`` and SHA-1 hex it.
        """
        excluded = {"file", "cloud_name", "resource_type", "api_key", "signature"}
        pairs = []
        for k in sorted(params.keys()):
            if k in excluded:
                continue
            v = params[k]
            if v is None:
                continue
            pairs.append(f"{k}={_render_signed(v)}")
        to_sign = "&".join(pairs) + api_secret
        return hashlib.sha1(to_sign.encode("utf-8")).hexdigest()

    # -- Upload API call -----------------------------------------------------

    def _upload_call(
        self,
        cloud_name: str,
        api_key: str,
        api_secret: str,
        resource_type: str,
        endpoint: str,
        params: dict,
        files: Optional[dict] = None,
    ) -> dict:
        """POST to the Upload API surface with signature.

        ``endpoint`` is appended after ``/v1_1/{cloud}/{resource_type}/``,
        e.g. ``upload``, ``rename``, ``tags``, ``context``, ``generate_archive``.
        """
        body = {k: v for k, v in params.items() if v is not None}
        body["timestamp"] = int(time.time())
        body["signature"] = self._sign(body, api_secret)
        body["api_key"] = api_key

        # Lists go out as repeated ``k[]`` fields (signed comma-joined, as the
        # SDKs do); dicts as ``k1=v1|k2=v2``.
        form: dict[str, Any] = {}
        for k, v in body.items():
            if isinstance(v, list):
                form[f"{k}[]"] = [str(x) for x in v]
            else:
                form[k] = _render_form(v)

        client = self._http(self._admin_base(cloud_name))
        path = f"/{resource_type}/{endpoint}"
        resp = client.post(path, data=form, files=files)
        return resp.json() if resp.content else {}

    # -- Admin API call ------------------------------------------------------

    def _admin_get(
        self,
        cloud_name: str,
        api_key: str,
        api_secret: str,
        path: str,
        params: Optional[dict] = None,
    ) -> dict:
        client = self._http(self._admin_base(cloud_name))
        resp = client.get(path, params=_clean(params), auth=(api_key, api_secret))
        return resp.json() if resp.content else {}

    def _admin_post(
        self,
        cloud_name: str,
        api_key: str,
        api_secret: str,
        path: str,
        json_body: Optional[dict] = None,
    ) -> dict:
        client = self._http(self._admin_base(cloud_name))
        return (
            client.post_json(path, json=_clean(json_body), auth=(api_key, api_secret))
            or {}
        )

    def _admin_put(
        self,
        cloud_name: str,
        api_key: str,
        api_secret: str,
        path: str,
        json_body: Optional[dict] = None,
    ) -> dict:
        client = self._http(self._admin_base(cloud_name))
        resp = client.put(path, json=_clean(json_body), auth=(api_key, api_secret))
        return resp.json() if resp.content else {}

    def _admin_delete(
        self,
        cloud_name: str,
        api_key: str,
        api_secret: str,
        path: str,
        params: Optional[dict] = None,
        json_body: Optional[dict] = None,
    ) -> dict:
        client = self._http(self._admin_base(cloud_name))
        kwargs: dict[str, Any] = {"params": _clean(params)}
        if json_body is not None:
            kwargs["json"] = json_body
        resp = client.delete(path, auth=(api_key, api_secret), **kwargs)
        return resp.json() if resp.content else {}

    # -- v2 APIs (Analyze, Image Generation, Live Streaming) -----------------

    def _v2_call(
        self,
        cloud_name: str,
        api_key: str,
        api_secret: str,
        product: str,
        method: str,
        path: str,
        json_body: Optional[dict] = None,
    ) -> dict:
        client = self._http(f"{API_V2_BASE}/{product}/{cloud_name}")
        kwargs: dict[str, Any] = {"auth": (api_key, api_secret)}
        if json_body is not None:
            kwargs["json"] = json_body
        resp = client.request(method, path, **kwargs)
        return resp.json() if resp.content else {}

    # -- Signed API URLs -----------------------------------------------------

    def _signed_api_url(
        self, cloud_name: str, api_key: str, api_secret: str, path: str, params: dict
    ) -> dict:
        """Build a signed Upload API GET URL; no HTTP call is made."""
        signed: dict[str, Any] = {
            k: v for k, v in params.items() if v is not None and v != []
        }
        signed["timestamp"] = int(time.time())
        signed["signature"] = self._sign(signed, api_secret)
        signed["api_key"] = api_key
        query: list[tuple[str, str]] = []
        for k, v in signed.items():
            if isinstance(v, list):
                query.extend((f"{k}[]", str(x)) for x in v)
            else:
                query.append((k, _render_signed(v)))
        return {"url": f"{self._admin_base(cloud_name)}{path}?{urlencode(query)}"}

    # -- Capability handlers -------------------------------------------------

    def _upload(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        file_value = _required(params, "file")
        resource_type = _enum(
            params, "resource_type", (*_RESOURCE_TYPES, "auto"), "auto"
        )

        wire: dict[str, Any] = {"file": file_value}
        for src in (
            "public_id",
            "folder",
            "transformation",
            "moderation",
            "categorization",
            "auto_tagging",
        ):
            if params.get(src) is not None:
                wire[src] = params[src]
        for flag in ("overwrite", "unique_filename", "use_filename"):
            if params.get(flag) is not None:
                wire[flag] = bool(params[flag])
        if params.get("tags"):
            wire["tags"] = ",".join(params["tags"])
        if params.get("context"):
            wire["context"] = dict(params["context"])

        payload = self._upload_call(
            cloud_name,
            api_key,
            api_secret,
            resource_type,
            "upload",
            wire,
        )
        # Defensive: Cloudinary upload doesn't echo api_secret/api_key, but
        # drop them anyway so future API regressions can't leak credentials.
        return scrub.drop(payload, _CRED_FIELDS)

    def _get_asset(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        public_id = _required(params, "public_id")
        resource_type = _resource_type(params)
        delivery_type = _delivery_type(params)
        path = (
            f"/resources/{resource_type}/{delivery_type}/"
            f"{_path_id(public_id, 'public_id')}"
        )
        query = {
            "colors": _bool_str(params.get("include_colors")),
            "image_metadata": _bool_str(params.get("include_image_metadata")),
            "faces": _bool_str(params.get("include_faces")),
            "related_next_cursor": params.get("related_next_cursor"),
            "derived_next_cursor": params.get("derived_next_cursor"),
        }
        for flag, wire in _ASSET_DETAIL_FLAGS.items():
            query[wire] = _bool_str(params.get(flag))
        if params.get("max_derived") is not None:
            query["max_results"] = _clamp(params["max_derived"], 1, 100)
        payload = self._admin_get(cloud_name, api_key, api_secret, path, query)
        # Defensive credential scrub; see _upload.
        return scrub.drop(payload, _CRED_FIELDS)

    def _list_resources(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        path = f"/resources/{resource_type}"
        query = {
            "type": params.get("type") or "upload",
            "prefix": params.get("prefix"),
            "tags": _bool_str(params.get("tags")),
            "context": _bool_str(params.get("context")),
            "max_results": _clamp(params.get("max_results", 50), 1, 500),
            "next_cursor": params.get("next_cursor"),
        }
        return self._admin_get(cloud_name, api_key, api_secret, path, query)

    def _search(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        # ``expression`` is required by schema but empty string is valid
        # (match-all). Use .get() rather than _required to allow "".
        if "expression" not in params:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: expression")
        body: dict[str, Any] = {
            "expression": params["expression"],
            "max_results": _clamp(params.get("max_results", 50), 1, 500),
        }
        if params.get("sort_by"):
            body["sort_by"] = params["sort_by"]
        if params.get("next_cursor"):
            body["next_cursor"] = params["next_cursor"]
        if params.get("with_field"):
            body["with_field"] = list(params["with_field"])
        if params.get("aggregate"):
            body["aggregate"] = list(params["aggregate"])
        return self._admin_post(
            cloud_name, api_key, api_secret, "/resources/search", body
        )

    def _delete_asset(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        public_ids = list(_required(params, "public_ids"))
        if not public_ids:
            raise ExecutionError(BAD_REQUEST, "public_ids must be non-empty")
        resource_type = _resource_type(params)
        path = f"/resources/{resource_type}/upload"
        # Cloudinary's DELETE-by-public-ids takes repeated ``public_ids[]``
        # query params plus an optional ``invalidate``.
        query: dict[str, Any] = {"public_ids[]": public_ids}
        if params.get("invalidate"):
            query["invalidate"] = "true"
        return self._admin_delete(cloud_name, api_key, api_secret, path, query)

    def _delete_by_tag(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        tag = _required(params, "tag")
        resource_type = _resource_type(params)
        path = f"/resources/{resource_type}/tags/{_seg(tag)}"
        return self._admin_delete(cloud_name, api_key, api_secret, path)

    def _rename(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        wire: dict[str, Any] = {
            "from_public_id": _required(params, "from_public_id"),
            "to_public_id": _required(params, "to_public_id"),
        }
        if params.get("overwrite") is not None:
            wire["overwrite"] = bool(params["overwrite"])
        if params.get("invalidate") is not None:
            wire["invalidate"] = bool(params["invalidate"])
        return self._upload_call(
            cloud_name, api_key, api_secret, resource_type, "rename", wire
        )

    def _update_tags(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        public_ids = list(_required(params, "public_ids"))
        command = _required(params, "command")
        wire: dict[str, Any] = {
            "public_ids": public_ids,
            "command": command,
        }
        if params.get("tag"):
            wire["tag"] = params["tag"]
        if params.get("tags"):
            wire["tag"] = ",".join(params["tags"])
        return self._upload_call(
            cloud_name, api_key, api_secret, resource_type, "tags", wire
        )

    def _update_context(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        public_ids = list(_required(params, "public_ids"))
        command = _required(params, "command")
        wire: dict[str, Any] = {
            "public_ids": public_ids,
            "command": command,
        }
        if params.get("context"):
            wire["context"] = dict(params["context"])
        return self._upload_call(
            cloud_name, api_key, api_secret, resource_type, "context", wire
        )

    def _list_folders(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        path = "/folders"
        sub = params.get("path")
        if sub:
            path = f"/folders/{_path_id(sub, 'path')}"
        query = {
            "max_results": _clamp(params.get("max_results", 50), 1, 500),
            "next_cursor": params.get("next_cursor"),
        }
        return self._admin_get(cloud_name, api_key, api_secret, path, query)

    def _create_folder(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        folder_path = _required(params, "path")
        path = f"/folders/{_path_id(folder_path, 'path')}"
        return self._admin_post(cloud_name, api_key, api_secret, path, {})

    def _transform_url(self, params: dict, credentials: dict) -> dict:
        cloud_name, _api_key, api_secret = self._creds(credentials)
        public_id = _required(params, "public_id")
        resource_type = _resource_type(params)
        transformation = params.get("transformation") or ""
        version = params.get("version")
        fmt = params.get("format")
        sign = bool(params.get("sign_url"))

        # res.cloudinary.com/{cloud}/{rt}/upload/{transformation}/[s--SIG--/]v{ver}/{public_id}[.{ext}]
        segs = [resource_type, "upload"]
        if sign:
            # Cloudinary signs ``{transformation}/{public_id}`` with SHA-1 then
            # base64url-trims to 8 chars. The transformation is part of the
            # signed payload — signatures don't survive transformation changes.
            payload_parts = [p for p in (transformation, public_id) if p]
            payload = "/".join(payload_parts)
            digest = hashlib.sha1((payload + api_secret).encode("utf-8")).digest()
            import base64 as _b64

            sig = _b64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")[:8]
            segs.append(f"s--{sig}--")
        if transformation:
            segs.append(transformation)
        if version is not None:
            segs.append(f"v{int(version)}")
        tail = quote(public_id, safe="/")
        if fmt:
            tail = f"{tail}.{fmt}"
        segs.append(tail)

        url = f"{DELIVERY_BASE}/{cloud_name}/" + "/".join(segs)
        # res.cloudinary.com is always HTTPS; the http:// form is the same URL.
        http_url = url.replace("https://", "http://", 1)
        return {"url": http_url, "secure_url": url}

    def _list_tags(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        path = f"/tags/{resource_type}"
        query = {
            "prefix": params.get("prefix"),
            "max_results": _clamp(params.get("max_results", 100), 1, 500),
            "next_cursor": params.get("next_cursor"),
        }
        return self._admin_get(cloud_name, api_key, api_secret, path, query)

    def _generate_archive(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        wire: dict[str, Any] = {
            "mode": params.get("mode") or "download",
            "target_format": params.get("target_format") or "zip",
        }
        if params.get("tags"):
            wire["tags"] = list(params["tags"])
        if params.get("public_ids"):
            wire["public_ids"] = list(params["public_ids"])
        if params.get("prefixes"):
            wire["prefixes"] = list(params["prefixes"])
        if params.get("expires_at") is not None:
            wire["expires_at"] = int(params["expires_at"])
        return self._upload_call(
            cloud_name,
            api_key,
            api_secret,
            resource_type,
            "generate_archive",
            wire,
        )

    def _get_usage(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        return self._admin_get(cloud_name, api_key, api_secret, "/usage")

    def _ping(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        return self._admin_get(cloud_name, api_key, api_secret, "/ping")

    # -- Account -------------------------------------------------------------

    def _get_config(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        query = {"settings": _bool_str(params.get("include_settings"))}
        return self._admin_get(cloud_name, api_key, api_secret, "/config", query)

    # -- Resource listings ---------------------------------------------------

    def _list_resources_by_asset_folder(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        query = {"asset_folder": _required(params, "asset_folder")}
        query.update(_listing_query(params))
        return self._admin_get(
            cloud_name, api_key, api_secret, "/resources/by_asset_folder", query
        )

    def _list_resources_by_asset_ids(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        asset_ids = _non_empty_list(params, "asset_ids")
        query: dict[str, Any] = {"asset_ids[]": asset_ids}
        query.update(_listing_flags(params))
        return self._admin_get(
            cloud_name, api_key, api_secret, "/resources/by_asset_ids", query
        )

    def _list_resources_by_tag(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        tag = _seg(_required(params, "tag"))
        path = f"/resources/{resource_type}/tags/{tag}"
        return self._admin_get(
            cloud_name, api_key, api_secret, path, _listing_query(params)
        )

    def _list_resources_by_context(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        query = {
            "key": _required(params, "key"),
            "value": params.get("value"),
        }
        query.update(_listing_query(params))
        return self._admin_get(
            cloud_name,
            api_key,
            api_secret,
            f"/resources/{resource_type}/context",
            query,
        )

    def _list_resources_in_moderation(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        kind = _enum(params, "moderation_kind", _MODERATION_KINDS)
        status = _enum(params, "status", _MODERATION_STATUSES)
        path = f"/resources/{resource_type}/moderations/{kind}/{status}"
        return self._admin_get(
            cloud_name, api_key, api_secret, path, _listing_query(params)
        )

    def _get_asset_by_asset_id(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        asset_id = _seg(_required(params, "asset_id"))
        query = {
            "colors": _bool_str(params.get("include_colors")),
            "image_metadata": _bool_str(params.get("include_image_metadata")),
            "faces": _bool_str(params.get("include_faces")),
            "derived_next_cursor": params.get("derived_next_cursor"),
        }
        for flag in _ASSET_ID_DETAIL_FLAGS:
            query[_ASSET_DETAIL_FLAGS[flag]] = _bool_str(params.get(flag))
        if params.get("max_derived") is not None:
            query["max_results"] = _clamp(params["max_derived"], 1, 100)
        payload = self._admin_get(
            cloud_name, api_key, api_secret, f"/resources/{asset_id}", query
        )
        # Defensive credential scrub; see _upload.
        return scrub.drop(payload, _CRED_FIELDS)

    def _visual_search(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        sources = {
            k: params[k]
            for k in ("image_url", "image_asset_id", "text")
            if params.get(k)
        }
        if len(sources) != 1:
            raise ExecutionError(
                BAD_REQUEST,
                "provide exactly one of image_url, image_asset_id, or text",
            )
        return self._admin_get(
            cloud_name, api_key, api_secret, "/resources/visual_search", sources
        )

    # -- Resource updates ----------------------------------------------------

    def _update_asset(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        delivery_type = _delivery_type(params)
        public_id = _path_id(_required(params, "public_id"), "public_id")
        path = f"/resources/{resource_type}/{delivery_type}/{public_id}"
        payload = self._admin_post(
            cloud_name, api_key, api_secret, path, _asset_update_body(params)
        )
        # Defensive credential scrub; see _upload.
        return scrub.drop(payload, _CRED_FIELDS)

    def _update_asset_by_asset_id(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        asset_id = _seg(_required(params, "asset_id"))
        payload = self._admin_put(
            cloud_name,
            api_key,
            api_secret,
            f"/resources/{asset_id}",
            _asset_update_body(params),
        )
        # Defensive credential scrub; see _upload.
        return scrub.drop(payload, _CRED_FIELDS)

    def _restore_assets(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        delivery_type = _delivery_type(params)
        body: dict[str, Any] = {"public_ids": _non_empty_list(params, "public_ids")}
        if params.get("versions"):
            body["versions"] = list(params["versions"])
        path = f"/resources/{resource_type}/{delivery_type}/restore"
        return self._admin_post(cloud_name, api_key, api_secret, path, body)

    def _restore_assets_by_asset_id(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        body: dict[str, Any] = {"asset_ids": _non_empty_list(params, "asset_ids")}
        if params.get("versions"):
            body["versions"] = list(params["versions"])
        return self._admin_post(
            cloud_name, api_key, api_secret, "/resources/restore", body
        )

    def _related_by_public_id_path(self, params: dict) -> str:
        resource_type = _resource_type(params)
        delivery_type = _delivery_type(params)
        public_id = _path_id(_required(params, "public_id"), "public_id")
        return f"/resources/related_assets/{resource_type}/{delivery_type}/{public_id}"

    def _add_related_assets(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        body = {"assets_to_relate": _non_empty_list(params, "assets_to_relate")}
        return self._admin_post(
            cloud_name,
            api_key,
            api_secret,
            self._related_by_public_id_path(params),
            body,
        )

    def _delete_related_assets(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        body = {"assets_to_unrelate": _non_empty_list(params, "assets_to_unrelate")}
        return self._admin_delete(
            cloud_name,
            api_key,
            api_secret,
            self._related_by_public_id_path(params),
            json_body=body,
        )

    def _add_related_assets_by_asset_id(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        asset_id = _seg(_required(params, "asset_id"))
        body = {"assets_to_relate": _non_empty_list(params, "assets_to_relate")}
        return self._admin_post(
            cloud_name,
            api_key,
            api_secret,
            f"/resources/related_assets/{asset_id}",
            body,
        )

    def _delete_related_assets_by_asset_id(
        self, params: dict, credentials: dict
    ) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        asset_id = _seg(_required(params, "asset_id"))
        body = {"assets_to_unrelate": _non_empty_list(params, "assets_to_unrelate")}
        return self._admin_delete(
            cloud_name,
            api_key,
            api_secret,
            f"/resources/related_assets/{asset_id}",
            json_body=body,
        )

    # -- Resource deletes ----------------------------------------------------

    def _delete_assets_by_asset_id(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        query: dict[str, Any] = {"asset_ids[]": _non_empty_list(params, "asset_ids")}
        if params.get("invalidate"):
            query["invalidate"] = "true"
        if params.get("keep_original") is not None:
            query["keep_original"] = _bool_str(params["keep_original"])
        return self._admin_delete(cloud_name, api_key, api_secret, "/resources", query)

    def _delete_by_prefix(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        delivery_type = _delivery_type(params)
        query: dict[str, Any] = {"prefix": _required(params, "prefix")}
        if params.get("invalidate"):
            query["invalidate"] = "true"
        if params.get("next_cursor"):
            query["next_cursor"] = params["next_cursor"]
        path = f"/resources/{resource_type}/{delivery_type}"
        return self._admin_delete(cloud_name, api_key, api_secret, path, query)

    def _delete_derived_resources(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        ids = _non_empty_list(params, "derived_resource_ids")
        return self._admin_delete(
            cloud_name,
            api_key,
            api_secret,
            "/derived_resources",
            {"derived_resource_ids[]": ids},
        )

    def _delete_backed_up_versions(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        asset_id = _seg(_required(params, "asset_id"))
        ids = _non_empty_list(params, "version_ids")
        return self._admin_delete(
            cloud_name,
            api_key,
            api_secret,
            f"/resources/backup/{asset_id}",
            {"version_ids[]": ids},
        )

    # -- Folders -------------------------------------------------------------

    def _search_folders(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        body: dict[str, Any] = {
            "max_results": _clamp(params.get("max_results", 50), 1, 500),
        }
        if params.get("expression"):
            body["expression"] = params["expression"]
        if params.get("sort_by"):
            body["sort_by"] = list(params["sort_by"])
        if params.get("next_cursor"):
            body["next_cursor"] = params["next_cursor"]
        return self._admin_post(
            cloud_name, api_key, api_secret, "/folders/search", body
        )

    def _rename_folder(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        folder = _path_id(_required(params, "path"), "path")
        to_folder = _required(params, "to_folder")
        _path_id(to_folder, "to_folder")
        return self._admin_put(
            cloud_name,
            api_key,
            api_secret,
            f"/folders/{folder}",
            {"to_folder": to_folder},
        )

    def _delete_folder(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        folder = _path_id(_required(params, "path"), "path")
        query = {"skip_backup": _bool_str(params.get("skip_backup"))}
        return self._admin_delete(
            cloud_name, api_key, api_secret, f"/folders/{folder}", query
        )

    # -- Structured metadata -------------------------------------------------

    def _list_metadata_fields(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        return self._admin_get(cloud_name, api_key, api_secret, "/metadata_fields")

    def _get_metadata_field(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        field_id = _seg(_required(params, "external_id"))
        return self._admin_get(
            cloud_name, api_key, api_secret, f"/metadata_fields/{field_id}"
        )

    def _create_metadata_field(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        body = _metadata_field_body(params)
        body["type"] = _enum(params, "type", _METADATA_FIELD_TYPES)
        body["label"] = _required(params, "label")
        return self._admin_post(
            cloud_name, api_key, api_secret, "/metadata_fields", body
        )

    def _update_metadata_field(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        field_id = _seg(_required(params, "external_id"))
        body = _metadata_field_body(params)
        body.pop("external_id", None)
        if params.get("label"):
            body["label"] = params["label"]
        return self._admin_put(
            cloud_name, api_key, api_secret, f"/metadata_fields/{field_id}", body
        )

    def _delete_metadata_field(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        field_id = _seg(_required(params, "external_id"))
        return self._admin_delete(
            cloud_name, api_key, api_secret, f"/metadata_fields/{field_id}"
        )

    def _update_metadata_datasource(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        field_id = _seg(_required(params, "external_id"))
        values = _datasource_values(_non_empty_list(params, "values"))
        return self._admin_put(
            cloud_name,
            api_key,
            api_secret,
            f"/metadata_fields/{field_id}/datasource",
            {"values": values},
        )

    def _delete_metadata_datasource_entries(
        self, params: dict, credentials: dict
    ) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        field_id = _seg(_required(params, "external_id"))
        body = {"external_ids": _non_empty_list(params, "entry_external_ids")}
        return self._admin_delete(
            cloud_name,
            api_key,
            api_secret,
            f"/metadata_fields/{field_id}/datasource",
            json_body=body,
        )

    def _restore_metadata_datasource_entries(
        self, params: dict, credentials: dict
    ) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        field_id = _seg(_required(params, "external_id"))
        body = {"external_ids": _non_empty_list(params, "entry_external_ids")}
        return self._admin_post(
            cloud_name,
            api_key,
            api_secret,
            f"/metadata_fields/{field_id}/datasource_restore",
            body,
        )

    def _reorder_metadata_datasource(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        field_id = _seg(_required(params, "external_id"))
        body = {
            "order_by": "value",
            "direction": _enum(params, "direction", ("asc", "desc"), "asc"),
        }
        return self._admin_post(
            cloud_name,
            api_key,
            api_secret,
            f"/metadata_fields/{field_id}/datasource/order",
            body,
        )

    def _search_metadata_datasource(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        body = {
            "term": _required(params, "term"),
            "max_results": _clamp(params.get("max_results", 100), 1, 500),
        }
        return self._admin_post(
            cloud_name,
            api_key,
            api_secret,
            "/metadata_fields/datasource/search",
            body,
        )

    def _list_metadata_rules(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        return self._admin_get(cloud_name, api_key, api_secret, "/metadata_rules")

    def _create_metadata_rule(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        body: dict[str, Any] = {
            "metadata_field_id": _required(params, "metadata_field_id"),
            "condition": dict(_required(params, "condition")),
            "result": dict(_required(params, "result")),
            "name": params.get("name"),
        }
        return self._admin_post(
            cloud_name, api_key, api_secret, "/metadata_rules", body
        )

    def _update_metadata_rule(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        rule_id = _seg(_required(params, "external_id"))
        body: dict[str, Any] = {
            k: params.get(k)
            for k in ("metadata_field_id", "condition", "result", "name")
        }
        if params.get("state") is not None:
            body["state"] = _enum(params, "state", ("active", "inactive"))
        return self._admin_put(
            cloud_name, api_key, api_secret, f"/metadata_rules/{rule_id}", body
        )

    def _delete_metadata_rule(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        rule_id = _seg(_required(params, "external_id"))
        return self._admin_delete(
            cloud_name, api_key, api_secret, f"/metadata_rules/{rule_id}"
        )

    # -- Upload presets ------------------------------------------------------

    def _list_upload_presets(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        return self._admin_get(
            cloud_name, api_key, api_secret, "/upload_presets", _page_query(params)
        )

    def _get_upload_preset(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        name = _seg(_required(params, "name"))
        return self._admin_get(
            cloud_name, api_key, api_secret, f"/upload_presets/{name}"
        )

    def _create_upload_preset(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        body = _upload_preset_body(params)
        body["name"] = params.get("name")
        return self._admin_post(
            cloud_name, api_key, api_secret, "/upload_presets", body
        )

    def _update_upload_preset(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        name = _seg(_required(params, "name"))
        return self._admin_put(
            cloud_name,
            api_key,
            api_secret,
            f"/upload_presets/{name}",
            _upload_preset_body(params),
        )

    def _delete_upload_preset(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        name = _seg(_required(params, "name"))
        return self._admin_delete(
            cloud_name, api_key, api_secret, f"/upload_presets/{name}"
        )

    # -- Upload mappings -----------------------------------------------------

    def _list_upload_mappings(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        return self._admin_get(
            cloud_name, api_key, api_secret, "/upload_mappings", _page_query(params)
        )

    def _get_upload_mapping(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        query = {"folder": _required(params, "folder")}
        return self._admin_get(
            cloud_name, api_key, api_secret, "/upload_mappings", query
        )

    def _create_upload_mapping(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        return self._admin_post(
            cloud_name,
            api_key,
            api_secret,
            "/upload_mappings",
            _upload_mapping_body(params),
        )

    def _update_upload_mapping(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        return self._admin_put(
            cloud_name,
            api_key,
            api_secret,
            "/upload_mappings",
            _upload_mapping_body(params),
        )

    def _delete_upload_mapping(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        query = {"folder": _required(params, "folder")}
        return self._admin_delete(
            cloud_name, api_key, api_secret, "/upload_mappings", query
        )

    # -- Transformations -----------------------------------------------------

    def _list_transformations(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        query = _page_query(params, 100)
        query["named"] = _bool_str(params.get("named"))
        return self._admin_get(
            cloud_name, api_key, api_secret, "/transformations", query
        )

    def _get_transformation(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        query = _page_query(params)
        query["transformation"] = _required(params, "transformation")
        return self._admin_get(
            cloud_name, api_key, api_secret, "/transformations", query
        )

    def _create_transformation(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        name = _seg(_required(params, "name"))
        body: dict[str, Any] = {"transformation": _required(params, "definition")}
        if params.get("allowed_for_strict") is not None:
            body["allowed_for_strict"] = bool(params["allowed_for_strict"])
        return self._admin_post(
            cloud_name, api_key, api_secret, f"/transformations/{name}", body
        )

    def _update_transformation(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        transformation = _required(params, "transformation")
        body: dict[str, Any] = {"unsafe_update": params.get("definition")}
        if params.get("allowed_for_strict") is not None:
            body["allowed_for_strict"] = bool(params["allowed_for_strict"])
        if len(_clean(body) or {}) == 0:
            raise ExecutionError(
                BAD_REQUEST, "provide definition or allowed_for_strict to update"
            )
        body["transformation"] = transformation
        return self._admin_put(
            cloud_name, api_key, api_secret, "/transformations", body
        )

    def _delete_transformation(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        query = {"transformation": _required(params, "transformation")}
        return self._admin_delete(
            cloud_name, api_key, api_secret, "/transformations", query
        )

    # -- Streaming profiles --------------------------------------------------

    def _list_streaming_profiles(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        return self._admin_get(cloud_name, api_key, api_secret, "/streaming_profiles")

    def _get_streaming_profile(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        name = _seg(_required(params, "name"))
        return self._admin_get(
            cloud_name, api_key, api_secret, f"/streaming_profiles/{name}"
        )

    def _create_streaming_profile(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        body = _streaming_profile_body(params)
        body["name"] = _required(params, "name")
        return self._admin_post(
            cloud_name, api_key, api_secret, "/streaming_profiles", body
        )

    def _update_streaming_profile(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        name = _seg(_required(params, "name"))
        return self._admin_put(
            cloud_name,
            api_key,
            api_secret,
            f"/streaming_profiles/{name}",
            _streaming_profile_body(params),
        )

    def _delete_streaming_profile(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        name = _seg(_required(params, "name"))
        return self._admin_delete(
            cloud_name, api_key, api_secret, f"/streaming_profiles/{name}"
        )

    # -- Triggers ------------------------------------------------------------

    def _list_triggers(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        query = {"event_type": params.get("event_type")}
        return self._admin_get(cloud_name, api_key, api_secret, "/triggers", query)

    def _create_trigger(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        body = _trigger_body(params)
        body["uri"] = _https_url(_required(params, "uri"), "uri")
        body["event_type"] = _enum(params, "event_type", _TRIGGER_EVENT_TYPES)
        return self._admin_post(cloud_name, api_key, api_secret, "/triggers", body)

    def _update_trigger(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        trigger_id = _seg(_required(params, "trigger_id"))
        body = _trigger_body(params)
        if params.get("new_uri"):
            body["new_uri"] = _https_url(params["new_uri"], "new_uri")
        return self._admin_put(
            cloud_name, api_key, api_secret, f"/triggers/{trigger_id}", body
        )

    def _delete_trigger(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        trigger_id = _seg(_required(params, "trigger_id"))
        return self._admin_delete(
            cloud_name, api_key, api_secret, f"/triggers/{trigger_id}"
        )

    def _test_trigger(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        trigger_id = _seg(_required(params, "trigger_id"))
        sample_data = _required(params, "sample_data")
        if not isinstance(sample_data, dict) or not sample_data:
            raise ExecutionError(BAD_REQUEST, "sample_data must be a non-empty object")
        body = {"sample_data": dict(sample_data)}
        return self._admin_post(
            cloud_name, api_key, api_secret, f"/triggers/{trigger_id}/test", body
        )

    # -- Upload API: asset operations ----------------------------------------

    def _destroy_asset(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        wire: dict[str, Any] = {
            "public_id": _required(params, "public_id"),
            "type": _delivery_type(params),
        }
        if params.get("invalidate") is not None:
            wire["invalidate"] = bool(params["invalidate"])
        return self._upload_call(
            cloud_name, api_key, api_secret, resource_type, "destroy", wire
        )

    def _explicit(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        wire: dict[str, Any] = {
            "public_id": _required(params, "public_id"),
            "type": _delivery_type(params),
        }
        if params.get("eager"):
            wire["eager"] = "|".join(params["eager"])
        for src in (
            "moderation",
            "categorization",
            "detection",
            "ocr",
            "raw_convert",
            "background_removal",
            "auto_tagging",
            "face_coordinates",
            "custom_coordinates",
            "display_name",
        ):
            if params.get(src) is not None:
                wire[src] = params[src]
        for flag in (
            "eager_async",
            "invalidate",
            "overwrite",
            "quality_analysis",
            "accessibility_analysis",
        ):
            if params.get(flag) is not None:
                wire[flag] = bool(params[flag])
        if params.get("tags"):
            wire["tags"] = ",".join(params["tags"])
        if params.get("context"):
            wire["context"] = dict(params["context"])
        if params.get("metadata"):
            wire["metadata"] = _render_metadata(dict(params["metadata"]))
        payload = self._upload_call(
            cloud_name, api_key, api_secret, resource_type, "explicit", wire
        )
        # Defensive credential scrub; see _upload.
        return scrub.drop(payload, _CRED_FIELDS)

    def _explode(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        transformation = _required(params, "transformation")
        if "pg_all" not in transformation.split(","):
            raise ExecutionError(
                BAD_REQUEST, "transformation must include pg_all for explode"
            )
        wire: dict[str, Any] = {
            "public_id": _required(params, "public_id"),
            "transformation": transformation,
            "type": _delivery_type(params),
            "format": params.get("format"),
        }
        return self._upload_call(
            cloud_name, api_key, api_secret, "image", "explode", wire
        )

    def _create_multi(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        tag = params.get("tag")
        urls = params.get("urls")
        if bool(tag) == bool(urls):
            raise ExecutionError(BAD_REQUEST, "provide exactly one of tag or urls")
        wire: dict[str, Any] = {
            "tag": tag or None,
            "urls": list(urls) if urls else None,
            "transformation": params.get("transformation"),
            "format": params.get("format"),
        }
        if params.get("async") is not None:
            wire["async"] = bool(params["async"])
        return self._upload_call(
            cloud_name, api_key, api_secret, "image", "multi", wire
        )

    def _create_text_image(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        wire: dict[str, Any] = {"text": _required(params, "text")}
        for src in (
            "public_id",
            "font_family",
            "font_size",
            "font_color",
            "font_weight",
            "font_style",
            "background",
            "opacity",
            "text_decoration",
        ):
            if params.get(src) is not None:
                wire[src] = params[src]
        return self._upload_call(cloud_name, api_key, api_secret, "image", "text", wire)

    def _update_metadata(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        metadata = _required(params, "metadata")
        wire: dict[str, Any] = {
            "public_ids": _non_empty_list(params, "public_ids"),
            "metadata": _render_metadata(metadata),
            "type": _delivery_type(params),
        }
        if params.get("clear_invalid") is not None:
            wire["clear_invalid"] = bool(params["clear_invalid"])
        return self._upload_call(
            cloud_name, api_key, api_secret, resource_type, "metadata", wire
        )

    # -- Bulk deletion -------------------------------------------------------

    def _delete_all_resources(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        delivery_type = _delivery_type(params)
        query: dict[str, Any] = {"all": "true"}
        if params.get("keep_original") is not None:
            query["keep_original"] = _bool_str(params["keep_original"])
        if params.get("invalidate"):
            query["invalidate"] = "true"
        if params.get("transformations"):
            query["transformations"] = "|".join(params["transformations"])
        if params.get("next_cursor"):
            query["next_cursor"] = params["next_cursor"]
        path = f"/resources/{resource_type}/{delivery_type}"
        return self._admin_delete(cloud_name, api_key, api_secret, path, query)

    # -- Last access reports -------------------------------------------------

    def _create_last_access_report(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        body: dict[str, Any] = {
            "from_date": _iso_date(params, "from_date"),
            "to_date": _iso_date(params, "to_date"),
        }
        if not body["from_date"] and not body["to_date"]:
            raise ExecutionError(BAD_REQUEST, "provide from_date, to_date, or both")
        if params.get("resource_type"):
            body["resource_type"] = _enum(params, "resource_type", _RESOURCE_TYPES)
        if params.get("type"):
            body["type"] = str(params["type"])
        if params.get("exclude_folders"):
            folders = [str(f) for f in params["exclude_folders"]]
            if len(folders) > 50:
                raise ExecutionError(BAD_REQUEST, "exclude_folders allows up to 50")
            body["exclude_folders"] = folders
        if params.get("sort_by"):
            body["sort_by"] = _enum(params, "sort_by", _LAST_ACCESS_SORT_BY)
        if params.get("direction"):
            body["direction"] = _enum(params, "direction", ("asc", "desc"))
        return self._admin_post(
            cloud_name, api_key, api_secret, "/resources_last_access_reports", body
        )

    def _list_last_access_reports(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        return self._admin_get(
            cloud_name,
            api_key,
            api_secret,
            "/resources_last_access_reports",
            _page_query(params, 10),
        )

    def _get_last_access_report(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        report_id = _seg(_required(params, "report_id"))
        return self._admin_get(
            cloud_name,
            api_key,
            api_secret,
            f"/resources_last_access_reports/{report_id}",
        )

    def _list_last_access_report_resources(
        self, params: dict, credentials: dict
    ) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        report_id = _seg(_required(params, "report_id"))
        return self._admin_get(
            cloud_name,
            api_key,
            api_secret,
            f"/resources/last_access_report/{report_id}",
            _page_query(params, 10),
        )

    # -- Upload API: by asset_id and slideshows ------------------------------

    def _destroy_asset_by_asset_id(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        wire: dict[str, Any] = {"asset_id": _required(params, "asset_id")}
        if params.get("invalidate") is not None:
            wire["invalidate"] = bool(params["invalidate"])
        return self._upload_call(
            cloud_name, api_key, api_secret, resource_type, "destroy", wire
        )

    def _create_slideshow(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        manifest_transformation = params.get("manifest_transformation")
        manifest_json = params.get("manifest_json")
        if bool(manifest_transformation) == bool(manifest_json):
            raise ExecutionError(
                BAD_REQUEST,
                "provide exactly one of manifest_transformation or manifest_json",
            )
        wire: dict[str, Any] = {
            "manifest_transformation": manifest_transformation or None,
            "manifest_json": json.dumps(manifest_json) if manifest_json else None,
            "public_id": params.get("public_id"),
            "transformation": params.get("transformation"),
            "upload_preset": params.get("upload_preset"),
        }
        if params.get("overwrite") is not None:
            wire["overwrite"] = bool(params["overwrite"])
        if params.get("tags"):
            wire["tags"] = ",".join(params["tags"])
        return self._upload_call(
            cloud_name, api_key, api_secret, "video", "create_slideshow", wire
        )

    # -- Signed download URLs ------------------------------------------------

    def _private_download_url(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        query = {
            "public_id": _required(params, "public_id"),
            "format": _required(params, "format"),
            "type": _enum(params, "type", _DELIVERY_TYPES, "private"),
            "attachment": _download_flag(params, "attachment"),
            "expires_at": _int_or_none(params.get("expires_at")),
        }
        return self._signed_api_url(
            cloud_name, api_key, api_secret, f"/{resource_type}/download", query
        )

    def _download_by_asset_id_url(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        query = {
            "asset_id": _required(params, "asset_id"),
            "format": params.get("format"),
            "transformation": params.get("transformation"),
            "target_filename": params.get("target_filename"),
            "attachment": _download_flag(params, "attachment"),
            "streaming_attachment": _download_flag(params, "streaming_attachment"),
            "expires_at": _int_or_none(params.get("expires_at")),
        }
        return self._signed_api_url(
            cloud_name, api_key, api_secret, "/asset/download", query
        )

    def _download_backup_url(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        query = {
            "asset_id": _required(params, "asset_id"),
            "version_id": _required(params, "version_id"),
        }
        return self._signed_api_url(
            cloud_name, api_key, api_secret, "/download_backup", query
        )

    def _download_archive_url(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        resource_type = _resource_type(params)
        sources = {
            k: list(params[k])
            for k in ("tags", "public_ids", "prefixes")
            if params.get(k)
        }
        if not sources:
            raise ExecutionError(
                BAD_REQUEST, "provide at least one of tags, public_ids, or prefixes"
            )
        query: dict[str, Any] = {
            "mode": "download",
            "target_format": _enum(params, "target_format", ("zip", "tgz"), "zip"),
            "type": _delivery_type(params),
            "flatten_folders": _download_flag(params, "flatten_folders"),
            "expires_at": _int_or_none(params.get("expires_at")),
            **sources,
        }
        return self._signed_api_url(
            cloud_name,
            api_key,
            api_secret,
            f"/{resource_type}/generate_archive",
            query,
        )

    # -- People --------------------------------------------------------------

    def _list_people(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        query = {
            "name_prefix": params.get("name_prefix"),
            "next_cursor": params.get("next_cursor"),
        }
        if params.get("name_status"):
            query["name_status"] = _enum(
                params, "name_status", ("named", "unnamed", "all")
            )
        return self._admin_get(cloud_name, api_key, api_secret, "/people", query)

    def _get_person(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        person_id = _seg(_required(params, "person_id"))
        return self._admin_get(cloud_name, api_key, api_secret, f"/people/{person_id}")

    def _list_person_assets(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        person_id = _seg(_required(params, "person_id"))
        query = {
            "expression": params.get("expression"),
            "next_cursor": params.get("next_cursor"),
        }
        return self._admin_get(
            cloud_name, api_key, api_secret, f"/people/{person_id}/assets", query
        )

    def _update_person(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        person_id = _seg(_required(params, "person_id"))
        body: dict[str, Any] = {
            "name": params.get("name"),
            "thumbnail_asset_id": params.get("thumbnail_asset_id"),
        }
        if params.get("status"):
            body["status"] = _enum(params, "status", ("active", "hidden"))
        body = {k: v for k, v in body.items() if v is not None}
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields to update")
        return self._admin_put(
            cloud_name, api_key, api_secret, f"/people/{person_id}", body
        )

    # -- Folder roles --------------------------------------------------------

    def _list_folder_roles(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        folder_id = _seg(_required(params, "folder_external_id"))
        return self._admin_get(
            cloud_name, api_key, api_secret, f"/folder_operations/invite/{folder_id}"
        )

    def _update_folder_roles(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        folder_id = _seg(_required(params, "folder_external_id"))
        body = {
            "principal": {
                "id": _required(params, "principal_id"),
                "type": _enum(params, "principal_type", ("user", "group", "apiKey")),
            },
            "operation": _enum(params, "operation", ("add", "remove")),
            "roles": [str(r) for r in _non_empty_list(params, "roles")],
        }
        return self._admin_post(
            cloud_name,
            api_key,
            api_secret,
            f"/folder_operations/invite/{folder_id}",
            body,
        )

    # -- Analyze API ---------------------------------------------------------

    def _analyze_asset(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        analysis_type = _enum(params, "analysis_type", _ANALYSIS_TYPES)
        body: dict[str, Any] = {"source": _analysis_source(params)}
        for name, owner in _ANALYSIS_TYPE_PARAMS.items():
            if params.get(name):
                if analysis_type != owner:
                    raise ExecutionError(
                        BAD_REQUEST, f"{name} only applies to {owner} analysis"
                    )
                body[name] = list(params[name])
        if analysis_type == "ai_vision_tagging":
            body["tag_definitions"] = _tag_definitions(params)
        if params.get("async") is not None:
            body["async"] = bool(params["async"])
        return self._v2_call(
            cloud_name,
            api_key,
            api_secret,
            "analysis",
            "POST",
            f"/analyze/{analysis_type}",
            body,
        )

    def _get_analysis_task(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        task_id = _seg(_required(params, "task_id"))
        return self._v2_call(
            cloud_name, api_key, api_secret, "analysis", "GET", f"/tasks/{task_id}"
        )

    # -- Image Generation API ------------------------------------------------

    def _generate_image(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        return self._v2_call(
            cloud_name,
            api_key,
            api_secret,
            "generate",
            "POST",
            "/text_to_image",
            _generation_body(params),
        )

    def _generate_image_from_references(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        body = _generation_body(params)
        body["reference_images"] = _reference_images(params)
        return self._v2_call(
            cloud_name,
            api_key,
            api_secret,
            "generate",
            "POST",
            "/image_to_image",
            body,
        )

    def _get_generation_task(self, params: dict, credentials: dict) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        task_id = _seg(_required(params, "task_id"))
        return self._v2_call(
            cloud_name, api_key, api_secret, "generate", "GET", f"/tasks/{task_id}"
        )

    # -- Live Streaming API --------------------------------------------------

    def _live(
        self,
        credentials: dict,
        method: str,
        path: str,
        json_body: Optional[dict] = None,
    ) -> dict:
        cloud_name, api_key, api_secret = self._creds(credentials)
        return self._v2_call(
            cloud_name, api_key, api_secret, "video", method, path, json_body
        )

    def _list_live_streams(self, params: dict, credentials: dict) -> dict:
        return _scrub_live_streams(self._live(credentials, "GET", "/live_streams"))

    def _get_live_stream(self, params: dict, credentials: dict) -> dict:
        path = f"/live_streams/{_live_stream_seg(params)}"
        return _scrub_live_streams(self._live(credentials, "GET", path))

    def _create_live_stream(self, params: dict, credentials: dict) -> dict:
        body = _live_stream_body(params)
        body["input"] = {"type": params.get("input_type") or "rtmp"}
        return _scrub_live_streams(
            self._live(credentials, "POST", "/live_streams", body)
        )

    def _update_live_stream(self, params: dict, credentials: dict) -> dict:
        path = f"/live_streams/{_live_stream_seg(params)}"
        body = _live_stream_body(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields to update")
        return _scrub_live_streams(self._live(credentials, "PATCH", path, body))

    def _delete_live_stream(self, params: dict, credentials: dict) -> dict:
        path = f"/live_streams/{_live_stream_seg(params)}"
        return self._live(credentials, "DELETE", path)

    def _activate_live_stream(self, params: dict, credentials: dict) -> dict:
        path = f"/live_streams/{_live_stream_seg(params)}/activate"
        return self._live(credentials, "POST", path)

    def _idle_live_stream(self, params: dict, credentials: dict) -> dict:
        path = f"/live_streams/{_live_stream_seg(params)}/idle"
        return self._live(credentials, "POST", path)

    def _list_live_stream_outputs(self, params: dict, credentials: dict) -> dict:
        path = f"/live_streams/{_live_stream_seg(params)}/outputs"
        return _scrub_live_outputs(self._live(credentials, "GET", path))

    def _get_live_stream_output(self, params: dict, credentials: dict) -> dict:
        return _scrub_live_outputs(
            self._live(credentials, "GET", _live_output_path(params))
        )

    def _create_live_stream_output(self, params: dict, credentials: dict) -> dict:
        path = f"/live_streams/{_live_stream_seg(params)}/outputs"
        body = _live_output_body(params)
        body["type"] = _enum(params, "type", ("hls", "archive", "simulcast"))
        if params.get("vendor"):
            body["vendor"] = params["vendor"]
        if body["type"] == "simulcast" and not body.get("uri"):
            raise ExecutionError(BAD_REQUEST, "simulcast outputs need a uri")
        return _scrub_live_outputs(self._live(credentials, "POST", path, body))

    def _update_live_stream_output(self, params: dict, credentials: dict) -> dict:
        body = _live_output_body(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields to update")
        return _scrub_live_outputs(
            self._live(credentials, "PATCH", _live_output_path(params), body)
        )

    def _delete_live_stream_output(self, params: dict, credentials: dict) -> dict:
        return self._live(credentials, "DELETE", _live_output_path(params))


# ---- Module helpers --------------------------------------------------------

_RESOURCE_TYPES = ("image", "video", "raw")
_DELIVERY_TYPES = ("upload", "private", "authenticated")
_MODERATION_KINDS = (
    "manual",
    "webpurify",
    "aws_rek",
    "aws_rek_video",
    "perception_point",
    "google_video_moderation",
    "duplicate",
)
_LAST_ACCESS_SORT_BY = ("accessed_at", "resource_type", "created_at")
_MODERATION_STATUSES = ("pending", "approved", "rejected", "queued", "aborted")
_METADATA_FIELD_TYPES = ("string", "integer", "date", "enum", "set")
_TRIGGER_EVENT_TYPES = (
    "all",
    "access_control_changed",
    "bulk_refresh_auto_fetch",
    "create_folder",
    "delete",
    "delete_by_token",
    "delete_folder",
    "eager",
    "error",
    "explode",
    "generate_archive",
    "info",
    "invalidate_custom_cdn",
    "moderation",
    "moderation_summary",
    "move",
    "move_or_rename_asset_folder",
    "multi",
    "proof_status_changed",
    "publish",
    "rename",
    "report",
    "related_assets",
    "resource_context_changed",
    "resource_display_name_changed",
    "resource_metadata_changed",
    "resource_tags_changed",
    "restore_asset_version",
    "upload",
)

_ASSET_DETAIL_FLAGS = {
    "include_media_metadata": "media_metadata",
    "include_quality_analysis": "quality_analysis",
    "include_accessibility_analysis": "accessibility_analysis",
    "include_pages": "pages",
    "include_phash": "phash",
    "include_coordinates": "coordinates",
    "include_versions": "versions",
    "include_related": "related",
}
_ASSET_ID_DETAIL_FLAGS = (
    "include_quality_analysis",
    "include_accessibility_analysis",
    "include_pages",
    "include_phash",
    "include_coordinates",
    "include_versions",
)
_ANALYSIS_TYPES = (
    "ai_vision_general",
    "ai_vision_moderation",
    "ai_vision_tagging",
    "captioning",
    "cld_fashion",
    "cld_text",
    "coco",
    "google_logo_detection",
    "google_tagging",
    "human_anatomy",
    "image_quality",
    "lvis",
    "shop_classifier",
    "unidet",
    "watermark_detection",
)
_ANALYSIS_TYPE_PARAMS = {
    "prompts": "ai_vision_general",
    "rejection_questions": "ai_vision_moderation",
}
_MODEL_PREFERENCES = (
    "balanced",
    "quality",
    "economy",
    "balanced_fast",
    "quality_fast",
    "economy_fast",
)
_STREAM_URI_SCHEMES = ("rtmp://", "rtmps://", "srt://")


def _iso_date(params: dict, name: str) -> Optional[str]:
    value = params.get(name)
    if not value:
        return None
    s = str(value)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a yyyy-mm-dd date")
    return s


def _int_or_none(value: Any) -> Optional[int]:
    return int(value) if value is not None else None


def _download_flag(params: dict, name: str) -> Optional[bool]:
    return True if params.get(name) else None


def _analysis_source(params: dict) -> dict:
    asset_id = params.get("asset_id")
    uri = params.get("uri")
    if bool(asset_id) == bool(uri):
        raise ExecutionError(BAD_REQUEST, "provide exactly one of asset_id or uri")
    if asset_id:
        return {"asset_id": asset_id}
    return {"uri": _https_url(uri, "uri")}


def _tag_definitions(params: dict) -> list:
    out = []
    for entry in _non_empty_list(params, "tag_definitions"):
        if (
            not isinstance(entry, dict)
            or not entry.get("name")
            or not entry.get("description")
        ):
            raise ExecutionError(
                BAD_REQUEST, "each tag definition needs a name and description"
            )
        out.append({"name": entry["name"], "description": entry["description"]})
    return out


def _generation_model(params: dict) -> Optional[dict]:
    model_id = params.get("model_id")
    family = params.get("model_family")
    auto = bool(params.get("auto_model"))
    if sum(bool(x) for x in (model_id, family, auto)) > 1:
        raise ExecutionError(
            BAD_REQUEST, "use only one of model_id, model_family, or auto_model"
        )
    if params.get("model_tier") and not family:
        raise ExecutionError(BAD_REQUEST, "model_tier needs model_family")
    if params.get("model_preference") and not auto:
        raise ExecutionError(BAD_REQUEST, "model_preference needs auto_model")
    if model_id:
        return {"id": model_id}
    if family:
        model = {"family": family}
        if params.get("model_tier"):
            model["tier"] = _enum(params, "model_tier", ("standard", "premium"))
        return model
    if auto:
        model = {"mode": "auto"}
        if params.get("model_preference"):
            model["preference"] = _enum(params, "model_preference", _MODEL_PREFERENCES)
        return model
    return None


def _generation_image_size(params: dict) -> Optional[dict]:
    ratio = {k: params[k] for k in ("aspect_ratio", "resolution") if params.get(k)}
    pixels = {k: int(params[k]) for k in ("width", "height") if params.get(k)}
    if ratio and pixels:
        raise ExecutionError(
            BAD_REQUEST, "use aspect_ratio/resolution or width/height, not both"
        )
    if pixels and len(pixels) != 2:
        raise ExecutionError(BAD_REQUEST, "width and height go together")
    return ratio or pixels or None


def _generation_body(params: dict) -> dict:
    body: dict[str, Any] = {"prompt": _required(params, "prompt")}
    model = _generation_model(params)
    if model:
        body["model"] = model
    size = _generation_image_size(params)
    if size:
        body["image_size"] = size
    if params.get("format"):
        body["format"] = params["format"]
    target = {
        "public_id": params.get("public_id"),
        "upload_preset": params.get("upload_preset"),
    }
    if params.get("target_type"):
        target["target_type"] = _enum(
            params, "target_type", ("managed_asset", "temporary")
        )
    target = {k: v for k, v in target.items() if v is not None}
    if target:
        body["target"] = target
    if params.get("seed") is not None:
        body["seed"] = int(params["seed"])
    if params.get("async") is not None:
        body["async"] = bool(params["async"])
    return body


def _reference_images(params: dict) -> list:
    refs = _non_empty_list(params, "reference_images")
    if len(refs) > 4:
        raise ExecutionError(BAD_REQUEST, "at most 4 reference_images")
    out = []
    for ref in refs:
        if not isinstance(ref, dict) or bool(ref.get("url")) == bool(
            ref.get("asset_id")
        ):
            raise ExecutionError(
                BAD_REQUEST, "each reference image needs exactly one of url or asset_id"
            )
        if ref.get("url"):
            out.append(
                {"source_type": "url", "url": _https_url(ref["url"], "reference url")}
            )
        else:
            out.append({"source_type": "managed_asset", "asset_id": ref["asset_id"]})
    return out


def _live_stream_seg(params: dict) -> str:
    return _seg(_required(params, "live_stream_id"))


def _live_output_path(params: dict) -> str:
    output_id = _seg(_required(params, "output_id"))
    return f"/live_streams/{_live_stream_seg(params)}/outputs/{output_id}"


def _live_stream_body(params: dict) -> dict:
    body: dict[str, Any] = {}
    if params.get("name") is not None:
        body["name"] = params["name"]
    for src in ("idle_timeout_sec", "max_runtime_sec"):
        if params.get(src) is not None:
            body[src] = int(params[src])
    return body


def _live_output_body(params: dict) -> dict:
    body: dict[str, Any] = {}
    for src in ("name", "stream_key", "public_id"):
        if params.get(src) is not None:
            body[src] = params[src]
    if params.get("uri") is not None:
        uri = str(params["uri"])
        if not uri.startswith(_STREAM_URI_SCHEMES):
            raise ExecutionError(
                BAD_REQUEST, "uri must be an rtmp://, rtmps:// or srt:// URL"
            )
        body["uri"] = uri
    return body


def _scrub_output(output: Any) -> Any:
    # stream_key: the third-party destination's publishing secret.
    return scrub.drop(output, ["stream_key"])


def _scrub_stream(stream: Any) -> Any:
    if isinstance(stream, dict) and isinstance(stream.get("outputs"), list):
        return {**stream, "outputs": [_scrub_output(o) for o in stream["outputs"]]}
    return stream


def _scrub_data(payload: Any, fn) -> Any:
    if not isinstance(payload, dict):
        return payload
    data = payload.get("data")
    if isinstance(data, list):
        return {**payload, "data": [fn(d) for d in data]}
    if isinstance(data, dict):
        return {**payload, "data": fn(data)}
    return payload


def _scrub_live_streams(payload: Any) -> Any:
    return _scrub_data(payload, _scrub_stream)


def _scrub_live_outputs(payload: Any) -> Any:
    return _scrub_data(payload, _scrub_output)


def _enum(params: dict, name: str, allowed, default: Optional[str] = None) -> str:
    value = params.get(name) or default
    if value is None:
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    if value not in allowed:
        raise ExecutionError(
            BAD_REQUEST, f"{name} must be one of: {', '.join(allowed)}"
        )
    return value


def _resource_type(params: dict) -> str:
    return _enum(params, "resource_type", _RESOURCE_TYPES, "image")


def _delivery_type(params: dict) -> str:
    return _enum(params, "type", _DELIVERY_TYPES, "upload")


def _seg(value: Any) -> str:
    """Encode one URL path segment; rejects dot segments that would climb."""
    s = str(value)
    if s in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {s!r}")
    return quote(s, safe="")


def _path_id(value: Any, name: str) -> str:
    """Encode a slash-delimited public_id or folder path for the URL."""
    s = str(value)
    if any(part in ("", ".", "..") for part in s.split("/")):
        raise ExecutionError(BAD_REQUEST, f"invalid {name}: {s!r}")
    return quote(s, safe="/")


def _https_url(value: Any, name: str) -> str:
    s = str(value)
    if not s.startswith("https://"):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an https:// URL")
    return s


def _non_empty_list(params: dict, name: str) -> list:
    value = _required(params, name)
    items = list(value)
    if not items:
        raise ExecutionError(BAD_REQUEST, f"{name} must be non-empty")
    return items


def _page_query(params: dict, default: int = 50) -> dict:
    return {
        "max_results": _clamp(params.get("max_results", default), 1, 500),
        "next_cursor": params.get("next_cursor"),
    }


def _listing_flags(params: dict) -> dict:
    query: dict[str, Any] = {
        flag: _bool_str(params.get(flag))
        for flag in ("tags", "context", "metadata", "moderations")
    }
    if params.get("fields"):
        query["fields"] = ",".join(params["fields"])
    return query


def _listing_query(params: dict) -> dict:
    query = _page_query(params)
    query.update(_listing_flags(params))
    if params.get("direction"):
        query["direction"] = _enum(params, "direction", ("asc", "desc"))
    return query


def _render_metadata(metadata: dict) -> str:
    """Render structured metadata as ``external_id=value|...`` for the wire.

    List values (set fields) are JSON-encoded; ``=``, ``|`` and ``"`` inside
    scalar values are backslash-escaped per Cloudinary's REST format.
    """
    parts = []
    for key in sorted(metadata):
        value = metadata[key]
        if isinstance(value, list):
            rendered = json.dumps([str(v) for v in value])
        else:
            rendered = str(value)
            for ch in ("\\", "=", "|", '"'):
                rendered = rendered.replace(ch, "\\" + ch)
        parts.append(f"{key}={rendered}")
    return "|".join(parts)


def _asset_update_body(params: dict) -> dict:
    body: dict[str, Any] = {}
    for src in (
        "display_name",
        "asset_folder",
        "face_coordinates",
        "custom_coordinates",
        "quality_override",
        "moderation_status",
        "auto_tagging",
        "detection",
        "ocr",
        "raw_convert",
        "categorization",
        "background_removal",
    ):
        if params.get(src) is not None:
            body[src] = params[src]
    for flag in ("unique_display_name", "clear_invalid"):
        if params.get(flag) is not None:
            body[flag] = bool(params[flag])
    if params.get("tags") is not None:
        body["tags"] = ",".join(params["tags"])
    if params.get("context"):
        body["context"] = _render_signed(dict(params["context"]))
    if params.get("metadata"):
        body["metadata"] = _render_metadata(dict(params["metadata"]))
    if not body:
        raise ExecutionError(BAD_REQUEST, "no fields to update")
    return body


def _datasource_values(values: list) -> list:
    out = []
    for entry in values:
        if not isinstance(entry, dict) or not entry.get("value"):
            raise ExecutionError(BAD_REQUEST, "each datasource entry needs a value")
        item = {"value": entry["value"]}
        if entry.get("external_id"):
            item["external_id"] = entry["external_id"]
        out.append(item)
    return out


def _metadata_field_body(params: dict) -> dict:
    body: dict[str, Any] = {}
    for src in ("external_id", "default_value", "validation", "restrictions"):
        if params.get(src) is not None:
            body[src] = params[src]
    for flag in ("mandatory", "default_disabled", "allow_dynamic_list_values"):
        if params.get(flag) is not None:
            body[flag] = bool(params[flag])
    if params.get("datasource_values"):
        body["datasource"] = {
            "values": _datasource_values(list(params["datasource_values"]))
        }
    return body


def _upload_preset_body(params: dict) -> dict:
    body: dict[str, Any] = {}
    for src in (
        "folder",
        "asset_folder",
        "transformation",
        "moderation",
        "categorization",
        "auto_tagging",
        "type",
    ):
        if params.get(src) is not None:
            body[src] = params[src]
    for flag in (
        "unsigned",
        "disallow_public_id",
        "live",
        "overwrite",
        "use_filename",
        "unique_filename",
        "use_asset_folder_as_public_id_prefix",
    ):
        if params.get(flag) is not None:
            body[flag] = bool(params[flag])
    if params.get("tags"):
        body["tags"] = ",".join(params["tags"])
    if params.get("allowed_formats"):
        body["allowed_formats"] = ",".join(params["allowed_formats"])
    if params.get("eager"):
        body["eager"] = "|".join(params["eager"])
    return body


def _upload_mapping_body(params: dict) -> dict:
    return {
        "folder": _required(params, "folder"),
        "template": _https_url(_required(params, "template"), "template"),
    }


def _streaming_profile_body(params: dict) -> dict:
    reps = _non_empty_list(params, "representations")
    body: dict[str, Any] = {
        "representations": json.dumps([{"transformation": t} for t in reps]),
    }
    if params.get("display_name"):
        body["display_name"] = params["display_name"]
    return body


def _trigger_body(params: dict) -> dict:
    body: dict[str, Any] = {}
    if params.get("additive") is not None:
        body["additive"] = bool(params["additive"])
    if params.get("filter") is not None:
        body["filter"] = dict(params["filter"])
    if params.get("auth_scheme") is not None:
        body["auth_scheme"] = _enum(
            params, "auth_scheme", ("default", "legacy_hmac", "eddsa_v2")
        )
    if params.get("payload_template") is not None:
        body["payload_template"] = params["payload_template"]
    return body


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _bool_str(v) -> Optional[str]:
    if v is None:
        return None
    return "true" if v else "false"


def _clean(d: Optional[dict]) -> Optional[dict]:
    if not d:
        return None
    return {k: v for k, v in d.items() if v is not None}


def _render_signed(v: Any) -> str:
    """Render a param value as it must appear in the signature payload.

    Cloudinary expects lists comma-joined, dicts as ``k=v|k=v``, booleans
    lowercase, everything else stringified.
    """
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, list):
        return ",".join(str(x) for x in v)
    if isinstance(v, dict):
        return "|".join(f"{k}={v[k]}" for k in sorted(v.keys()))
    return str(v)


def _render_form(v: Any) -> str:
    """Render a param value for the multipart/form-data body.

    Same shape as the signed payload for scalars and dicts; list values are
    expanded into ``k[]`` fields by ``_upload_call`` before this is reached.
    """
    return _render_signed(v)


# Keep ``requests`` referenced so static analyzers preserve the import; the
# tests rely on it for the shared HTTPClient session.
_ = requests

__all__ = ["API_BASE", "API_V2_BASE", "DELIVERY_BASE", "CloudinaryAdapter"]
