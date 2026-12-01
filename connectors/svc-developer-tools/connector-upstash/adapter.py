"""Upstash (management API v2) provider adapter -- pure business logic.

Capability map:
    Redis:       list_databases, get_database, create_database,
                 delete_database, reset_database_password, rename_database,
                 enable_eviction, disable_eviction, enable_tls,
                 enable_auto_upgrade, disable_auto_upgrade,
                 change_database_plan, update_database_budget,
                 update_database_regions, move_to_team, get_database_stats,
                 get_database_traffic, get_database_insights
    Backups:     list_database_backups, create_database_backup,
                 delete_database_backup, restore_database_backup,
                 enable_daily_backup, disable_daily_backup,
                 analyze_database_backup, get_database_backup_analysis
    QStash:      list_qstash_users, get_qstash_user,
                 rotate_qstash_token, set_qstash_plan, get_qstash_stats,
                 list_qstash_ipv4, move_qstash_to_team, update_qstash_budget,
                 enable_qstash_prod_pack, disable_qstash_prod_pack
    Vector:      list_vector_indexes, get_vector_index, create_vector_index,
                 delete_vector_index, rename_vector_index,
                 reset_vector_index_password, set_vector_index_plan,
                 transfer_vector_index, get_vector_stats,
                 get_vector_index_stats
    Search:      list_search_indexes, get_search_index, create_search_index,
                 delete_search_index, rename_search_index,
                 reset_search_index_password, transfer_search_index,
                 get_search_stats, get_search_index_stats
    Account:     list_teams, create_team, delete_team, list_team_members,
                 add_team_member, remove_team_member, list_audit_logs
                 (list_teams is reused for verify)

Notes:
    - HTTP Basic auth: ``Authorization: Basic base64(email:api_key)`` is
      computed per-request from credential fields so neither value is
      serialized into URLs or logs.
    - The Upstash management API occasionally returns 200 with a body of
      shape ``{"error": "..."}`` instead of an HTTP error code; the adapter
      inspects body shape too.
    - Capabilities that return live data-plane credentials (Redis passwords,
      Vector and Search REST tokens, QStash tokens) are scrubbed unless the
      operator explicitly requested the create or reset capability, which
      surfaces the secret once.
"""

import base64
from typing import Any
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://api.upstash.com/v2"

# Body-shape error hints that mean the stored credentials are bad even
# though the HTTP code says 200.
_AUTH_BODY_HINTS = (
    "unauthoriz",
    "invalid api key",
    "invalid credentials",
    "forbidden",
)

# Fields that leak data-plane credentials in management responses; scrubbed
# for read paths so an agent with a list/get capability cannot extract a
# usable Redis/Vector/Search/QStash secret.
_DB_SECRET_FIELDS = ("password", "rest_token", "read_only_rest_token")
_VECTOR_SECRET_FIELDS = ("token", "read_only_token")
_SEARCH_SECRET_FIELDS = ("token", "read_only_token")
_QSTASH_SECRET_FIELDS = ("token", "read_only_token")


class UpstashAdapter:
    def __init__(self) -> None:
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "upstash.list_databases": self._list_databases,
            "upstash.get_database": self._get_database,
            "upstash.create_database": self._create_database,
            "upstash.delete_database": self._delete_database,
            "upstash.reset_database_password": self._reset_database_password,
            "upstash.rename_database": self._rename_database,
            "upstash.enable_eviction": self._enable_eviction,
            "upstash.disable_eviction": self._disable_eviction,
            "upstash.move_to_team": self._move_to_team,
            "upstash.get_database_stats": self._get_database_stats,
            "upstash.enable_tls": self._enable_tls,
            "upstash.enable_auto_upgrade": self._enable_auto_upgrade,
            "upstash.disable_auto_upgrade": self._disable_auto_upgrade,
            "upstash.change_database_plan": self._change_database_plan,
            "upstash.update_database_budget": self._update_database_budget,
            "upstash.update_database_regions": self._update_database_regions,
            "upstash.get_database_traffic": self._get_database_traffic,
            "upstash.get_database_insights": self._get_database_insights,
            "upstash.list_database_backups": self._list_database_backups,
            "upstash.create_database_backup": self._create_database_backup,
            "upstash.delete_database_backup": self._delete_database_backup,
            "upstash.restore_database_backup": self._restore_database_backup,
            "upstash.enable_daily_backup": self._enable_daily_backup,
            "upstash.disable_daily_backup": self._disable_daily_backup,
            "upstash.analyze_database_backup": self._analyze_database_backup,
            "upstash.get_database_backup_analysis": self._get_database_backup_analysis,
            "upstash.list_qstash_users": self._list_qstash_users,
            "upstash.get_qstash_user": self._get_qstash_user,
            "upstash.rotate_qstash_token": self._rotate_qstash_token,
            "upstash.set_qstash_plan": self._set_qstash_plan,
            "upstash.get_qstash_stats": self._get_qstash_stats,
            "upstash.list_qstash_ipv4": self._list_qstash_ipv4,
            "upstash.move_qstash_to_team": self._move_qstash_to_team,
            "upstash.update_qstash_budget": self._update_qstash_budget,
            "upstash.enable_qstash_prod_pack": self._enable_qstash_prod_pack,
            "upstash.disable_qstash_prod_pack": self._disable_qstash_prod_pack,
            "upstash.list_vector_indexes": self._list_vector_indexes,
            "upstash.get_vector_index": self._get_vector_index,
            "upstash.create_vector_index": self._create_vector_index,
            "upstash.delete_vector_index": self._delete_vector_index,
            "upstash.rename_vector_index": self._rename_vector_index,
            "upstash.reset_vector_index_password": self._reset_vector_index_password,
            "upstash.set_vector_index_plan": self._set_vector_index_plan,
            "upstash.transfer_vector_index": self._transfer_vector_index,
            "upstash.get_vector_stats": self._get_vector_stats,
            "upstash.get_vector_index_stats": self._get_vector_index_stats,
            "upstash.list_search_indexes": self._list_search_indexes,
            "upstash.get_search_index": self._get_search_index,
            "upstash.create_search_index": self._create_search_index,
            "upstash.delete_search_index": self._delete_search_index,
            "upstash.rename_search_index": self._rename_search_index,
            "upstash.reset_search_index_password": self._reset_search_index_password,
            "upstash.transfer_search_index": self._transfer_search_index,
            "upstash.get_search_stats": self._get_search_stats,
            "upstash.get_search_index_stats": self._get_search_index_stats,
            "upstash.list_teams": self._list_teams,
            "upstash.create_team": self._create_team,
            "upstash.delete_team": self._delete_team,
            "upstash.list_team_members": self._list_team_members,
            "upstash.add_team_member": self._add_team_member,
            "upstash.remove_team_member": self._remove_team_member,
            "upstash.list_audit_logs": self._list_audit_logs,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "upstash.list_teams", credentials)

    # ---- request plumbing --------------------------------------------------

    def _auth_header(self, credentials: dict) -> str:
        email = credentials.get("email")
        api_key = credentials.get("api_key") or credentials.get("access_token")
        if not email or not api_key:
            raise ExecutionError(BAD_REQUEST, "missing email or api_key in credentials")
        token = base64.b64encode(f"{email}:{api_key}".encode("utf-8")).decode("ascii")
        return f"Basic {token}"

    def _request(
        self,
        method: str,
        path: str,
        credentials: dict,
        json_body: Any = None,
        query: dict | None = None,
    ) -> Any:
        headers = {
            "Authorization": self._auth_header(credentials),
            "Accept": "application/json",
        }
        http = self._http_factory()
        kwargs: dict = {"headers": headers}
        if json_body is not None:
            kwargs["json"] = json_body
        if query:
            kwargs["params"] = query
        resp = http.request(method, path, **kwargs)

        if not resp.content:
            return None
        try:
            payload = resp.json()
        except ValueError as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"non-JSON response: {resp.text[:200]}"
            ) from e

        # Body-shape error: 200 with {"error": "..."}.
        if isinstance(payload, dict) and "error" in payload and len(payload) <= 2:
            message = str(payload.get("error") or "")
            message_l = message.lower()
            if any(hint in message_l for hint in _AUTH_BODY_HINTS):
                raise ExecutionError(INVALID_TOKEN, f"upstash auth: {message}")
            raise ExecutionError(UPSTREAM_ERROR, f"upstash: {message}")
        return payload

    # ---- redis databases ---------------------------------------------------

    def _list_databases(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/redis/databases", credentials)
        items = payload or []
        return {
            "databases": [scrub.drop(d, _DB_SECRET_FIELDS) for d in items],
        }

    def _get_database(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        payload = self._request(
            "GET", f"/redis/database/{_seg(database_id)}", credentials
        )
        return {"database": scrub.drop(payload or {}, _DB_SECRET_FIELDS)}

    def _create_database(self, params: dict, credentials: dict) -> dict:
        body = {
            "database_name": _required(params, "name"),
            "platform": _required(params, "platform"),
            "primary_region": _required(params, "primary_region"),
            **_pick(params, ("read_regions", "eviction", "tls", "plan", "budget")),
        }
        payload = self._request("POST", "/redis/database", credentials, json_body=body)
        # Surface created database (password is intentionally NOT scrubbed
        # here -- creation is the one-shot reveal moment the spec calls out).
        return {"database": payload or {}}

    def _delete_database(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        self._request("DELETE", f"/redis/database/{_seg(database_id)}", credentials)
        return {"deleted": True, "database_id": database_id}

    def _reset_database_password(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        payload = self._request(
            "POST", f"/redis/reset-password/{_seg(database_id)}", credentials
        )
        # Reset returns the new password; this is the one-shot reveal.
        return {"database": payload or {}}

    def _rename_database(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        name = _required(params, "name")
        payload = self._request(
            "POST",
            f"/redis/rename/{_seg(database_id)}",
            credentials,
            json_body={"name": name},
        )
        return {"database": scrub.drop(payload or {}, _DB_SECRET_FIELDS)}

    def _enable_eviction(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        payload = self._request(
            "POST", f"/redis/enable-eviction/{_seg(database_id)}", credentials
        )
        return {"database": scrub.drop(payload or {}, _DB_SECRET_FIELDS)}

    def _disable_eviction(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        payload = self._request(
            "POST", f"/redis/disable-eviction/{_seg(database_id)}", credentials
        )
        return {"database": scrub.drop(payload or {}, _DB_SECRET_FIELDS)}

    def _move_to_team(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        team_id = _required(params, "team_id")
        self._request(
            "POST",
            "/redis/move-to-team",
            credentials,
            json_body={"database_id": database_id, "team_id": team_id},
        )
        return {"moved": True, "database_id": database_id, "team_id": team_id}

    def _get_database_stats(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        payload = self._request(
            "GET",
            f"/redis/stats/{_seg(database_id)}",
            credentials,
            query=_pick(params, ("period",)),
        )
        return {"stats": payload or {}}

    def _enable_tls(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        payload = self._request(
            "POST", f"/redis/enable-tls/{_seg(database_id)}", credentials
        )
        return {"database": scrub.drop(payload or {}, _DB_SECRET_FIELDS)}

    def _enable_auto_upgrade(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        self._request(
            "POST", f"/redis/enable-autoupgrade/{_seg(database_id)}", credentials
        )
        return {"auto_upgrade": True, "database_id": database_id}

    def _disable_auto_upgrade(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        self._request(
            "POST", f"/redis/disable-autoupgrade/{_seg(database_id)}", credentials
        )
        return {"auto_upgrade": False, "database_id": database_id}

    def _change_database_plan(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        _required(params, "plan_name")
        body = _pick(params, ("plan_name", "auto_upgrade", "prod_pack_enabled"))
        body["database_id"] = database_id
        self._request(
            "POST",
            f"/redis/{_seg(database_id)}/change-plan",
            credentials,
            json_body=body,
        )
        return {
            "updated": True,
            "database_id": database_id,
            "plan_name": body["plan_name"],
        }

    def _update_database_budget(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        budget = _required(params, "budget")
        self._request(
            "PATCH",
            f"/redis/update-budget/{_seg(database_id)}",
            credentials,
            json_body={"budget": budget},
        )
        return {"updated": True, "database_id": database_id, "budget": budget}

    def _update_database_regions(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        read_regions = params.get("read_regions")
        if not isinstance(read_regions, list):
            raise ExecutionError(BAD_REQUEST, "read_regions must be a list")
        self._request(
            "POST",
            f"/redis/update-regions/{_seg(database_id)}",
            credentials,
            json_body={"read_regions": read_regions},
        )
        return {
            "updated": True,
            "database_id": database_id,
            "read_regions": read_regions,
        }

    def _get_database_traffic(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        payload = self._request(
            "GET",
            f"/redis/traffic/{_seg(database_id)}",
            credentials,
            query=_pick(params, ("period",)),
        )
        return {"traffic": payload or {}}

    def _get_database_insights(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        payload = self._request(
            "GET",
            f"/redis/insights/{_seg(database_id)}",
            credentials,
            query=_pick(params, ("period", "replica", "by")),
        )
        return {"insights": payload or {}}

    # ---- redis backups -----------------------------------------------------

    def _list_database_backups(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        payload = self._request(
            "GET", f"/redis/list-backup/{_seg(database_id)}", credentials
        )
        return {"backups": payload or []}

    def _create_database_backup(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        name = _required(params, "name")
        self._request(
            "POST",
            f"/redis/create-backup/{_seg(database_id)}",
            credentials,
            json_body={"name": name},
        )
        return {"created": True, "database_id": database_id, "name": name}

    def _delete_database_backup(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        backup_id = _required(params, "backup_id")
        self._request(
            "DELETE",
            f"/redis/delete-backup/{_seg(database_id)}/{_seg(backup_id)}",
            credentials,
        )
        return {"deleted": True, "database_id": database_id, "backup_id": backup_id}

    def _restore_database_backup(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        backup_id = _required(params, "backup_id")
        self._request(
            "POST",
            f"/redis/restore-backup/{_seg(database_id)}",
            credentials,
            json_body={"backup_id": backup_id},
        )
        return {
            "restored": True,
            "database_id": database_id,
            "backup_id": backup_id,
        }

    def _enable_daily_backup(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        self._request(
            "PATCH", f"/redis/enable-dailybackup/{_seg(database_id)}", credentials
        )
        return {"daily_backup": True, "database_id": database_id}

    def _disable_daily_backup(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        self._request(
            "PATCH", f"/redis/disable-dailybackup/{_seg(database_id)}", credentials
        )
        return {"daily_backup": False, "database_id": database_id}

    def _analyze_database_backup(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        backup_id = _required(params, "backup_id")
        payload = self._request(
            "POST",
            f"/redis/backup-analysis/{_seg(database_id)}/{_seg(backup_id)}",
            credentials,
        )
        return {"analysis": payload or {}}

    def _get_database_backup_analysis(self, params: dict, credentials: dict) -> dict:
        database_id = _required(params, "database_id")
        backup_id = _required(params, "backup_id")
        payload = self._request(
            "GET",
            f"/redis/backup-analysis/{_seg(database_id)}/{_seg(backup_id)}",
            credentials,
        )
        return {"analysis": payload or {}}

    # ---- qstash ------------------------------------------------------------

    def _list_qstash_users(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/qstash/users", credentials)
        items = payload or []
        return {
            "qstash_users": [scrub.drop(u, _QSTASH_SECRET_FIELDS) for u in items],
        }

    def _get_qstash_user(self, params: dict, credentials: dict) -> dict:
        qstash_id = _required(params, "qstash_id")
        payload = self._request("GET", f"/qstash/user/{_seg(qstash_id)}", credentials)
        return {"qstash_user": scrub.drop(payload or {}, _QSTASH_SECRET_FIELDS)}

    def _rotate_qstash_token(self, params: dict, credentials: dict) -> dict:
        qstash_id = _required(params, "qstash_id")
        payload = self._request(
            "POST", f"/qstash/rotate-token/{_seg(qstash_id)}", credentials
        )
        # Rotation returns the new QStash token; this is the one-shot reveal.
        return {"qstash_user": payload or {}}

    def _set_qstash_plan(self, params: dict, credentials: dict) -> dict:
        qstash_id = _required(params, "qstash_id")
        plan_name = _required(params, "plan_name")
        self._request(
            "POST",
            f"/qstash/set-plan/{_seg(qstash_id)}",
            credentials,
            json_body={"plan_name": plan_name},
        )
        return {"updated": True, "qstash_id": qstash_id, "plan_name": plan_name}

    def _get_qstash_stats(self, params: dict, credentials: dict) -> dict:
        qstash_id = _required(params, "qstash_id")
        payload = self._request(
            "GET",
            f"/qstash/stats/{_seg(qstash_id)}",
            credentials,
            query=_pick(params, ("period",)),
        )
        return {"stats": payload or {}}

    def _list_qstash_ipv4(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/qstash/ipv4", credentials)
        return {"addresses": payload or []}

    def _move_qstash_to_team(self, params: dict, credentials: dict) -> dict:
        qstash_id = _required(params, "qstash_id")
        team_id = _required(params, "team_id")
        self._request(
            "POST",
            "/qstash/move-to-team",
            credentials,
            json_body={"qstash_id": qstash_id, "target_team_id": team_id},
        )
        return {"moved": True, "qstash_id": qstash_id, "team_id": team_id}

    def _update_qstash_budget(self, params: dict, credentials: dict) -> dict:
        qstash_id = _required(params, "qstash_id")
        budget = _required(params, "budget")
        if not isinstance(budget, int) or not (budget == 0 or 20 <= budget <= 10000):
            raise ExecutionError(BAD_REQUEST, "budget must be 0 or 20 to 10000")
        self._request(
            "PATCH",
            f"/qstash/update-budget/{_seg(qstash_id)}",
            credentials,
            json_body={"budget": budget},
        )
        return {"updated": True, "qstash_id": qstash_id, "budget": budget}

    def _enable_qstash_prod_pack(self, params: dict, credentials: dict) -> dict:
        qstash_id = _required(params, "qstash_id")
        self._request("POST", f"/qstash/enable-prodpack/{_seg(qstash_id)}", credentials)
        return {"prod_pack_enabled": True, "qstash_id": qstash_id}

    def _disable_qstash_prod_pack(self, params: dict, credentials: dict) -> dict:
        qstash_id = _required(params, "qstash_id")
        self._request(
            "POST", f"/qstash/disable-prodpack/{_seg(qstash_id)}", credentials
        )
        return {"prod_pack_enabled": False, "qstash_id": qstash_id}

    # ---- vector ------------------------------------------------------------

    def _list_vector_indexes(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/vector/index", credentials)
        items = payload or []
        return {
            "indexes": [scrub.drop(i, _VECTOR_SECRET_FIELDS) for i in items],
        }

    def _get_vector_index(self, params: dict, credentials: dict) -> dict:
        index_id = _required(params, "index_id")
        payload = self._request("GET", f"/vector/index/{_seg(index_id)}", credentials)
        return {"index": scrub.drop(payload or {}, _VECTOR_SECRET_FIELDS)}

    def _create_vector_index(self, params: dict, credentials: dict) -> dict:
        for field in (
            "name",
            "region",
            "similarity_function",
            "dimension_count",
        ):
            _required(params, field)
        body = _pick(
            params,
            (
                "name",
                "region",
                "similarity_function",
                "dimension_count",
                "type",
                "embedding_model",
                "index_type",
                "sparse_embedding_model",
            ),
        )
        payload = self._request("POST", "/vector/index", credentials, json_body=body)
        # One-shot reveal of the index REST tokens.
        return {"index": payload or {}}

    def _delete_vector_index(self, params: dict, credentials: dict) -> dict:
        index_id = _required(params, "index_id")
        self._request("DELETE", f"/vector/index/{_seg(index_id)}", credentials)
        return {"deleted": True, "index_id": index_id}

    def _rename_vector_index(self, params: dict, credentials: dict) -> dict:
        index_id = _required(params, "index_id")
        name = _required(params, "name")
        self._request(
            "POST",
            f"/vector/index/{_seg(index_id)}/rename",
            credentials,
            json_body={"name": name},
        )
        return {"renamed": True, "index_id": index_id, "name": name}

    def _reset_vector_index_password(self, params: dict, credentials: dict) -> dict:
        index_id = _required(params, "index_id")
        self._request(
            "POST", f"/vector/index/{_seg(index_id)}/reset-password", credentials
        )
        return {"reset": True, "index_id": index_id}

    def _set_vector_index_plan(self, params: dict, credentials: dict) -> dict:
        index_id = _required(params, "index_id")
        target_plan = _required(params, "target_plan")
        self._request(
            "POST",
            f"/vector/index/{_seg(index_id)}/setplan",
            credentials,
            json_body={"target_plan": target_plan},
        )
        return {"updated": True, "index_id": index_id, "target_plan": target_plan}

    def _transfer_vector_index(self, params: dict, credentials: dict) -> dict:
        index_id = _required(params, "index_id")
        team_id = _required(params, "team_id")
        self._request(
            "POST",
            f"/vector/index/{_seg(index_id)}/transfer",
            credentials,
            json_body={"target_account": team_id},
        )
        return {"transferred": True, "index_id": index_id, "team_id": team_id}

    def _get_vector_stats(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/vector/index/stats", credentials)
        return {"stats": payload or {}}

    def _get_vector_index_stats(self, params: dict, credentials: dict) -> dict:
        index_id = _required(params, "index_id")
        payload = self._request(
            "GET",
            f"/vector/index/{_seg(index_id)}/stats",
            credentials,
            query=_pick(params, ("period",)),
        )
        return {"stats": payload or {}}

    # ---- search ------------------------------------------------------------

    def _list_search_indexes(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/search", credentials)
        items = payload or []
        return {
            "indexes": [scrub.drop(i, _SEARCH_SECRET_FIELDS) for i in items],
        }

    def _get_search_index(self, params: dict, credentials: dict) -> dict:
        index_id = _required(params, "index_id")
        payload = self._request("GET", f"/search/{_seg(index_id)}", credentials)
        return {"index": scrub.drop(payload or {}, _SEARCH_SECRET_FIELDS)}

    def _create_search_index(self, params: dict, credentials: dict) -> dict:
        for field in ("name", "region", "type"):
            _required(params, field)
        body = _pick(params, ("name", "region", "type"))
        payload = self._request("POST", "/search", credentials, json_body=body)
        # One-shot reveal of the index REST tokens.
        return {"index": payload or {}}

    def _delete_search_index(self, params: dict, credentials: dict) -> dict:
        index_id = _required(params, "index_id")
        self._request("DELETE", f"/search/{_seg(index_id)}", credentials)
        return {"deleted": True, "index_id": index_id}

    def _rename_search_index(self, params: dict, credentials: dict) -> dict:
        index_id = _required(params, "index_id")
        name = _required(params, "name")
        self._request(
            "POST",
            f"/search/{_seg(index_id)}/rename",
            credentials,
            json_body={"name": name},
        )
        return {"renamed": True, "index_id": index_id, "name": name}

    def _reset_search_index_password(self, params: dict, credentials: dict) -> dict:
        index_id = _required(params, "index_id")
        self._request("POST", f"/search/{_seg(index_id)}/reset-password", credentials)
        return {"reset": True, "index_id": index_id}

    def _transfer_search_index(self, params: dict, credentials: dict) -> dict:
        index_id = _required(params, "index_id")
        team_id = _required(params, "team_id")
        self._request(
            "POST",
            f"/search/{_seg(index_id)}/transfer",
            credentials,
            json_body={"target_account": team_id},
        )
        return {"transferred": True, "index_id": index_id, "team_id": team_id}

    def _get_search_stats(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/search/stats", credentials)
        return {"stats": payload or {}}

    def _get_search_index_stats(self, params: dict, credentials: dict) -> dict:
        index_id = _required(params, "index_id")
        payload = self._request(
            "GET",
            f"/search/{_seg(index_id)}/stats",
            credentials,
            query=_pick(params, ("period",)),
        )
        return {"stats": payload or {}}

    # ---- account & teams ---------------------------------------------------

    def _list_teams(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/teams", credentials)
        return {"teams": payload or []}

    def _create_team(self, params: dict, credentials: dict) -> dict:
        team_name = _required(params, "team_name")
        body = {"team_name": team_name, "copy_cc": bool(params.get("copy_cc"))}
        payload = self._request("POST", "/team", credentials, json_body=body)
        return {"team": payload or {}}

    def _delete_team(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        self._request("DELETE", f"/team/{_seg(team_id)}", credentials)
        return {"deleted": True, "team_id": team_id}

    def _list_team_members(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        payload = self._request("GET", f"/teams/{_seg(team_id)}", credentials)
        return {"members": payload or []}

    def _add_team_member(self, params: dict, credentials: dict) -> dict:
        for field in ("team_id", "member_email", "member_role"):
            _required(params, field)
        body = _pick(params, ("team_id", "member_email", "member_role"))
        payload = self._request("POST", "/teams/member", credentials, json_body=body)
        return {"member": payload or {}}

    def _remove_team_member(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        member_email = _required(params, "member_email")
        self._request(
            "DELETE",
            "/teams/member",
            credentials,
            json_body={"team_id": team_id, "member_email": member_email},
        )
        return {"removed": True, "team_id": team_id, "member_email": member_email}

    def _list_audit_logs(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/auditlogs", credentials)
        return {"audit_logs": payload or []}


# ---- module helpers --------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _pick(params: dict, keys: tuple[str, ...]) -> dict:
    return {k: params[k] for k in keys if k in params and params[k] is not None}


def _seg(value: Any) -> str:
    text = str(value)
    if text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text}")
    return quote(text, safe="")
