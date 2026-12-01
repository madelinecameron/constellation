"""Airtable connector adapter — pure business logic, no gRPC/proto.

Airtable REST API. Auth: ``Authorization: Bearer <PAT>``. The PAT (``pat...``)
is base-scoped at issue time and carries the scopes the user selected when
creating it; the platform does not request scopes.

Two API surfaces:
  - Records:  https://api.airtable.com/v0/{base_id}/{table_id}
  - Metadata: https://api.airtable.com/v0/meta/...

Provider quirks worth knowing (see also SCHEMA.md / spec):
  - 5 req/sec per base. 429 returns a 30 s cooldown affecting the PAT.
  - All batch ops cap at 10 records.
  - filter_by_formula is Airtable formula syntax, not SQL.
  - typecast=false (default) returns 422 for unknown select options.
  - cell_format=string requires both time_zone and user_locale; the adapter
    defaults them to UTC/en-us with a warning rather than 400ing.

Docs: https://airtable.com/developers/web/api/introduction
"""

from typing import Any
from urllib.parse import quote, urlencode

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://api.airtable.com/v0"

# Airtable rejects record-list URLs over 16k chars; switch to POST /listRecords.
_MAX_LIST_QUERY_LEN = 15000
_MAX_SYNC_CSV_BYTES = 2 * 1024 * 1024


class AirtableAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "airtable.get_current_user", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "airtable.list_bases": self._list_bases,
            "airtable.list_tables": self._list_tables,
            "airtable.list_records": self._list_records,
            "airtable.get_record": self._get_record,
            "airtable.search_records": self._search_records,
            "airtable.create_records": self._create_records,
            "airtable.update_records": self._update_records,
            "airtable.replace_records": self._replace_records,
            "airtable.delete_records": self._delete_records,
            "airtable.create_table": self._create_table,
            "airtable.create_field": self._create_field,
            "airtable.update_field": self._update_field,
            "airtable.list_record_comments": self._list_record_comments,
            "airtable.create_record_comment": self._create_record_comment,
            "airtable.list_webhooks": self._list_webhooks,
            "airtable.create_webhook": self._create_webhook,
            "airtable.delete_webhook": self._delete_webhook,
            "airtable.refresh_webhook": self._refresh_webhook,
            "airtable.update_record": self._update_record,
            "airtable.replace_record": self._replace_record,
            "airtable.delete_record": self._delete_record,
            "airtable.sync_csv": self._sync_csv,
            "airtable.update_record_comment": self._update_record_comment,
            "airtable.delete_record_comment": self._delete_record_comment,
            "airtable.get_current_user": self._get_current_user,
            "airtable.create_base": self._create_base,
            "airtable.get_base": self._get_base,
            "airtable.update_table": self._update_table,
            "airtable.list_views": self._list_views,
            "airtable.get_view": self._get_view,
            "airtable.get_interface": self._get_interface,
            "airtable.list_block_installations": self._list_block_installations,
            "airtable.get_workspace": self._get_workspace,
            "airtable.list_webhook_payloads": self._list_webhook_payloads,
            "airtable.enable_webhook_notifications": (
                self._enable_webhook_notifications
            ),
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- HTTP plumbing -------------------------------------------------------

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        token = credentials.get("personal_access_token") or credentials.get("api_token")
        if not token:
            raise ExecutionError(
                BAD_REQUEST, "missing personal_access_token in credentials"
            )
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        return self._http_factory(), headers

    # -- Metadata: bases / tables --------------------------------------------

    def _list_bases(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("offset"):
            query["offset"] = str(params["offset"])
        payload = (
            http.get_json(
                "/meta/bases",
                params=query or None,
                headers=headers,
            )
            or {}
        )
        return {
            "bases": payload.get("bases", []),
            "offset": payload.get("offset"),
        }

    def _list_tables(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        http, headers = self._http(credentials)
        query = None
        if params.get("include_visible_field_ids"):
            query = [("include[]", "visibleFieldIds")]
        payload = (
            http.get_json(
                f"/meta/bases/{base_id}/tables", params=query, headers=headers
            )
            or {}
        )
        return {"tables": payload.get("tables", [])}

    # -- Records -------------------------------------------------------------

    def _list_records(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        table_id = _seg(params, "table_id")
        http, headers = self._http(credentials)
        query = self._build_list_query(params)
        if len(urlencode(query)) > _MAX_LIST_QUERY_LEN:
            payload = (
                http.post_json(
                    f"/{base_id}/{table_id}/listRecords",
                    json=self._build_list_body(params),
                    headers=headers,
                )
                or {}
            )
        else:
            payload = (
                http.get_json(
                    f"/{base_id}/{table_id}",
                    params=query or None,
                    headers=headers,
                )
                or {}
            )
        return {
            "records": payload.get("records", []),
            "offset": payload.get("offset"),
        }

    def _get_record(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        table_id = _seg(params, "table_id")
        record_id = _seg(params, "record_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("return_fields_by_field_id"):
            query["returnFieldsByFieldId"] = "true"
        if params.get("include_date_dependency_metadata"):
            query["includeDateDependencyMetadata"] = "true"
        query.update(dict(self._cell_format_query(params)))
        payload = (
            http.get_json(
                f"/{base_id}/{table_id}/{record_id}",
                params=query or None,
                headers=headers,
            )
            or {}
        )
        return payload

    def _search_records(self, params: dict, credentials: dict) -> dict:
        base_id = _required(params, "base_id")
        table_id = _required(params, "table_id")
        field = _required(params, "field")
        query_str = _required(params, "query")
        case_sensitive = bool(params.get("case_sensitive", False))
        max_records = int(params.get("max_records", 50))

        # FIND() is case-sensitive; wrap both sides with LOWER() for
        # case-insensitive search. Escape any single quotes in the query
        # to prevent breaking out of the formula literal.
        escaped = query_str.replace("'", r"\'")
        wrapped_field = "{" + field.replace("}", "") + "}"
        if case_sensitive:
            formula = f"FIND('{escaped}', {wrapped_field})"
        else:
            formula = f"FIND(LOWER('{escaped}'), LOWER({wrapped_field}&''))"

        synthetic = {
            "base_id": base_id,
            "table_id": table_id,
            "filter_by_formula": formula,
            "max_records": max_records,
        }
        return self._list_records(synthetic, credentials)

    def _create_records(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        table_id = _seg(params, "table_id")
        records = _required(params, "records")
        if not isinstance(records, list) or not records:
            raise ExecutionError(BAD_REQUEST, "records must be a non-empty list")
        if len(records) > 10:
            raise ExecutionError(
                BAD_REQUEST, "records list capped at 10 per call by Airtable"
            )
        http, headers = self._http(credentials)
        body: dict[str, Any] = {"records": records}
        if params.get("typecast"):
            body["typecast"] = True
        if params.get("return_fields_by_field_id"):
            body["returnFieldsByFieldId"] = True
        payload = (
            http.post_json(
                f"/{base_id}/{table_id}",
                json=body,
                headers=headers,
            )
            or {}
        )
        return {"records": payload.get("records", [])}

    def _update_records(self, params: dict, credentials: dict) -> dict:
        return self._mutate_records("PATCH", params, credentials)

    def _replace_records(self, params: dict, credentials: dict) -> dict:
        return self._mutate_records("PUT", params, credentials)

    def _mutate_records(self, method: str, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        table_id = _seg(params, "table_id")
        records = _required(params, "records")
        if not isinstance(records, list) or not records:
            raise ExecutionError(BAD_REQUEST, "records must be a non-empty list")
        if len(records) > 10:
            raise ExecutionError(
                BAD_REQUEST, "records list capped at 10 per call by Airtable"
            )

        http, headers = self._http(credentials)
        body: dict[str, Any] = {"records": records}
        if params.get("typecast"):
            body["typecast"] = True
        if params.get("return_fields_by_field_id"):
            body["returnFieldsByFieldId"] = True
        if method == "PATCH" and params.get("perform_upsert"):
            body["performUpsert"] = self._normalize_upsert(params["perform_upsert"])

        resp = http.request(
            method,
            f"/{base_id}/{table_id}",
            json=body,
            headers=headers,
        )
        payload = resp.json() if resp.content else {}
        out: dict[str, Any] = {"records": payload.get("records", [])}
        if "createdRecords" in payload:
            out["createdRecords"] = payload["createdRecords"]
        if "updatedRecords" in payload:
            out["updatedRecords"] = payload["updatedRecords"]
        return out

    def _delete_records(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        table_id = _seg(params, "table_id")
        record_ids = _required(params, "record_ids")
        if not isinstance(record_ids, list) or not record_ids:
            raise ExecutionError(BAD_REQUEST, "record_ids must be a non-empty list")
        if len(record_ids) > 10:
            raise ExecutionError(
                BAD_REQUEST, "record_ids capped at 10 per call by Airtable"
            )
        http, headers = self._http(credentials)
        # Airtable expects repeated records[] query params.
        query = [("records[]", rid) for rid in record_ids]
        resp = http.request(
            "DELETE",
            f"/{base_id}/{table_id}",
            params=query,
            headers=headers,
        )
        payload = resp.json() if resp.content else {}
        return {"records": payload.get("records", [])}

    # -- Metadata writes -----------------------------------------------------

    def _create_table(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        name = _required(params, "name")
        fields = _required(params, "fields")
        if not isinstance(fields, list) or not fields:
            raise ExecutionError(BAD_REQUEST, "fields must be a non-empty list")
        http, headers = self._http(credentials)
        body: dict[str, Any] = {"name": name, "fields": fields}
        if params.get("description") is not None:
            body["description"] = params["description"]
        payload = (
            http.post_json(
                f"/meta/bases/{base_id}/tables",
                json=body,
                headers=headers,
            )
            or {}
        )
        return payload

    def _create_field(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        table_id = _seg(params, "table_id")
        name = _required(params, "name")
        type_ = _required(params, "type")
        http, headers = self._http(credentials)
        body: dict[str, Any] = {"name": name, "type": type_}
        if params.get("options") is not None:
            body["options"] = params["options"]
        if params.get("description") is not None:
            body["description"] = params["description"]
        payload = (
            http.post_json(
                f"/meta/bases/{base_id}/tables/{table_id}/fields",
                json=body,
                headers=headers,
            )
            or {}
        )
        return payload

    def _update_field(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        table_id = _seg(params, "table_id")
        field_id = _seg(params, "field_id")
        http, headers = self._http(credentials)
        body: dict[str, Any] = {}
        for src in ("name", "description", "options"):
            if params.get(src) is not None:
                body[src] = params[src]
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_field requires at least one of: name, description, options",
            )
        resp = http.request(
            "PATCH",
            f"/meta/bases/{base_id}/tables/{table_id}/fields/{field_id}",
            json=body,
            headers=headers,
        )
        payload = resp.json() if resp.content else {}
        return payload

    # -- Record comments -----------------------------------------------------

    def _list_record_comments(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        table_id = _seg(params, "table_id")
        record_id = _seg(params, "record_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("page_size") is not None:
            query["pageSize"] = str(_clamp(params["page_size"], 1, 100))
        if params.get("offset"):
            query["offset"] = str(params["offset"])
        payload = (
            http.get_json(
                f"/{base_id}/{table_id}/{record_id}/comments",
                params=query or None,
                headers=headers,
            )
            or {}
        )
        return {
            "comments": payload.get("comments", []),
            "offset": payload.get("offset"),
        }

    def _create_record_comment(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        table_id = _seg(params, "table_id")
        record_id = _seg(params, "record_id")
        text = _required(params, "text")
        http, headers = self._http(credentials)
        body = {"text": text}
        if params.get("parent_comment_id"):
            body["parentCommentId"] = str(params["parent_comment_id"])
        payload = (
            http.post_json(
                f"/{base_id}/{table_id}/{record_id}/comments",
                json=body,
                headers=headers,
            )
            or {}
        )
        return payload

    # -- Webhooks ------------------------------------------------------------

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/bases/{base_id}/webhooks", headers=headers) or {}
        # Some Airtable responses include macSecretBase64 inside list items
        # (rare, but documented for newly-created hooks). Drop defensively so
        # an agent with list-webhooks but not create-webhooks can't extract
        # signing material. See specs/connector-response-scrubbing.md.
        webhooks = [
            scrub.drop(w, ["macSecretBase64"]) for w in payload.get("webhooks") or []
        ]
        return {"webhooks": webhooks}

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        notification_url = _required(params, "notification_url")
        specification = _required(params, "specification")
        http, headers = self._http(credentials)
        body = {
            "notificationUrl": notification_url,
            "specification": specification,
        }
        payload = (
            http.post_json(
                f"/bases/{base_id}/webhooks",
                json=body,
                headers=headers,
            )
            or {}
        )
        # Airtable returns macSecretBase64 here — the HMAC signing secret for
        # incoming webhook deliveries. An agent that holds this can forge
        # webhook payloads to /our/ ingest endpoint. Operator-scoped flow
        # captures it out-of-band; scrub from the agent-visible response.
        return scrub.drop(payload, ["macSecretBase64"])

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        webhook_id = _seg(params, "webhook_id")
        http, headers = self._http(credentials)
        resp = http.request(
            "DELETE",
            f"/bases/{base_id}/webhooks/{webhook_id}",
            headers=headers,
        )
        return {"ok": 200 <= resp.status_code < 300}

    def _refresh_webhook(self, params: dict, credentials: dict) -> dict:
        # Airtable webhooks expire 7 days after the last refresh or payload
        # fetch. An external cron should hit this every ~6 days per webhook.
        # Non-destructive — extends the existing subscription's window.
        base_id = _seg(params, "base_id")
        webhook_id = _seg(params, "webhook_id")
        http, headers = self._http(credentials)
        payload = (
            http.post_json(
                f"/bases/{base_id}/webhooks/{webhook_id}/refresh",
                json={},
                headers=headers,
            )
            or {}
        )
        return {
            "webhook_id": params["webhook_id"],
            "expiration_time": payload.get("expirationTime"),
        }

    # -- Single-record writes ------------------------------------------------

    def _update_record(self, params: dict, credentials: dict) -> dict:
        return self._mutate_record("PATCH", params, credentials)

    def _replace_record(self, params: dict, credentials: dict) -> dict:
        return self._mutate_record("PUT", params, credentials)

    def _mutate_record(self, method: str, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        table_id = _seg(params, "table_id")
        record_id = _seg(params, "record_id")
        fields = _required(params, "fields")
        if not isinstance(fields, dict):
            raise ExecutionError(BAD_REQUEST, "fields must be an object")
        http, headers = self._http(credentials)
        body: dict[str, Any] = {"fields": fields}
        if params.get("typecast"):
            body["typecast"] = True
        if params.get("return_fields_by_field_id"):
            body["returnFieldsByFieldId"] = True
        resp = http.request(
            method,
            f"/{base_id}/{table_id}/{record_id}",
            json=body,
            headers=headers,
        )
        return resp.json() if resp.content else {}

    def _delete_record(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        table_id = _seg(params, "table_id")
        record_id = _seg(params, "record_id")
        http, headers = self._http(credentials)
        resp = http.request(
            "DELETE",
            f"/{base_id}/{table_id}/{record_id}",
            headers=headers,
        )
        return resp.json() if resp.content else {"id": params["record_id"]}

    def _sync_csv(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        table_id = _seg(params, "table_id")
        sync_id = _seg(params, "api_endpoint_sync_id")
        csv = _required(params, "csv")
        if not isinstance(csv, str):
            raise ExecutionError(BAD_REQUEST, "csv must be a string")
        data = csv.encode("utf-8")
        if len(data) > _MAX_SYNC_CSV_BYTES:
            raise ExecutionError(BAD_REQUEST, "csv exceeds Airtable's 2 MB sync limit")
        http, headers = self._http(credentials)
        resp = http.request(
            "POST",
            f"/{base_id}/{table_id}/sync/{sync_id}",
            data=data,
            headers={**headers, "Content-Type": "text/csv"},
        )
        payload = resp.json() if resp.content else {}
        return {"ok": True, "response": payload}

    # -- Record comment writes -----------------------------------------------

    def _update_record_comment(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        table_id = _seg(params, "table_id")
        record_id = _seg(params, "record_id")
        comment_id = _seg(params, "comment_id")
        text = _required(params, "text")
        http, headers = self._http(credentials)
        resp = http.request(
            "PATCH",
            f"/{base_id}/{table_id}/{record_id}/comments/{comment_id}",
            json={"text": text},
            headers=headers,
        )
        return resp.json() if resp.content else {}

    def _delete_record_comment(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        table_id = _seg(params, "table_id")
        record_id = _seg(params, "record_id")
        comment_id = _seg(params, "comment_id")
        http, headers = self._http(credentials)
        resp = http.request(
            "DELETE",
            f"/{base_id}/{table_id}/{record_id}/comments/{comment_id}",
            headers=headers,
        )
        payload = resp.json() if resp.content else {}
        return {
            "id": payload.get("id", params["comment_id"]),
            "deleted": bool(payload.get("deleted", True)),
        }

    # -- Identity, bases, workspaces -----------------------------------------

    def _get_current_user(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        return http.get_json("/meta/whoami", headers=headers) or {}

    def _create_base(self, params: dict, credentials: dict) -> dict:
        workspace_id = _required(params, "workspace_id")
        name = _required(params, "name")
        tables = _required(params, "tables")
        if not isinstance(tables, list) or not tables:
            raise ExecutionError(BAD_REQUEST, "tables must be a non-empty list")
        http, headers = self._http(credentials)
        payload = (
            http.post_json(
                "/meta/bases",
                json={"workspaceId": workspace_id, "name": name, "tables": tables},
                headers=headers,
            )
            or {}
        )
        return payload

    def _get_base(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        http, headers = self._http(credentials)
        query = _include_query(params, ("collaborators", "interfaces", "packages"))
        return (
            http.get_json(f"/meta/bases/{base_id}", params=query, headers=headers) or {}
        )

    def _update_table(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        table_id = _seg(params, "table_id")
        body: dict[str, Any] = {}
        for src, dst in (
            ("name", "name"),
            ("description", "description"),
            ("date_dependency_settings", "dateDependencySettings"),
        ):
            if params.get(src) is not None:
                body[dst] = params[src]
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_table requires at least one of: name, description, "
                "date_dependency_settings",
            )
        http, headers = self._http(credentials)
        resp = http.request(
            "PATCH",
            f"/meta/bases/{base_id}/tables/{table_id}",
            json=body,
            headers=headers,
        )
        return resp.json() if resp.content else {}

    def _list_views(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        http, headers = self._http(credentials)
        query = None
        if params.get("include_visible_field_ids"):
            query = [("include[]", "visibleFieldIds")]
        payload = (
            http.get_json(f"/meta/bases/{base_id}/views", params=query, headers=headers)
            or {}
        )
        return {"views": payload.get("views", [])}

    def _get_view(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        view_id = _seg(params, "view_id")
        http, headers = self._http(credentials)
        query = None
        if params.get("include_visible_field_ids"):
            query = [("include[]", "visibleFieldIds")]
        return (
            http.get_json(
                f"/meta/bases/{base_id}/views/{view_id}",
                params=query,
                headers=headers,
            )
            or {}
        )

    def _get_interface(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        page_bundle_id = _seg(params, "page_bundle_id")
        http, headers = self._http(credentials)
        query = _include_query(params, ("collaborators",))
        return (
            http.get_json(
                f"/meta/bases/{base_id}/interfaces/{page_bundle_id}",
                params=query,
                headers=headers,
            )
            or {}
        )

    def _list_block_installations(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/meta/bases/{base_id}/blockInstallations", headers=headers
        )
        if isinstance(payload, dict):
            payload = payload.get("blockInstallations", [])
        return {"block_installations": payload or []}

    def _get_workspace(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        http, headers = self._http(credentials)
        query = _include_query(params, ("collaborators",))
        return (
            http.get_json(
                f"/meta/workspaces/{workspace_id}", params=query, headers=headers
            )
            or {}
        )

    # -- Webhook payloads / notifications ------------------------------------

    def _list_webhook_payloads(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        webhook_id = _seg(params, "webhook_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("cursor") is not None:
            query["cursor"] = str(int(params["cursor"]))
        if params.get("limit") is not None:
            query["limit"] = str(_clamp(params["limit"], 1, 50))
        payload = (
            http.get_json(
                f"/bases/{base_id}/webhooks/{webhook_id}/payloads",
                params=query or None,
                headers=headers,
            )
            or {}
        )
        return {
            "payloads": payload.get("payloads", []),
            "cursor": payload.get("cursor"),
            "mightHaveMore": bool(payload.get("mightHaveMore", False)),
        }

    def _enable_webhook_notifications(self, params: dict, credentials: dict) -> dict:
        base_id = _seg(params, "base_id")
        webhook_id = _seg(params, "webhook_id")
        if not isinstance(params.get("enable"), bool):
            raise ExecutionError(BAD_REQUEST, "enable must be a boolean")
        http, headers = self._http(credentials)
        http.post_json(
            f"/bases/{base_id}/webhooks/{webhook_id}/enableNotifications",
            json={"enable": params["enable"]},
            headers=headers,
        )
        return {"webhook_id": params["webhook_id"], "enabled": params["enable"]}

    # -- Internals -----------------------------------------------------------

    def _build_list_query(self, params: dict) -> list[tuple[str, str]]:
        """list_records uses array-form query params (fields[], sort[0][field], ...).
        Returns a list of tuples so the HTTP client preserves repeats and order.
        """
        out: list[tuple[str, str]] = []

        if params.get("view"):
            out.append(("view", str(params["view"])))
        for f in params.get("fields") or []:
            out.append(("fields[]", str(f)))
        if params.get("filter_by_formula"):
            out.append(("filterByFormula", str(params["filter_by_formula"])))
        for i, s in enumerate(params.get("sort") or []):
            if not isinstance(s, dict) or "field" not in s:
                raise ExecutionError(BAD_REQUEST, "each sort entry must have a 'field'")
            out.append((f"sort[{i}][field]", str(s["field"])))
            if s.get("direction"):
                if s["direction"] not in ("asc", "desc"):
                    raise ExecutionError(
                        BAD_REQUEST, "sort.direction must be 'asc' or 'desc'"
                    )
                out.append((f"sort[{i}][direction]", s["direction"]))
        if params.get("max_records") is not None:
            out.append(("maxRecords", str(int(params["max_records"]))))
        if params.get("page_size") is not None:
            out.append(("pageSize", str(_clamp(params["page_size"], 1, 100))))
        if params.get("offset"):
            out.append(("offset", str(params["offset"])))
        if params.get("return_fields_by_field_id"):
            out.append(("returnFieldsByFieldId", "true"))

        if params.get("include_date_dependency_metadata"):
            out.append(("includeDateDependencyMetadata", "true"))
        for m in params.get("record_metadata") or []:
            out.append(("recordMetadata[]", str(m)))
        out.extend(self._cell_format_query(params))
        return out

    def _cell_format_query(self, params: dict) -> list[tuple[str, str]]:
        out: list[tuple[str, str]] = []
        cell_format = params.get("cell_format")
        if cell_format:
            out.append(("cellFormat", str(cell_format)))
            if cell_format == "string":
                # Airtable requires both when cell_format=string. Default
                # rather than 400; document the assumption.
                out.append(("timeZone", str(params.get("time_zone") or "utc")))
                out.append(("userLocale", str(params.get("user_locale") or "en-us")))
        else:
            if params.get("time_zone"):
                out.append(("timeZone", str(params["time_zone"])))
            if params.get("user_locale"):
                out.append(("userLocale", str(params["user_locale"])))
        return out

    def _build_list_body(self, params: dict) -> dict:
        """JSON body for POST /listRecords, mirroring _build_list_query."""
        body: dict[str, Any] = {}
        for key, value in self._build_list_query(params):
            if key == "fields[]":
                body.setdefault("fields", []).append(value)
            elif key == "recordMetadata[]":
                body.setdefault("recordMetadata", []).append(value)
            elif key.startswith("sort["):
                continue
            elif key in ("maxRecords", "pageSize"):
                body[key] = int(value)
            elif key in ("returnFieldsByFieldId", "includeDateDependencyMetadata"):
                body[key] = True
            else:
                body[key] = value
        sort = [
            {k: v for k, v in s.items() if k in ("field", "direction")}
            for s in params.get("sort") or []
        ]
        if sort:
            body["sort"] = sort
        return body

    def _normalize_upsert(self, upsert: Any) -> dict:
        if not isinstance(upsert, dict):
            raise ExecutionError(BAD_REQUEST, "perform_upsert must be an object")
        fields = upsert.get("fields_to_merge_on") or upsert.get("fieldsToMergeOn")
        if not isinstance(fields, list) or not fields:
            raise ExecutionError(
                BAD_REQUEST,
                "perform_upsert.fields_to_merge_on must be a non-empty list",
            )
        if len(fields) > 3:
            raise ExecutionError(
                BAD_REQUEST,
                "perform_upsert.fields_to_merge_on accepts at most 3 fields",
            )
        return {"fieldsToMergeOn": list(fields)}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(params: dict, name: str) -> str:
    value = str(_required(params, name))
    if value in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path value for {name}")
    return quote(value, safe="")


def _include_query(params: dict, allowed: tuple) -> list[tuple[str, str]] | None:
    include = params.get("include") or []
    for item in include:
        if item not in allowed:
            raise ExecutionError(
                BAD_REQUEST, f"include values must be one of: {', '.join(allowed)}"
            )
    return [("include[]", str(i)) for i in include] or None


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))
