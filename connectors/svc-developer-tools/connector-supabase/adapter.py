"""Supabase provider adapter -- pure business logic.

One integration account = one Supabase project. Credentials carry the
``project_url`` (e.g. ``https://abcd.supabase.co``) and the
``service_role_key`` JWT. Every Supabase sub-API (PostgREST, GoTrue, Storage,
Edge Functions) is gated by the same JWT, which must be sent in BOTH
``apikey`` and ``Authorization: Bearer`` headers.

Capability surface:
    Data (PostgREST):  query_table, insert_rows, update_rows, delete_rows,
                       call_rpc, list_tables, list_functions, count_rows
    Auth (GoTrue):     list_auth_users, get_auth_user, create_auth_user,
                       update_auth_user, delete_auth_user,
                       invite_user_by_email, generate_link,
                       list/update/delete_auth_user_factor(s),
                       list_auth_user_passkeys, delete_auth_user_passkey,
                       list_auth_audit_logs, *_sso_provider(s),
                       *_oauth_client(s), *_custom_oauth_provider(s),
                       get_auth_settings, get_auth_health, send_magic_link,
                       send_password_recovery, resend_auth_email
    Storage:           list_buckets, create_bucket, list_storage_objects,
                       upload_storage_object, download_storage_object,
                       delete_storage_object, sign_storage_url,
                       get/update/empty/delete_bucket,
                       list_storage_objects_v2, update_storage_object,
                       get_storage_object_info, move_storage_object,
                       copy_storage_object, sign_storage_urls,
                       create_signed_upload_url, delete_storage_object_versions,
                       get/update/delete_bucket_lifecycle, purge_bucket_cache,
                       purge_storage_object_cache
    Analytics:         list/create/delete_analytics_bucket,
                       get_iceberg_catalog_config, *_iceberg_namespace(s),
                       *_iceberg_table(s), commit_iceberg_table
    Vectors:           *_vector_bucket(s), *_vector_index(es), put/get/list/
                       query/delete_vectors
    Edge Functions:    invoke_edge_function
    Realtime:          broadcast_realtime_message

Notes:
    - The service_role JWT bypasses RLS. The adapter never logs it and
      scrubs anon/service-role keys, DB passwords, and JWT secrets out of
      any response payload before returning to the agent.
    - Non-public schemas use ``Accept-Profile`` (reads) / ``Content-Profile``
      (writes) headers, not URL paths.
    - Storage list is POST with paging in the body (counter-intuitive).
    - Verify probes the GoTrue admin users list, which requires service_role.
"""

import base64
import json
import uuid
from typing import Any, Optional
from urllib.parse import parse_qsl, quote

from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    scrub,
)

# Top-level keys we never want bubbling out of any Supabase response. The
# Supabase API itself doesn't normally echo these, but defence-in-depth keeps
# the agent safe if a future endpoint starts surfacing them (e.g. through an
# RPC that selects from a settings table).
_SCRUB_KEYS = (
    "anon_key",
    "service_role_key",
    "service_role",
    "anon",
    "jwt_secret",
    "db_password",
    "database_password",
    "password",
)


_SECRET_CONFIG_MARKERS = ("secret", "token", "access-key", "password", "credential")

# Iceberg REST joins multi-level namespace parts with the unit separator.
_NS_SEP = "\x1f"

_EDGE_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")

_COUNT_MODES = ("exact", "planned", "estimated")

_TRANSFORM_FIELDS = ("width", "height", "resize", "format", "quality")

_SSO_FIELDS = (
    "metadata_url",
    "metadata_xml",
    "domains",
    "attribute_mapping",
    "name_id_format",
    "resource_id",
    "disabled",
)

_NAME_ID_FORMATS = {
    "persistent": "urn:oasis:names:tc:SAML:2.0:nameid-format:persistent",
    "emailAddress": "urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress",
    "transient": "urn:oasis:names:tc:SAML:2.0:nameid-format:transient",
    "unspecified": "urn:oasis:names:tc:SAML:1.1:nameid-format:unspecified",
}

_OAUTH_CLIENT_FIELDS = (
    "client_name",
    "client_uri",
    "logo_uri",
    "redirect_uris",
    "grant_types",
    "token_endpoint_auth_method",
)

_CUSTOM_PROVIDER_FIELDS = (
    "name",
    "client_id",
    "client_secret",
    "acceptable_client_ids",
    "scopes",
    "custom_claims_allowlist",
    "pkce_enabled",
    "attribute_mapping",
    "authorization_params",
    "enabled",
    "email_optional",
    "issuer",
    "discovery_url",
    "skip_nonce_check",
    "authorization_url",
    "token_url",
    "userinfo_url",
    "jwks_uri",
)


class SupabaseAdapter:
    def __init__(self) -> None:
        self._http_factory = lambda base_url, session=None: HTTPClient(
            base_url=base_url, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            # data
            "supabase.query_table": self._query_table,
            "supabase.insert_rows": self._insert_rows,
            "supabase.update_rows": self._update_rows,
            "supabase.delete_rows": self._delete_rows,
            "supabase.call_rpc": self._call_rpc,
            "supabase.list_tables": self._list_tables,
            "supabase.list_functions": self._list_functions,
            "supabase.count_rows": self._count_rows,
            # auth
            "supabase.list_auth_users": self._list_auth_users,
            "supabase.get_auth_user": self._get_auth_user,
            "supabase.create_auth_user": self._create_auth_user,
            "supabase.update_auth_user": self._update_auth_user,
            "supabase.delete_auth_user": self._delete_auth_user,
            "supabase.invite_user_by_email": self._invite_user_by_email,
            "supabase.generate_link": self._generate_link,
            "supabase.list_auth_user_factors": self._list_auth_user_factors,
            "supabase.update_auth_user_factor": self._update_auth_user_factor,
            "supabase.delete_auth_user_factor": self._delete_auth_user_factor,
            "supabase.list_auth_user_passkeys": self._list_auth_user_passkeys,
            "supabase.delete_auth_user_passkey": self._delete_auth_user_passkey,
            "supabase.list_auth_audit_logs": self._list_auth_audit_logs,
            "supabase.list_sso_providers": self._list_sso_providers,
            "supabase.get_sso_provider": self._get_sso_provider,
            "supabase.create_sso_provider": self._create_sso_provider,
            "supabase.update_sso_provider": self._update_sso_provider,
            "supabase.delete_sso_provider": self._delete_sso_provider,
            "supabase.list_oauth_clients": self._list_oauth_clients,
            "supabase.get_oauth_client": self._get_oauth_client,
            "supabase.create_oauth_client": self._create_oauth_client,
            "supabase.update_oauth_client": self._update_oauth_client,
            "supabase.delete_oauth_client": self._delete_oauth_client,
            "supabase.list_custom_oauth_providers": self._list_custom_oauth_providers,
            "supabase.get_custom_oauth_provider": self._get_custom_oauth_provider,
            "supabase.create_custom_oauth_provider": self._create_custom_oauth_provider,
            "supabase.update_custom_oauth_provider": self._update_custom_oauth_provider,
            "supabase.delete_custom_oauth_provider": self._delete_custom_oauth_provider,
            "supabase.get_auth_settings": self._get_auth_settings,
            "supabase.get_auth_health": self._get_auth_health,
            "supabase.send_magic_link": self._send_magic_link,
            "supabase.send_password_recovery": self._send_password_recovery,
            "supabase.resend_auth_email": self._resend_auth_email,
            # storage
            "supabase.list_buckets": self._list_buckets,
            "supabase.create_bucket": self._create_bucket,
            "supabase.list_storage_objects": self._list_storage_objects,
            "supabase.upload_storage_object": self._upload_storage_object,
            "supabase.download_storage_object": self._download_storage_object,
            "supabase.delete_storage_object": self._delete_storage_object,
            "supabase.sign_storage_url": self._sign_storage_url,
            "supabase.get_bucket": self._get_bucket,
            "supabase.update_bucket": self._update_bucket,
            "supabase.empty_bucket": self._empty_bucket,
            "supabase.delete_bucket": self._delete_bucket,
            "supabase.list_storage_objects_v2": self._list_storage_objects_v2,
            "supabase.update_storage_object": self._update_storage_object,
            "supabase.get_storage_object_info": self._get_storage_object_info,
            "supabase.move_storage_object": self._move_storage_object,
            "supabase.copy_storage_object": self._copy_storage_object,
            "supabase.sign_storage_urls": self._sign_storage_urls,
            "supabase.create_signed_upload_url": self._create_signed_upload_url,
            "supabase.delete_storage_object_versions": self._delete_storage_object_versions,
            "supabase.get_bucket_lifecycle": self._get_bucket_lifecycle,
            "supabase.update_bucket_lifecycle": self._update_bucket_lifecycle,
            "supabase.delete_bucket_lifecycle": self._delete_bucket_lifecycle,
            "supabase.purge_bucket_cache": self._purge_bucket_cache,
            "supabase.purge_storage_object_cache": self._purge_storage_object_cache,
            # storage analytics (iceberg)
            "supabase.list_analytics_buckets": self._list_analytics_buckets,
            "supabase.create_analytics_bucket": self._create_analytics_bucket,
            "supabase.delete_analytics_bucket": self._delete_analytics_bucket,
            "supabase.get_iceberg_catalog_config": self._get_iceberg_catalog_config,
            "supabase.list_iceberg_namespaces": self._list_iceberg_namespaces,
            "supabase.create_iceberg_namespace": self._create_iceberg_namespace,
            "supabase.get_iceberg_namespace": self._get_iceberg_namespace,
            "supabase.drop_iceberg_namespace": self._drop_iceberg_namespace,
            "supabase.list_iceberg_tables": self._list_iceberg_tables,
            "supabase.create_iceberg_table": self._create_iceberg_table,
            "supabase.get_iceberg_table": self._get_iceberg_table,
            "supabase.commit_iceberg_table": self._commit_iceberg_table,
            "supabase.drop_iceberg_table": self._drop_iceberg_table,
            # storage vectors
            "supabase.list_vector_buckets": self._list_vector_buckets,
            "supabase.create_vector_bucket": self._create_vector_bucket,
            "supabase.get_vector_bucket": self._get_vector_bucket,
            "supabase.delete_vector_bucket": self._delete_vector_bucket,
            "supabase.list_vector_indexes": self._list_vector_indexes,
            "supabase.create_vector_index": self._create_vector_index,
            "supabase.get_vector_index": self._get_vector_index,
            "supabase.delete_vector_index": self._delete_vector_index,
            "supabase.put_vectors": self._put_vectors,
            "supabase.get_vectors": self._get_vectors,
            "supabase.list_vectors": self._list_vectors,
            "supabase.query_vectors": self._query_vectors,
            "supabase.delete_vectors": self._delete_vectors,
            # edge functions
            "supabase.invoke_edge_function": self._invoke_edge_function,
            # realtime
            "supabase.broadcast_realtime_message": self._broadcast_realtime_message,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        # The GoTrue admin API only accepts the service_role key, so an anon
        # key or a wrong project fails here instead of on the first admin call.
        capability_id = "supabase.list_auth_users"
        try:
            self._list_auth_users({"per_page": 1}, credentials)
        except ExecutionError as e:
            message = e.message
            if e.code == NOT_FOUND:
                message = (
                    "supabase project unreachable; check project_url: "
                    f"{credentials.get('project_url', '')}"
                )
            return {
                "verified": False,
                "upstream_error": message,
                "verified_capability_id": capability_id,
                "error_code": e.code
                if e.code in (INVALID_TOKEN, RATE_LIMITED)
                else UPSTREAM_ERROR,
            }
        return {
            "verified": True,
            "upstream_error": "",
            "verified_capability_id": capability_id,
            "error_code": "",
        }

    # ---- request plumbing --------------------------------------------------

    def _client(self, credentials: dict) -> HTTPClient:
        project_url, _ = _project_and_key(credentials)
        return self._http_factory(project_url)

    def _auth_headers(self, credentials: dict, extra: Optional[dict] = None) -> dict:
        _, key = _project_and_key(credentials)
        headers = {"apikey": key, "Authorization": f"Bearer {key}"}
        if extra:
            headers.update(extra)
        return headers

    # ---- data (PostgREST) --------------------------------------------------

    def _postgrest_filter_params(self, filters: dict) -> list[tuple[str, str]]:
        """Serialize a {column: 'op.value'} filter dict to query tuples."""
        params: list[tuple[str, str]] = []
        for column, expr in filters.items():
            if expr is None:
                continue
            params.append((str(column), str(expr)))
        return params

    def _query_table(self, params: dict, credentials: dict) -> dict:
        table = _required(params, "table")
        schema = params.get("schema", "public")
        http = self._client(credentials)
        query: list[tuple[str, Any]] = [("select", params.get("select", "*"))]
        if params.get("order"):
            query.append(("order", params["order"]))
        if params.get("limit") is not None:
            query.append(("limit", params["limit"]))
        if params.get("offset") is not None:
            query.append(("offset", params["offset"]))
        for k, v in self._postgrest_filter_params(params.get("filter") or {}):
            query.append((k, v))
        headers = self._auth_headers(credentials, {"Accept-Profile": schema})
        resp = http.get(f"/rest/v1/{_seg(table)}", params=query, headers=headers)
        body = _json_or_empty(resp)
        return {"rows": body if isinstance(body, list) else [body]}

    def _count_rows(self, params: dict, credentials: dict) -> dict:
        table = _required(params, "table")
        mode = params.get("count", "exact")
        if mode not in _COUNT_MODES:
            raise ExecutionError(BAD_REQUEST, f"unsupported count mode: {mode}")
        extra = {
            "Accept-Profile": params.get("schema", "public"),
            "Prefer": f"count={mode}",
        }
        http = self._client(credentials)
        resp = http.request(
            "HEAD",
            f"/rest/v1/{_seg(table)}",
            params=self._postgrest_filter_params(params.get("filter") or {}) or None,
            headers=self._auth_headers(credentials, extra),
        )
        total = (resp.headers.get("Content-Range") or "").rpartition("/")[2]
        if not total.isdigit():
            raise ExecutionError(
                UPSTREAM_ERROR, "PostgREST response did not include a row count"
            )
        return {"count": int(total), "mode": mode}

    def _insert_rows(self, params: dict, credentials: dict) -> dict:
        table = _required(params, "table")
        rows = _required(params, "rows")
        if not isinstance(rows, list) or not rows:
            raise ExecutionError(BAD_REQUEST, "rows must be a non-empty array")
        schema = params.get("schema", "public")
        prefer = ["return=representation"]
        if params.get("upsert"):
            prefer.append("resolution=merge-duplicates")
        extra = {
            "Content-Profile": schema,
            "Content-Type": "application/json",
            "Prefer": ",".join(prefer),
        }
        query: list[tuple[str, str]] = []
        if params.get("upsert") and params.get("on_conflict"):
            query.append(("on_conflict", str(params["on_conflict"])))
        http = self._client(credentials)
        resp = http.post(
            f"/rest/v1/{_seg(table)}",
            params=query or None,
            data=json.dumps(rows),
            headers=self._auth_headers(credentials, extra),
        )
        body = _json_or_empty(resp)
        return {"rows": body if isinstance(body, list) else [body]}

    def _update_rows(self, params: dict, credentials: dict) -> dict:
        table = _required(params, "table")
        patch = _required(params, "patch")
        filters = _required(params, "filter")
        if not isinstance(filters, dict) or not filters:
            raise ExecutionError(
                BAD_REQUEST, "update requires at least one filter entry"
            )
        schema = params.get("schema", "public")
        extra = {
            "Content-Profile": schema,
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        }
        http = self._client(credentials)
        resp = http.patch(
            f"/rest/v1/{_seg(table)}",
            params=self._postgrest_filter_params(filters),
            data=json.dumps(patch),
            headers=self._auth_headers(credentials, extra),
        )
        body = _json_or_empty(resp)
        return {"rows": body if isinstance(body, list) else [body]}

    def _delete_rows(self, params: dict, credentials: dict) -> dict:
        table = _required(params, "table")
        filters = _required(params, "filter")
        if not isinstance(filters, dict) or not filters:
            raise ExecutionError(
                BAD_REQUEST, "delete requires at least one filter entry"
            )
        schema = params.get("schema", "public")
        extra = {
            "Content-Profile": schema,
            "Prefer": "return=representation",
        }
        http = self._client(credentials)
        resp = http.delete(
            f"/rest/v1/{_seg(table)}",
            params=self._postgrest_filter_params(filters),
            headers=self._auth_headers(credentials, extra),
        )
        body = _json_or_empty(resp)
        return {"rows": body if isinstance(body, list) else [body]}

    def _call_rpc(self, params: dict, credentials: dict) -> dict:
        fn = _required(params, "function_name")
        schema = params.get("schema", "public")
        extra = {
            "Content-Profile": schema,
            "Accept-Profile": schema,
            "Content-Type": "application/json",
        }
        http = self._client(credentials)
        resp = http.post(
            f"/rest/v1/rpc/{_seg(fn)}",
            data=json.dumps(params.get("args") or {}),
            headers=self._auth_headers(credentials, extra),
        )
        return {"result": _json_or_empty(resp)}

    def _list_tables(self, params: dict, credentials: dict) -> dict:
        schema = params.get("schema", "public")
        http = self._client(credentials)
        headers = self._auth_headers(credentials, {"Accept-Profile": schema})
        resp = http.get("/rest/v1/", headers=headers)
        doc = _json_or_empty(resp) or {}
        tables = []
        for name, spec in (doc.get("definitions") or {}).items():
            kind = (
                "view"
                if isinstance(spec, dict) and spec.get("type") == "view"
                else "table"
            )
            tables.append({"name": name, "kind": kind})
        return {"tables": tables}

    def _list_functions(self, params: dict, credentials: dict) -> dict:
        schema = params.get("schema", "public")
        http = self._client(credentials)
        headers = self._auth_headers(credentials, {"Accept-Profile": schema})
        resp = http.get("/rest/v1/", headers=headers)
        doc = _json_or_empty(resp) or {}
        functions = []
        for path, methods in (doc.get("paths") or {}).items():
            if not path.startswith("/rpc/"):
                continue
            name = path[len("/rpc/") :]
            args = {}
            post = (methods or {}).get("post") or {}
            for p in post.get("parameters") or []:
                if p.get("in") == "body":
                    schema_def = p.get("schema") or {}
                    args = schema_def.get("properties") or {}
                    break
            functions.append({"name": name, "args": args})
        return {"functions": functions}

    # ---- auth (GoTrue) -----------------------------------------------------

    def _list_auth_users(self, params: dict, credentials: dict) -> dict:
        page = params.get("page", 1)
        per_page = params.get("per_page", 50)
        http = self._client(credentials)
        query = {"page": page, "per_page": per_page}
        if params.get("filter"):
            query["filter"] = params["filter"]
        resp = http.get(
            "/auth/v1/admin/users",
            params=query,
            headers=self._auth_headers(credentials),
        )
        body = _json_or_empty(resp) or {}
        users = body.get("users") if isinstance(body, dict) else body
        users = [_scrub_user(u) for u in (users or [])]
        return {"users": users, "aud": (body or {}).get("aud", "")}

    def _get_auth_user(self, params: dict, credentials: dict) -> dict:
        user_id = _required(params, "user_id")
        http = self._client(credentials)
        resp = http.get(
            f"/auth/v1/admin/users/{_seg(user_id)}",
            headers=self._auth_headers(credentials),
        )
        return {"user": _scrub_user(_json_or_empty(resp))}

    def _create_auth_user(self, params: dict, credentials: dict) -> dict:
        body = _pick(
            params,
            (
                "id",
                "email",
                "phone",
                "password",
                "password_hash",
                "email_confirm",
                "phone_confirm",
                "user_metadata",
                "app_metadata",
                "role",
                "ban_duration",
            ),
        )
        if not body.get("email") and not body.get("phone"):
            raise ExecutionError(
                BAD_REQUEST, "create_auth_user requires email or phone"
            )
        http = self._client(credentials)
        resp = http.post(
            "/auth/v1/admin/users",
            data=json.dumps(body),
            headers=self._auth_headers(
                credentials, {"Content-Type": "application/json"}
            ),
        )
        return {"user": _scrub_user(_json_or_empty(resp))}

    def _update_auth_user(self, params: dict, credentials: dict) -> dict:
        user_id = _required(params, "user_id")
        body = _pick(
            params,
            (
                "email",
                "phone",
                "password",
                "email_confirm",
                "phone_confirm",
                "user_metadata",
                "app_metadata",
                "role",
                "ban_duration",
            ),
        )
        http = self._client(credentials)
        resp = http.put(
            f"/auth/v1/admin/users/{_seg(user_id)}",
            data=json.dumps(body),
            headers=self._auth_headers(
                credentials, {"Content-Type": "application/json"}
            ),
        )
        return {"user": _scrub_user(_json_or_empty(resp))}

    def _delete_auth_user(self, params: dict, credentials: dict) -> dict:
        user_id = _required(params, "user_id")
        http = self._client(credentials)
        kwargs: dict = {}
        if params.get("should_soft_delete"):
            kwargs["data"] = json.dumps({"should_soft_delete": True})
            extra = {"Content-Type": "application/json"}
        else:
            extra = None
        http.delete(
            f"/auth/v1/admin/users/{_seg(user_id)}",
            headers=self._auth_headers(credentials, extra),
            **kwargs,
        )
        return {"deleted": True}

    def _invite_user_by_email(self, params: dict, credentials: dict) -> dict:
        email = _required(params, "email")
        body = {"email": email}
        if params.get("data") is not None:
            body["data"] = params["data"]
        http = self._client(credentials)
        resp = http.post(
            "/auth/v1/invite",
            params=_redirect_query(params),
            data=json.dumps(body),
            headers=self._auth_headers(
                credentials, {"Content-Type": "application/json"}
            ),
        )
        return {"user": _scrub_user(_json_or_empty(resp))}

    def _generate_link(self, params: dict, credentials: dict) -> dict:
        link_type = _required(params, "type")
        email = _required(params, "email")
        body: dict = {"type": link_type, "email": email}
        for k in ("new_email", "password", "data", "redirect_to"):
            if params.get(k) is not None:
                body[k] = params[k]
        http = self._client(credentials)
        resp = http.post(
            "/auth/v1/admin/generate_link",
            data=json.dumps(body),
            headers=self._auth_headers(
                credentials, {"Content-Type": "application/json"}
            ),
        )
        return {"link": _json_or_empty(resp)}

    def _auth_request(
        self,
        method: str,
        path: str,
        credentials: dict,
        body: Optional[dict] = None,
        query: Optional[dict] = None,
    ) -> Any:
        extra = {"Content-Type": "application/json"} if body is not None else None
        kwargs: dict = {"headers": self._auth_headers(credentials, extra)}
        if body is not None:
            kwargs["data"] = json.dumps(body)
        if query:
            kwargs["params"] = query
        resp = self._client(credentials).request(method, f"/auth/v1{path}", **kwargs)
        return _json_or_empty(resp)

    def _list_auth_user_factors(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(_required(params, "user_id"))
        body = self._auth_request("GET", f"/admin/users/{user_id}/factors", credentials)
        return {"factors": body or []}

    def _update_auth_user_factor(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(_required(params, "user_id"))
        factor_id = _seg(_required(params, "factor_id"))
        body = _pick(params, ("friendly_name", "phone"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide friendly_name or phone")
        out = self._auth_request(
            "PUT", f"/admin/users/{user_id}/factors/{factor_id}", credentials, body
        )
        return {"factor": out or {}}

    def _delete_auth_user_factor(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(_required(params, "user_id"))
        factor_id = _seg(_required(params, "factor_id"))
        self._auth_request(
            "DELETE", f"/admin/users/{user_id}/factors/{factor_id}", credentials
        )
        return {"deleted": True}

    def _list_auth_user_passkeys(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(_required(params, "user_id"))
        body = self._auth_request(
            "GET", f"/admin/users/{user_id}/passkeys", credentials
        )
        passkeys = body.get("passkeys") if isinstance(body, dict) else body
        return {"passkeys": passkeys or []}

    def _delete_auth_user_passkey(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(_required(params, "user_id"))
        passkey_id = _seg(_required(params, "passkey_id"))
        self._auth_request(
            "DELETE", f"/admin/users/{user_id}/passkeys/{passkey_id}", credentials
        )
        return {"deleted": True}

    def _list_auth_audit_logs(self, params: dict, credentials: dict) -> dict:
        query = {
            "page": params.get("page", 1),
            "per_page": params.get("per_page", 50),
        }
        if params.get("query"):
            query["query"] = params["query"]
        body = self._auth_request("GET", "/admin/audit", credentials, query=query)
        return {"logs": body or []}

    def _list_sso_providers(self, params: dict, credentials: dict) -> dict:
        query = (
            {"resource_id": params["resource_id"]}
            if params.get("resource_id")
            else None
        )
        body = self._auth_request(
            "GET", "/admin/sso/providers", credentials, query=query
        )
        return {"providers": (body or {}).get("items") or []}

    def _get_sso_provider(self, params: dict, credentials: dict) -> dict:
        provider_id = _seg(_required(params, "provider_id"))
        body = self._auth_request(
            "GET", f"/admin/sso/providers/{provider_id}", credentials
        )
        return {"provider": body or {}}

    def _create_sso_provider(self, params: dict, credentials: dict) -> dict:
        body = _sso_body(params)
        if not body.get("metadata_url") and not body.get("metadata_xml"):
            raise ExecutionError(BAD_REQUEST, "provide metadata_url or metadata_xml")
        body["type"] = "saml"
        out = self._auth_request("POST", "/admin/sso/providers", credentials, body)
        return {"provider": out or {}}

    def _update_sso_provider(self, params: dict, credentials: dict) -> dict:
        provider_id = _seg(_required(params, "provider_id"))
        body = _sso_body(params)
        if "name_id_format" not in body:
            current = self._auth_request(
                "GET", f"/admin/sso/providers/{provider_id}", credentials
            )
            stored = ((current or {}).get("saml") or {}).get("name_id_format")
            if stored:
                body["name_id_format"] = stored
        out = self._auth_request(
            "PUT", f"/admin/sso/providers/{provider_id}", credentials, body
        )
        return {"provider": out or {}}

    def _delete_sso_provider(self, params: dict, credentials: dict) -> dict:
        provider_id = _seg(_required(params, "provider_id"))
        out = self._auth_request(
            "DELETE", f"/admin/sso/providers/{provider_id}", credentials
        )
        return {"provider": out or {}}

    def _list_oauth_clients(self, params: dict, credentials: dict) -> dict:
        body = self._auth_request("GET", "/admin/oauth/clients", credentials)
        clients = body.get("clients") if isinstance(body, dict) else body
        return {"clients": [_scrub_client(c) for c in clients or []]}

    def _get_oauth_client(self, params: dict, credentials: dict) -> dict:
        client_id = _seg(_required(params, "client_id"))
        body = self._auth_request(
            "GET", f"/admin/oauth/clients/{client_id}", credentials
        )
        return {"client": _scrub_client(body or {})}

    def _create_oauth_client(self, params: dict, credentials: dict) -> dict:
        _required(params, "redirect_uris")
        body = _pick(params, ("client_type",) + _OAUTH_CLIENT_FIELDS)
        out = self._auth_request("POST", "/admin/oauth/clients", credentials, body)
        return {"client": _scrub_client(out or {})}

    def _update_oauth_client(self, params: dict, credentials: dict) -> dict:
        client_id = _seg(_required(params, "client_id"))
        body = _pick(params, _OAUTH_CLIENT_FIELDS)
        out = self._auth_request(
            "PUT", f"/admin/oauth/clients/{client_id}", credentials, body
        )
        return {"client": _scrub_client(out or {})}

    def _delete_oauth_client(self, params: dict, credentials: dict) -> dict:
        client_id = _seg(_required(params, "client_id"))
        self._auth_request("DELETE", f"/admin/oauth/clients/{client_id}", credentials)
        return {"deleted": True}

    def _list_custom_oauth_providers(self, params: dict, credentials: dict) -> dict:
        query = (
            {"type": params["provider_type"]} if params.get("provider_type") else None
        )
        body = self._auth_request(
            "GET", "/admin/custom-providers", credentials, query=query
        )
        items = body.get("providers") if isinstance(body, dict) else body
        return {"providers": [_scrub_client(p) for p in items or []]}

    def _get_custom_oauth_provider(self, params: dict, credentials: dict) -> dict:
        identifier = _provider_identifier(_required(params, "identifier"))
        body = self._auth_request(
            "GET", f"/admin/custom-providers/{identifier}", credentials
        )
        return {"provider": _scrub_client(body or {})}

    def _create_custom_oauth_provider(self, params: dict, credentials: dict) -> dict:
        for name in (
            "provider_type",
            "identifier",
            "name",
            "client_id",
            "client_secret",
        ):
            _required(params, name)
        body = _pick(params, ("provider_type", "identifier") + _CUSTOM_PROVIDER_FIELDS)
        out = self._auth_request("POST", "/admin/custom-providers", credentials, body)
        return {"provider": _scrub_client(out or {})}

    def _update_custom_oauth_provider(self, params: dict, credentials: dict) -> dict:
        identifier = _provider_identifier(_required(params, "identifier"))
        body = _pick(params, _CUSTOM_PROVIDER_FIELDS)
        out = self._auth_request(
            "PUT", f"/admin/custom-providers/{identifier}", credentials, body
        )
        return {"provider": _scrub_client(out or {})}

    def _delete_custom_oauth_provider(self, params: dict, credentials: dict) -> dict:
        identifier = _provider_identifier(_required(params, "identifier"))
        self._auth_request(
            "DELETE", f"/admin/custom-providers/{identifier}", credentials
        )
        return {"deleted": True}

    def _get_auth_settings(self, params: dict, credentials: dict) -> dict:
        return {"settings": self._auth_request("GET", "/settings", credentials) or {}}

    def _get_auth_health(self, params: dict, credentials: dict) -> dict:
        return {"health": self._auth_request("GET", "/health", credentials) or {}}

    def _send_magic_link(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "email": _required(params, "email"),
            "create_user": bool(params.get("create_user", False)),
        }
        if params.get("data") is not None:
            body["data"] = params["data"]
        self._auth_request(
            "POST", "/otp", credentials, body, query=_redirect_query(params)
        )
        return {"sent": True}

    def _send_password_recovery(self, params: dict, credentials: dict) -> dict:
        body = {"email": _required(params, "email")}
        self._auth_request(
            "POST", "/recover", credentials, body, query=_redirect_query(params)
        )
        return {"sent": True}

    def _resend_auth_email(self, params: dict, credentials: dict) -> dict:
        resend_type = _required(params, "type")
        body = {"type": resend_type, **_pick(params, ("email", "phone"))}
        if resend_type in ("signup", "email_change") and not body.get("email"):
            raise ExecutionError(BAD_REQUEST, f"{resend_type} resend requires email")
        if resend_type in ("sms", "phone_change") and not body.get("phone"):
            raise ExecutionError(BAD_REQUEST, f"{resend_type} resend requires phone")
        self._auth_request(
            "POST", "/resend", credentials, body, query=_redirect_query(params)
        )
        return {"sent": True}

    # ---- storage -----------------------------------------------------------

    def _storage_request(
        self,
        method: str,
        path: str,
        credentials: dict,
        body: Optional[dict] = None,
        query: Optional[dict] = None,
        headers: Optional[dict] = None,
    ) -> Any:
        extra = dict(headers or {})
        if body is not None:
            extra["Content-Type"] = "application/json"
        kwargs: dict = {"headers": self._auth_headers(credentials, extra)}
        if body is not None:
            kwargs["data"] = json.dumps(body)
        if query:
            kwargs["params"] = query
        resp = self._client(credentials).request(method, f"/storage/v1{path}", **kwargs)
        return _json_or_empty(resp)

    def _list_buckets(self, params: dict, credentials: dict) -> dict:
        query = {
            api: params[name]
            for name, api in (
                ("limit", "limit"),
                ("offset", "offset"),
                ("search", "search"),
                ("sort_column", "sortColumn"),
                ("sort_order", "sortOrder"),
            )
            if params.get(name) not in (None, "")
        }
        http = self._client(credentials)
        resp = http.get(
            "/storage/v1/bucket",
            params=query or None,
            headers=self._auth_headers(credentials),
        )
        return {"buckets": _json_or_empty(resp) or []}

    def _get_bucket(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(_required(params, "bucket"))
        return {
            "bucket": self._storage_request("GET", f"/bucket/{bucket}", credentials)
        }

    def _update_bucket(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "bucket")
        body: dict = {"id": name, "name": name}
        body.update(
            _pick(
                params,
                (
                    "public",
                    "file_size_limit",
                    "allowed_mime_types",
                    "versioning_status",
                ),
            )
        )
        out = self._storage_request("PUT", f"/bucket/{_seg(name)}", credentials, body)
        return {"result": out or {}}

    def _empty_bucket(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(_required(params, "bucket"))
        out = self._storage_request("POST", f"/bucket/{bucket}/empty", credentials, {})
        return {"result": out or {}}

    def _delete_bucket(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(_required(params, "bucket"))
        out = self._storage_request("DELETE", f"/bucket/{bucket}", credentials, {})
        return {"result": out or {}}

    def _create_bucket(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        body: dict = {
            "id": name,
            "name": name,
            "public": bool(params.get("public", False)),
        }
        if params.get("file_size_limit") is not None:
            body["file_size_limit"] = params["file_size_limit"]
        if params.get("allowed_mime_types") is not None:
            body["allowed_mime_types"] = params["allowed_mime_types"]
        if params.get("versioning_status"):
            body["versioning_status"] = params["versioning_status"]
        http = self._client(credentials)
        resp = http.post(
            "/storage/v1/bucket",
            data=json.dumps(body),
            headers=self._auth_headers(
                credentials, {"Content-Type": "application/json"}
            ),
        )
        return {"bucket": _json_or_empty(resp)}

    def _list_storage_objects(self, params: dict, credentials: dict) -> dict:
        bucket = _required(params, "bucket")
        body = {
            "prefix": params.get("prefix", ""),
            "limit": params.get("limit", 100),
            "offset": params.get("offset", 0),
        }
        if params.get("sort_by"):
            body["sortBy"] = params["sort_by"]
        if params.get("search"):
            body["search"] = params["search"]
        if params.get("exact_match") is not None:
            body["exactMatch"] = bool(params["exact_match"])
        body.update(_version_listing(params))
        http = self._client(credentials)
        resp = http.post(
            f"/storage/v1/object/list/{_seg(bucket)}",
            data=json.dumps(body),
            headers=self._auth_headers(
                credentials, {"Content-Type": "application/json"}
            ),
        )
        return {"objects": _json_or_empty(resp) or []}

    def _upload_storage_object(self, params: dict, credentials: dict) -> dict:
        return self._write_storage_object("POST", params, credentials)

    def _update_storage_object(self, params: dict, credentials: dict) -> dict:
        return self._write_storage_object("PUT", params, credentials)

    def _write_storage_object(
        self, method: str, params: dict, credentials: dict
    ) -> dict:
        bucket = _required(params, "bucket")
        path = _required(params, "path")
        content = _required(params, "content")
        encoding = params.get("content_encoding", "utf8")
        if encoding == "base64":
            try:
                payload = base64.b64decode(content, validate=True)
            except Exception as e:
                raise ExecutionError(BAD_REQUEST, f"invalid base64 content: {e}") from e
        else:
            payload = content.encode("utf-8") if isinstance(content, str) else content
        extra = {
            "Content-Type": params.get("content_type", "application/octet-stream"),
        }
        if params.get("cache_control") is not None:
            try:
                max_age = int(params["cache_control"])
            except (TypeError, ValueError) as e:
                raise ExecutionError(
                    BAD_REQUEST, "cache_control must be a whole number of seconds"
                ) from e
            extra["cache-control"] = f"max-age={max_age}"
        if method == "POST" and params.get("upsert"):
            extra["x-upsert"] = "true"
        http = self._client(credentials)
        resp = http.request(
            method,
            f"/storage/v1/object/{_seg(bucket)}/{_object_path(path)}",
            data=payload,
            headers=self._auth_headers(credentials, extra),
        )
        return _json_or_empty(resp) or {"Key": f"{bucket}/{path}"}

    def _download_storage_object(self, params: dict, credentials: dict) -> dict:
        bucket = _required(params, "bucket")
        path = _required(params, "path")
        as_format = params.get("as", "text")
        transform = _pick(params.get("transform") or {}, _TRANSFORM_FIELDS)
        route = "render/image/authenticated" if transform else "object"
        query = dict(transform)
        if params.get("version_id"):
            query["versionId"] = params["version_id"]
        http = self._client(credentials)
        resp = http.get(
            f"/storage/v1/{route}/{_seg(bucket)}/{_object_path(path)}",
            params=query or None,
            headers=self._auth_headers(credentials),
        )
        content_type = resp.headers.get("Content-Type", "application/octet-stream")
        raw = resp.content or b""
        if as_format == "base64":
            content = base64.b64encode(raw).decode("ascii")
        else:
            try:
                content = raw.decode("utf-8")
            except UnicodeDecodeError:
                content = base64.b64encode(raw).decode("ascii")
                as_format = "base64"
        return {
            "content": content,
            "content_type": content_type,
            "size": len(raw),
            "encoding": as_format,
        }

    def _delete_storage_object(self, params: dict, credentials: dict) -> dict:
        bucket = _required(params, "bucket")
        paths = _required(params, "paths")
        if not isinstance(paths, list) or not paths:
            raise ExecutionError(BAD_REQUEST, "paths must be a non-empty array")
        http = self._client(credentials)
        resp = http.delete(
            f"/storage/v1/object/{_seg(bucket)}",
            data=json.dumps({"prefixes": paths}),
            headers=self._auth_headers(
                credentials, {"Content-Type": "application/json"}
            ),
        )
        return {"deleted": _json_or_empty(resp) or []}

    def _sign_storage_url(self, params: dict, credentials: dict) -> dict:
        bucket = _required(params, "bucket")
        path = _required(params, "path")
        expires_in = _required(params, "expires_in")
        body: dict = {"expiresIn": expires_in}
        transform = _pick(params.get("transform") or {}, _TRANSFORM_FIELDS)
        if transform:
            body["transform"] = transform
        if params.get("version_id"):
            body["versionId"] = params["version_id"]
        http = self._client(credentials)
        resp = http.post(
            f"/storage/v1/object/sign/{_seg(bucket)}/{_object_path(path)}",
            data=json.dumps(body),
            headers=self._auth_headers(
                credentials, {"Content-Type": "application/json"}
            ),
        )
        out = _json_or_empty(resp) or {}
        if out.get("signedURL"):
            if params.get("download"):
                out["signedURL"] += "&download="
            out["signed_url"] = _storage_url(credentials, out["signedURL"])
        return out

    def _list_storage_objects_v2(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(_required(params, "bucket"))
        body: dict = {
            "prefix": params.get("prefix", ""),
            "limit": params.get("limit", 100),
            "with_delimiter": bool(params.get("with_delimiter", True)),
        }
        if params.get("cursor"):
            body["cursor"] = params["cursor"]
        if params.get("sort_by"):
            body["sortBy"] = params["sort_by"]
        body.update(_version_listing(params))
        out = (
            self._storage_request(
                "POST", f"/object/list-v2/{bucket}", credentials, body
            )
            or {}
        )
        return {
            "objects": out.get("objects") or [],
            "folders": out.get("folders") or [],
            "has_next": bool(out.get("hasNext")),
            "next_cursor": out.get("nextCursor") or "",
        }

    def _get_storage_object_info(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(_required(params, "bucket"))
        path = _object_path(_required(params, "path"))
        query = (
            {"versionId": params["version_id"]} if params.get("version_id") else None
        )
        out = self._storage_request(
            "GET", f"/object/info/{bucket}/{path}", credentials, query=query
        )
        return {"object": out or {}}

    def _object_transfer_body(self, params: dict) -> dict:
        source = _required(params, "source_path")
        destination = _required(params, "destination_path")
        _object_path(source)
        _object_path(destination)
        body = {
            "bucketId": _required(params, "bucket"),
            "sourceKey": source,
            "destinationKey": destination,
        }
        if params.get("destination_bucket"):
            body["destinationBucket"] = params["destination_bucket"]
        if params.get("source_version_id"):
            body["sourceVersionId"] = params["source_version_id"]
        return body

    def _move_storage_object(self, params: dict, credentials: dict) -> dict:
        body = self._object_transfer_body(params)
        out = self._storage_request("POST", "/object/move", credentials, body)
        return {"result": out or {}}

    def _copy_storage_object(self, params: dict, credentials: dict) -> dict:
        body = self._object_transfer_body(params)
        if params.get("copy_metadata") is not None:
            body["copyMetadata"] = bool(params["copy_metadata"])
        out = self._storage_request("POST", "/object/copy", credentials, body)
        return {"result": out or {}}

    def _sign_storage_urls(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(_required(params, "bucket"))
        paths = _required(params, "paths")
        if not isinstance(paths, list) or not paths:
            raise ExecutionError(BAD_REQUEST, "paths must be a non-empty array")
        for p in paths:
            _object_path(p)
        body = {"expiresIn": _required(params, "expires_in"), "paths": paths}
        out = self._storage_request("POST", f"/object/sign/{bucket}", credentials, body)
        urls = []
        for entry in out or []:
            if isinstance(entry, dict) and entry.get("signedURL"):
                entry = {
                    **entry,
                    "signed_url": _storage_url(credentials, entry["signedURL"]),
                }
            urls.append(entry)
        return {"urls": urls}

    def _create_signed_upload_url(self, params: dict, credentials: dict) -> dict:
        bucket = _required(params, "bucket")
        path = _required(params, "path")
        extra = {"Content-Type": "application/json"}
        if params.get("upsert"):
            extra["x-upsert"] = "true"
        resp = self._client(credentials).post(
            f"/storage/v1/object/upload/sign/{_seg(bucket)}/{_object_path(path)}",
            data="{}",
            headers=self._auth_headers(credentials, extra),
        )
        out = _json_or_empty(resp) or {}
        relative = out.get("url") or ""
        return {
            "url": _storage_url(credentials, relative) if relative else "",
            "token": out.get("token") or "",
            "path": path,
            "bucket": bucket,
        }

    def _delete_storage_object_versions(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(_required(params, "bucket"))
        versions = _required(params, "versions")
        if not isinstance(versions, list) or not versions:
            raise ExecutionError(BAD_REQUEST, "versions must be a non-empty array")
        prefixes = []
        for v in versions:
            if not isinstance(v, dict) or not v.get("path") or not v.get("version_id"):
                raise ExecutionError(
                    BAD_REQUEST, "each version needs path and version_id"
                )
            _object_path(v["path"])
            prefixes.append({"path": v["path"], "versionId": v["version_id"]})
        out = self._storage_request(
            "DELETE", f"/object/{bucket}", credentials, {"prefixes": prefixes}
        )
        return {"deleted": out or []}

    def _get_bucket_lifecycle(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(_required(params, "bucket"))
        out = self._storage_request("GET", f"/bucket/{bucket}/lifecycle", credentials)
        return {"rules": (out or {}).get("rules") or []}

    def _update_bucket_lifecycle(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(_required(params, "bucket"))
        rules = _required(params, "rules")
        if not isinstance(rules, list) or not rules:
            raise ExecutionError(BAD_REQUEST, "rules must be a non-empty array")
        body_rules = []
        for r in rules:
            if not isinstance(r, dict) or not r.get("noncurrent_days"):
                raise ExecutionError(BAD_REQUEST, "each rule needs noncurrent_days")
            expiration = {"noncurrentDays": r["noncurrent_days"]}
            if r.get("newer_noncurrent_versions") is not None:
                expiration["newerNoncurrentVersions"] = r["newer_noncurrent_versions"]
            rule = {
                "status": r.get("status", "Enabled"),
                "filter": {},
                "noncurrentVersionExpiration": expiration,
            }
            if r.get("id"):
                rule["id"] = r["id"]
            body_rules.append(rule)
        out = self._storage_request(
            "PUT", f"/bucket/{bucket}/lifecycle", credentials, {"rules": body_rules}
        )
        return {"rules": (out or {}).get("rules") or []}

    def _delete_bucket_lifecycle(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(_required(params, "bucket"))
        out = self._storage_request(
            "DELETE", f"/bucket/{bucket}/lifecycle", credentials, {}
        )
        return {"result": out or {}}

    def _purge_bucket_cache(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(_required(params, "bucket"))
        out = self._storage_request(
            "DELETE", f"/cdn/{bucket}", credentials, {}, query=_purge_query(params)
        )
        return {"result": out or {}}

    def _purge_storage_object_cache(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(_required(params, "bucket"))
        path = _object_path(_required(params, "path"))
        out = self._storage_request(
            "DELETE",
            f"/cdn/{bucket}/{path}",
            credentials,
            {},
            query=_purge_query(params),
        )
        return {"result": out or {}}

    # ---- storage analytics (Iceberg) ---------------------------------------

    def _list_analytics_buckets(self, params: dict, credentials: dict) -> dict:
        query = {
            api: params[name]
            for name, api in (
                ("limit", "limit"),
                ("offset", "offset"),
                ("search", "search"),
                ("sort_column", "sortColumn"),
                ("sort_order", "sortOrder"),
            )
            if params.get(name) not in (None, "")
        }
        out = self._storage_request(
            "GET", "/iceberg/bucket", credentials, query=query or None
        )
        return {"buckets": out or []}

    def _create_analytics_bucket(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name")}
        out = self._storage_request("POST", "/iceberg/bucket", credentials, body)
        return {"bucket": out or {}}

    def _delete_analytics_bucket(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(_required(params, "bucket"))
        out = self._storage_request("DELETE", f"/iceberg/bucket/{bucket}", credentials)
        return {"result": out or {}}

    def _get_iceberg_catalog_config(self, params: dict, credentials: dict) -> dict:
        query = {"warehouse": _required(params, "bucket")}
        out = self._storage_request(
            "GET", "/iceberg/v1/config", credentials, query=query
        )
        out = dict(out or {})
        for key in ("defaults", "overrides"):
            if isinstance(out.get(key), dict):
                out[key] = _drop_secret_config(out[key])
        return {"config": out}

    def _iceberg_ns_path(self, params: dict) -> str:
        bucket = _seg(_required(params, "bucket"))
        namespace = _seg(_required(params, "namespace"))
        return f"/iceberg/v1/{bucket}/namespaces/{namespace}"

    def _list_iceberg_namespaces(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(_required(params, "bucket"))
        query = _iceberg_page_query(params)
        if params.get("parent"):
            query["parent"] = params["parent"]
        out = (
            self._storage_request(
                "GET",
                f"/iceberg/v1/{bucket}/namespaces",
                credentials,
                query=query or None,
            )
            or {}
        )
        namespaces = []
        for ns in out.get("namespaces") or []:
            levels = [str(p) for p in ns] if isinstance(ns, list) else [str(ns)]
            namespaces.append({"name": _NS_SEP.join(levels), "label": ".".join(levels)})
        return {
            "namespaces": namespaces,
            "next_page_token": out.get("next-page-token") or "",
        }

    def _create_iceberg_namespace(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(_required(params, "bucket"))
        body: dict = {"namespace": str(_required(params, "namespace")).split(_NS_SEP)}
        if params.get("properties"):
            body["properties"] = params["properties"]
        out = self._storage_request(
            "POST",
            f"/iceberg/v1/{bucket}/namespaces",
            credentials,
            body,
            headers=_idempotency(params),
        )
        return {"namespace": out or {}}

    def _get_iceberg_namespace(self, params: dict, credentials: dict) -> dict:
        out = self._storage_request("GET", self._iceberg_ns_path(params), credentials)
        return {"namespace": out or {}}

    def _drop_iceberg_namespace(self, params: dict, credentials: dict) -> dict:
        self._storage_request(
            "DELETE",
            self._iceberg_ns_path(params),
            credentials,
            headers=_idempotency(params),
        )
        return {"deleted": True}

    def _list_iceberg_tables(self, params: dict, credentials: dict) -> dict:
        out = (
            self._storage_request(
                "GET",
                f"{self._iceberg_ns_path(params)}/tables",
                credentials,
                query=_iceberg_page_query(params) or None,
            )
            or {}
        )
        tables = [
            {
                "namespace": _NS_SEP.join(t.get("namespace") or []),
                "name": t.get("name", ""),
            }
            for t in out.get("identifiers") or []
            if isinstance(t, dict)
        ]
        return {"tables": tables, "next_page_token": out.get("next-page-token") or ""}

    def _create_iceberg_table(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "name": _required(params, "name"),
            "schema": _required(params, "schema"),
        }
        for name, api in (
            ("location", "location"),
            ("partition_spec", "partition-spec"),
            ("write_order", "write-order"),
            ("properties", "properties"),
            ("stage_create", "stage-create"),
        ):
            if params.get(name) is not None:
                body[api] = params[name]
        out = self._storage_request(
            "POST",
            f"{self._iceberg_ns_path(params)}/tables",
            credentials,
            body,
            headers=_idempotency(params),
        )
        return {"table": _scrub_iceberg_table(out or {})}

    def _iceberg_table_path(self, params: dict) -> str:
        table = _seg(_required(params, "table"))
        return f"{self._iceberg_ns_path(params)}/tables/{table}"

    def _get_iceberg_table(self, params: dict, credentials: dict) -> dict:
        query = {"snapshots": params["snapshots"]} if params.get("snapshots") else None
        out = self._storage_request(
            "GET", self._iceberg_table_path(params), credentials, query=query
        )
        return {"table": _scrub_iceberg_table(out or {})}

    def _commit_iceberg_table(self, params: dict, credentials: dict) -> dict:
        updates = _required(params, "updates")
        if not isinstance(updates, list) or not updates:
            raise ExecutionError(BAD_REQUEST, "updates must be a non-empty array")
        body = {"requirements": params.get("requirements") or [], "updates": updates}
        out = self._storage_request(
            "POST",
            self._iceberg_table_path(params),
            credentials,
            body,
            headers=_idempotency(params),
        )
        return {"table": _scrub_iceberg_table(out or {})}

    def _drop_iceberg_table(self, params: dict, credentials: dict) -> dict:
        query = {"purgeRequested": "true" if params.get("purge") else "false"}
        self._storage_request(
            "DELETE",
            self._iceberg_table_path(params),
            credentials,
            query=query,
            headers=_idempotency(params),
        )
        return {"deleted": True}

    # ---- storage vectors ---------------------------------------------------

    def _vector_request(self, op: str, body: dict, credentials: dict) -> Any:
        return self._storage_request("POST", f"/vector/{op}", credentials, body)

    def _vector_index_body(self, params: dict) -> dict:
        return {
            "vectorBucketName": _required(params, "bucket"),
            "indexName": _required(params, "index"),
        }

    def _list_vector_buckets(self, params: dict, credentials: dict) -> dict:
        body = _vector_page_body(params)
        if params.get("prefix"):
            body["prefix"] = params["prefix"]
        out = self._vector_request("ListVectorBuckets", body, credentials) or {}
        return {
            "buckets": out.get("vectorBuckets") or [],
            "next_token": out.get("nextToken") or "",
        }

    def _create_vector_bucket(self, params: dict, credentials: dict) -> dict:
        body = {"vectorBucketName": _required(params, "name")}
        self._vector_request("CreateVectorBucket", body, credentials)
        return {"created": True}

    def _get_vector_bucket(self, params: dict, credentials: dict) -> dict:
        body = {"vectorBucketName": _required(params, "bucket")}
        out = self._vector_request("GetVectorBucket", body, credentials) or {}
        return {"bucket": out.get("vectorBucket") or {}}

    def _delete_vector_bucket(self, params: dict, credentials: dict) -> dict:
        body = {"vectorBucketName": _required(params, "bucket")}
        self._vector_request("DeleteVectorBucket", body, credentials)
        return {"deleted": True}

    def _list_vector_indexes(self, params: dict, credentials: dict) -> dict:
        body = {"vectorBucketName": _required(params, "bucket")}
        body.update(_vector_page_body(params))
        if params.get("prefix"):
            body["prefix"] = params["prefix"]
        out = self._vector_request("ListIndexes", body, credentials) or {}
        return {
            "indexes": out.get("indexes") or [],
            "next_token": out.get("nextToken") or "",
        }

    def _create_vector_index(self, params: dict, credentials: dict) -> dict:
        body = self._vector_index_body(params)
        body.update(
            {
                "dataType": params.get("data_type", "float32"),
                "dimension": _required(params, "dimension"),
                "distanceMetric": _required(params, "distance_metric"),
            }
        )
        if params.get("non_filterable_metadata_keys"):
            body["metadataConfiguration"] = {
                "nonFilterableMetadataKeys": params["non_filterable_metadata_keys"]
            }
        self._vector_request("CreateIndex", body, credentials)
        return {"created": True}

    def _get_vector_index(self, params: dict, credentials: dict) -> dict:
        body = self._vector_index_body(params)
        out = self._vector_request("GetIndex", body, credentials) or {}
        return {"index": out.get("index") or {}}

    def _delete_vector_index(self, params: dict, credentials: dict) -> dict:
        self._vector_request(
            "DeleteIndex", self._vector_index_body(params), credentials
        )
        return {"deleted": True}

    def _put_vectors(self, params: dict, credentials: dict) -> dict:
        body = self._vector_index_body(params)
        vectors = _required(params, "vectors")
        if not isinstance(vectors, list) or not vectors:
            raise ExecutionError(BAD_REQUEST, "vectors must be a non-empty array")
        entries = []
        for v in vectors:
            if not isinstance(v, dict) or not v.get("key") or not v.get("data"):
                raise ExecutionError(BAD_REQUEST, "each vector needs key and data")
            entry: dict = {"key": v["key"], "data": {"float32": v["data"]}}
            if v.get("metadata") is not None:
                entry["metadata"] = v["metadata"]
            entries.append(entry)
        body["vectors"] = entries
        self._vector_request("PutVectors", body, credentials)
        return {"written": len(entries)}

    def _get_vectors(self, params: dict, credentials: dict) -> dict:
        body = self._vector_index_body(params)
        body["keys"] = _required_list(params, "keys")
        body.update(_vector_return_flags(params))
        out = self._vector_request("GetVectors", body, credentials) or {}
        return {"vectors": out.get("vectors") or []}

    def _list_vectors(self, params: dict, credentials: dict) -> dict:
        body = self._vector_index_body(params)
        body.update(_vector_page_body(params))
        body.update(_vector_return_flags(params))
        for name, api in (
            ("segment_count", "segmentCount"),
            ("segment_index", "segmentIndex"),
        ):
            if params.get(name) is not None:
                body[api] = params[name]
        out = self._vector_request("ListVectors", body, credentials) or {}
        return {
            "vectors": out.get("vectors") or [],
            "next_token": out.get("nextToken") or "",
        }

    def _query_vectors(self, params: dict, credentials: dict) -> dict:
        body = self._vector_index_body(params)
        body["queryVector"] = {"float32": _required_list(params, "query_vector")}
        body["topK"] = _required(params, "top_k")
        if params.get("filter"):
            body["filter"] = params["filter"]
        if params.get("next_token"):
            body["nextToken"] = params["next_token"]
        for name, api in (
            ("return_distance", "returnDistance"),
            ("return_metadata", "returnMetadata"),
        ):
            if params.get(name) is not None:
                body[api] = bool(params[name])
        out = self._vector_request("QueryVectors", body, credentials) or {}
        return {
            "vectors": out.get("vectors") or [],
            "distance_metric": out.get("distanceMetric") or "",
            "next_token": out.get("nextToken") or "",
        }

    def _delete_vectors(self, params: dict, credentials: dict) -> dict:
        body = self._vector_index_body(params)
        body["keys"] = _required_list(params, "keys")
        self._vector_request("DeleteVectors", body, credentials)
        return {"deleted": len(body["keys"])}

    # ---- edge functions ----------------------------------------------------

    def _invoke_edge_function(self, params: dict, credentials: dict) -> dict:
        slug, _, raw_query = str(_required(params, "function_slug")).partition("?")
        extra_headers = dict(params.get("headers") or {})
        if "body" in params:
            extra_headers.setdefault("Content-Type", "application/json")
            data = json.dumps(params["body"])
        else:
            data = None
        method = str(params.get("method") or "POST").upper()
        if method not in _EDGE_METHODS:
            raise ExecutionError(BAD_REQUEST, f"unsupported method: {method}")
        if method == "GET" and data is not None:
            raise ExecutionError(BAD_REQUEST, "GET requests cannot carry a body")
        http = self._client(credentials)
        resp = http.request(
            method,
            f"/functions/v1/{_object_path(slug)}",
            params=parse_qsl(raw_query, keep_blank_values=True) or None,
            data=data,
            headers=self._auth_headers(credentials, extra_headers),
        )
        content_type = resp.headers.get("Content-Type", "")
        if "application/json" in content_type:
            try:
                body = resp.json()
            except ValueError:
                body = resp.text
        else:
            body = resp.text
        return {
            "status": resp.status_code,
            "body": body,
            "headers": dict(resp.headers),
        }

    # ---- realtime ----------------------------------------------------------

    def _broadcast_realtime_message(self, params: dict, credentials: dict) -> dict:
        messages = _required(params, "messages")
        if not isinstance(messages, list) or not messages:
            raise ExecutionError(BAD_REQUEST, "messages must be a non-empty array")
        payload = []
        for m in messages:
            if not isinstance(m, dict) or not m.get("topic") or not m.get("event"):
                raise ExecutionError(BAD_REQUEST, "each message needs topic and event")
            entry = {
                "topic": m["topic"],
                "event": m["event"],
                "payload": m.get("payload") or {},
            }
            if m.get("private"):
                entry["private"] = True
            payload.append(entry)
        http = self._client(credentials)
        http.post(
            "/realtime/v1/api/broadcast",
            data=json.dumps({"messages": payload}),
            headers=self._auth_headers(
                credentials, {"Content-Type": "application/json"}
            ),
        )
        return {"sent": len(payload)}


# ---- module helpers --------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(value: Any) -> str:
    text = str(value)
    if text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _provider_identifier(value: Any) -> str:
    text = str(value)
    _seg(text)
    # GoTrue matches the raw path, so the "custom:" prefix must stay unescaped.
    return quote(text, safe=":")


def _sso_body(params: dict) -> dict:
    body = _pick(params, _SSO_FIELDS)
    if "name_id_format" in body:
        body["name_id_format"] = _NAME_ID_FORMATS.get(
            body["name_id_format"], body["name_id_format"]
        )
    return body


def _object_path(value: Any) -> str:
    text = str(value)
    parts = text.split("/")
    if text.startswith("/") or any(p in ("", ".", "..") for p in parts):
        raise ExecutionError(BAD_REQUEST, f"invalid object path: {text!r}")
    return "/".join(quote(p, safe="") for p in parts)


def _redirect_query(params: dict) -> Optional[dict]:
    if params.get("redirect_to"):
        return {"redirect_to": params["redirect_to"]}
    return None


def _pick(params: dict, keys: tuple[str, ...]) -> dict:
    return {k: params[k] for k in keys if k in params and params[k] is not None}


def _project_and_key(credentials: dict) -> tuple[str, str]:
    project_url = credentials.get("project_url")
    key = credentials.get("service_role_key") or credentials.get("access_token")
    if not project_url:
        raise ExecutionError(BAD_REQUEST, "missing project_url in credentials")
    if not key:
        raise ExecutionError(BAD_REQUEST, "missing service_role_key in credentials")
    return project_url.rstrip("/"), key


def _storage_url(credentials: dict, relative: str) -> str:
    project_url, _ = _project_and_key(credentials)
    return f"{project_url}/storage/v1{relative}"


def _json_or_empty(resp) -> Any:
    if not getattr(resp, "content", None):
        return None
    try:
        return resp.json()
    except ValueError:
        return None


def _scrub_user(user: Any) -> Any:
    """Strip credential-like fields from an auth user payload."""
    return scrub.drop(user, _SCRUB_KEYS)


def _scrub_client(payload: Any) -> Any:
    # client_secret: OAuth client credential returned on create and by custom providers.
    return scrub.drop(payload, ("client_secret",))


def _version_listing(params: dict) -> dict:
    return {
        api: params[name]
        for name, api in (
            ("noncurrent_versions", "noncurrentVersions"),
            ("delete_markers", "deleteMarkers"),
        )
        if params.get(name)
    }


def _purge_query(params: dict) -> Optional[dict]:
    return {"transformations": "true"} if params.get("transformations_only") else None


def _idempotency(params: dict) -> dict:
    return {"Idempotency-Key": str(params.get("idempotency_key") or uuid.uuid4())}


def _iceberg_page_query(params: dict) -> dict:
    query: dict = {}
    if params.get("page_token"):
        query["pageToken"] = params["page_token"]
    if params.get("page_size") is not None:
        query["pageSize"] = params["page_size"]
    return query


def _drop_secret_config(config: dict) -> dict:
    return {
        k: v
        for k, v in config.items()
        if not any(m in str(k).lower() for m in _SECRET_CONFIG_MARKERS)
    }


def _scrub_iceberg_table(payload: Any) -> Any:
    # storage-credentials: vended S3 credentials for direct table file access.
    out = scrub.drop(payload, ("storage-credentials",))
    if isinstance(out, dict) and isinstance(out.get("config"), dict):
        # config: Iceberg table config can carry s3 access keys and session tokens.
        out["config"] = _drop_secret_config(out["config"])
    return out


def _required_list(params: dict, name: str) -> list:
    value = _required(params, name)
    if not isinstance(value, list) or not value:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty array")
    return value


def _vector_page_body(params: dict) -> dict:
    body: dict = {}
    if params.get("max_results") is not None:
        body["maxResults"] = params["max_results"]
    if params.get("next_token"):
        body["nextToken"] = params["next_token"]
    return body


def _vector_return_flags(params: dict) -> dict:
    return {
        api: bool(params[name])
        for name, api in (
            ("return_data", "returnData"),
            ("return_metadata", "returnMetadata"),
        )
        if params.get(name) is not None
    }
