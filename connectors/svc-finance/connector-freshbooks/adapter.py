"""FreshBooks provider adapter — pure business logic.

Capability map (FreshBooks API):
    freshbooks.get_me              -> GET /auth/api/v1/users/me
    freshbooks.list_clients        -> GET /accounting/account/{id}/users/clients
    freshbooks.get_client          -> GET /accounting/account/{id}/users/clients/{client_id}
    freshbooks.create_client       -> POST /accounting/account/{id}/users/clients
    freshbooks.list_invoices       -> GET /accounting/account/{id}/invoices/invoices
    freshbooks.get_invoice         -> GET /accounting/account/{id}/invoices/invoices/{invoice_id}
    freshbooks.create_invoice      -> POST /accounting/account/{id}/invoices/invoices
    freshbooks.list_expenses       -> GET /accounting/account/{id}/expenses/expenses

    Accounting CRUD resources (``_ACCOUNTING``), business-scoped projects,
    services, time entries and team members, webhook callbacks, ledger
    accounts, manual journal entries and reports (``_REPORTS``) are dispatched
    from tables below.

Notes:
    - Auth: OAuth 2.0 Bearer token. Token endpoint:
      ``https://api.freshbooks.com/auth/oauth/token``.
    - Two identity systems: ``account_id`` (Accounting API) and
      ``business_id`` (Identity API). After OAuth, call ``get_me`` to discover
      both. This adapter assumes the caller has already done so and supplies
      ``account_id`` per request (or via credentials).
    - JSON responses wrap data in ``response.result``.
"""

import os
import re
from dataclasses import dataclass
from functools import partial
from typing import Any, Callable, Optional

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    OAuth2Client,
    from_credentials,
    probe_verify,
    scrub,
)

API_BASE = "https://api.freshbooks.com"
TOKEN_ENDPOINT = "https://api.freshbooks.com/auth/oauth/token"


class FreshBooksAdapter:
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        self.client_id = client_id or os.environ.get("FRESHBOOKS_CLIENT_ID")
        self.client_secret = client_secret or os.environ.get("FRESHBOOKS_CLIENT_SECRET")
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "freshbooks.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "freshbooks.get_me": self._get_me,
            "freshbooks.list_clients": self._list_clients,
            "freshbooks.get_client": self._get_client,
            "freshbooks.create_client": self._create_client,
            "freshbooks.list_invoices": self._list_invoices,
            "freshbooks.get_invoice": self._get_invoice,
            "freshbooks.create_invoice": self._create_invoice,
            "freshbooks.list_expenses": self._list_expenses,
            **self._table_handlers(),
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(
        self, params: dict, credentials: dict, *, require_account: bool = True
    ) -> tuple[HTTPClient, dict, str]:
        oauth = OAuth2Client(
            token=from_credentials(credentials),
            token_endpoint=TOKEN_ENDPOINT,
            client_id=self.client_id,
            client_secret=self.client_secret,
        )
        http = self._http_factory()
        headers = {
            **oauth.auth_header(),
            "Accept": "application/json",
            "Api-Version": "alpha",
        }
        account = ""
        if require_account:
            account = params.get("account_id") or credentials.get("account_id") or ""
            if not account:
                raise ExecutionError(
                    BAD_REQUEST,
                    "account_id required (call freshbooks.get_me to discover it)",
                )
            account = _segment(account, "account_id")
        return http, headers, account

    # -- Identity -------------------------------------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        http, headers, _ = self._http(params, credentials, require_account=False)
        resp = http.get_json("/auth/api/v1/users/me", headers=headers)
        result = resp.get("response") or {}
        # Identity API doesn't wrap result the same way; use top-level
        # `business_memberships` etc.
        memberships = (
            result.get("business_memberships") or resp.get("business_memberships") or []
        )
        return {
            "id": result.get("id") or resp.get("id"),
            "email": result.get("email") or resp.get("email"),
            "first_name": result.get("first_name") or resp.get("first_name"),
            "last_name": result.get("last_name") or resp.get("last_name"),
            "business_memberships": [
                {
                    "id": m.get("id"),
                    "role": m.get("role"),
                    "business_id": (m.get("business") or {}).get("id"),
                    "account_id": (m.get("business") or {}).get("account_id"),
                    "business_uuid": (m.get("business") or {}).get("business_uuid"),
                    "name": (m.get("business") or {}).get("name"),
                }
                for m in memberships
            ],
        }

    # -- Clients --------------------------------------------------------------

    def _list_clients(self, params: dict, credentials: dict) -> dict:
        http, headers, account = self._http(params, credentials)
        query: dict[str, str] = {
            "page": str(int(params.get("page", 1))),
            "per_page": str(_clamp(params.get("per_page", 50), 1, 100)),
        }
        if params.get("search"):
            query["search[email_like]"] = params["search"]
        resp = http.get_json(
            f"/accounting/account/{account}/users/clients",
            params=query,
            headers=headers,
        )
        result = (resp.get("response") or {}).get("result") or {}
        return {
            "clients": [_strip_client(c) for c in result.get("clients") or []],
            "page": result.get("page"),
            "pages": result.get("pages"),
            "total": result.get("total"),
        }

    def _get_client(self, params: dict, credentials: dict) -> dict:
        client_id = _segment(_required(params, "client_id"), "client_id")
        http, headers, account = self._http(params, credentials)
        resp = http.get_json(
            f"/accounting/account/{account}/users/clients/{client_id}",
            headers=headers,
        )
        result = (resp.get("response") or {}).get("result") or {}
        return {"client": _strip_client(result.get("client") or {})}

    def _create_client(self, params: dict, credentials: dict) -> dict:
        http, headers, account = self._http(params, credentials)
        body = {"client": _strip_keys_to_freshbooks_client(params)}
        if not body["client"]:
            raise ExecutionError(
                BAD_REQUEST, "create_client requires at least one field"
            )
        _no_retry(http)
        resp = http.post(
            f"/accounting/account/{account}/users/clients",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        result = (resp.get("response") or {}).get("result") or {}
        return {"client": _strip_client(result.get("client") or {})}

    # -- Invoices -------------------------------------------------------------

    def _list_invoices(self, params: dict, credentials: dict) -> dict:
        http, headers, account = self._http(params, credentials)
        query: dict[str, str] = {
            "page": str(int(params.get("page", 1))),
            "per_page": str(_clamp(params.get("per_page", 50), 1, 100)),
        }
        if params.get("status"):
            query["search[v3_status]"] = params["status"]
        if params.get("client_id"):
            query["search[customerid]"] = str(params["client_id"])
        _add_search(query, params, _INVOICE_FILTERS)
        resp = http.get_json(
            f"/accounting/account/{account}/invoices/invoices",
            params=query,
            headers=headers,
        )
        result = (resp.get("response") or {}).get("result") or {}
        return {
            "invoices": [_strip_invoice(i) for i in result.get("invoices") or []],
            "page": result.get("page"),
            "pages": result.get("pages"),
            "total": result.get("total"),
        }

    def _get_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _segment(_required(params, "invoice_id"), "invoice_id")
        http, headers, account = self._http(params, credentials)
        resp = http.get_json(
            f"/accounting/account/{account}/invoices/invoices/{invoice_id}",
            headers=headers,
        )
        result = (resp.get("response") or {}).get("result") or {}
        return {"invoice": _strip_invoice(result.get("invoice") or {})}

    def _create_invoice(self, params: dict, credentials: dict) -> dict:
        client_id = _required(params, "client_id")
        line_items = params.get("line_items") or []
        if not line_items:
            raise ExecutionError(BAD_REQUEST, "create_invoice requires line_items")
        http, headers, account = self._http(params, credentials)
        invoice = {
            "customerid": int(client_id) if str(client_id).isdigit() else client_id,
            "lines": [
                {
                    "name": li.get("name"),
                    "description": li.get("description"),
                    "qty": str(li.get("qty", 1)),
                    "unit_cost": {
                        "amount": str(li["unit_cost"]),
                        "code": li.get("currency", "USD"),
                    },
                    "type": li.get("type", "0"),
                }
                for li in line_items
            ],
        }
        if params.get("create_date"):
            invoice["create_date"] = params["create_date"]
        if params.get("due_offset_days") is not None:
            invoice["due_offset_days"] = params["due_offset_days"]
        if params.get("po_number"):
            invoice["po_number"] = params["po_number"]
        if params.get("currency_code"):
            invoice["currency_code"] = params["currency_code"]

        _no_retry(http)
        resp = http.post(
            f"/accounting/account/{account}/invoices/invoices",
            json={"invoice": invoice},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        result = (resp.get("response") or {}).get("result") or {}
        return {"invoice": _strip_invoice(result.get("invoice") or {})}

    # -- Expenses -------------------------------------------------------------

    def _list_expenses(self, params: dict, credentials: dict) -> dict:
        http, headers, account = self._http(params, credentials)
        query: dict[str, str] = {
            "page": str(int(params.get("page", 1))),
            "per_page": str(_clamp(params.get("per_page", 50), 1, 100)),
        }
        _add_search(query, params, _ACCOUNTING["expense"].filters)
        resp = http.get_json(
            f"/accounting/account/{account}/expenses/expenses",
            params=query,
            headers=headers,
        )
        result = (resp.get("response") or {}).get("result") or {}
        return {
            "expenses": [
                {
                    "id": e.get("id"),
                    "amount": (e.get("amount") or {}).get("amount"),
                    "currency_code": (e.get("amount") or {}).get("code"),
                    "date": e.get("date"),
                    "vendor": e.get("vendor"),
                    "categoryid": e.get("categoryid"),
                    "notes": e.get("notes"),
                    "status": e.get("status"),
                }
                for e in result.get("expenses") or []
            ],
            "page": result.get("page"),
            "pages": result.get("pages"),
            "total": result.get("total"),
        }

    # -- Table dispatch -------------------------------------------------------

    def _table_handlers(self) -> dict[str, Callable[[dict, dict], dict]]:
        handlers: dict[str, Callable[[dict, dict], dict]] = {}
        for res in _ACCOUNTING.values():
            for op, cap in res.ops.items():
                handlers[f"freshbooks.{cap}"] = partial(self._accounting_op, res, op)
        for cap, report in _REPORTS.items():
            handlers[cap] = partial(self._report, report)
        handlers.update(
            {
                "freshbooks.send_invoice": self._send_invoice,
                "freshbooks.mark_invoice_sent": self._mark_invoice_sent,
                "freshbooks.get_invoice_payment_options": self._get_payment_options,
                "freshbooks.add_invoice_payment_option": self._add_payment_option,
                "freshbooks.get_default_payment_options": self._default_payment_opts,
                "freshbooks.list_team_members": self._list_team_members,
                "freshbooks.get_team_member": self._get_team_member,
                "freshbooks.list_projects": self._list_projects,
                "freshbooks.get_project": self._get_project,
                "freshbooks.create_project": self._create_project,
                "freshbooks.update_project": self._update_project,
                "freshbooks.delete_project": self._delete_project,
                "freshbooks.list_services": self._list_services,
                "freshbooks.get_service": self._get_service,
                "freshbooks.create_service": self._create_service,
                "freshbooks.get_service_rate": self._get_service_rate,
                "freshbooks.create_service_rate": partial(self._set_rate, "post"),
                "freshbooks.update_service_rate": partial(self._set_rate, "put"),
                "freshbooks.list_time_entries": self._list_time_entries,
                "freshbooks.get_time_entry": self._get_time_entry,
                "freshbooks.create_time_entry": self._create_time_entry,
                "freshbooks.update_time_entry": self._update_time_entry,
                "freshbooks.delete_time_entry": self._delete_time_entry,
                "freshbooks.list_callbacks": self._list_callbacks,
                "freshbooks.get_callback": self._get_callback,
                "freshbooks.create_callback": self._create_callback,
                "freshbooks.verify_callback": self._verify_callback,
                "freshbooks.resend_callback_verification": self._resend_callback,
                "freshbooks.delete_callback": self._delete_callback,
                "freshbooks.get_ledger_account": self._get_ledger_account,
                "freshbooks.create_ledger_account": self._create_ledger_account,
                "freshbooks.list_journal_entries": self._list_journal_entries,
                "freshbooks.create_journal_entry": self._create_journal_entry,
                "freshbooks.update_journal_entry": self._update_journal_entry,
                "freshbooks.list_account_entry_details": self._account_entry_details,
            }
        )
        return handlers

    # -- Accounting CRUD resources --------------------------------------------

    def _accounting_op(
        self, res: "_Resource", op: str, params: dict, credentials: dict
    ) -> dict:
        http, headers, account = self._http(params, credentials)
        base = f"/accounting/account/{account}/{res.path}"
        write_headers = {**headers, "Content-Type": "application/json"}

        if op == "list":
            query = _page_query(params)
            _add_search(query, params, res.filters)
            result = _result(http.get_json(base, params=query, headers=headers))
            items = result.get(res.list_key or res.plural) or []
            return {
                res.plural: [res.shape(x) for x in items],
                "page": result.get("page"),
                "pages": result.get("pages"),
                "total": result.get("total"),
            }

        if op == "create":
            for name in res.required:
                _required(params, name)
            body = res.body(params)
            if not body:
                raise ExecutionError(BAD_REQUEST, f"{res.ops[op]} requires fields")
            _no_retry(http)
            resp = http.post(base, json={res.key: body}, headers=write_headers)
            return {res.key: res.shape(_result(resp.json()).get(res.key) or {})}

        item_id = _segment(_required(params, res.id_param), res.id_param)
        url = f"{base}/{item_id}"

        if op == "get":
            result = _result(http.get_json(url, headers=headers))
            return {res.key: res.shape(result.get(res.key) or {})}

        if op == "update":
            if params.get("vis_state") is not None:
                body = {"vis_state": int(params["vis_state"])}
            else:
                body = res.body(params)
            if not body:
                raise ExecutionError(BAD_REQUEST, f"{res.ops[op]} requires fields")
            resp = http.put(url, json={res.key: body}, headers=write_headers)
            return {res.key: res.shape(_result(resp.json()).get(res.key) or {})}

        if res.delete_verb == "delete":
            http.delete(url, headers=headers)
        else:
            http.put(url, json={res.key: {"vis_state": 1}}, headers=write_headers)
        return {"deleted": True, res.id_param: item_id}

    # -- Invoice actions ------------------------------------------------------

    def _invoice_action(
        self, params: dict, credentials: dict, body: dict, *, retry: bool = True
    ) -> dict:
        invoice_id = _segment(_required(params, "invoice_id"), "invoice_id")
        http, headers, account = self._http(params, credentials)
        if not retry:
            _no_retry(http)
        resp = http.put(
            f"/accounting/account/{account}/invoices/invoices/{invoice_id}",
            json={"invoice": body},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"invoice": _strip_invoice(_result(resp).get("invoice") or {})}

    def _send_invoice(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"action_email": True}
        if params.get("email_recipients"):
            body["email_recipients"] = list(params["email_recipients"])
        if params.get("email_include_pdf") is not None:
            body["email_include_pdf"] = bool(params["email_include_pdf"])
        custom = _pick(params, (("email_subject", "subject"), ("email_body", "body")))
        if custom:
            body["invoice_customized_email"] = custom
        return self._invoice_action(params, credentials, body, retry=False)

    def _mark_invoice_sent(self, params: dict, credentials: dict) -> dict:
        return self._invoice_action(params, credentials, {"action_mark_as_sent": True})

    # -- Online payments ------------------------------------------------------

    def _get_payment_options(self, params: dict, credentials: dict) -> dict:
        invoice_id = _segment(_required(params, "invoice_id"), "invoice_id")
        http, headers, account = self._http(params, credentials)
        resp = http.get_json(
            f"/payments/account/{account}/invoice/{invoice_id}/payment_options",
            headers=headers,
        )
        return {"payment_options": resp.get("payment_options")}

    def _add_payment_option(self, params: dict, credentials: dict) -> dict:
        invoice_id = _segment(_required(params, "invoice_id"), "invoice_id")
        gateway = _required(params, "gateway_name")
        http, headers, account = self._http(params, credentials)
        body: dict[str, Any] = {
            "gateway_name": gateway,
            "entity_id": invoice_id,
            "entity_type": "invoice",
        }
        for flag in _PAYMENT_OPTION_FLAGS:
            if params.get(flag) is not None:
                body[flag] = bool(params[flag])
        _no_retry(http)
        resp = http.post(
            f"/payments/account/{account}/invoice/{invoice_id}/payment_options",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"payment_options": resp.get("payment_options")}

    def _default_payment_opts(self, params: dict, credentials: dict) -> dict:
        http, headers, account = self._http(params, credentials)
        resp = http.get_json(
            f"/payments/account/{account}/payment_options",
            params={"entity_type": "invoice"},
            headers=headers,
        )
        return {"payment_options": resp.get("payment_options")}

    # -- Team members ---------------------------------------------------------

    def _list_team_members(self, params: dict, credentials: dict) -> dict:
        http, headers, _ = self._http(params, credentials, require_account=False)
        business = _business(params, credentials, "business_id")
        query = _page_query(params)
        if params.get("active") is not None:
            query["active"] = _query_value(params["active"])
        resp = http.get_json(
            f"/auth/api/v1/businesses/{business}/team_members",
            params=query,
            headers=headers,
        )
        meta = resp.get("meta") or {}
        return {
            "team_members": resp.get("response") or [],
            "page": meta.get("page"),
            "per_page": meta.get("per_page"),
            "total": meta.get("total"),
        }

    def _get_team_member(self, params: dict, credentials: dict) -> dict:
        member = _segment(_required(params, "team_member_id"), "team_member_id")
        http, headers, _ = self._http(params, credentials, require_account=False)
        business = _business(params, credentials, "business_id")
        resp = http.get_json(
            f"/auth/api/v1/businesses/{business}/team_members/{member}",
            headers=headers,
        )
        return {"team_member": resp.get("response")}

    # -- Projects -------------------------------------------------------------

    def _projects(self, params: dict, credentials: dict) -> tuple:
        http, headers, _ = self._http(params, credentials, require_account=False)
        business = _business(params, credentials, "business_id")
        return http, headers, f"/projects/business/{business}"

    def _list_projects(self, params: dict, credentials: dict) -> dict:
        http, headers, base = self._projects(params, credentials)
        query = _page_query(params)
        _add_plain(query, params, ("active", "complete", "updated_since", "sort"))
        resp = http.get_json(f"{base}/projects", params=query, headers=headers)
        return {"projects": resp.get("projects") or [], **_meta(resp)}

    def _get_project(self, params: dict, credentials: dict) -> dict:
        project_id = _segment(_required(params, "project_id"), "project_id")
        http, headers, base = self._projects(params, credentials)
        resp = http.get_json(f"{base}/project/{project_id}", headers=headers)
        return {"project": resp.get("project")}

    def _create_project(self, params: dict, credentials: dict) -> dict:
        _required(params, "title")
        http, headers, base = self._projects(params, credentials)
        _no_retry(http)
        resp = http.post(
            f"{base}/project",
            json={"project": _build(params, _PROJECT_FIELDS)},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"project": resp.get("project")}

    def _update_project(self, params: dict, credentials: dict) -> dict:
        project_id = _segment(_required(params, "project_id"), "project_id")
        body = _build(params, _PROJECT_FIELDS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_project requires fields")
        http, headers, base = self._projects(params, credentials)
        resp = http.put(
            f"{base}/project/{project_id}",
            json={"project": body},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"project": resp.get("project")}

    def _delete_project(self, params: dict, credentials: dict) -> dict:
        project_id = _segment(_required(params, "project_id"), "project_id")
        http, headers, base = self._projects(params, credentials)
        http.delete(f"{base}/project/{project_id}", headers=headers)
        return {"deleted": True, "project_id": project_id}

    # -- Services -------------------------------------------------------------

    def _services(self, params: dict, credentials: dict) -> tuple:
        http, headers, _ = self._http(params, credentials, require_account=False)
        business = _business(params, credentials, "business_id")
        return http, headers, f"/comments/business/{business}"

    def _list_services(self, params: dict, credentials: dict) -> dict:
        http, headers, base = self._services(params, credentials)
        resp = http.get_json(
            f"{base}/services", params=_page_query(params), headers=headers
        )
        return {"services": resp.get("services") or [], **_meta(resp)}

    def _get_service(self, params: dict, credentials: dict) -> dict:
        service_id = _segment(_required(params, "service_id"), "service_id")
        http, headers, base = self._services(params, credentials)
        resp = http.get_json(f"{base}/service/{service_id}", headers=headers)
        return {"service": resp.get("service")}

    def _create_service(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name")}
        if params.get("billable") is not None:
            body["billable"] = bool(params["billable"])
        http, headers, base = self._services(params, credentials)
        _no_retry(http)
        resp = http.post(
            f"{base}/service",
            json={"service": body},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"service": resp.get("service")}

    def _get_service_rate(self, params: dict, credentials: dict) -> dict:
        service_id = _segment(_required(params, "service_id"), "service_id")
        http, headers, base = self._services(params, credentials)
        resp = http.get_json(f"{base}/service/{service_id}/rate", headers=headers)
        return {"service_rate": resp.get("service_rate")}

    def _set_rate(self, method: str, params: dict, credentials: dict) -> dict:
        service_id = _segment(_required(params, "service_id"), "service_id")
        rate = _decimal(_required(params, "rate"))
        http, headers, base = self._services(params, credentials)
        _no_retry(http)
        resp = http.request(
            method.upper(),
            f"{base}/service/{service_id}/rate",
            json={"service_rate": {"rate": rate}},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"service_rate": resp.get("service_rate")}

    # -- Time entries ---------------------------------------------------------

    def _time(self, params: dict, credentials: dict) -> tuple:
        http, headers, _ = self._http(params, credentials, require_account=False)
        business = _business(params, credentials, "business_id")
        return http, headers, f"/timetracking/business/{business}/time_entries"

    def _list_time_entries(self, params: dict, credentials: dict) -> dict:
        http, headers, base = self._time(params, credentials)
        query = _page_query(params)
        _add_plain(
            query,
            params,
            (
                "started_from",
                "started_to",
                "client_id",
                "identity_id",
                "billable",
                "billed",
                "team",
                "updated_since",
                "include_unlogged",
                "include_deleted",
            ),
        )
        resp = http.get_json(base, params=query, headers=headers)
        return {"time_entries": resp.get("time_entries") or [], **_meta(resp)}

    def _get_time_entry(self, params: dict, credentials: dict) -> dict:
        entry_id = _segment(_required(params, "time_entry_id"), "time_entry_id")
        http, headers, base = self._time(params, credentials)
        resp = http.get_json(f"{base}/{entry_id}", headers=headers)
        return {"time_entry": resp.get("time_entry")}

    def _create_time_entry(self, params: dict, credentials: dict) -> dict:
        _required(params, "duration")
        _required(params, "started_at")
        body = {"is_logged": True, **_build(params, _TIME_ENTRY_FIELDS)}
        http, headers, base = self._time(params, credentials)
        _no_retry(http)
        resp = http.post(
            base,
            json={"time_entry": body},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"time_entry": resp.get("time_entry")}

    def _update_time_entry(self, params: dict, credentials: dict) -> dict:
        entry_id = _segment(_required(params, "time_entry_id"), "time_entry_id")
        body = _build(params, _TIME_ENTRY_FIELDS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_time_entry requires fields")
        http, headers, base = self._time(params, credentials)
        resp = http.put(
            f"{base}/{entry_id}",
            json={"time_entry": body},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"time_entry": resp.get("time_entry")}

    def _delete_time_entry(self, params: dict, credentials: dict) -> dict:
        entry_id = _segment(_required(params, "time_entry_id"), "time_entry_id")
        http, headers, base = self._time(params, credentials)
        http.delete(f"{base}/{entry_id}", headers=headers)
        return {"deleted": True, "time_entry_id": entry_id}

    # -- Webhook callbacks ----------------------------------------------------

    def _callbacks(self, params: dict, credentials: dict) -> tuple:
        http, headers, account = self._http(params, credentials)
        return http, headers, f"/events/account/{account}/events/callbacks"

    def _list_callbacks(self, params: dict, credentials: dict) -> dict:
        http, headers, base = self._callbacks(params, credentials)
        result = _result(
            http.get_json(base, params=_page_query(params), headers=headers)
        )
        return {
            "callbacks": result.get("callbacks") or [],
            "page": result.get("page"),
            "pages": result.get("pages"),
            "total": result.get("total"),
        }

    def _get_callback(self, params: dict, credentials: dict) -> dict:
        callback_id = _segment(_required(params, "callback_id"), "callback_id")
        http, headers, base = self._callbacks(params, credentials)
        result = _result(http.get_json(f"{base}/{callback_id}", headers=headers))
        return {"callback": result.get("callback")}

    def _create_callback(self, params: dict, credentials: dict) -> dict:
        body = {"event": _required(params, "event"), "uri": _required(params, "uri")}
        http, headers, base = self._callbacks(params, credentials)
        _no_retry(http)
        resp = http.post(
            base,
            json={"callback": body},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"callback": _result(resp).get("callback")}

    def _put_callback(
        self, params: dict, credentials: dict, body: dict, *, retry: bool = True
    ) -> dict:
        callback_id = _segment(_required(params, "callback_id"), "callback_id")
        http, headers, base = self._callbacks(params, credentials)
        if not retry:
            _no_retry(http)
        resp = http.put(
            f"{base}/{callback_id}",
            json={"callback": body},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"callback": _result(resp).get("callback")}

    def _verify_callback(self, params: dict, credentials: dict) -> dict:
        body = {"verifier": _required(params, "verifier")}
        return self._put_callback(params, credentials, body)

    def _resend_callback(self, params: dict, credentials: dict) -> dict:
        return self._put_callback(params, credentials, {"resend": True}, retry=False)

    def _delete_callback(self, params: dict, credentials: dict) -> dict:
        callback_id = _segment(_required(params, "callback_id"), "callback_id")
        http, headers, base = self._callbacks(params, credentials)
        http.delete(f"{base}/{callback_id}", headers=headers)
        return {"deleted": True, "callback_id": callback_id}

    # -- Ledger accounts and journal entries ----------------------------------

    def _ledger(self, params: dict, credentials: dict) -> tuple:
        http, headers, _ = self._http(params, credentials, require_account=False)
        business = _business(params, credentials, "business_uuid")
        return http, headers, f"/accounting/businesses/{business}"

    def _get_ledger_account(self, params: dict, credentials: dict) -> dict:
        account_uuid = _segment(_required(params, "account_uuid"), "account_uuid")
        http, headers, base = self._ledger(params, credentials)
        resp = http.get_json(
            f"{base}/ledger_accounts/accounts/{account_uuid}", headers=headers
        )
        return {"ledger_account": resp.get("data")}

    def _create_ledger_account(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        _required(params, "type")
        body = _build(params, _LEDGER_ACCOUNT_FIELDS)
        http, headers, base = self._ledger(params, credentials)
        _no_retry(http)
        resp = http.post(
            f"{base}/ledger_accounts/accounts",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"ledger_account": resp.get("data", resp)}

    def _list_journal_entries(self, params: dict, credentials: dict) -> dict:
        http, headers, base = self._ledger(params, credentials)
        query = {
            "page_number": str(int(params.get("page", 1))),
            "page_size": str(_clamp(params.get("per_page", 50), 1, 100)),
        }
        resp = http.get_json(
            f"{base}/journal_entries",
            params=query,
            headers={**headers, **_JOURNAL_HEADERS},
        )
        page = resp.get("page") or {}
        return {
            "journal_entries": resp.get("manualJournalEntries") or [],
            "page": page.get("number"),
            "pages": page.get("pages"),
            "total": page.get("total"),
        }

    def _create_journal_entry(self, params: dict, credentials: dict) -> dict:
        _required(params, "date")
        if not params.get("details"):
            raise ExecutionError(BAD_REQUEST, "create_journal_entry requires details")
        http, headers, base = self._ledger(params, credentials)
        _no_retry(http)
        resp = http.post(
            f"{base}/journal_entries",
            json={"manualJournalEntry": _journal_entry(params)},
            headers={
                **headers,
                **_JOURNAL_HEADERS,
                "Content-Type": "application/json",
            },
        ).json()
        return {"journal_entry": resp.get("manualJournalEntry", resp)}

    def _update_journal_entry(self, params: dict, credentials: dict) -> dict:
        entry_id = _segment(_required(params, "journal_entry_id"), "journal_entry_id")
        body = _journal_entry(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_journal_entry requires fields")
        http, headers, base = self._ledger(params, credentials)
        resp = http.put(
            f"{base}/journal_entries/{entry_id}",
            json={"manualJournalEntry": {"id": entry_id, **body}},
            headers={**headers, **_JOURNAL_HEADERS, "Content-Type": "application/json"},
        ).json()
        return {"journal_entry": resp.get("manualJournalEntry", resp)}

    def _account_entry_details(self, params: dict, credentials: dict) -> dict:
        account_uuid = _segment(_required(params, "account_uuid"), "account_uuid")
        http, headers, base = self._ledger(params, credentials)
        query = {**_page_query(params), "use_ledger_entries": "true"}
        _add_plain(
            query,
            params,
            ("start_date", "end_date", "currency_code", "include_children"),
        )
        result = _result(
            http.get_json(
                f"{base}/reports/account_entry_details/{account_uuid}",
                params=query,
                headers=headers,
            )
        )
        return {
            "account_entry_details": result.get("account_entry_details") or [],
            "page": result.get("page"),
            "pages": result.get("pages"),
            "total": result.get("total"),
        }

    # -- Reports --------------------------------------------------------------

    def _report(self, report: "_Report", params: dict, credentials: dict) -> dict:
        if report.business:
            http, headers, _ = self._http(params, credentials, require_account=False)
            business = _business(params, credentials, "business_uuid")
            path = f"/accounting/businesses/{business}/reports/{report.path}"
        else:
            http, headers, account = self._http(params, credentials)
            path = f"/accounting/account/{account}/reports/accounting/{report.path}"
        query: dict[str, Any] = {}
        if report.ledger:
            query["use_ledger_entries"] = "true"
        for param, key in report.params:
            value = params.get(param)
            if value in (None, ""):
                continue
            if isinstance(value, list):
                query[f"{key}[]"] = [str(v) for v in value]
            else:
                query[key] = _query_value(value)
        result = _result(http.get_json(path, params=query, headers=headers))
        # download_token: bearer credential for the report's file export
        return {report.key: scrub.drop(result.get(report.key), ["download_token"])}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _no_retry(http: HTTPClient) -> None:
    # FreshBooks has no idempotency key, so a retried create or email can duplicate it.
    http.max_retries = 0


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _strip_keys_to_freshbooks_client(params: dict) -> dict:
    out = {}
    for src, dst in (
        ("first_name", "fname"),
        ("last_name", "lname"),
        ("organization", "organization"),
        ("email", "email"),
        ("notes", "note"),
        ("currency_code", "currency_code"),
        ("language", "language"),
        ("home_phone", "home_phone"),
        ("mobile_phone", "mob_phone"),
        ("business_phone", "bus_phone"),
        ("street", "p_street"),
        ("street2", "p_street2"),
        ("city", "p_city"),
        ("province", "p_province"),
        ("postal_code", "p_code"),
        ("country", "p_country"),
        ("vat_name", "vat_name"),
        ("vat_number", "vat_number"),
    ):
        if src in params:
            out[dst] = params[src]
    if "contacts" in params:
        out["contacts"] = [
            _pick(
                c,
                (
                    ("email", "email"),
                    ("first_name", "fname"),
                    ("last_name", "lname"),
                    ("phone", "phone1"),
                ),
            )
            for c in params["contacts"] or []
        ]
    return out


def _strip_client(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "first_name": c.get("fname"),
        "last_name": c.get("lname"),
        "organization": c.get("organization"),
        "email": c.get("email"),
        "currency_code": c.get("currency_code"),
        "vis_state": c.get("vis_state"),
        "updated_at": c.get("updated"),
    }


def _strip_invoice(i: dict) -> dict:
    amount = i.get("amount") or {}
    return {
        "id": i.get("id"),
        "invoice_number": i.get("invoice_number"),
        "v3_status": i.get("v3_status"),
        "customer_id": i.get("customerid"),
        "amount": amount.get("amount"),
        "currency_code": amount.get("code") or i.get("currency_code"),
        "create_date": i.get("create_date"),
        "due_date": i.get("due_date"),
        "paid": (i.get("paid") or {}).get("amount"),
        "outstanding": (i.get("outstanding") or {}).get("amount"),
        "lines": [
            {
                "name": line.get("name"),
                "description": line.get("description"),
                "qty": line.get("qty"),
                "unit_cost": (line.get("unit_cost") or {}).get("amount"),
            }
            for line in i.get("lines") or []
        ],
    }


_SEGMENT_RE = re.compile(r"[A-Za-z0-9_.-]{1,64}")
_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_JOURNAL_HEADERS = {"x-api-version": "2023-09-25"}
_JOURNAL_SIDES = {"debit": "TYPE_DEBIT", "credit": "TYPE_CREDIT"}
_INVOICE_FILTERS = (
    ("invoice_number", "invoice_number_like"),
    ("currency_code", "currency_code"),
    ("date_min", "date_min"),
    ("date_max", "date_max"),
    ("updated_min", "updated_min"),
    ("updated_max", "updated_max"),
)
_PAYMENT_OPTION_FLAGS = (
    "has_credit_card",
    "has_ach_transfer",
    "has_bacs_debit",
    "has_sepa_debit",
    "has_paypal_smart_checkout",
    "allow_partial_payments",
)


def _segment(value: Any, name: str) -> str:
    text = str(value)
    if not _SEGMENT_RE.fullmatch(text) or text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid {name}")
    return text


def _business(params: dict, credentials: dict, key: str) -> str:
    value = params.get(key) or credentials.get(key)
    if not value:
        raise ExecutionError(
            BAD_REQUEST, f"{key} required (call freshbooks.get_me to discover it)"
        )
    return _segment(value, key)


def _result(resp: Any) -> dict:
    return ((resp or {}).get("response") or {}).get("result") or {}


def _meta(resp: dict) -> dict:
    meta = resp.get("meta") or {}
    return {
        "page": meta.get("page"),
        "pages": meta.get("pages"),
        "total": meta.get("total"),
    }


def _page_query(params: dict) -> dict[str, Any]:
    return {
        "page": str(int(params.get("page", 1))),
        "per_page": str(_clamp(params.get("per_page", 50), 1, 100)),
    }


def _query_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _add_search(query: dict, params: dict, filters: tuple) -> None:
    for param, key in filters:
        if params.get(param) not in (None, ""):
            query[f"search[{key}]"] = _query_value(params[param])


def _add_plain(query: dict, params: dict, names: tuple) -> None:
    for name in names:
        if params.get(name) not in (None, ""):
            query[name] = _query_value(params[name])


def _pick(source: dict, pairs: tuple) -> dict:
    return {dst: source[src] for src, dst in pairs if source.get(src) is not None}


def _same(value: Any, _params: dict) -> Any:
    return value


def _id(value: Any, _params: dict) -> Any:
    return int(value) if str(value).isdigit() else value


def _decimal(value: Any, _params: Optional[dict] = None) -> str:
    return str(value)


def _flag(value: Any, _params: dict) -> bool:
    return bool(value)


def _money(value: Any, params: dict) -> dict:
    money = {"amount": str(value)}
    if params.get("currency_code"):
        money["code"] = params["currency_code"]
    return money


def _lines(items: list, params: dict) -> list:
    out = []
    for li in items or []:
        line: dict[str, Any] = {
            "qty": str(li.get("qty", 1)),
            "unit_cost": _money(
                _required(li, "unit_cost"),
                {"currency_code": li.get("currency") or params.get("currency_code")},
            ),
            "type": str(li.get("type", "0")),
            **_pick(
                li,
                (
                    ("name", "name"),
                    ("description", "description"),
                    ("tax_name1", "taxName1"),
                    ("tax_name2", "taxName2"),
                ),
            ),
        }
        for src, dst in (("tax_amount1", "taxAmount1"), ("tax_amount2", "taxAmount2")):
            if li.get(src) is not None:
                line[dst] = str(li[src])
        out.append(line)
    return out


def _bill_lines(items: list, params: dict) -> list:
    out = []
    for li in items or []:
        line: dict[str, Any] = {
            "categoryid": _id(_required(li, "category_id"), params),
            "quantity": li.get("quantity", 1),
            "unit_cost": _money(_required(li, "unit_cost"), params),
            **_pick(
                li,
                (
                    ("description", "description"),
                    ("tax_name1", "tax_name1"),
                    ("tax_percent1", "tax_percent1"),
                    ("tax_name2", "tax_name2"),
                    ("tax_percent2", "tax_percent2"),
                ),
            ),
        }
        out.append(line)
    return out


def _income_taxes(taxes: list, _params: dict) -> list:
    return [{"name": t.get("name"), "amount": str(t.get("amount"))} for t in taxes]


def _build(params: dict, fields: tuple) -> dict:
    return {
        target: conv(params[param], params)
        for param, target, conv in fields
        if params.get(param) is not None
    }


def _fields(fields: tuple) -> Callable[[dict], dict]:
    return lambda params: _build(params, fields)


def _raw(item: dict) -> dict:
    return item


def _journal_entry(params: dict) -> dict:
    out: dict[str, Any] = _pick(
        params,
        (
            ("name", "name"),
            ("entry_number", "journalEntryNumber"),
            ("description", "description"),
        ),
    )
    if params.get("date"):
        match = _DATE_RE.match(str(params["date"]))
        if not match:
            raise ExecutionError(BAD_REQUEST, "date must be YYYY-MM-DD")
        year, month, day = (int(g) for g in match.groups())
        out["userEnteredDate"] = {"year": year, "month": month, "day": day}
    if params.get("details"):
        out["details"] = [_journal_line(d, params) for d in params["details"]]
    return out


def _journal_line(line: dict, params: dict) -> dict:
    side = _JOURNAL_SIDES.get(_required(line, "side"))
    if not side:
        raise ExecutionError(BAD_REQUEST, "side must be debit or credit")
    return {
        "accountId": _required(line, "account_uuid"),
        "amount": {
            "amount": str(_required(line, "amount")),
            "code": line.get("currency_code") or params.get("currency_code") or "USD",
        },
        "type": side,
    }


@dataclass(frozen=True)
class _Resource:
    path: str
    key: str
    plural: str
    id_param: str
    ops: dict
    body: Callable[[dict], dict] = lambda params: {}
    shape: Callable[[dict], dict] = _raw
    filters: tuple = ()
    required: tuple = ()
    delete_verb: str = "put"
    list_key: str = ""


_DOCUMENT_FIELDS = (
    ("create_date", "create_date", _same),
    ("currency_code", "currency_code", _same),
    ("po_number", "po_number", _same),
    ("notes", "notes", _same),
    ("terms", "terms", _same),
    ("language", "language", _same),
    ("discount_value", "discount_value", _decimal),
    ("line_items", "lines", _lines),
)

_INVOICE_FIELDS = (
    ("client_id", "customerid", _id),
    ("invoice_number", "invoice_number", _same),
    ("due_offset_days", "due_offset_days", _same),
    *_DOCUMENT_FIELDS,
)

_ESTIMATE_FIELDS = (
    ("client_id", "customerid", _id),
    ("estimate_number", "estimate_number", _same),
    *_DOCUMENT_FIELDS,
)

_CREDIT_NOTE_FIELDS = (
    ("client_id", "clientid", _id),
    ("credit_number", "credit_number", _same),
    ("credit_type", "credit_type", _same),
    *_DOCUMENT_FIELDS,
)

_INVOICE_PROFILE_FIELDS = (
    ("client_id", "customerid", _id),
    ("frequency", "frequency", _same),
    ("number_recurring", "numberRecurring", _same),
    ("send_email", "send_email", _flag),
    ("disable", "disable", _flag),
    ("due_offset_days", "due_offset_days", _same),
    ("include_unbilled_time", "include_unbilled_time", _flag),
    *_DOCUMENT_FIELDS,
)

_EXPENSE_FIELDS = (
    ("amount", "amount", _money),
    ("category_id", "categoryid", _id),
    ("staff_id", "staffid", _id),
    ("date", "date", _same),
    ("vendor", "vendor", _same),
    ("notes", "notes", _same),
    ("client_id", "clientid", _id),
    ("project_id", "projectid", _id),
    ("markup_percent", "markup_percent", _decimal),
    ("tax_name1", "taxName1", _same),
    ("tax_amount1", "taxAmount1", _money),
    ("tax_name2", "taxName2", _same),
    ("tax_amount2", "taxAmount2", _money),
)

_PAYMENT_FIELDS = (
    ("invoice_id", "invoiceid", _id),
    ("amount", "amount", _money),
    ("date", "date", _same),
    ("type", "type", _same),
    ("note", "note", _same),
    ("send_client_notification", "send_client_notification", _flag),
)

_OTHER_INCOME_FIELDS = (
    ("amount", "amount", _money),
    ("category_name", "category_name", _same),
    ("date", "date", _same),
    ("payment_type", "payment_type", _same),
    ("source", "source", _same),
    ("note", "note", _same),
    ("taxes", "taxes", _income_taxes),
)

_TAX_FIELDS = (
    ("name", "name", _same),
    ("number", "number", _same),
    ("amount", "amount", _decimal),
    ("compound", "compound", _flag),
)

_ITEM_FIELDS = (
    ("name", "name", _same),
    ("description", "description", _same),
    ("qty", "qty", _decimal),
    ("unit_cost", "unit_cost", _money),
    ("inventory", "inventory", _decimal),
    ("tax1", "tax1", _id),
    ("tax2", "tax2", _id),
    ("sku", "sku", _same),
)

_TASK_FIELDS = (
    ("name", "name", _same),
    ("description", "description", _same),
    ("rate", "rate", _money),
    ("billable", "billable", _flag),
    ("tax1", "tax1", _id),
    ("tax2", "tax2", _id),
)

_BILL_FIELDS = (
    ("vendor_id", "vendorid", _id),
    ("issue_date", "issue_date", _same),
    ("due_offset_days", "due_offset_days", _same),
    ("currency_code", "currency_code", _same),
    ("language", "language", _same),
    ("bill_number", "bill_number", _same),
    ("line_items", "lines", _bill_lines),
)

_BILL_VENDOR_FIELDS = tuple(
    (name, name, _same)
    for name in (
        "vendor_name",
        "primary_contact_first_name",
        "primary_contact_last_name",
        "primary_contact_email",
        "phone",
        "website",
        "account_number",
        "street",
        "street2",
        "city",
        "province",
        "postal_code",
        "country",
        "currency_code",
        "language",
        "note",
        "is_1099",
    )
)

_BILL_PAYMENT_FIELDS = (
    ("bill_id", "billid", _id),
    ("amount", "amount", _money),
    ("paid_date", "paid_date", _same),
    ("payment_type", "payment_type", _same),
    ("note", "note", _same),
)

_PROJECT_FIELDS = (
    ("title", "title", _same),
    ("description", "description", _same),
    ("due_date", "due_date", _same),
    ("client_id", "client_id", _id),
    ("internal", "internal", _flag),
    ("budget", "budget", _same),
    ("fixed_price", "fixed_price", _decimal),
    ("rate", "rate", _decimal),
    ("billing_method", "billing_method", _same),
    ("project_type", "project_type", _same),
)

_TIME_ENTRY_FIELDS = (
    ("duration", "duration", _same),
    ("started_at", "started_at", _same),
    ("is_logged", "is_logged", _flag),
    ("client_id", "client_id", _id),
    ("project_id", "project_id", _id),
    ("service_id", "service_id", _id),
    ("note", "note", _same),
    ("billable", "billable", _flag),
    ("billed", "billed", _flag),
    ("internal", "internal", _flag),
    ("identity_id", "identity_id", _id),
)

_LEDGER_ACCOUNT_FIELDS = (
    ("name", "name", _same),
    ("number", "number", _same),
    ("type", "type", _same),
    ("sub_type", "sub_type", _same),
    ("parent_account_uuid", "parent_account", _same),
    ("description", "description", _same),
    ("state", "state", _same),
)


def _crud(singular: str, plural: str) -> dict:
    return {
        "list": f"list_{plural}",
        "get": f"get_{singular}",
        "create": f"create_{singular}",
        "update": f"update_{singular}",
        "delete": f"delete_{singular}",
    }


_ACCOUNTING: dict[str, _Resource] = {
    "client": _Resource(
        path="users/clients",
        key="client",
        plural="clients",
        id_param="client_id",
        ops={"update": "update_client", "delete": "delete_client"},
        body=_strip_keys_to_freshbooks_client,
        shape=_strip_client,
    ),
    "invoice": _Resource(
        path="invoices/invoices",
        key="invoice",
        plural="invoices",
        id_param="invoice_id",
        ops={"update": "update_invoice", "delete": "delete_invoice"},
        body=_fields(_INVOICE_FIELDS),
        shape=_strip_invoice,
    ),
    "invoice_profile": _Resource(
        path="invoice_profiles/invoice_profiles",
        key="invoice_profile",
        plural="invoice_profiles",
        id_param="invoice_profile_id",
        ops=_crud("invoice_profile", "invoice_profiles"),
        body=_fields(_INVOICE_PROFILE_FIELDS),
        filters=(("client_id", "clientid"), ("currency_code", "currency_code")),
        required=("client_id", "frequency", "line_items"),
    ),
    "estimate": _Resource(
        path="estimates/estimates",
        key="estimate",
        plural="estimates",
        id_param="estimate_id",
        ops=_crud("estimate", "estimates"),
        body=_fields(_ESTIMATE_FIELDS),
        filters=(
            ("client_id", "clientid"),
            ("estimate_number", "estimate_number_like"),
            ("date_min", "date_min"),
            ("date_max", "date_max"),
        ),
        required=("client_id", "line_items"),
    ),
    "credit_note": _Resource(
        path="credit_notes/credit_notes",
        key="credit_note",
        plural="credit_notes",
        id_param="credit_note_id",
        ops=_crud("credit_note", "credit_notes"),
        body=_fields(_CREDIT_NOTE_FIELDS),
        required=("client_id", "line_items"),
    ),
    "payment": _Resource(
        path="payments/payments",
        key="payment",
        plural="payments",
        id_param="payment_id",
        ops=_crud("payment", "payments"),
        body=_fields(_PAYMENT_FIELDS),
        filters=(
            ("invoice_id", "invoiceid"),
            ("client_id", "clientid"),
            ("date_min", "date_min"),
            ("date_max", "date_max"),
        ),
        required=("invoice_id", "amount", "date", "type"),
    ),
    "other_income": _Resource(
        path="other_incomes/other_incomes",
        key="other_income",
        plural="other_incomes",
        id_param="income_id",
        ops={
            "list": "list_other_income",
            "get": "get_other_income",
            "create": "create_other_income",
            "update": "update_other_income",
            "delete": "delete_other_income",
        },
        body=_fields(_OTHER_INCOME_FIELDS),
        filters=(("category_name", "category_name"),),
        required=("amount", "category_name", "date"),
        delete_verb="delete",
        list_key="other_income",
    ),
    "tax": _Resource(
        path="taxes/taxes",
        key="tax",
        plural="taxes",
        id_param="tax_id",
        ops=_crud("tax", "taxes"),
        body=_fields(_TAX_FIELDS),
        filters=(("name", "name"),),
        required=("name",),
        delete_verb="delete",
    ),
    "item": _Resource(
        path="items/items",
        key="item",
        plural="items",
        id_param="item_id",
        ops=_crud("item", "items"),
        body=_fields(_ITEM_FIELDS),
        filters=(("sku", "sku"), ("description", "description")),
        required=("name",),
    ),
    "task": _Resource(
        path="projects/tasks",
        key="task",
        plural="tasks",
        id_param="task_id",
        ops=_crud("task", "tasks"),
        body=_fields(_TASK_FIELDS),
        filters=(("billable", "billable"),),
        required=("name",),
    ),
    "expense": _Resource(
        path="expenses/expenses",
        key="expense",
        plural="expenses",
        id_param="expense_id",
        ops={
            "get": "get_expense",
            "create": "create_expense",
            "update": "update_expense",
            "delete": "delete_expense",
        },
        body=_fields(_EXPENSE_FIELDS),
        filters=(
            ("category_id", "categoryid"),
            ("client_id", "clientid"),
            ("project_id", "projectid"),
            ("vendor", "vendor"),
            ("date_min", "date_min"),
            ("date_max", "date_max"),
            ("updated_min", "updated_min"),
            ("updated_max", "updated_max"),
        ),
        required=("amount", "category_id", "date"),
    ),
    "expense_category": _Resource(
        path="expenses/categories",
        key="category",
        plural="categories",
        id_param="category_id",
        ops={"list": "list_expense_categories", "get": "get_expense_category"},
        filters=(("name", "name"), ("parent_id", "parentid")),
    ),
    "bill": _Resource(
        path="bills/bills",
        key="bill",
        plural="bills",
        id_param="bill_id",
        ops=_crud("bill", "bills"),
        body=_fields(_BILL_FIELDS),
        filters=(("vendor_id", "vendorid"), ("currency_code", "currency_code")),
        required=("vendor_id", "issue_date", "line_items"),
    ),
    "bill_vendor": _Resource(
        path="bill_vendors/bill_vendors",
        key="bill_vendor",
        plural="bill_vendors",
        id_param="vendor_id",
        ops=_crud("bill_vendor", "bill_vendors"),
        body=_fields(_BILL_VENDOR_FIELDS),
        required=("vendor_name",),
    ),
    "bill_payment": _Resource(
        path="bill_payments/bill_payments",
        key="bill_payment",
        plural="bill_payments",
        id_param="bill_payment_id",
        ops=_crud("bill_payment", "bill_payments"),
        body=_fields(_BILL_PAYMENT_FIELDS),
        required=("bill_id", "amount", "paid_date", "payment_type"),
    ),
    "gateway": _Resource(
        path="systems/gateways",
        key="gateway",
        plural="gateways",
        id_param="gateway_id",
        ops={"list": "list_gateways", "delete": "delete_gateway"},
        delete_verb="delete",
    ),
}


@dataclass(frozen=True)
class _Report:
    key: str
    path: str
    business: bool
    ledger: bool = False
    params: tuple = ()


_RANGE = (
    ("start_date", "start_date"),
    ("end_date", "end_date"),
    ("currency_code", "currency_code"),
)

_REPORTS: dict[str, _Report] = {
    "freshbooks.report_profit_and_loss": _Report(
        "profit_and_loss",
        "profit_and_loss",
        business=True,
        ledger=True,
        params=(*_RANGE, ("cash_based", "cash_based"), ("resolution", "resolution")),
    ),
    "freshbooks.report_balance_sheet": _Report(
        "balance_sheet",
        "balance_sheet",
        business=True,
        ledger=True,
        params=(
            ("as_of_date", "date1"),
            ("compare_date", "date2"),
            ("currency_code", "currency_code"),
            ("cash_based", "cash_based"),
        ),
    ),
    "freshbooks.report_cash_flow": _Report(
        "cash_flow", "cash_flow", business=True, params=_RANGE
    ),
    "freshbooks.report_general_ledger": _Report(
        "general_ledger",
        "general_ledger",
        business=True,
        params=(*_RANGE, ("ledger_account_id", "accountid")),
    ),
    "freshbooks.report_trial_balance": _Report(
        "trial_balance", "trial_balance", business=True, ledger=True, params=_RANGE
    ),
    "freshbooks.report_chart_of_accounts": _Report(
        "journal_entry_accounts",
        "chart_of_accounts",
        business=True,
        ledger=True,
        params=(
            *_RANGE,
            ("account_type", "account_type"),
            ("state", "state"),
            ("sort", "sort"),
        ),
    ),
    "freshbooks.report_expense_details": _Report(
        "expense_details",
        "expense_details",
        business=True,
        params=(
            *_RANGE,
            ("group_by", "group_by"),
            ("exclude_personal", "exclude_personal"),
            ("include_project", "include_project"),
            ("client_id", "client_id"),
        ),
    ),
    "freshbooks.report_manual_journal_entries": _Report(
        "manual_journal_entry_report",
        "manual_journal_entry_report",
        business=True,
        params=_RANGE,
    ),
    "freshbooks.report_invoice_details": _Report(
        "invoice_details",
        "invoice_details",
        business=False,
        params=(
            *_RANGE,
            ("client_ids", "clientids"),
            ("status_ids", "statusids"),
            ("date_type", "date_type"),
        ),
    ),
    "freshbooks.report_payments_collected": _Report(
        "payments_collected",
        "payments_collected",
        business=False,
        params=(
            *_RANGE,
            ("client_ids", "clientids"),
            ("payment_methods", "payment_methods"),
        ),
    ),
    "freshbooks.report_tax_summary": _Report(
        "taxsummary",
        "taxsummary",
        business=False,
        params=(*_RANGE, ("cash_based", "cash_based")),
    ),
    "freshbooks.report_accounts_aging": _Report(
        "accounts_aging", "accounts_aging", business=False, params=_RANGE
    ),
}
