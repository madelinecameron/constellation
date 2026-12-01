"""YNAB (You Need A Budget) provider adapter — pure business logic.

Capability map:
    ynab.get_user             -> GET /user
    ynab.list_budgets         -> GET /plans
    ynab.get_budget           -> GET /plans/{id}
    ynab.get_budget_settings  -> GET /plans/{id}/settings
    ynab.list_accounts        -> GET /plans/{id}/accounts
    ynab.get_account          -> GET /plans/{id}/accounts/{account_id}
    ynab.create_account       -> POST /plans/{id}/accounts
    ynab.list_categories      -> GET /plans/{id}/categories
    ynab.get_category         -> GET /plans/{id}/categories/{category_id}
    ynab.create_category      -> POST /plans/{id}/categories
    ynab.update_category      -> PATCH /plans/{id}/categories/{category_id}
    ynab.get_month_category   -> GET /plans/{id}/months/{month}/categories/{category_id}
    ynab.update_month_category -> PATCH /plans/{id}/months/{month}/categories/{category_id}
    ynab.create_category_group -> POST /plans/{id}/category_groups
    ynab.update_category_group -> PATCH /plans/{id}/category_groups/{group_id}
    ynab.list_payees          -> GET /plans/{id}/payees
    ynab.get_payee            -> GET /plans/{id}/payees/{payee_id}
    ynab.create_payee         -> POST /plans/{id}/payees
    ynab.update_payee         -> PATCH /plans/{id}/payees/{payee_id}
    ynab.list_payee_locations -> GET /plans/{id}/payee_locations
                                 (or /payees/{payee_id}/payee_locations)
    ynab.get_payee_location   -> GET /plans/{id}/payee_locations/{location_id}
    ynab.list_months          -> GET /plans/{id}/months
    ynab.get_month            -> GET /plans/{id}/months/{month}
    ynab.list_money_movements -> GET /plans/{id}[/months/{month}]/money_movements
    ynab.list_money_movement_groups
                              -> GET /plans/{id}[/months/{month}]/money_movement_groups
    ynab.list_transactions    -> GET /plans/{id}/transactions (delta-aware via server_knowledge)
    ynab.get_transaction      -> GET /plans/{id}/transactions/{txn_id}
    ynab.create_transaction   -> POST /plans/{id}/transactions
    ynab.create_transactions  -> POST /plans/{id}/transactions (bulk)
    ynab.update_transactions  -> PATCH /plans/{id}/transactions
    ynab.import_transactions  -> POST /plans/{id}/transactions/import
    ynab.update_transaction   -> PUT /plans/{id}/transactions/{txn_id}
    ynab.delete_transaction   -> DELETE /plans/{id}/transactions/{txn_id}
    ynab.list_scheduled_transactions  -> GET /plans/{id}/scheduled_transactions
    ynab.get_scheduled_transaction    -> GET .../scheduled_transactions/{sched_id}
    ynab.create_scheduled_transaction -> POST /plans/{id}/scheduled_transactions
    ynab.update_scheduled_transaction -> PUT .../scheduled_transactions/{sched_id}
    ynab.delete_scheduled_transaction -> DELETE .../scheduled_transactions/{sched_id}

Notes:
    - YNAB amounts are in **milliunits** (×1000). $1.23 -> 1230. Adapter passes
      values through unchanged; callers should know.
    - Authorization: Bearer personal access token OR OAuth 2.0 access token —
      the credentials dict's ``access_token`` works for both.
    - Delta sync: pass the ``last_knowledge_of_server`` from the prior response
      back as the ``since`` param to fetch only changed records.
    - Rate limit: 200 req/hr. The shared HTTPClient retries on 429 + Retry-After.
    - Creates with no dedupe key (no import_id) are sent once, never retried,
      because YNAB may have committed a write that answered 5xx.
    - YNAB calls budgets "plans" in its API. Capability ids and the ``budget_id``
      param keep the budget naming; paths use the documented ``/plans`` prefix.
"""

import re
from typing import Any
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    OAuth2Token,
    probe_verify,
)

YNAB_BASE = "https://api.ynab.com/v1"

_MONTH_RE = re.compile(r"\d{4}-\d{2}-01")


class YNABAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=YNAB_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "ynab.get_user", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "ynab.get_user": self._get_user,
            "ynab.list_budgets": self._list_budgets,
            "ynab.get_budget": self._get_budget,
            "ynab.get_budget_settings": self._get_budget_settings,
            "ynab.list_accounts": self._list_accounts,
            "ynab.get_account": self._get_account,
            "ynab.create_account": self._create_account,
            "ynab.list_categories": self._list_categories,
            "ynab.get_category": self._get_category,
            "ynab.create_category": self._create_category,
            "ynab.update_category": self._update_category,
            "ynab.get_month_category": self._get_month_category,
            "ynab.update_month_category": self._update_month_category,
            "ynab.create_category_group": self._create_category_group,
            "ynab.update_category_group": self._update_category_group,
            "ynab.list_payees": self._list_payees,
            "ynab.get_payee": self._get_payee,
            "ynab.create_payee": self._create_payee,
            "ynab.update_payee": self._update_payee,
            "ynab.list_payee_locations": self._list_payee_locations,
            "ynab.get_payee_location": self._get_payee_location,
            "ynab.list_months": self._list_months,
            "ynab.get_month": self._get_month,
            "ynab.list_money_movements": self._list_money_movements,
            "ynab.list_money_movement_groups": self._list_money_movement_groups,
            "ynab.list_transactions": self._list_transactions,
            "ynab.get_transaction": self._get_transaction,
            "ynab.create_transaction": self._create_transaction,
            "ynab.create_transactions": self._create_transactions,
            "ynab.update_transactions": self._update_transactions,
            "ynab.import_transactions": self._import_transactions,
            "ynab.update_transaction": self._update_transaction,
            "ynab.delete_transaction": self._delete_transaction,
            "ynab.list_scheduled_transactions": self._list_scheduled_transactions,
            "ynab.get_scheduled_transaction": self._get_scheduled_transaction,
            "ynab.create_scheduled_transaction": self._create_scheduled_transaction,
            "ynab.update_scheduled_transaction": self._update_scheduled_transaction,
            "ynab.delete_scheduled_transaction": self._delete_scheduled_transaction,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(self, credentials: dict, retry: bool = True) -> tuple[HTTPClient, dict]:
        token = OAuth2Token(access_token=credentials.get("access_token", ""))
        if not token.access_token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        http = self._http_factory()
        if not retry:
            http.max_retries = 0
        return http, token.auth_header()

    def _get_data(self, path: str, credentials: dict, query=None) -> dict:
        http, auth = self._http(credentials)
        resp = http.get_json(path, params=query or {}, headers=auth)
        return resp.get("data") or {}

    def _send(
        self,
        method: str,
        path: str,
        body: dict | None,
        credentials: dict,
        retry: bool = True,
    ) -> dict:
        """Send a write. Pass retry=False when YNAB has no way to dedupe a repeat."""
        http, auth = self._http(credentials, retry=retry)
        if body is None:
            resp = http.request(method, path, headers=auth)
        else:
            resp = http.request(
                method,
                path,
                json=body,
                headers={**auth, "Content-Type": "application/json"},
            )
        return (resp.json() if resp.content else {}).get("data") or {}

    # -- User -----------------------------------------------------------------

    def _get_user(self, params: dict, credentials: dict) -> dict:
        data = self._get_data("/user", credentials)
        return {"user": {"id": (data.get("user") or {}).get("id")}}

    # -- Budgets / accounts / categories / payees -----------------------------

    def _list_budgets(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("include_accounts"):
            query["include_accounts"] = "true"
        data = self._get_data("/plans", credentials, query)
        default = data.get("default_plan")
        return {
            "budgets": [_strip_budget_summary(b) for b in data.get("plans") or []],
            "default_budget": _strip_budget_summary(default) if default else None,
        }

    def _get_budget_settings(self, params: dict, credentials: dict) -> dict:
        data = self._get_data(f"{_plan_path(params)}/settings", credentials)
        settings = data.get("settings") or {}
        return {
            "settings": {
                "date_format": settings.get("date_format"),
                "currency_format": settings.get("currency_format"),
            }
        }

    def _get_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(_required(params, "account_id"))
        data = self._get_data(
            f"{_plan_path(params)}/accounts/{account_id}", credentials
        )
        return {"account": _strip_account(data.get("account") or {})}

    def _create_account(self, params: dict, credentials: dict) -> dict:
        base = _plan_path(params)
        account = {
            "name": _required(params, "name"),
            "type": _required(params, "type"),
            "balance": _required_int(params, "balance"),
        }
        data = self._send(
            "POST", f"{base}/accounts", {"account": account}, credentials, retry=False
        )
        return {"account": _strip_account(data.get("account") or {})}

    def _get_budget(self, params: dict, credentials: dict) -> dict:
        data = self._get_data(_plan_path(params), credentials, _delta_query(params))
        return {
            "budget": data.get("plan"),
            "server_knowledge": data.get("server_knowledge"),
        }

    def _list_accounts(self, params: dict, credentials: dict) -> dict:
        data = self._get_data(
            f"{_plan_path(params)}/accounts", credentials, _delta_query(params)
        )
        return {
            "accounts": [_strip_account(a) for a in data.get("accounts") or []],
            "server_knowledge": data.get("server_knowledge"),
        }

    def _list_categories(self, params: dict, credentials: dict) -> dict:
        data = self._get_data(
            f"{_plan_path(params)}/categories", credentials, _delta_query(params)
        )
        groups = data.get("category_groups") or []
        return {
            "category_groups": [
                {
                    "id": g.get("id"),
                    "name": g.get("name"),
                    "hidden": g.get("hidden"),
                    "deleted": g.get("deleted"),
                    "categories": [
                        _strip_category(c) for c in g.get("categories") or []
                    ],
                }
                for g in groups
            ],
            "server_knowledge": data.get("server_knowledge"),
        }

    def _get_category(self, params: dict, credentials: dict) -> dict:
        category_id = _seg(_required(params, "category_id"))
        data = self._get_data(
            f"{_plan_path(params)}/categories/{category_id}", credentials
        )
        return {"category": _strip_category(data.get("category") or {})}

    def _create_category(self, params: dict, credentials: dict) -> dict:
        base = _plan_path(params)
        _required(params, "name")
        _required(params, "category_group_id")
        category = _category_payload(params)
        data = self._send(
            "POST",
            f"{base}/categories",
            {"category": category},
            credentials,
            retry=False,
        )
        return _category_result(data)

    def _update_category(self, params: dict, credentials: dict) -> dict:
        base = _plan_path(params)
        category_id = _seg(_required(params, "category_id"))
        category = _category_payload(params)
        if not category:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        data = self._send(
            "PATCH",
            f"{base}/categories/{category_id}",
            {"category": category},
            credentials,
        )
        return _category_result(data)

    def _get_month_category(self, params: dict, credentials: dict) -> dict:
        path = _month_category_path(params)
        data = self._get_data(path, credentials)
        return {"category": _strip_category(data.get("category") or {})}

    def _update_month_category(self, params: dict, credentials: dict) -> dict:
        path = _month_category_path(params)
        body = {"category": {"budgeted": _required_int(params, "budgeted")}}
        data = self._send("PATCH", path, body, credentials)
        return _category_result(data)

    def _create_category_group(self, params: dict, credentials: dict) -> dict:
        base = _plan_path(params)
        body = {"category_group": {"name": _required(params, "name")}}
        data = self._send(
            "POST", f"{base}/category_groups", body, credentials, retry=False
        )
        return _category_group_result(data)

    def _update_category_group(self, params: dict, credentials: dict) -> dict:
        base = _plan_path(params)
        group_id = _seg(_required(params, "category_group_id"))
        body = {"category_group": {"name": _required(params, "name")}}
        data = self._send(
            "PATCH", f"{base}/category_groups/{group_id}", body, credentials
        )
        return _category_group_result(data)

    def _list_payees(self, params: dict, credentials: dict) -> dict:
        data = self._get_data(
            f"{_plan_path(params)}/payees", credentials, _delta_query(params)
        )
        return {
            "payees": [_strip_payee(p) for p in data.get("payees") or []],
            "server_knowledge": data.get("server_knowledge"),
        }

    def _get_payee(self, params: dict, credentials: dict) -> dict:
        payee_id = _seg(_required(params, "payee_id"))
        data = self._get_data(f"{_plan_path(params)}/payees/{payee_id}", credentials)
        return {"payee": _strip_payee(data.get("payee") or {})}

    def _create_payee(self, params: dict, credentials: dict) -> dict:
        base = _plan_path(params)
        body = {"payee": {"name": _required(params, "name")}}
        data = self._send("POST", f"{base}/payees", body, credentials, retry=False)
        return _payee_result(data)

    def _update_payee(self, params: dict, credentials: dict) -> dict:
        base = _plan_path(params)
        payee_id = _seg(_required(params, "payee_id"))
        body = {"payee": {"name": _required(params, "name")}}
        data = self._send("PATCH", f"{base}/payees/{payee_id}", body, credentials)
        return _payee_result(data)

    def _list_payee_locations(self, params: dict, credentials: dict) -> dict:
        base = _plan_path(params)
        if params.get("payee_id"):
            path = f"{base}/payees/{_seg(params['payee_id'])}/payee_locations"
        else:
            path = f"{base}/payee_locations"
        data = self._get_data(path, credentials)
        return {
            "payee_locations": [
                _strip_payee_location(loc) for loc in data.get("payee_locations") or []
            ]
        }

    def _get_payee_location(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(_required(params, "payee_location_id"))
        data = self._get_data(
            f"{_plan_path(params)}/payee_locations/{location_id}", credentials
        )
        return {
            "payee_location": _strip_payee_location(data.get("payee_location") or {})
        }

    # -- Months / money movements ---------------------------------------------

    def _list_months(self, params: dict, credentials: dict) -> dict:
        data = self._get_data(
            f"{_plan_path(params)}/months", credentials, _delta_query(params)
        )
        return {
            "months": [_strip_month(m) for m in data.get("months") or []],
            "server_knowledge": data.get("server_knowledge"),
        }

    def _get_month(self, params: dict, credentials: dict) -> dict:
        data = self._get_data(
            f"{_plan_path(params)}/months/{_month(params)}", credentials
        )
        month = data.get("month") or {}
        return {
            "month": {
                **_strip_month(month),
                "categories": [
                    _strip_category(c) for c in month.get("categories") or []
                ],
            }
        }

    def _list_money_movements(self, params: dict, credentials: dict) -> dict:
        data = self._get_data(
            _optional_month_path(params, "money_movements"), credentials
        )
        return {
            "money_movements": [
                _strip_money_movement(m) for m in data.get("money_movements") or []
            ],
            "server_knowledge": data.get("server_knowledge"),
        }

    def _list_money_movement_groups(self, params: dict, credentials: dict) -> dict:
        data = self._get_data(
            _optional_month_path(params, "money_movement_groups"), credentials
        )
        return {
            "money_movement_groups": [
                {
                    "id": g.get("id"),
                    "group_created_at": g.get("group_created_at"),
                    "month": g.get("month"),
                    "note": g.get("note"),
                    "performed_by_user_id": g.get("performed_by_user_id"),
                }
                for g in data.get("money_movement_groups") or []
            ],
            "server_knowledge": data.get("server_knowledge"),
        }

    # -- Transactions ---------------------------------------------------------

    def _list_transactions(self, params: dict, credentials: dict) -> dict:
        base = _plan_path(params)
        query = _delta_query(params)
        if params.get("since_date"):
            query["since_date"] = params["since_date"]
        if params.get("until_date"):
            query["until_date"] = params["until_date"]
        if params.get("type"):
            query["type"] = params["type"]

        scoped = [f for f in ("account_id", "category_id", "payee_id") if params.get(f)]
        if params.get("month") and scoped:
            raise ExecutionError(
                BAD_REQUEST, f"month cannot be combined with {', '.join(scoped)}"
            )

        if params.get("month"):
            path = f"{base}/months/{_month(params)}/transactions"
        elif params.get("account_id"):
            path = f"{base}/accounts/{_seg(params['account_id'])}/transactions"
        elif params.get("category_id"):
            path = f"{base}/categories/{_seg(params['category_id'])}/transactions"
        elif params.get("payee_id"):
            path = f"{base}/payees/{_seg(params['payee_id'])}/transactions"
        else:
            path = f"{base}/transactions"

        data = self._get_data(path, credentials, query)
        return {
            "transactions": [
                _strip_transaction(t) for t in data.get("transactions") or []
            ],
            "server_knowledge": data.get("server_knowledge"),
        }

    def _get_transaction(self, params: dict, credentials: dict) -> dict:
        base = _plan_path(params)
        txn_id = _required(params, "transaction_id")
        data = self._get_data(f"{base}/transactions/{_seg(txn_id)}", credentials)
        return {"transaction": _strip_transaction(data.get("transaction") or {})}

    def _create_transaction(self, params: dict, credentials: dict) -> dict:
        base = _plan_path(params)
        txn = _build_txn_payload(params, require_full=True)
        data = self._send(
            "POST",
            f"{base}/transactions",
            {"transaction": txn},
            credentials,
            retry=bool(txn.get("import_id")),
        )
        return {
            "transaction": _strip_transaction(data.get("transaction") or {}),
            "duplicate_import_ids": data.get("duplicate_import_ids", []),
        }

    def _create_transactions(self, params: dict, credentials: dict) -> dict:
        base = _plan_path(params)
        items = _required_list(params, "transactions")
        txns = [_build_txn_payload(item, require_full=True) for item in items]
        data = self._send(
            "POST",
            f"{base}/transactions",
            {"transactions": txns},
            credentials,
            retry=all(t.get("import_id") for t in txns),
        )
        return _saved_transactions(data)

    def _update_transactions(self, params: dict, credentials: dict) -> dict:
        base = _plan_path(params)
        items = _required_list(params, "transactions")
        txns = [_bulk_update_item(item) for item in items]
        data = self._send(
            "PATCH", f"{base}/transactions", {"transactions": txns}, credentials
        )
        return _saved_transactions(data)

    def _import_transactions(self, params: dict, credentials: dict) -> dict:
        base = _plan_path(params)
        data = self._send("POST", f"{base}/transactions/import", None, credentials)
        return {"transaction_ids": data.get("transaction_ids") or []}

    def _update_transaction(self, params: dict, credentials: dict) -> dict:
        base = _plan_path(params)
        txn_id = _required(params, "transaction_id")
        txn = _build_txn_payload(params, require_full=False)
        if not txn:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        data = self._send(
            "PUT",
            f"{base}/transactions/{_seg(txn_id)}",
            {"transaction": txn},
            credentials,
        )
        return {"transaction": _strip_transaction(data.get("transaction") or {})}

    def _delete_transaction(self, params: dict, credentials: dict) -> dict:
        base = _plan_path(params)
        txn_id = _required(params, "transaction_id")
        self._send("DELETE", f"{base}/transactions/{_seg(txn_id)}", None, credentials)
        return {"deleted": True, "transaction_id": txn_id}

    # -- Scheduled transactions -----------------------------------------------

    def _list_scheduled_transactions(self, params: dict, credentials: dict) -> dict:
        data = self._get_data(
            f"{_plan_path(params)}/scheduled_transactions",
            credentials,
            _delta_query(params),
        )
        return {
            "scheduled_transactions": [
                _strip_scheduled(t) for t in data.get("scheduled_transactions") or []
            ],
            "server_knowledge": data.get("server_knowledge"),
        }

    def _get_scheduled_transaction(self, params: dict, credentials: dict) -> dict:
        data = self._get_data(_scheduled_path(params), credentials)
        return {
            "scheduled_transaction": _strip_scheduled(
                data.get("scheduled_transaction") or {}
            )
        }

    def _create_scheduled_transaction(self, params: dict, credentials: dict) -> dict:
        base = _plan_path(params)
        body = {"scheduled_transaction": _scheduled_payload(params)}
        data = self._send(
            "POST", f"{base}/scheduled_transactions", body, credentials, retry=False
        )
        return {
            "scheduled_transaction": _strip_scheduled(
                data.get("scheduled_transaction") or {}
            )
        }

    def _update_scheduled_transaction(self, params: dict, credentials: dict) -> dict:
        path = _scheduled_path(params)
        body = {"scheduled_transaction": _scheduled_payload(params)}
        data = self._send("PUT", path, body, credentials)
        return {
            "scheduled_transaction": _strip_scheduled(
                data.get("scheduled_transaction") or {}
            )
        }

    def _delete_scheduled_transaction(self, params: dict, credentials: dict) -> dict:
        path = _scheduled_path(params)
        self._send("DELETE", path, None, credentials)
        return {
            "deleted": True,
            "scheduled_transaction_id": params["scheduled_transaction_id"],
        }


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _required_int(params: dict, name: str) -> int:
    value = params.get(name)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer (milliunits)")
    return value


def _seg(value: Any) -> str:
    text = str(value)
    if text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text}")
    return quote(text, safe="")


def _plan_path(params: dict) -> str:
    return f"/plans/{_seg(_required(params, 'budget_id'))}"


def _delta_query(params: dict) -> dict:
    if params.get("last_knowledge_of_server"):
        return {"last_knowledge_of_server": str(params["last_knowledge_of_server"])}
    return {}


def _month(params: dict) -> str:
    month = str(_required(params, "month"))
    if month != "current" and not _MONTH_RE.fullmatch(month):
        raise ExecutionError(
            BAD_REQUEST, "month must be 'current' or a month start like 2026-04-01"
        )
    return _seg(month)


def _optional_month_path(params: dict, resource: str) -> str:
    base = _plan_path(params)
    if params.get("month"):
        return f"{base}/months/{_month(params)}/{resource}"
    return f"{base}/{resource}"


def _month_category_path(params: dict) -> str:
    base = _plan_path(params)
    category_id = _seg(_required(params, "category_id"))
    return f"{base}/months/{_month(params)}/categories/{category_id}"


def _category_payload(params: dict) -> dict:
    fields = (
        "name",
        "note",
        "category_group_id",
        "goal_target",
        "goal_target_date",
        "goal_needs_whole_amount",
        "goal_frequency",
    )
    body = {f: params[f] for f in fields if f in params}
    if params.get("remove_goal"):
        if "goal_target" in body:
            raise ExecutionError(
                BAD_REQUEST, "remove_goal cannot be combined with goal_target"
            )
        body["goal_target"] = None
    return body


def _category_result(data: dict) -> dict:
    return {
        "category": _strip_category(data.get("category") or {}),
        "server_knowledge": data.get("server_knowledge"),
    }


def _category_group_result(data: dict) -> dict:
    g = data.get("category_group") or {}
    return {
        "category_group": {
            "id": g.get("id"),
            "name": g.get("name"),
            "hidden": g.get("hidden"),
            "deleted": g.get("deleted"),
        },
        "server_knowledge": data.get("server_knowledge"),
    }


def _required_list(params: dict, name: str) -> list:
    value = params.get(name)
    if not isinstance(value, list) or not value:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty array")
    for item in value:
        if not isinstance(item, dict):
            raise ExecutionError(BAD_REQUEST, f"each entry in {name} must be an object")
    return value


def _subtransactions(value: Any) -> list:
    if not isinstance(value, list):
        raise ExecutionError(BAD_REQUEST, "subtransactions must be an array")
    fields = ("amount", "payee_id", "payee_name", "category_id", "memo")
    subs = []
    for sub in value:
        if not isinstance(sub, dict):
            raise ExecutionError(BAD_REQUEST, "each subtransaction must be an object")
        _required_int(sub, "amount")
        subs.append({f: sub[f] for f in fields if f in sub})
    return subs


def _bulk_update_item(item: dict) -> dict:
    has_id = bool(item.get("id"))
    has_import_id = bool(item.get("import_id"))
    if has_id == has_import_id:
        raise ExecutionError(
            BAD_REQUEST, "each transaction needs exactly one of id or import_id"
        )
    fields = {k: v for k, v in item.items() if k != "import_id"}
    body = _build_txn_payload(fields, require_full=False)
    if not body:
        raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
    if has_id:
        return {"id": item["id"], **body}
    return {"import_id": item["import_id"], **body}


def _saved_transactions(data: dict) -> dict:
    return {
        "transaction_ids": data.get("transaction_ids") or [],
        "transactions": [_strip_transaction(t) for t in data.get("transactions") or []],
        "duplicate_import_ids": data.get("duplicate_import_ids") or [],
        "server_knowledge": data.get("server_knowledge"),
    }


def _scheduled_path(params: dict) -> str:
    sched_id = _seg(_required(params, "scheduled_transaction_id"))
    return f"{_plan_path(params)}/scheduled_transactions/{sched_id}"


def _scheduled_payload(params: dict) -> dict:
    _required(params, "account_id")
    _required(params, "date")
    fields = (
        "account_id",
        "date",
        "amount",
        "payee_id",
        "payee_name",
        "category_id",
        "memo",
        "flag_color",
        "frequency",
    )
    return {f: params[f] for f in fields if f in params}


def _build_txn_payload(params: dict, *, require_full: bool) -> dict:
    body: dict = {}
    field_map = {
        "account_id": "account_id",
        "date": "date",
        "amount": "amount",  # milliunits (e.g. -12340 = -$12.34)
        "payee_id": "payee_id",
        "payee_name": "payee_name",
        "category_id": "category_id",
        "memo": "memo",
        "cleared": "cleared",  # "cleared" | "uncleared" | "reconciled"
        "approved": "approved",
        "flag_color": "flag_color",
    }
    for src, dst in field_map.items():
        if src in params:
            body[dst] = params[src]
    if "import_id" in params:
        if not require_full:
            raise ExecutionError(
                BAD_REQUEST, "import_id cannot be changed on an existing transaction"
            )
        body["import_id"] = params["import_id"]
    if "subtransactions" in params:
        body["subtransactions"] = _subtransactions(params["subtransactions"])

    if require_full:
        for required in ("account_id", "date", "amount"):
            if required not in body:
                raise ExecutionError(
                    BAD_REQUEST, f"missing required field for create: {required}"
                )
    return body


def _strip_budget_summary(b: dict) -> dict:
    summary = {
        "id": b.get("id"),
        "name": b.get("name"),
        "last_modified_at": b.get("last_modified_on"),
        "currency_format": (b.get("currency_format") or {}).get("iso_code"),
        "first_month": b.get("first_month"),
        "last_month": b.get("last_month"),
    }
    if "accounts" in b:
        summary["accounts"] = [_strip_account(a) for a in b.get("accounts") or []]
    return summary


def _strip_account(a: dict) -> dict:
    return {
        "id": a.get("id"),
        "name": a.get("name"),
        "type": a.get("type"),
        "on_budget": a.get("on_budget"),
        "closed": a.get("closed"),
        "balance": a.get("balance"),  # milliunits
        "cleared_balance": a.get("cleared_balance"),
        "uncleared_balance": a.get("uncleared_balance"),
        "transfer_payee_id": a.get("transfer_payee_id"),
        "note": a.get("note"),
        "direct_import_linked": a.get("direct_import_linked"),
        "direct_import_in_error": a.get("direct_import_in_error"),
        "last_reconciled_at": a.get("last_reconciled_at"),
        "deleted": a.get("deleted"),
    }


def _strip_category(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "category_group_id": c.get("category_group_id"),
        "category_group_name": c.get("category_group_name"),
        "name": c.get("name"),
        "hidden": c.get("hidden"),
        "note": c.get("note"),
        "budgeted": c.get("budgeted"),
        "activity": c.get("activity"),
        "balance": c.get("balance"),
        "goal_type": c.get("goal_type"),
        "goal_target": c.get("goal_target"),
        "goal_target_date": c.get("goal_target_date"),
        "goal_needs_whole_amount": c.get("goal_needs_whole_amount"),
        "goal_cadence": c.get("goal_cadence"),
        "goal_percentage_complete": c.get("goal_percentage_complete"),
        "goal_under_funded": c.get("goal_under_funded"),
        "deleted": c.get("deleted"),
    }


def _strip_month(m: dict) -> dict:
    return {
        "month": m.get("month"),
        "note": m.get("note"),
        "income": m.get("income"),
        "budgeted": m.get("budgeted"),
        "activity": m.get("activity"),
        "to_be_budgeted": m.get("to_be_budgeted"),
        "age_of_money": m.get("age_of_money"),
        "deleted": m.get("deleted"),
    }


def _strip_money_movement(m: dict) -> dict:
    return {
        "id": m.get("id"),
        "month": m.get("month"),
        "moved_at": m.get("moved_at"),
        "note": m.get("note"),
        "money_movement_group_id": m.get("money_movement_group_id"),
        "performed_by_user_id": m.get("performed_by_user_id"),
        "from_category_id": m.get("from_category_id"),
        "to_category_id": m.get("to_category_id"),
        "amount": m.get("amount"),
    }


def _strip_scheduled(t: dict) -> dict:
    return {
        "id": t.get("id"),
        "date_first": t.get("date_first"),
        "date_next": t.get("date_next"),
        "frequency": t.get("frequency"),
        "amount": t.get("amount"),
        "memo": t.get("memo"),
        "flag_color": t.get("flag_color"),
        "account_id": t.get("account_id"),
        "account_name": t.get("account_name"),
        "payee_id": t.get("payee_id"),
        "payee_name": t.get("payee_name"),
        "category_id": t.get("category_id"),
        "category_name": t.get("category_name"),
        "transfer_account_id": t.get("transfer_account_id"),
        "subtransactions": [
            {
                "id": sub.get("id"),
                "amount": sub.get("amount"),
                "memo": sub.get("memo"),
                "payee_id": sub.get("payee_id"),
                "category_id": sub.get("category_id"),
                "transfer_account_id": sub.get("transfer_account_id"),
                "deleted": sub.get("deleted"),
            }
            for sub in t.get("subtransactions") or []
        ],
        "deleted": t.get("deleted"),
    }


def _strip_payee(p: dict) -> dict:
    return {
        "id": p.get("id"),
        "name": p.get("name"),
        "transfer_account_id": p.get("transfer_account_id"),
        "deleted": p.get("deleted"),
    }


def _payee_result(data: dict) -> dict:
    return {
        "payee": _strip_payee(data.get("payee") or {}),
        "server_knowledge": data.get("server_knowledge"),
    }


def _strip_payee_location(loc: dict) -> dict:
    return {
        "id": loc.get("id"),
        "payee_id": loc.get("payee_id"),
        "latitude": loc.get("latitude"),
        "longitude": loc.get("longitude"),
        "deleted": loc.get("deleted"),
    }


def _strip_transaction(t: dict) -> dict:
    return {
        "id": t.get("id"),
        "date": t.get("date"),
        "amount": t.get("amount"),
        "memo": t.get("memo"),
        "cleared": t.get("cleared"),
        "approved": t.get("approved"),
        "flag_color": t.get("flag_color"),
        "account_id": t.get("account_id"),
        "account_name": t.get("account_name"),
        "payee_id": t.get("payee_id"),
        "payee_name": t.get("payee_name"),
        "category_id": t.get("category_id"),
        "category_name": t.get("category_name"),
        "transfer_account_id": t.get("transfer_account_id"),
        "transfer_transaction_id": t.get("transfer_transaction_id"),
        "import_id": t.get("import_id"),
        "matched_transaction_id": t.get("matched_transaction_id"),
        "type": t.get("type"),
        "parent_transaction_id": t.get("parent_transaction_id"),
        "subtransactions": [
            {
                "id": sub.get("id"),
                "amount": sub.get("amount"),
                "memo": sub.get("memo"),
                "payee_id": sub.get("payee_id"),
                "payee_name": sub.get("payee_name"),
                "category_id": sub.get("category_id"),
                "category_name": sub.get("category_name"),
                "transfer_account_id": sub.get("transfer_account_id"),
                "deleted": sub.get("deleted"),
            }
            for sub in t.get("subtransactions") or []
        ],
        "deleted": t.get("deleted"),
    }
