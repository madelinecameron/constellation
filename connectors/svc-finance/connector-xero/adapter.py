"""Xero provider adapter — pure business logic.

Capability map (Xero Accounting API):
    xero.list_tenants            -> GET https://api.xero.com/connections (lists allowed tenants)
    xero.list_contacts           -> GET /api.xro/2.0/Contacts
    xero.get_contact             -> GET /api.xro/2.0/Contacts/{id}
    xero.create_contact          -> POST /api.xro/2.0/Contacts
    xero.list_invoices           -> GET /api.xro/2.0/Invoices
    xero.get_invoice             -> GET /api.xro/2.0/Invoices/{id}
    xero.create_invoice          -> POST /api.xro/2.0/Invoices
    xero.list_accounts           -> GET /api.xro/2.0/Accounts
    xero.list_bank_transactions  -> GET /api.xro/2.0/BankTransactions

Notes:
    - Auth: OAuth 2.0 with PKCE; ``Authorization: Bearer <access_token>``.
    - Multi-tenant: each request requires the ``Xero-tenant-id`` header. Pass
      ``tenant_id`` in params or via ``credentials``.
    - Page numbers (1-based) for paginated reads; default page size = 100.
    - Every other resource (credit notes, payments, manual journals, settings,
      reports, ...) goes through the table-driven ``_Resource`` helpers below.
      Responses are converted to snake_case and each item gains an ``id``.
    - History and notes, conversion balances (``/Setup``) and the Assets,
      Projects, Files and Payroll (AU ``/payroll.xro/1.0``, UK and NZ
      ``/payroll.xro/2.0``) APIs share the same token and tenant header.
      The API families are table-driven through ``ROUTES``.
    - Path segments built from params are percent-escaped by ``_seg``.
    - Money movers (payments, batch payments, bank transactions, bank
      transfers, allocations, posting an AU pay run) always send an
      ``Idempotency-Key`` header, generating a UUID4 when the caller omits
      one. Other writes forward a caller-supplied key.
"""

import os
import re
import uuid
from dataclasses import dataclass
from functools import partial
from typing import Any, Callable, Optional
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    OAuth2Client,
    from_credentials,
    probe_verify,
)

API_BASE = "https://api.xero.com"
TOKEN_ENDPOINT = "https://identity.xero.com/connect/token"
ACCOUNTING = "/api.xro/2.0"
ASSETS_API = "/assets.xro/1.0"
PROJECTS_API = "/projects.xro/2.0"
FILES_API = "/files.xro/1.0"
IDEMPOTENCY_KEY_MAX = 128


class XeroAdapter:
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        self.client_id = client_id or os.environ.get("XERO_CLIENT_ID")
        self.client_secret = client_secret or os.environ.get("XERO_CLIENT_SECRET")
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "xero.list_tenants", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "xero.list_tenants": self._list_tenants,
            "xero.list_contacts": self._list_contacts,
            "xero.get_contact": self._get_contact,
            "xero.create_contact": self._create_contact,
            "xero.list_invoices": self._list_invoices,
            "xero.get_invoice": self._get_invoice,
            "xero.create_invoice": self._create_invoice,
            "xero.list_accounts": self._list_accounts,
            "xero.list_bank_transactions": self._list_bank_transactions,
            **self._extended_handlers(),
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(
        self,
        params: dict,
        credentials: dict,
        *,
        require_tenant: bool = True,
        idempotent: bool = False,
    ) -> tuple[HTTPClient, dict]:
        oauth = OAuth2Client(
            token=from_credentials(credentials),
            token_endpoint=TOKEN_ENDPOINT,
            client_id=self.client_id,
            client_secret=self.client_secret,
        )
        http = self._http_factory()
        headers = {**oauth.auth_header(), "Accept": "application/json"}
        if require_tenant:
            tenant = params.get("tenant_id") or credentials.get("tenant_id")
            if not tenant:
                raise ExecutionError(
                    BAD_REQUEST,
                    "tenant_id required (call xero.list_tenants once to discover)",
                )
            headers["Xero-tenant-id"] = tenant
        if idempotent or params.get("idempotency_key") is not None:
            headers["Idempotency-Key"] = _idempotency_key(params)
        return http, headers

    # -- Tenant discovery ----------------------------------------------------

    def _list_tenants(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials, require_tenant=False)
        connections = http.get_json("/connections", headers=headers)
        return {
            "tenants": [
                {
                    "id": c.get("id"),
                    "tenant_id": c.get("tenantId"),
                    "tenant_name": c.get("tenantName"),
                    "tenant_type": c.get("tenantType"),
                    "created_at": c.get("createdDateUtc"),
                    "updated_at": c.get("updatedDateUtc"),
                }
                for c in connections
            ]
        }

    # -- Contacts -------------------------------------------------------------

    def _list_contacts(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query: dict[str, str] = {"page": _int_param(params, "page", 1)}
        if params.get("where"):
            query["where"] = params["where"]
        if params.get("order"):
            query["order"] = params["order"]
        if params.get("include_archived"):
            query["includeArchived"] = "true"
        query.update(_query(params, _SEARCH_QUERY))
        if params.get("if_modified_since"):
            headers = {**headers, "If-Modified-Since": params["if_modified_since"]}
        resp = http.get_json("/api.xro/2.0/Contacts", params=query, headers=headers)
        return {
            "contacts": [_strip_contact(c) for c in resp.get("Contacts") or []],
            "page": query.get("page"),
        }

    def _get_contact(self, params: dict, credentials: dict) -> dict:
        contact_id = _required(params, "contact_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/api.xro/2.0/Contacts/{_seg(contact_id)}", headers=headers
        )
        contacts = resp.get("Contacts") or []
        if not contacts:
            return {"contact": None}
        return {"contact": _strip_contact(contacts[0])}

    def _create_contact(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        http, headers = self._http(params, credentials)
        body: dict = {"Name": name}
        if params.get("email"):
            body["EmailAddress"] = params["email"]
        if params.get("first_name"):
            body["FirstName"] = params["first_name"]
        if params.get("last_name"):
            body["LastName"] = params["last_name"]
        if params.get("contact_status"):
            body["ContactStatus"] = params["contact_status"]
        # Xero accepts a single contact OR { Contacts: [...] } for batch.
        resp = http.post(
            "/api.xro/2.0/Contacts",
            json={"Contacts": [body]},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        contacts = resp.get("Contacts") or []
        return {"contact": _strip_contact(contacts[0]) if contacts else None}

    # -- Invoices -------------------------------------------------------------

    def _list_invoices(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query: dict[str, str] = {"page": _int_param(params, "page", 1)}
        if params.get("where"):
            query["where"] = params["where"]
        if params.get("status"):
            # Status filter is a where clause; convert for convenience.
            existing_where = query.get("where", "")
            piece = f'Status=="{params["status"]}"'
            query["where"] = f"{existing_where} && {piece}" if existing_where else piece
        if params.get("order"):
            query["order"] = params["order"]
        query.update(_query(params, _SEARCH_QUERY))
        resp = http.get_json("/api.xro/2.0/Invoices", params=query, headers=headers)
        return {
            "invoices": [_strip_invoice(i) for i in resp.get("Invoices") or []],
            "page": query.get("page"),
        }

    def _get_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _required(params, "invoice_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/api.xro/2.0/Invoices/{_seg(invoice_id)}", headers=headers
        )
        invoices = resp.get("Invoices") or []
        return {"invoice": _strip_invoice(invoices[0]) if invoices else None}

    def _create_invoice(self, params: dict, credentials: dict) -> dict:
        contact_id = _required(params, "contact_id")
        line_items = params.get("line_items") or []
        if not line_items:
            raise ExecutionError(BAD_REQUEST, "create_invoice requires line_items")
        invoice_type = params.get("type", "ACCREC")  # ACCREC = sales / ACCPAY = bills
        body = {
            "Type": invoice_type,
            "Contact": {"ContactID": contact_id},
            "LineItems": [
                {
                    "Description": li.get("description"),
                    "Quantity": li.get("quantity", 1),
                    "UnitAmount": float(li["unit_amount"]),
                    "AccountCode": li.get("account_code"),
                    "TaxType": li.get("tax_type"),
                    "ItemCode": li.get("item_code"),
                }
                for li in line_items
            ],
        }
        if params.get("date"):
            body["Date"] = params["date"]
        if params.get("due_date"):
            body["DueDate"] = params["due_date"]
        if params.get("reference"):
            body["Reference"] = params["reference"]
        if params.get("status"):
            body["Status"] = params["status"]

        http, headers = self._http(params, credentials)
        resp = http.post(
            "/api.xro/2.0/Invoices",
            json={"Invoices": [body]},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        invoices = resp.get("Invoices") or []
        return {"invoice": _strip_invoice(invoices[0]) if invoices else None}

    # -- Accounts -------------------------------------------------------------

    def _list_accounts(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query: dict[str, str] = {}
        if params.get("where"):
            query["where"] = params["where"]
        resp = http.get_json("/api.xro/2.0/Accounts", params=query, headers=headers)
        return {
            "accounts": [
                {
                    "id": a.get("AccountID"),
                    "code": a.get("Code"),
                    "name": a.get("Name"),
                    "type": a.get("Type"),
                    "status": a.get("Status"),
                    "tax_type": a.get("TaxType"),
                    "description": a.get("Description"),
                    "class": a.get("Class"),
                }
                for a in resp.get("Accounts") or []
            ]
        }

    # -- Bank transactions ---------------------------------------------------

    def _list_bank_transactions(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query: dict[str, str] = {"page": _int_param(params, "page", 1)}
        if params.get("where"):
            query["where"] = params["where"]
        resp = http.get_json(
            "/api.xro/2.0/BankTransactions", params=query, headers=headers
        )
        return {
            "transactions": [
                {
                    "id": t.get("BankTransactionID"),
                    "type": t.get("Type"),
                    "date": t.get("Date"),
                    "reference": t.get("Reference"),
                    "total": t.get("Total"),
                    "currency_code": t.get("CurrencyCode"),
                    "status": t.get("Status"),
                    "bank_account_id": (t.get("BankAccount") or {}).get("AccountID"),
                    "contact_id": (t.get("Contact") or {}).get("ContactID"),
                }
                for t in resp.get("BankTransactions") or []
            ],
            "page": query.get("page"),
        }

    # -- Table-driven resources ----------------------------------------------

    def _extended_handlers(self) -> dict[str, Callable[[dict, dict], dict]]:
        p = partial
        handlers = {
            "xero.disconnect_tenant": self._disconnect_tenant,
            "xero.list_organisations": p(self._list, ORGANISATIONS),
            "xero.list_organisation_actions": p(self._list, ORGANISATION_ACTIONS),
            "xero.get_organisation_cis_settings": p(
                self._sub_get, ORGANISATIONS, "CISSettings", "cis_settings"
            ),
            "xero.get_invoice_reminder_settings": p(self._list, INVOICE_REMINDERS),
            "xero.get_account": p(self._get, ACCOUNTS),
            "xero.create_account": p(self._create, ACCOUNTS, ACCOUNT_BODY),
            "xero.update_account": p(self._update, ACCOUNTS, ACCOUNT_BODY),
            "xero.delete_account": p(self._delete, ACCOUNTS),
            "xero.list_branding_themes": p(self._list, BRANDING_THEMES),
            "xero.get_branding_theme": p(self._get, BRANDING_THEMES),
            "xero.list_currencies": p(self._list, CURRENCIES),
            "xero.create_currency": p(self._create, CURRENCIES, CURRENCY_BODY),
            "xero.list_items": p(self._list, ITEMS),
            "xero.get_item": p(self._get, ITEMS),
            "xero.create_item": p(self._create, ITEMS, ITEM_BODY),
            "xero.update_item": p(self._update, ITEMS, ITEM_BODY),
            "xero.delete_item": p(self._delete, ITEMS),
            "xero.list_tax_rates": p(self._list, TAX_RATES),
            "xero.get_tax_rate": p(self._get, TAX_RATES),
            "xero.create_tax_rate": p(self._create, TAX_RATES, TAX_RATE_BODY),
            "xero.update_tax_rate": self._update_tax_rate,
            "xero.list_tracking_categories": p(self._list, TRACKING_CATEGORIES),
            "xero.get_tracking_category": p(self._get, TRACKING_CATEGORIES),
            "xero.create_tracking_category": p(
                self._create, TRACKING_CATEGORIES, TRACKING_CATEGORY_BODY
            ),
            "xero.update_tracking_category": p(
                self._update, TRACKING_CATEGORIES, TRACKING_CATEGORY_BODY
            ),
            "xero.delete_tracking_category": p(self._delete, TRACKING_CATEGORIES),
            "xero.create_tracking_option": self._create_tracking_option,
            "xero.update_tracking_option": self._update_tracking_option,
            "xero.delete_tracking_option": self._delete_tracking_option,
            "xero.list_users": p(self._list, USERS),
            "xero.get_user": p(self._get, USERS),
            "xero.update_contact": p(self._update, CONTACTS, CONTACT_BODY),
            "xero.get_contact_cis_settings": p(
                self._sub_get, CONTACTS, "CISSettings", "cis_settings"
            ),
            "xero.list_contact_groups": p(self._list, CONTACT_GROUPS),
            "xero.get_contact_group": p(self._get, CONTACT_GROUPS),
            "xero.create_contact_group": p(
                self._create, CONTACT_GROUPS, CONTACT_GROUP_BODY
            ),
            "xero.update_contact_group": p(
                self._update, CONTACT_GROUPS, CONTACT_GROUP_BODY
            ),
            "xero.add_contacts_to_group": self._add_contacts_to_group,
            "xero.remove_contact_from_group": self._remove_contact_from_group,
            "xero.remove_all_contacts_from_group": self._remove_all_from_group,
            "xero.update_invoice": p(self._update, INVOICES, INVOICE_BODY),
            "xero.email_invoice": self._email_invoice,
            "xero.get_online_invoice_url": self._get_online_invoice_url,
            "xero.list_budgets": p(self._list, BUDGETS),
            "xero.get_budget": p(self._get, BUDGETS),
            "xero.list_attachments": self._list_attachments,
            "xero.list_tax_reports": p(self._list, REPORTS),
            "xero.get_tax_report": p(self._get, REPORTS),
            "xero.delete_payment": p(self._mark_deleted, PAYMENTS),
            "xero.delete_batch_payment": p(self._mark_deleted, BATCH_PAYMENTS),
            "xero.delete_bank_transfer": p(self._mark_deleted, BANK_TRANSFERS),
        }
        for name, res, body, listed in DOCUMENTS:
            if listed:
                handlers[f"xero.list_{res.plural}"] = p(self._list, res)
            handlers[f"xero.get_{name}"] = p(self._get, res)
            if body.create:
                handlers[f"xero.create_{name}"] = p(
                    self._create, res, body, money=body.money
                )
            if body.update:
                handlers[f"xero.update_{name}"] = p(self._update, res, body)
        handlers["xero.delete_linked_transaction"] = p(
            self._delete, LINKED_TRANSACTIONS
        )
        for name, res in ALLOCATABLE:
            handlers[f"xero.allocate_{name}"] = p(self._allocate, res)
            handlers[f"xero.delete_{name}_allocation"] = p(self._delete_allocation, res)
        for cap, (report, query, required) in REPORT_QUERIES.items():
            handlers[cap] = p(self._report, report, query, required)
        for name, res in HISTORY_ENTITIES:
            handlers[f"xero.list_{name}_history"] = p(self._history, res)
            handlers[f"xero.add_{name}_note"] = p(self._add_note, res)
        handlers["xero.update_setup"] = self._setup
        for cap, route in ROUTES.items():
            handlers[cap] = p(self._route, route)
        return handlers

    def _list(self, res: "_Resource", params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query: dict[str, str] = {}
        if res.paged:
            query["page"] = _int_param(params, "page", 1)
            if params.get("page_size"):
                query["pageSize"] = _int_param(params, "page_size")
        query.update(_query(params, (("where", "where"), ("order", "order"))))
        query.update(_query(params, res.query))
        if params.get("if_modified_since"):
            headers = {**headers, "If-Modified-Since": params["if_modified_since"]}
        resp = http.get_json(f"{ACCOUNTING}/{res.path}", params=query, headers=headers)
        out: dict = {res.plural: [_item(res, r) for r in resp.get(res.key) or []]}
        if res.paged:
            out["page"] = query["page"]
            if resp.get("pagination"):
                out["pagination"] = _shape(resp["pagination"])
        return out

    def _get(self, res: "_Resource", params: dict, credentials: dict) -> dict:
        record_id = _required(params, res.id_param)
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"{ACCOUNTING}/{res.path}/{_seg(record_id)}",
            params=_query(params, res.get_query),
            headers=headers,
        )
        return _first(res, resp)

    def _create(
        self,
        res: "_Resource",
        body_spec: "_Body",
        params: dict,
        credentials: dict,
        *,
        money: bool = False,
    ) -> dict:
        body = body_spec.build(params, creating=True)
        http, headers = self._http(params, credentials, idempotent=money)
        resp = http.put(
            f"{ACCOUNTING}/{res.path}",
            json=body if res.bare_create else {res.key: [body]},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return _first(res, resp)

    def _update(
        self, res: "_Resource", body_spec: "_Body", params: dict, credentials: dict
    ) -> dict:
        record_id = _required(params, res.id_param)
        body = body_spec.build(params, creating=False)
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"{ACCOUNTING}/{res.path}/{_seg(record_id)}",
            json=body if res.bare_update else {res.key: [body]},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return _first(res, resp)

    def _delete(self, res: "_Resource", params: dict, credentials: dict) -> dict:
        record_id = _required(params, res.id_param)
        http, headers = self._http(params, credentials)
        http.delete(f"{ACCOUNTING}/{res.path}/{_seg(record_id)}", headers=headers)
        return {"deleted": True, "id": record_id}

    def _mark_deleted(self, res: "_Resource", params: dict, credentials: dict) -> dict:
        record_id = _required(params, res.id_param)
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"{ACCOUNTING}/{res.path}/{_seg(record_id)}",
            json={"Status": "DELETED"},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return _first(res, resp)

    def _sub_get(
        self, res: "_Resource", sub: str, out_key: str, params: dict, credentials: dict
    ) -> dict:
        record_id = _required(params, res.id_param)
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"{ACCOUNTING}/{res.path}/{_seg(record_id)}/{sub}", headers=headers
        )
        return {out_key: _shape(resp.get(sub) or [])}

    def _allocate(self, res: "_Resource", params: dict, credentials: dict) -> dict:
        record_id = _required(params, res.id_param)
        body = ALLOCATION_BODY.build(params, creating=True)
        http, headers = self._http(params, credentials, idempotent=True)
        resp = http.put(
            f"{ACCOUNTING}/{res.path}/{_seg(record_id)}/Allocations",
            json={"Allocations": [body]},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        allocations = resp.get("Allocations") or []
        return {"allocation": _shape(allocations[0]) if allocations else None}

    def _delete_allocation(
        self, res: "_Resource", params: dict, credentials: dict
    ) -> dict:
        record_id = _required(params, res.id_param)
        allocation_id = _required(params, "allocation_id")
        http, headers = self._http(params, credentials)
        resp = http.delete(
            f"{ACCOUNTING}/{res.path}/{_seg(record_id)}"
            f"/Allocations/{_seg(allocation_id)}",
            headers=headers,
        )
        return {"allocation": _shape(resp.json()) if resp.content else None}

    def _report(
        self,
        report: str,
        query_map: tuple,
        required: tuple,
        params: dict,
        credentials: dict,
    ) -> dict:
        for name in required:
            _required(params, name)
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"{ACCOUNTING}/Reports/{report}",
            params=_query(params, query_map),
            headers=headers,
        )
        reports = resp.get("Reports") or []
        return {"report": _shape(reports[0]) if reports else None}

    def _history(self, res: "_Resource", params: dict, credentials: dict) -> dict:
        record_id = _required(params, res.id_param)
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"{ACCOUNTING}/{res.path}/{_seg(record_id)}/History", headers=headers
        )
        return {"history_records": _shape(resp.get("HistoryRecords") or [])}

    def _add_note(self, res: "_Resource", params: dict, credentials: dict) -> dict:
        record_id = _required(params, res.id_param)
        details = _required(params, "details")
        http, headers = self._http(params, credentials)
        resp = http.put(
            f"{ACCOUNTING}/{res.path}/{_seg(record_id)}/History",
            json={"HistoryRecords": [{"Details": details}]},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        records = resp.get("HistoryRecords") or []
        return {"history_record": _shape(records[0]) if records else None}

    def _setup(self, params: dict, credentials: dict) -> dict:
        body = SETUP_BODY.build(params, creating=True)
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"{ACCOUNTING}/Setup",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"import_summary": _shape(resp.get("ImportSummary"))}

    # -- Assets, Projects and Files APIs -------------------------------------

    def _route(self, route: "_Route", params: dict, credentials: dict) -> dict:
        names = _PATH_PARAM.findall(route.path)
        ids = {name: _required(params, name) for name in names}
        path = _PATH_PARAM.sub(lambda m: _seg(ids[m.group(1)]), route.path)
        body = (
            route.body.build(params, creating=not route.partial) if route.body else None
        )
        if body is not None and route.array:
            body = [body]
        money = bool(route.body and route.body.money)
        http, headers = self._http(params, credentials, idempotent=money)
        if params.get("if_modified_since"):
            headers = {**headers, "If-Modified-Since": params["if_modified_since"]}
        kwargs: dict = {"headers": headers}
        if route.method == "GET":
            query = _query(params, route.query)
            if route.paged:
                query = {route.paged[0]: _int_param(params, "page", 1), **query}
                if params.get("page_size"):
                    query[route.paged[1]] = _int_param(params, "page_size")
            kwargs["params"] = query
        if body is not None:
            kwargs["json"] = body
            kwargs["headers"] = {**headers, "Content-Type": "application/json"}
        resp = http.request(route.method, path, **kwargs)
        data = resp.json() if resp.content else None
        if route.done:
            if data is None:
                return {route.done: True, **ids}
            return {route.done: True, **ids, route.out: _shape(data)}
        if route.raw:
            return {route.out: data}
        if route.many:
            rows = (data or {}).get(route.items) if route.items else data
            out: dict = {route.out: [_with_id(route, r) for r in rows or []]}
            if route.paged:
                out["page"] = kwargs["params"][route.paged[0]]
                meta = (data or {}).get("pagination") if route.items else None
                if meta is None and isinstance(data, dict):
                    skip = {route.items, *_ENVELOPE}
                    meta = {k: v for k, v in data.items() if k not in skip}
                if meta:
                    out["pagination"] = _shape(meta)
            return out
        if route.items and isinstance(data, dict):
            data = data.get(route.items)
            if isinstance(data, list):
                data = data[0] if data else None
        return {route.out: _with_id(route, data) if data else None}

    # -- Identity ------------------------------------------------------------

    def _disconnect_tenant(self, params: dict, credentials: dict) -> dict:
        connection_id = _required(params, "connection_id")
        http, headers = self._http(params, credentials, require_tenant=False)
        http.delete(f"/connections/{_seg(connection_id)}", headers=headers)
        return {"disconnected": True, "connection_id": connection_id}

    # -- Invoice actions -----------------------------------------------------

    def _email_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _required(params, "invoice_id")
        http, headers = self._http(params, credentials)
        http.post(
            f"{ACCOUNTING}/Invoices/{_seg(invoice_id)}/Email",
            json={},
            headers={**headers, "Content-Type": "application/json"},
        )
        return {"sent": True, "invoice_id": invoice_id}

    def _get_online_invoice_url(self, params: dict, credentials: dict) -> dict:
        invoice_id = _required(params, "invoice_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"{ACCOUNTING}/Invoices/{_seg(invoice_id)}/OnlineInvoice", headers=headers
        )
        online = resp.get("OnlineInvoices") or [{}]
        return {"invoice_id": invoice_id, "url": online[0].get("OnlineInvoiceUrl")}

    # -- Contact groups ------------------------------------------------------

    def _add_contacts_to_group(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "contact_group_id")
        contact_ids = _required(params, "contact_ids")
        http, headers = self._http(params, credentials)
        resp = http.put(
            f"{ACCOUNTING}/ContactGroups/{_seg(group_id)}/Contacts",
            json={"Contacts": [{"ContactID": cid} for cid in contact_ids]},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"contacts": [_item(CONTACTS, c) for c in resp.get("Contacts") or []]}

    def _remove_contact_from_group(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "contact_group_id")
        contact_id = _required(params, "contact_id")
        http, headers = self._http(params, credentials)
        http.delete(
            f"{ACCOUNTING}/ContactGroups/{_seg(group_id)}/Contacts/{_seg(contact_id)}",
            headers=headers,
        )
        return {"removed": True, "contact_group_id": group_id, "contact_id": contact_id}

    def _remove_all_from_group(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "contact_group_id")
        http, headers = self._http(params, credentials)
        http.delete(
            f"{ACCOUNTING}/ContactGroups/{_seg(group_id)}/Contacts", headers=headers
        )
        return {"removed": True, "contact_group_id": group_id}

    # -- Tax rates / tracking options ----------------------------------------

    def _update_tax_rate(self, params: dict, credentials: dict) -> dict:
        _required(params, "tax_type")
        body = TAX_RATE_BODY.build(params, creating=False)
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"{ACCOUNTING}/TaxRates",
            json={"TaxRates": [body]},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return _first(TAX_RATES, resp)

    def _tracking_options_path(self, params: dict) -> str:
        category_id = _required(params, "tracking_category_id")
        return f"{ACCOUNTING}/TrackingCategories/{_seg(category_id)}/Options"

    def _create_tracking_option(self, params: dict, credentials: dict) -> dict:
        path = self._tracking_options_path(params)
        body = TRACKING_OPTION_BODY.build(params, creating=True)
        http, headers = self._http(params, credentials)
        resp = http.put(
            path, json=body, headers={**headers, "Content-Type": "application/json"}
        ).json()
        return _first(TRACKING_OPTIONS, resp)

    def _update_tracking_option(self, params: dict, credentials: dict) -> dict:
        path = self._tracking_options_path(params)
        option_id = _required(params, "tracking_option_id")
        body = TRACKING_OPTION_BODY.build(params, creating=False)
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"{path}/{_seg(option_id)}",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return _first(TRACKING_OPTIONS, resp)

    def _delete_tracking_option(self, params: dict, credentials: dict) -> dict:
        path = self._tracking_options_path(params)
        option_id = _required(params, "tracking_option_id")
        http, headers = self._http(params, credentials)
        resp = http.delete(f"{path}/{_seg(option_id)}", headers=headers)
        return _first(TRACKING_OPTIONS, resp.json() if resp.content else {})

    # -- Attachments ---------------------------------------------------------

    def _list_attachments(self, params: dict, credentials: dict) -> dict:
        entity = _required(params, "entity")
        if entity not in ATTACHMENT_ENTITIES:
            raise ExecutionError(BAD_REQUEST, f"unsupported entity: {entity}")
        record_id = _required(params, "record_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"{ACCOUNTING}/{entity}/{_seg(record_id)}/Attachments", headers=headers
        )
        return {
            "attachments": [
                _item(ATTACHMENTS, a) for a in resp.get("Attachments") or []
            ]
        }


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, "", []):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _strip_contact(c: dict) -> dict:
    return {
        "id": c.get("ContactID"),
        "name": c.get("Name"),
        "email": c.get("EmailAddress"),
        "first_name": c.get("FirstName"),
        "last_name": c.get("LastName"),
        "status": c.get("ContactStatus"),
        "is_supplier": c.get("IsSupplier"),
        "is_customer": c.get("IsCustomer"),
        "updated_at": c.get("UpdatedDateUTC"),
    }


def _strip_invoice(i: dict) -> dict:
    contact = i.get("Contact") or {}
    return {
        "id": i.get("InvoiceID"),
        "invoice_number": i.get("InvoiceNumber"),
        "type": i.get("Type"),
        "status": i.get("Status"),
        "date": i.get("Date"),
        "due_date": i.get("DueDate"),
        "reference": i.get("Reference"),
        "currency_code": i.get("CurrencyCode"),
        "total": i.get("Total"),
        "amount_due": i.get("AmountDue"),
        "amount_paid": i.get("AmountPaid"),
        "contact_id": contact.get("ContactID"),
        "contact_name": contact.get("Name"),
        "line_items": [
            {
                "description": line.get("Description"),
                "quantity": line.get("Quantity"),
                "unit_amount": line.get("UnitAmount"),
                "account_code": line.get("AccountCode"),
                "tax_type": line.get("TaxType"),
            }
            for line in i.get("LineItems") or []
        ],
    }


def _seg(value: Any) -> str:
    text = str(value)
    if not text or text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {value!r}")
    return quote(text, safe="")


def _idempotency_key(params: dict) -> str:
    """Dedup token for writes; generated when the caller omits one."""
    key = params.get("idempotency_key")
    if key is None:
        return str(uuid.uuid4())
    if not isinstance(key, str) or not key:
        raise ExecutionError(BAD_REQUEST, "idempotency_key must be a non-empty string")
    if len(key) > IDEMPOTENCY_KEY_MAX:
        raise ExecutionError(
            BAD_REQUEST, f"idempotency_key exceeds {IDEMPOTENCY_KEY_MAX} chars"
        )
    return key


def _int_param(params: dict, name: str, default: Optional[int] = None) -> str:
    try:
        return str(int(params.get(name, default)))
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer") from None


_SEARCH_QUERY = (
    ("page_size", "pageSize"),
    ("search_term", "searchTerm"),
    ("summary_only", "summaryOnly"),
)


def _query_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return ",".join(str(v) for v in value)
    return str(value)


def _query(params: dict, mapping: tuple) -> dict[str, str]:
    return {
        key: _query_value(params[name])
        for name, key in mapping
        if params.get(name) is not None and params.get(name) != ""
    }


_WORD_BOUNDARY = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


def _snake(key: str) -> str:
    return _WORD_BOUNDARY.sub("_", key).lower()


def _shape(value: Any) -> Any:
    if isinstance(value, dict):
        return {_snake(k): _shape(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_shape(v) for v in value]
    return value


@dataclass(frozen=True)
class _Resource:
    path: str
    item: str
    id_field: str = ""
    id_param: str = ""
    collection: str = ""
    paged: bool = False
    query: tuple = ()
    get_query: tuple = ()
    strip: Optional[Callable[[dict], dict]] = None
    bare_create: bool = False
    bare_update: bool = False

    @property
    def key(self) -> str:
        return self.collection or self.path

    @property
    def plural(self) -> str:
        return _snake(self.key)


def _item(res: _Resource, raw: dict) -> dict:
    if res.strip:
        return res.strip(raw)
    shaped = _shape(raw)
    if res.id_field:
        return {"id": raw.get(res.id_field), **shaped}
    return shaped


def _first(res: _Resource, resp: dict) -> dict:
    items = resp.get(res.key) or []
    return {res.item: _item(res, items[0]) if items else None}


@dataclass(frozen=True)
class _Body:
    """Maps snake_case params onto a Xero request body.

    Each field is ``(param, dotted.XeroPath)`` or ``(param, path, convert)``.
    """

    fields: tuple
    required: tuple = ()
    one_of: tuple = ()
    create: bool = True
    update: bool = True
    money: bool = False

    def build(self, params: dict, *, creating: bool) -> dict:
        if creating:
            for name in self.required:
                _required(params, name)
            for group in self.one_of:
                if not any(params.get(name) not in (None, "") for name in group):
                    raise ExecutionError(
                        BAD_REQUEST, f"one of {', '.join(group)} is required"
                    )
        body = _build(params, self.fields)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields to send")
        return body


def _build(params: dict, fields: tuple) -> dict:
    if not isinstance(params, dict):
        raise TypeError("expected an object")
    body: dict = {}
    for spec in fields:
        name, path = spec[0], spec[1]
        if params.get(name) is None:
            continue
        try:
            value = spec[2](params[name]) if len(spec) > 2 else params[name]
        except (TypeError, ValueError, AttributeError):
            raise ExecutionError(BAD_REQUEST, f"invalid value for {name}") from None
        target = body
        *parents, leaf = path.split(".")
        for parent in parents:
            target = target.setdefault(parent, {})
        target[leaf] = value
    return body


def _rows(fields: tuple) -> Callable[[list], list]:
    return lambda rows: [_build(row, fields) for row in rows]


def _tracking(rows: list) -> list:
    return [{"Name": t.get("name"), "Option": t.get("option")} for t in rows]


_LINE_ITEM = (
    ("description", "Description"),
    ("quantity", "Quantity", float),
    ("unit_amount", "UnitAmount", float),
    ("line_amount", "LineAmount", float),
    ("account_code", "AccountCode"),
    ("item_code", "ItemCode"),
    ("tax_type", "TaxType"),
    ("discount_rate", "DiscountRate", float),
    ("tracking", "Tracking", _tracking),
)
_LINE_ITEMS = ("line_items", "LineItems", _rows(_LINE_ITEM))
_CONTACT_REF = ("contact_id", "Contact.ContactID")
_DOC_COMMON = (
    ("date", "Date"),
    ("reference", "Reference"),
    ("status", "Status"),
    ("currency_code", "CurrencyCode"),
    ("line_amount_types", "LineAmountTypes"),
    ("branding_theme_id", "BrandingThemeID"),
)

CONTACT_BODY = _Body(
    (
        ("name", "Name"),
        ("email", "EmailAddress"),
        ("first_name", "FirstName"),
        ("last_name", "LastName"),
        ("contact_status", "ContactStatus"),
        ("contact_number", "ContactNumber"),
        ("account_number", "AccountNumber"),
        ("tax_number", "TaxNumber"),
        ("default_currency", "DefaultCurrency"),
    ),
    create=False,
)
INVOICE_BODY = _Body(
    (
        _CONTACT_REF,
        _LINE_ITEMS,
        *_DOC_COMMON,
        ("due_date", "DueDate"),
        ("invoice_number", "InvoiceNumber"),
        ("sent_to_contact", "SentToContact"),
        ("expected_payment_date", "ExpectedPaymentDate"),
        ("planned_payment_date", "PlannedPaymentDate"),
    ),
    create=False,
)
CREDIT_NOTE_BODY = _Body(
    (
        ("type", "Type"),
        _CONTACT_REF,
        _LINE_ITEMS,
        *_DOC_COMMON,
        ("credit_note_number", "CreditNoteNumber"),
        ("sent_to_contact", "SentToContact"),
    ),
    required=("type", "contact_id", "line_items"),
)
PURCHASE_ORDER_BODY = _Body(
    (
        _CONTACT_REF,
        _LINE_ITEMS,
        *_DOC_COMMON,
        ("purchase_order_number", "PurchaseOrderNumber"),
        ("delivery_date", "DeliveryDate"),
        ("expected_arrival_date", "ExpectedArrivalDate"),
        ("delivery_address", "DeliveryAddress"),
        ("attention_to", "AttentionTo"),
        ("telephone", "Telephone"),
        ("delivery_instructions", "DeliveryInstructions"),
        ("sent_to_contact", "SentToContact"),
    ),
    required=("contact_id", "line_items"),
)
QUOTE_BODY = _Body(
    (
        _CONTACT_REF,
        _LINE_ITEMS,
        *_DOC_COMMON,
        ("expiry_date", "ExpiryDate"),
        ("quote_number", "QuoteNumber"),
        ("title", "Title"),
        ("summary", "Summary"),
        ("terms", "Terms"),
    ),
    required=("contact_id", "line_items", "date"),
)
REPEATING_INVOICE_BODY = _Body(
    (
        ("type", "Type"),
        _CONTACT_REF,
        _LINE_ITEMS,
        ("reference", "Reference"),
        ("status", "Status"),
        ("currency_code", "CurrencyCode"),
        ("line_amount_types", "LineAmountTypes"),
        ("branding_theme_id", "BrandingThemeID"),
        ("schedule_period", "Schedule.Period", int),
        ("schedule_unit", "Schedule.Unit"),
        ("due_date", "Schedule.DueDate", int),
        ("due_date_type", "Schedule.DueDateType"),
        ("start_date", "Schedule.StartDate"),
        ("end_date", "Schedule.EndDate"),
        ("approved_for_sending", "ApprovedForSending"),
        ("send_copy", "SendCopy"),
        ("mark_as_sent", "MarkAsSent"),
        ("include_pdf", "IncludePDF"),
    ),
    required=(
        "type",
        "contact_id",
        "line_items",
        "schedule_period",
        "schedule_unit",
        "start_date",
    ),
)
LINKED_TRANSACTION_BODY = _Body(
    (
        ("source_transaction_id", "SourceTransactionID"),
        ("source_line_item_id", "SourceLineItemID"),
        ("contact_id", "ContactID"),
        ("target_transaction_id", "TargetTransactionID"),
        ("target_line_item_id", "TargetLineItemID"),
    ),
    required=("source_transaction_id", "source_line_item_id"),
)
PAYMENT_BODY = _Body(
    (
        ("invoice_id", "Invoice.InvoiceID"),
        ("credit_note_id", "CreditNote.CreditNoteID"),
        ("prepayment_id", "Prepayment.PrepaymentID"),
        ("overpayment_id", "Overpayment.OverpaymentID"),
        ("account_id", "Account.AccountID"),
        ("account_code", "Account.Code"),
        ("date", "Date"),
        ("amount", "Amount", float),
        ("currency_rate", "CurrencyRate", float),
        ("reference", "Reference"),
        ("is_reconciled", "IsReconciled"),
    ),
    required=("amount", "date"),
    one_of=(
        ("invoice_id", "credit_note_id", "prepayment_id", "overpayment_id"),
        ("account_id", "account_code"),
    ),
    update=False,
    money=True,
)
BATCH_PAYMENT_BODY = _Body(
    (
        ("account_id", "Account.AccountID"),
        ("date", "Date"),
        ("reference", "Reference"),
        ("particulars", "Particulars"),
        ("code", "Code"),
        ("details", "Details"),
        ("narrative", "Narrative"),
        (
            "payments",
            "Payments",
            _rows(
                (
                    ("invoice_id", "Invoice.InvoiceID"),
                    ("amount", "Amount", float),
                    ("bank_account_number", "BankAccountNumber"),
                    ("particulars", "Particulars"),
                    ("code", "Code"),
                    ("reference", "Reference"),
                    ("details", "Details"),
                )
            ),
        ),
    ),
    required=("account_id", "date", "payments"),
    update=False,
    money=True,
)
ALLOCATION_BODY = _Body(
    (
        ("invoice_id", "Invoice.InvoiceID"),
        ("amount", "Amount", float),
        ("date", "Date"),
    ),
    required=("invoice_id", "amount", "date"),
)
BANK_TRANSACTION_BODY = _Body(
    (
        ("type", "Type"),
        _CONTACT_REF,
        ("bank_account_id", "BankAccount.AccountID"),
        _LINE_ITEMS,
        ("date", "Date"),
        ("reference", "Reference"),
        ("status", "Status"),
        ("currency_code", "CurrencyCode"),
        ("currency_rate", "CurrencyRate", float),
        ("line_amount_types", "LineAmountTypes"),
        ("is_reconciled", "IsReconciled"),
        ("url", "Url"),
    ),
    required=("type", "contact_id", "bank_account_id", "line_items"),
    money=True,
)
BANK_TRANSFER_BODY = _Body(
    (
        ("from_bank_account_id", "FromBankAccount.AccountID"),
        ("to_bank_account_id", "ToBankAccount.AccountID"),
        ("amount", "Amount", float),
        ("date", "Date"),
        ("reference", "Reference"),
        ("currency_rate", "CurrencyRate", float),
    ),
    required=("from_bank_account_id", "to_bank_account_id", "amount"),
    update=False,
    money=True,
)
MANUAL_JOURNAL_BODY = _Body(
    (
        ("narration", "Narration"),
        (
            "journal_lines",
            "JournalLines",
            _rows(
                (
                    ("line_amount", "LineAmount", float),
                    ("account_code", "AccountCode"),
                    ("account_id", "AccountID"),
                    ("description", "Description"),
                    ("tax_type", "TaxType"),
                    ("tracking", "Tracking", _tracking),
                )
            ),
        ),
        ("date", "Date"),
        ("status", "Status"),
        ("line_amount_types", "LineAmountTypes"),
        ("show_on_cash_basis_reports", "ShowOnCashBasisReports"),
        ("url", "Url"),
    ),
    required=("narration", "journal_lines"),
)
NO_WRITES = _Body((), create=False, update=False)
ACCOUNT_BODY = _Body(
    (
        ("code", "Code"),
        ("name", "Name"),
        ("type", "Type"),
        ("status", "Status"),
        ("description", "Description"),
        ("tax_type", "TaxType"),
        ("bank_account_number", "BankAccountNumber"),
        ("bank_account_type", "BankAccountType"),
        ("currency_code", "CurrencyCode"),
        ("enable_payments_to_account", "EnablePaymentsToAccount"),
        ("show_in_expense_claims", "ShowInExpenseClaims"),
        ("add_to_watchlist", "AddToWatchlist"),
        ("reporting_code", "ReportingCode"),
    ),
    required=("name", "type"),
)
CURRENCY_BODY = _Body((("code", "Code"),), required=("code",))
ITEM_BODY = _Body(
    (
        ("code", "Code"),
        ("name", "Name"),
        ("description", "Description"),
        ("purchase_description", "PurchaseDescription"),
        ("is_sold", "IsSold"),
        ("is_purchased", "IsPurchased"),
        ("inventory_asset_account_code", "InventoryAssetAccountCode"),
        ("sales_unit_price", "SalesDetails.UnitPrice", float),
        ("sales_account_code", "SalesDetails.AccountCode"),
        ("sales_tax_type", "SalesDetails.TaxType"),
        ("purchase_unit_price", "PurchaseDetails.UnitPrice", float),
        ("purchase_account_code", "PurchaseDetails.AccountCode"),
        ("purchase_cogs_account_code", "PurchaseDetails.COGSAccountCode"),
        ("purchase_tax_type", "PurchaseDetails.TaxType"),
    ),
    required=("code",),
)
TAX_RATE_BODY = _Body(
    (
        ("name", "Name"),
        ("tax_type", "TaxType"),
        ("report_tax_type", "ReportTaxType"),
        ("status", "Status"),
        (
            "tax_components",
            "TaxComponents",
            _rows(
                (
                    ("name", "Name"),
                    ("rate", "Rate", float),
                    ("is_compound", "IsCompound"),
                    ("is_non_recoverable", "IsNonRecoverable"),
                )
            ),
        ),
    ),
    required=("name", "tax_components"),
)
TRACKING_CATEGORY_BODY = _Body(
    (("name", "Name"), ("status", "Status")), required=("name",)
)
TRACKING_OPTION_BODY = _Body(
    (("name", "Name"), ("status", "Status")), required=("name",)
)
CONTACT_GROUP_BODY = _Body((("name", "Name"), ("status", "Status")), required=("name",))


ORGANISATIONS = _Resource(
    "Organisation",
    "organisation",
    "OrganisationID",
    "organisation_id",
    collection="Organisations",
)
ORGANISATION_ACTIONS = _Resource("Organisation/Actions", "action", collection="Actions")
INVOICE_REMINDERS = _Resource(
    "InvoiceReminders/Settings", "invoice_reminder", collection="InvoiceReminders"
)
ACCOUNTS = _Resource("Accounts", "account", "AccountID", "account_id", bare_create=True)
BRANDING_THEMES = _Resource(
    "BrandingThemes", "branding_theme", "BrandingThemeID", "branding_theme_id"
)
CURRENCIES = _Resource("Currencies", "currency", "Code", bare_create=True)
ITEMS = _Resource("Items", "item", "ItemID", "item_id")
TAX_RATES = _Resource("TaxRates", "tax_rate", "TaxType", "tax_type")
TRACKING_CATEGORIES = _Resource(
    "TrackingCategories",
    "tracking_category",
    "TrackingCategoryID",
    "tracking_category_id",
    query=(("include_archived", "includeArchived"),),
    bare_create=True,
    bare_update=True,
)
TRACKING_OPTIONS = _Resource(
    "Options", "tracking_option", "TrackingOptionID", "tracking_option_id"
)
USERS = _Resource("Users", "user", "UserID", "user_id")
BUDGETS = _Resource(
    "Budgets",
    "budget",
    "BudgetID",
    "budget_id",
    query=(("budget_ids", "IDs"), ("date_from", "DateFrom"), ("date_to", "DateTo")),
    get_query=(("date_from", "DateFrom"), ("date_to", "DateTo")),
)
CONTACTS = _Resource(
    "Contacts", "contact", "ContactID", "contact_id", strip=_strip_contact
)
CONTACT_GROUPS = _Resource(
    "ContactGroups", "contact_group", "ContactGroupID", "contact_group_id"
)
INVOICES = _Resource(
    "Invoices", "invoice", "InvoiceID", "invoice_id", strip=_strip_invoice
)
CREDIT_NOTES = _Resource(
    "CreditNotes", "credit_note", "CreditNoteID", "credit_note_id", paged=True
)
PURCHASE_ORDERS = _Resource(
    "PurchaseOrders",
    "purchase_order",
    "PurchaseOrderID",
    "purchase_order_id",
    paged=True,
    query=(("status", "Status"), ("date_from", "DateFrom"), ("date_to", "DateTo")),
)
QUOTES = _Resource(
    "Quotes",
    "quote",
    "QuoteID",
    "quote_id",
    paged=True,
    query=(
        ("contact_id", "ContactID"),
        ("status", "Status"),
        ("quote_number", "QuoteNumber"),
        ("date_from", "DateFrom"),
        ("date_to", "DateTo"),
        ("expiry_date_from", "ExpiryDateFrom"),
        ("expiry_date_to", "ExpiryDateTo"),
    ),
)
REPEATING_INVOICES = _Resource(
    "RepeatingInvoices",
    "repeating_invoice",
    "RepeatingInvoiceID",
    "repeating_invoice_id",
)
LINKED_TRANSACTIONS = _Resource(
    "LinkedTransactions",
    "linked_transaction",
    "LinkedTransactionID",
    "linked_transaction_id",
    paged=True,
    bare_create=True,
    query=(
        ("source_transaction_id", "SourceTransactionID"),
        ("target_transaction_id", "TargetTransactionID"),
        ("contact_id", "ContactID"),
        ("status", "Status"),
    ),
)
PAYMENTS = _Resource("Payments", "payment", "PaymentID", "payment_id", paged=True)
BATCH_PAYMENTS = _Resource(
    "BatchPayments", "batch_payment", "BatchPaymentID", "batch_payment_id"
)
OVERPAYMENTS = _Resource(
    "Overpayments", "overpayment", "OverpaymentID", "overpayment_id", paged=True
)
PREPAYMENTS = _Resource(
    "Prepayments", "prepayment", "PrepaymentID", "prepayment_id", paged=True
)
BANK_TRANSACTIONS = _Resource(
    "BankTransactions", "bank_transaction", "BankTransactionID", "bank_transaction_id"
)
BANK_TRANSFERS = _Resource(
    "BankTransfers",
    "bank_transfer",
    "BankTransferID",
    "bank_transfer_id",
    query=(("include_deleted", "includeDeleted"),),
)
MANUAL_JOURNALS = _Resource(
    "ManualJournals",
    "manual_journal",
    "ManualJournalID",
    "manual_journal_id",
    paged=True,
)
REPORTS = _Resource("Reports", "report", "ReportID", "report_id")
ATTACHMENTS = _Resource("Attachments", "attachment", "AttachmentID")

DOCUMENTS = (
    ("credit_note", CREDIT_NOTES, CREDIT_NOTE_BODY, True),
    ("purchase_order", PURCHASE_ORDERS, PURCHASE_ORDER_BODY, True),
    ("quote", QUOTES, QUOTE_BODY, True),
    ("repeating_invoice", REPEATING_INVOICES, REPEATING_INVOICE_BODY, True),
    ("linked_transaction", LINKED_TRANSACTIONS, LINKED_TRANSACTION_BODY, True),
    ("payment", PAYMENTS, PAYMENT_BODY, True),
    ("batch_payment", BATCH_PAYMENTS, BATCH_PAYMENT_BODY, True),
    ("overpayment", OVERPAYMENTS, NO_WRITES, True),
    ("prepayment", PREPAYMENTS, NO_WRITES, True),
    ("bank_transaction", BANK_TRANSACTIONS, BANK_TRANSACTION_BODY, False),
    ("bank_transfer", BANK_TRANSFERS, BANK_TRANSFER_BODY, True),
    ("manual_journal", MANUAL_JOURNALS, MANUAL_JOURNAL_BODY, True),
)
ALLOCATABLE = (
    ("credit_note", CREDIT_NOTES),
    ("overpayment", OVERPAYMENTS),
    ("prepayment", PREPAYMENTS),
)
ATTACHMENT_ENTITIES = (
    "Accounts",
    "BankTransactions",
    "BankTransfers",
    "Contacts",
    "CreditNotes",
    "Invoices",
    "ManualJournals",
    "PurchaseOrders",
    "Quotes",
    "RepeatingInvoices",
)

_AGED = (
    ("contact_id", "contactId"),
    ("date", "date"),
    ("from_date", "fromDate"),
    ("to_date", "toDate"),
)
REPORT_QUERIES = {
    "xero.report_ten_ninety_nine": (
        "TenNinetyNine",
        (("report_year", "reportYear"),),
        (),
    ),
    "xero.report_aged_payables": ("AgedPayablesByContact", _AGED, ("contact_id",)),
    "xero.report_aged_receivables": (
        "AgedReceivablesByContact",
        _AGED,
        ("contact_id",),
    ),
    "xero.report_balance_sheet": (
        "BalanceSheet",
        (
            ("date", "date"),
            ("periods", "periods"),
            ("timeframe", "timeframe"),
            ("tracking_option_id_1", "trackingOptionID1"),
            ("tracking_option_id_2", "trackingOptionID2"),
            ("standard_layout", "standardLayout"),
            ("payments_only", "paymentsOnly"),
        ),
        (),
    ),
    "xero.report_bank_summary": (
        "BankSummary",
        (("from_date", "fromDate"), ("to_date", "toDate")),
        (),
    ),
    "xero.report_executive_summary": ("ExecutiveSummary", (("date", "date"),), ()),
    "xero.report_profit_and_loss": (
        "ProfitAndLoss",
        (
            ("from_date", "fromDate"),
            ("to_date", "toDate"),
            ("periods", "periods"),
            ("timeframe", "timeframe"),
            ("tracking_category_id", "trackingCategoryID"),
            ("tracking_option_id", "trackingOptionID"),
            ("tracking_category_id_2", "trackingCategoryID2"),
            ("tracking_option_id_2", "trackingOptionID2"),
            ("standard_layout", "standardLayout"),
            ("payments_only", "paymentsOnly"),
        ),
        (),
    ),
    "xero.report_trial_balance": (
        "TrialBalance",
        (("date", "date"), ("payments_only", "paymentsOnly")),
        (),
    ),
}

HISTORY_ENTITIES = (
    ("bank_transaction", BANK_TRANSACTIONS),
    ("bank_transfer", BANK_TRANSFERS),
    ("batch_payment", BATCH_PAYMENTS),
    ("contact", CONTACTS),
    ("credit_note", CREDIT_NOTES),
    ("invoice", INVOICES),
    ("item", ITEMS),
    ("manual_journal", MANUAL_JOURNALS),
    ("overpayment", OVERPAYMENTS),
    ("payment", PAYMENTS),
    ("prepayment", PREPAYMENTS),
    ("purchase_order", PURCHASE_ORDERS),
    ("quote", QUOTES),
    ("repeating_invoice", REPEATING_INVOICES),
)

SETUP_BODY = _Body(
    (
        ("conversion_month", "ConversionDate.Month", int),
        ("conversion_year", "ConversionDate.Year", int),
        (
            "conversion_balances",
            "ConversionBalances",
            _rows(
                (
                    ("account_code", "AccountCode"),
                    ("balance", "Balance", float),
                    (
                        "balance_details",
                        "BalanceDetails",
                        _rows(
                            (
                                ("balance", "Balance", float),
                                ("currency_code", "CurrencyCode"),
                                ("currency_rate", "CurrencyRate", float),
                            )
                        ),
                    ),
                )
            ),
        ),
        (
            "accounts",
            "Accounts",
            _rows(
                (
                    ("code", "Code"),
                    ("name", "Name"),
                    ("type", "Type"),
                    ("tax_type", "TaxType"),
                    ("description", "Description"),
                    ("bank_account_number", "BankAccountNumber"),
                    ("currency_code", "CurrencyCode"),
                )
            ),
        ),
    ),
)

_PATH_PARAM = re.compile(r"\{(\w+)\}")
_ENVELOPE = ("Id", "Status", "ProviderName", "DateTimeUTC")


@dataclass(frozen=True)
class _Route:
    """One call on the Assets, Projects, Files or Payroll APIs.

    ``path`` names its params as ``{param}``; each is required and escaped.
    ``done`` names the flag returned instead of a body (204 responses).
    ``items`` is the response key holding the record(s); a one-record call
    takes the first entry when Xero wraps it in a list. ``array`` sends the
    body as a one-element list and ``partial`` skips the create-only checks.
    """

    method: str
    path: str
    out: str
    id_field: str = ""
    query: tuple = ()
    body: Optional[_Body] = None
    many: bool = False
    items: str = ""
    paged: tuple = ()
    done: str = ""
    raw: bool = False
    array: bool = False
    partial: bool = False


def _with_id(route: _Route, raw: dict) -> dict:
    shaped = _shape(raw)
    if route.id_field and isinstance(raw, dict):
        return {"id": raw.get(route.id_field), **shaped}
    return shaped


_DEPRECIATION = (
    ("depreciation_method", "bookDepreciationSetting.depreciationMethod"),
    ("averaging_method", "bookDepreciationSetting.averagingMethod"),
    ("depreciation_rate", "bookDepreciationSetting.depreciationRate", float),
    ("effective_life_years", "bookDepreciationSetting.effectiveLifeYears", int),
    (
        "depreciation_calculation_method",
        "bookDepreciationSetting.depreciationCalculationMethod",
    ),
)
ASSET_BODY = _Body(
    (
        ("asset_name", "assetName"),
        ("asset_number", "assetNumber"),
        ("asset_type_id", "assetTypeId"),
        ("asset_status", "assetStatus"),
        ("purchase_date", "purchaseDate"),
        ("purchase_price", "purchasePrice", float),
        ("serial_number", "serialNumber"),
        ("warranty_expiry_date", "warrantyExpiryDate"),
        *_DEPRECIATION,
        ("depreciation_start_date", "bookDepreciationDetail.depreciationStartDate"),
        ("cost_limit", "bookDepreciationDetail.costLimit", float),
        ("residual_value", "bookDepreciationDetail.residualValue", float),
    ),
    required=("asset_name",),
)
ASSET_TYPE_BODY = _Body(
    (
        ("asset_type_name", "assetTypeName"),
        ("fixed_asset_account_id", "fixedAssetAccountId"),
        ("depreciation_expense_account_id", "depreciationExpenseAccountId"),
        ("accumulated_depreciation_account_id", "accumulatedDepreciationAccountId"),
        *_DEPRECIATION,
    ),
    required=("asset_type_name", "depreciation_method", "averaging_method"),
)
PROJECT_BODY = _Body(
    (
        ("contact_id", "contactId"),
        ("name", "name"),
        ("estimate_amount", "estimateAmount", float),
        ("deadline_utc", "deadlineUtc"),
    ),
    required=("name",),
)
PROJECT_STATUS_BODY = _Body((("status", "status"),), required=("status",))
TASK_BODY = _Body(
    (
        ("name", "name"),
        ("rate_value", "rate.value", float),
        ("rate_currency", "rate.currency"),
        ("charge_type", "chargeType"),
        ("estimate_minutes", "estimateMinutes", int),
    ),
    required=("name", "rate_value", "rate_currency", "charge_type"),
)
TIME_ENTRY_BODY = _Body(
    (
        ("user_id", "userId"),
        ("task_id", "taskId"),
        ("date_utc", "dateUtc"),
        ("duration", "duration", int),
        ("description", "description"),
    ),
    required=("user_id", "task_id", "date_utc", "duration"),
)
FILE_BODY = _Body((("name", "Name"), ("folder_id", "FolderId")))
FOLDER_BODY = _Body((("name", "Name"),), required=("name",))
ASSOCIATION_BODY = _Body(
    (
        ("object_id", "ObjectId"),
        ("object_group", "ObjectGroup"),
        ("object_type", "ObjectType"),
        ("send_with_object", "SendWithObject"),
    ),
    required=("object_id", "object_group"),
)

_ASSET = f"{ASSETS_API}/Assets"
_PROJECT = f"{PROJECTS_API}/Projects/{{project_id}}"
_TASK = f"{_PROJECT}/Tasks"
_TIME = f"{_PROJECT}/Time"
_FILE = f"{FILES_API}/Files/{{file_id}}"
_FOLDER = f"{FILES_API}/Folders"
_CAMEL_PAGE = ("page", "pageSize")
_FILES_PAGE = ("page", "pagesize")
_FILES_SORT = (("sort", "sort"), ("direction", "direction"))

ROUTES = {
    "xero.list_assets": _Route(
        "GET",
        _ASSET,
        "assets",
        "assetId",
        query=(
            ("status", "status"),
            ("order_by", "orderBy"),
            ("sort_direction", "sortDirection"),
            ("filter_by", "filterBy"),
        ),
        many=True,
        items="items",
        paged=_CAMEL_PAGE,
    ),
    "xero.get_asset": _Route("GET", f"{_ASSET}/{{asset_id}}", "asset", "assetId"),
    "xero.create_asset": _Route("POST", _ASSET, "asset", "assetId", body=ASSET_BODY),
    "xero.list_asset_types": _Route(
        "GET", f"{ASSETS_API}/AssetTypes", "asset_types", "assetTypeId", many=True
    ),
    "xero.create_asset_type": _Route(
        "POST",
        f"{ASSETS_API}/AssetTypes",
        "asset_type",
        "assetTypeId",
        body=ASSET_TYPE_BODY,
    ),
    "xero.get_asset_settings": _Route("GET", f"{ASSETS_API}/Settings", "settings"),
    "xero.list_projects": _Route(
        "GET",
        f"{PROJECTS_API}/Projects",
        "projects",
        "projectId",
        query=(
            ("project_ids", "projectIds"),
            ("contact_id", "contactID"),
            ("states", "states"),
        ),
        many=True,
        items="items",
        paged=_CAMEL_PAGE,
    ),
    "xero.get_project": _Route("GET", _PROJECT, "project", "projectId"),
    "xero.create_project": _Route(
        "POST", f"{PROJECTS_API}/Projects", "project", "projectId", body=PROJECT_BODY
    ),
    "xero.update_project": _Route(
        "PUT", _PROJECT, "project", body=PROJECT_BODY, done="updated"
    ),
    "xero.update_project_status": _Route(
        "PATCH", _PROJECT, "project", body=PROJECT_STATUS_BODY, done="updated"
    ),
    "xero.list_project_users": _Route(
        "GET",
        f"{PROJECTS_API}/ProjectsUsers",
        "users",
        "userId",
        many=True,
        items="items",
        paged=_CAMEL_PAGE,
    ),
    "xero.list_project_tasks": _Route(
        "GET",
        _TASK,
        "tasks",
        "taskId",
        query=(("task_ids", "taskIds"), ("charge_type", "chargeType")),
        many=True,
        items="items",
        paged=_CAMEL_PAGE,
    ),
    "xero.get_project_task": _Route("GET", f"{_TASK}/{{task_id}}", "task", "taskId"),
    "xero.create_project_task": _Route("POST", _TASK, "task", "taskId", body=TASK_BODY),
    "xero.update_project_task": _Route(
        "PUT", f"{_TASK}/{{task_id}}", "task", body=TASK_BODY, done="updated"
    ),
    "xero.delete_project_task": _Route(
        "DELETE", f"{_TASK}/{{task_id}}", "task", done="deleted"
    ),
    "xero.list_time_entries": _Route(
        "GET",
        _TIME,
        "time_entries",
        "timeEntryId",
        query=(
            ("user_id", "userId"),
            ("task_id", "taskId"),
            ("invoice_id", "invoiceId"),
            ("contact_id", "contactId"),
            ("states", "states"),
            ("is_chargeable", "isChargeable"),
            ("date_after_utc", "dateAfterUtc"),
            ("date_before_utc", "dateBeforeUtc"),
        ),
        many=True,
        items="items",
        paged=_CAMEL_PAGE,
    ),
    "xero.get_time_entry": _Route(
        "GET", f"{_TIME}/{{time_entry_id}}", "time_entry", "timeEntryId"
    ),
    "xero.create_time_entry": _Route(
        "POST", _TIME, "time_entry", "timeEntryId", body=TIME_ENTRY_BODY
    ),
    "xero.update_time_entry": _Route(
        "PUT",
        f"{_TIME}/{{time_entry_id}}",
        "time_entry",
        body=TIME_ENTRY_BODY,
        done="updated",
    ),
    "xero.delete_time_entry": _Route(
        "DELETE", f"{_TIME}/{{time_entry_id}}", "time_entry", done="deleted"
    ),
    "xero.list_files": _Route(
        "GET",
        f"{FILES_API}/Files",
        "files",
        "Id",
        query=_FILES_SORT,
        many=True,
        items="Items",
        paged=_FILES_PAGE,
    ),
    "xero.get_file": _Route("GET", _FILE, "file", "Id"),
    "xero.update_file": _Route("PUT", _FILE, "file", "Id", body=FILE_BODY),
    "xero.delete_file": _Route("DELETE", _FILE, "file", done="deleted"),
    "xero.list_file_associations": _Route(
        "GET", f"{_FILE}/Associations", "associations", "ObjectId", many=True
    ),
    "xero.create_file_association": _Route(
        "POST",
        f"{_FILE}/Associations",
        "association",
        "ObjectId",
        body=ASSOCIATION_BODY,
    ),
    "xero.delete_file_association": _Route(
        "DELETE", f"{_FILE}/Associations/{{object_id}}", "association", done="deleted"
    ),
    "xero.list_object_associations": _Route(
        "GET",
        f"{FILES_API}/Associations/{{object_id}}",
        "associations",
        "FileId",
        query=(("page", "page"), ("page_size", "pagesize"), *_FILES_SORT),
        many=True,
    ),
    "xero.count_associations": _Route(
        "GET",
        f"{FILES_API}/Associations/Count",
        "counts",
        query=(("object_ids", "ObjectIds"),),
        raw=True,
    ),
    "xero.list_folders": _Route(
        "GET", _FOLDER, "folders", "Id", query=(("sort", "sort"),), many=True
    ),
    "xero.get_folder": _Route("GET", f"{_FOLDER}/{{folder_id}}", "folder", "Id"),
    "xero.create_folder": _Route("POST", _FOLDER, "folder", "Id", body=FOLDER_BODY),
    "xero.update_folder": _Route(
        "PUT", f"{_FOLDER}/{{folder_id}}", "folder", "Id", body=FOLDER_BODY
    ),
    "xero.delete_folder": _Route(
        "DELETE", f"{_FOLDER}/{{folder_id}}", "folder", done="deleted"
    ),
    "xero.get_inbox": _Route("GET", f"{FILES_API}/Inbox", "folder", "Id"),
}

# -- Payroll AU, UK and NZ -----------------------------------------------------

PAYROLL_AU = "/payroll.xro/1.0"
PAYROLL_V2 = "/payroll.xro/2.0"


def _obj(fields: tuple) -> Callable[[dict], dict]:
    return lambda value: _build(value, fields)


@dataclass(frozen=True)
class _ListBody:
    """Sends one array param as the whole request body."""

    param: str
    fields: tuple
    money: bool = False

    def build(self, params: dict, *, creating: bool) -> list:
        rows = _required(params, self.param)
        if not isinstance(rows, list) or not rows:
            raise ExecutionError(BAD_REQUEST, f"{self.param} must be a non-empty list")
        if not all(isinstance(row, dict) for row in rows):
            raise ExecutionError(BAD_REQUEST, f"invalid value for {self.param}")
        return [_build(row, self.fields) for row in rows]


_AU_EARNINGS_LINE = (
    ("earnings_rate_id", "EarningsRateID"),
    ("calculation_type", "CalculationType"),
    ("annual_salary", "AnnualSalary", float),
    ("number_of_units_per_week", "NumberOfUnitsPerWeek", float),
    ("rate_per_unit", "RatePerUnit", float),
    ("normal_number_of_units", "NormalNumberOfUnits", float),
    ("amount", "Amount", float),
    ("number_of_units", "NumberOfUnits", float),
    ("fixed_amount", "FixedAmount", float),
)
_AU_DEDUCTION_LINE = (
    ("deduction_type_id", "DeductionTypeID"),
    ("calculation_type", "CalculationType"),
    ("amount", "Amount", float),
    ("percentage", "Percentage", float),
    ("number_of_units", "NumberOfUnits", float),
)
_AU_SUPER_LINE = (
    ("super_membership_id", "SuperMembershipID"),
    ("contribution_type", "ContributionType"),
    ("calculation_type", "CalculationType"),
    ("minimum_monthly_earnings", "MinimumMonthlyEarnings", float),
    ("expense_account_code", "ExpenseAccountCode"),
    ("liability_account_code", "LiabilityAccountCode"),
    ("percentage", "Percentage", float),
    ("amount", "Amount", float),
)
_AU_REIMBURSEMENT_LINE = (
    ("reimbursement_type_id", "ReimbursementTypeID"),
    ("amount", "Amount", float),
    ("description", "Description"),
    ("expense_account", "ExpenseAccount"),
)
_AU_LEAVE_LINE = (
    ("leave_type_id", "LeaveTypeID"),
    ("calculation_type", "CalculationType"),
    ("number_of_units", "NumberOfUnits", float),
    ("annual_number_of_units", "AnnualNumberOfUnits", float),
    ("full_time_number_of_units_per_period", "FullTimeNumberOfUnitsPerPeriod", float),
    ("is_qualifying_earnings", "IsQualifyingEarnings"),
)
_AU_TEMPLATE_LINES = (
    ("earnings_lines", "EarningsLines", _rows(_AU_EARNINGS_LINE)),
    ("deduction_lines", "DeductionLines", _rows(_AU_DEDUCTION_LINE)),
    ("super_lines", "SuperLines", _rows(_AU_SUPER_LINE)),
    ("reimbursement_lines", "ReimbursementLines", _rows(_AU_REIMBURSEMENT_LINE)),
)
_AU_PAY_TEMPLATE = (
    *_AU_TEMPLATE_LINES,
    ("leave_lines", "LeaveLines", _rows(_AU_LEAVE_LINE)),
)
_AU_OPENING_BALANCES = (
    ("opening_balance_date", "OpeningBalanceDate"),
    ("tax", "Tax"),
    *_AU_TEMPLATE_LINES,
    (
        "leave_lines",
        "LeaveLines",
        _rows((("leave_type_id", "LeaveTypeID"), ("number_of_units", "NumberOfUnits"))),
    ),
)
_AU_TAX_DECLARATION = (
    ("employment_basis", "EmploymentBasis"),
    ("tfn_exemption_type", "TFNExemptionType"),
    ("tax_file_number", "TaxFileNumber"),
    ("abn", "ABN"),
    ("australian_resident_for_tax_purposes", "AustralianResidentForTaxPurposes"),
    ("residency_status", "ResidencyStatus"),
    ("tax_free_threshold_claimed", "TaxFreeThresholdClaimed"),
    ("tax_offset_estimated_amount", "TaxOffsetEstimatedAmount", float),
    ("has_help_debt", "HasHELPDebt"),
    ("has_sfss_debt", "HasSFSSDebt"),
    ("has_trade_support_loan_debt", "HasTradeSupportLoanDebt"),
    ("has_student_startup_loan", "HasStudentStartupLoan"),
    ("has_loan_or_student_debt", "HasLoanOrStudentDebt"),
    (
        "upward_variation_tax_withholding_amount",
        "UpwardVariationTaxWithholdingAmount",
        float,
    ),
    ("eligible_to_receive_leave_loading", "EligibleToReceiveLeaveLoading"),
    (
        "approved_withholding_variation_percentage",
        "ApprovedWithholdingVariationPercentage",
        float,
    ),
)
_AU_BANK_ACCOUNT = (
    ("statement_text", "StatementText"),
    ("account_name", "AccountName"),
    ("bsb", "BSB"),
    ("account_number", "AccountNumber"),
    ("remainder", "Remainder"),
    ("amount", "Amount", float),
)
_AU_SUPER_MEMBERSHIP = (
    ("super_membership_id", "SuperMembershipID"),
    ("super_fund_id", "SuperFundID"),
    ("employee_number", "EmployeeNumber"),
)
AU_EMPLOYEE_BODY = _Body(
    (
        ("employee_id", "EmployeeID"),
        ("first_name", "FirstName"),
        ("last_name", "LastName"),
        ("date_of_birth", "DateOfBirth"),
        ("title", "Title"),
        ("middle_names", "MiddleNames"),
        ("email", "Email"),
        ("gender", "Gender"),
        ("phone", "Phone"),
        ("mobile", "Mobile"),
        ("start_date", "StartDate"),
        ("job_title", "JobTitle"),
        ("classification", "Classification"),
        ("ordinary_earnings_rate_id", "OrdinaryEarningsRateID"),
        ("payroll_calendar_id", "PayrollCalendarID"),
        ("employee_group_name", "EmployeeGroupName"),
        ("is_authorised_to_approve_leave", "IsAuthorisedToApproveLeave"),
        ("is_authorised_to_approve_timesheets", "IsAuthorisedToApproveTimesheets"),
        ("termination_date", "TerminationDate"),
        ("termination_reason", "TerminationReason"),
        ("income_type", "IncomeType"),
        ("employment_type", "EmploymentType"),
        ("country_of_residence", "CountryOfResidence"),
        ("status", "Status"),
        ("address_line1", "HomeAddress.AddressLine1"),
        ("address_line2", "HomeAddress.AddressLine2"),
        ("city", "HomeAddress.City"),
        ("region", "HomeAddress.Region"),
        ("postal_code", "HomeAddress.PostalCode"),
        ("country", "HomeAddress.Country"),
        ("tax_declaration", "TaxDeclaration", _obj(_AU_TAX_DECLARATION)),
        ("bank_accounts", "BankAccounts", _rows(_AU_BANK_ACCOUNT)),
        ("super_memberships", "SuperMemberships", _rows(_AU_SUPER_MEMBERSHIP)),
        ("pay_template", "PayTemplate", _obj(_AU_PAY_TEMPLATE)),
        ("opening_balances", "OpeningBalances", _obj(_AU_OPENING_BALANCES)),
    ),
    required=("first_name", "last_name", "date_of_birth"),
)
AU_LEAVE_APPLICATION_BODY = _Body(
    (
        ("leave_application_id", "LeaveApplicationID"),
        ("employee_id", "EmployeeID"),
        ("leave_type_id", "LeaveTypeID"),
        ("title", "Title"),
        ("start_date", "StartDate"),
        ("end_date", "EndDate"),
        ("description", "Description"),
        ("pay_out_type", "PayOutType"),
        (
            "leave_periods",
            "LeavePeriods",
            _rows(
                (
                    ("number_of_units", "NumberOfUnits", float),
                    ("pay_period_start_date", "PayPeriodStartDate"),
                    ("pay_period_end_date", "PayPeriodEndDate"),
                )
            ),
        ),
    ),
    required=("employee_id", "leave_type_id", "title", "start_date", "end_date"),
)
_AU_EARNINGS_RATE = (
    ("earnings_rate_id", "EarningsRateID"),
    ("name", "Name"),
    ("account_code", "AccountCode"),
    ("type_of_units", "TypeOfUnits"),
    ("earnings_type", "EarningsType"),
    ("rate_type", "RateType"),
    ("rate_per_unit", "RatePerUnit"),
    ("multiplier", "Multiplier", float),
    ("amount", "Amount", float),
    ("accrue_leave", "AccrueLeave"),
    ("is_exempt_from_tax", "IsExemptFromTax"),
    ("is_exempt_from_super", "IsExemptFromSuper"),
    ("is_reportable_as_w1", "IsReportableAsW1"),
    ("is_qualifying_earnings", "IsQualifyingEarnings"),
    ("allowance_type", "AllowanceType"),
    ("current_record", "CurrentRecord"),
)
_AU_DEDUCTION_TYPE = (
    ("deduction_type_id", "DeductionTypeID"),
    ("name", "Name"),
    ("account_code", "AccountCode"),
    ("reduces_tax", "ReducesTax"),
    ("reduces_super", "ReducesSuper"),
    ("is_exempt_from_w1", "IsExemptFromW1"),
    ("deduction_category", "DeductionCategory"),
    ("current_record", "CurrentRecord"),
)
_AU_LEAVE_TYPE = (
    ("leave_type_id", "LeaveTypeID"),
    ("name", "Name"),
    ("type_of_units", "TypeOfUnits"),
    ("normal_entitlement", "NormalEntitlement", float),
    ("leave_loading_rate", "LeaveLoadingRate", float),
    ("is_paid_leave", "IsPaidLeave"),
    ("show_on_payslip", "ShowOnPayslip"),
    ("is_qualifying_earnings", "IsQualifyingEarnings"),
    ("leave_category_code", "LeaveCategoryCode"),
    ("current_record", "CurrentRecord"),
)
_AU_REIMBURSEMENT_TYPE = (
    ("reimbursement_type_id", "ReimbursementTypeID"),
    ("name", "Name"),
    ("account_code", "AccountCode"),
    ("current_record", "CurrentRecord"),
)
AU_PAY_ITEMS_BODY = _Body(
    (
        ("earnings_rates", "EarningsRates", _rows(_AU_EARNINGS_RATE)),
        ("deduction_types", "DeductionTypes", _rows(_AU_DEDUCTION_TYPE)),
        ("leave_types", "LeaveTypes", _rows(_AU_LEAVE_TYPE)),
        ("reimbursement_types", "ReimbursementTypes", _rows(_AU_REIMBURSEMENT_TYPE)),
    ),
)
AU_PAYROLL_CALENDAR_BODY = _Body(
    (
        ("name", "Name"),
        ("calendar_type", "CalendarType"),
        ("start_date", "StartDate"),
        ("payment_date", "PaymentDate"),
        ("reference_date", "ReferenceDate"),
    ),
    required=("name", "calendar_type", "start_date", "payment_date"),
)
AU_PAY_RUN_BODY = _Body(
    (("payroll_calendar_id", "PayrollCalendarID"),),
    required=("payroll_calendar_id",),
)
AU_PAY_RUN_UPDATE_BODY = _Body(
    (
        ("pay_run_id", "PayRunID"),
        ("pay_run_status", "PayRunStatus"),
        ("payslip_message", "PayslipMessage"),
    ),
    money=True,
)
AU_PAYSLIP_BODY = _Body(
    (
        ("earnings_lines", "EarningsLines", _rows(_AU_EARNINGS_LINE)),
        (
            "leave_earnings_lines",
            "LeaveEarningsLines",
            _rows(
                (
                    ("earnings_rate_id", "EarningsRateID"),
                    ("rate_per_unit", "RatePerUnit", float),
                    ("number_of_units", "NumberOfUnits", float),
                    ("pay_out_type", "PayOutType"),
                )
            ),
        ),
        (
            "timesheet_earnings_lines",
            "TimesheetEarningsLines",
            _rows(_AU_EARNINGS_LINE),
        ),
        ("deduction_lines", "DeductionLines", _rows(_AU_DEDUCTION_LINE)),
        (
            "leave_accrual_lines",
            "LeaveAccrualLines",
            _rows(
                (
                    ("leave_type_id", "LeaveTypeID"),
                    ("number_of_units", "NumberOfUnits", float),
                    ("auto_calculate", "AutoCalculate"),
                )
            ),
        ),
        ("reimbursement_lines", "ReimbursementLines", _rows(_AU_REIMBURSEMENT_LINE)),
        ("superannuation_lines", "SuperannuationLines", _rows(_AU_SUPER_LINE)),
        (
            "tax_lines",
            "TaxLines",
            _rows(
                (
                    ("payslip_tax_line_id", "PayslipTaxLineID"),
                    ("amount", "Amount", float),
                    ("tax_type_name", "TaxTypeName"),
                    ("description", "Description"),
                    ("manual_tax_type", "ManualTaxType"),
                    ("liability_account", "LiabilityAccount"),
                )
            ),
        ),
    ),
)
AU_SUPERFUND_BODY = _Body(
    (
        ("superfund_id", "SuperFundID"),
        ("type", "Type"),
        ("name", "Name"),
        ("abn", "ABN"),
        ("bsb", "BSB"),
        ("account_number", "AccountNumber"),
        ("account_name", "AccountName"),
        ("electronic_service_address", "ElectronicServiceAddress"),
        ("employer_number", "EmployerNumber"),
        ("spin", "SPIN"),
        ("usi", "USI"),
    ),
    required=("type",),
)
AU_TIMESHEET_BODY = _Body(
    (
        ("timesheet_id", "TimesheetID"),
        ("employee_id", "EmployeeID"),
        ("start_date", "StartDate"),
        ("end_date", "EndDate"),
        ("status", "Status"),
        (
            "timesheet_lines",
            "TimesheetLines",
            _rows(
                (
                    ("earnings_rate_id", "EarningsRateID"),
                    ("tracking_item_id", "TrackingItemID"),
                    ("number_of_units", "NumberOfUnits"),
                )
            ),
        ),
    ),
    required=("employee_id", "start_date", "end_date"),
)

_AU_LIST = (("where", "where"), ("order", "order"))
_AU_PAGE = ("page", "")
_AU_EMPLOYEE = f"{PAYROLL_AU}/Employees"
_AU_LEAVE = f"{PAYROLL_AU}/LeaveApplications"
_AU_LEAVE_ONE = f"{_AU_LEAVE}/{{leave_application_id}}"
_AU_CALENDAR = f"{PAYROLL_AU}/PayrollCalendars"
_AU_PAY_RUN = f"{PAYROLL_AU}/PayRuns"
_AU_SUPERFUND = f"{PAYROLL_AU}/Superfunds"
_AU_TIMESHEET = f"{PAYROLL_AU}/Timesheets"


def _au_list(path: str, out: str, id_field: str, items: str) -> _Route:
    return _Route(
        "GET",
        path,
        out,
        id_field,
        query=_AU_LIST,
        many=True,
        items=items,
        paged=_AU_PAGE,
    )


def _au_write(
    method: str, path: str, out: str, id_field: str, items: str, body: _Body, **kw
) -> _Route:
    return _Route(method, path, out, id_field, items=items, body=body, array=True, **kw)


ROUTES.update(
    {
        "xero.list_payroll_au_employees": _au_list(
            _AU_EMPLOYEE, "employees", "EmployeeID", "Employees"
        ),
        "xero.get_payroll_au_employee": _Route(
            "GET",
            f"{_AU_EMPLOYEE}/{{employee_id}}",
            "employee",
            "EmployeeID",
            items="Employees",
        ),
        "xero.create_payroll_au_employee": _au_write(
            "POST",
            _AU_EMPLOYEE,
            "employee",
            "EmployeeID",
            "Employees",
            AU_EMPLOYEE_BODY,
        ),
        "xero.update_payroll_au_employee": _au_write(
            "POST",
            f"{_AU_EMPLOYEE}/{{employee_id}}",
            "employee",
            "EmployeeID",
            "Employees",
            AU_EMPLOYEE_BODY,
            partial=True,
        ),
        "xero.list_payroll_au_leave_applications": _au_list(
            _AU_LEAVE, "leave_applications", "LeaveApplicationID", "LeaveApplications"
        ),
        "xero.list_payroll_au_leave_applications_with_periods": _au_list(
            f"{_AU_LEAVE}/v2",
            "leave_applications",
            "LeaveApplicationID",
            "LeaveApplications",
        ),
        "xero.get_payroll_au_leave_application": _Route(
            "GET",
            _AU_LEAVE_ONE,
            "leave_application",
            "LeaveApplicationID",
            items="LeaveApplications",
        ),
        "xero.create_payroll_au_leave_application": _au_write(
            "POST",
            _AU_LEAVE,
            "leave_application",
            "LeaveApplicationID",
            "LeaveApplications",
            AU_LEAVE_APPLICATION_BODY,
        ),
        "xero.update_payroll_au_leave_application": _au_write(
            "POST",
            _AU_LEAVE_ONE,
            "leave_application",
            "LeaveApplicationID",
            "LeaveApplications",
            AU_LEAVE_APPLICATION_BODY,
            partial=True,
        ),
        "xero.approve_payroll_au_leave_application": _Route(
            "POST",
            f"{_AU_LEAVE_ONE}/approve",
            "leave_application",
            "LeaveApplicationID",
            items="LeaveApplications",
        ),
        "xero.reject_payroll_au_leave_application": _Route(
            "POST",
            f"{_AU_LEAVE_ONE}/reject",
            "leave_application",
            "LeaveApplicationID",
            items="LeaveApplications",
        ),
        "xero.list_payroll_au_pay_items": _Route(
            "GET",
            f"{PAYROLL_AU}/PayItems",
            "pay_items",
            query=_AU_LIST,
            items="PayItems",
        ),
        "xero.update_payroll_au_pay_items": _Route(
            "POST",
            f"{PAYROLL_AU}/PayItems",
            "pay_items",
            items="PayItems",
            body=AU_PAY_ITEMS_BODY,
        ),
        "xero.list_payroll_au_payroll_calendars": _au_list(
            _AU_CALENDAR, "payroll_calendars", "PayrollCalendarID", "PayrollCalendars"
        ),
        "xero.get_payroll_au_payroll_calendar": _Route(
            "GET",
            f"{_AU_CALENDAR}/{{payroll_calendar_id}}",
            "payroll_calendar",
            "PayrollCalendarID",
            items="PayrollCalendars",
        ),
        "xero.create_payroll_au_payroll_calendar": _au_write(
            "POST",
            _AU_CALENDAR,
            "payroll_calendar",
            "PayrollCalendarID",
            "PayrollCalendars",
            AU_PAYROLL_CALENDAR_BODY,
        ),
        "xero.list_payroll_au_pay_runs": _au_list(
            _AU_PAY_RUN, "pay_runs", "PayRunID", "PayRuns"
        ),
        "xero.get_payroll_au_pay_run": _Route(
            "GET",
            f"{_AU_PAY_RUN}/{{pay_run_id}}",
            "pay_run",
            "PayRunID",
            items="PayRuns",
        ),
        "xero.create_payroll_au_pay_run": _au_write(
            "POST", _AU_PAY_RUN, "pay_run", "PayRunID", "PayRuns", AU_PAY_RUN_BODY
        ),
        "xero.update_payroll_au_pay_run": _au_write(
            "POST",
            f"{_AU_PAY_RUN}/{{pay_run_id}}",
            "pay_run",
            "PayRunID",
            "PayRuns",
            AU_PAY_RUN_UPDATE_BODY,
            partial=True,
        ),
        "xero.get_payroll_au_payslip": _Route(
            "GET",
            f"{PAYROLL_AU}/Payslip/{{payslip_id}}",
            "payslip",
            "PayslipID",
            items="Payslip",
        ),
        "xero.update_payroll_au_payslip": _au_write(
            "POST",
            f"{PAYROLL_AU}/Payslip/{{payslip_id}}",
            "payslip",
            "PayslipID",
            "Payslips",
            AU_PAYSLIP_BODY,
        ),
        "xero.get_payroll_au_settings": _Route(
            "GET", f"{PAYROLL_AU}/Settings", "settings", items="Settings"
        ),
        "xero.list_payroll_au_superfunds": _au_list(
            _AU_SUPERFUND, "superfunds", "SuperFundID", "SuperFunds"
        ),
        "xero.get_payroll_au_superfund": _Route(
            "GET",
            f"{_AU_SUPERFUND}/{{superfund_id}}",
            "superfund",
            "SuperFundID",
            items="SuperFunds",
        ),
        "xero.create_payroll_au_superfund": _au_write(
            "POST",
            _AU_SUPERFUND,
            "superfund",
            "SuperFundID",
            "SuperFunds",
            AU_SUPERFUND_BODY,
        ),
        "xero.update_payroll_au_superfund": _au_write(
            "POST",
            f"{_AU_SUPERFUND}/{{superfund_id}}",
            "superfund",
            "SuperFundID",
            "SuperFunds",
            AU_SUPERFUND_BODY,
            partial=True,
        ),
        "xero.list_payroll_au_superfund_products": _Route(
            "GET",
            f"{PAYROLL_AU}/SuperfundProducts",
            "products",
            "USI",
            query=(("abn", "ABN"), ("usi", "USI")),
            many=True,
            items="SuperFundProducts",
        ),
        "xero.list_payroll_au_timesheets": _au_list(
            _AU_TIMESHEET, "timesheets", "TimesheetID", "Timesheets"
        ),
        "xero.get_payroll_au_timesheet": _Route(
            "GET",
            f"{_AU_TIMESHEET}/{{timesheet_id}}",
            "timesheet",
            "TimesheetID",
            items="Timesheet",
        ),
        "xero.create_payroll_au_timesheet": _au_write(
            "POST",
            _AU_TIMESHEET,
            "timesheet",
            "TimesheetID",
            "Timesheets",
            AU_TIMESHEET_BODY,
        ),
        "xero.update_payroll_au_timesheet": _au_write(
            "POST",
            f"{_AU_TIMESHEET}/{{timesheet_id}}",
            "timesheet",
            "TimesheetID",
            "Timesheets",
            AU_TIMESHEET_BODY,
            partial=True,
        ),
    }
)

_V2_ADDRESS = (
    ("address_line1", "address.addressLine1"),
    ("address_line2", "address.addressLine2"),
    ("city", "address.city"),
    ("post_code", "address.postCode"),
    ("country_name", "address.countryName"),
)
_V2_EMPLOYEE = (
    ("title", "title"),
    ("first_name", "firstName"),
    ("last_name", "lastName"),
    ("date_of_birth", "dateOfBirth"),
    ("gender", "gender"),
    ("email", "email"),
    ("phone_number", "phoneNumber"),
    ("start_date", "startDate"),
    ("end_date", "endDate"),
    ("payroll_calendar_id", "payrollCalendarID"),
    *_V2_ADDRESS,
)
_UK_NI_CATEGORY = (
    ("ni_category", "niCategory"),
    ("workplace_postcode", "workplacePostcode"),
    ("start_date", "startDate"),
    ("date_first_employed_as_civilian", "dateFirstEmployedAsCivilian"),
)
_UK_CONTRACT = (
    ("start_date", "startDate"),
    ("employment_status", "employmentStatus"),
    ("contract_type", "contractType"),
    ("is_fixed_term", "isFixedTerm"),
    ("fixed_term_end_date", "fixedTermEndDate"),
)
_ADDRESS_REQUIRED = ("address_line1", "city", "post_code")
UK_EMPLOYEE_BODY = _Body(
    (
        *_V2_EMPLOYEE,
        ("national_insurance_number", "nationalInsuranceNumber"),
        ("is_off_payroll_worker", "isOffPayrollWorker"),
        ("ni_categories", "niCategories", _rows(_UK_NI_CATEGORY)),
        ("contracts", "contracts", _rows(_UK_CONTRACT)),
    ),
    required=(
        "title",
        "first_name",
        "last_name",
        "date_of_birth",
        "gender",
        *_ADDRESS_REQUIRED,
    ),
)
NZ_EMPLOYEE_BODY = _Body(
    (
        *_V2_EMPLOYEE,
        ("address_suburb", "address.suburb"),
        ("job_title", "jobTitle"),
        ("engagement_type", "engagementType"),
        ("fixed_term_end_date", "fixedTermEndDate"),
    ),
    required=("first_name", "last_name", "date_of_birth", *_ADDRESS_REQUIRED),
)
UK_EMPLOYMENT_BODY = _Body(
    (
        ("payroll_calendar_id", "payrollCalendarID"),
        ("start_date", "startDate"),
        ("employee_number", "employeeNumber"),
        ("ni_categories", "niCategories", _rows(_UK_NI_CATEGORY)),
        ("contracts", "contracts", _rows(_UK_CONTRACT)),
    ),
    required=("payroll_calendar_id", "start_date", "employee_number", "ni_categories"),
)
NZ_EMPLOYMENT_BODY = _Body(
    (
        ("payroll_calendar_id", "payrollCalendarID"),
        ("start_date", "startDate"),
        ("engagement_type", "engagementType"),
        ("fixed_term_end_date", "fixedTermEndDate"),
    ),
    required=("payroll_calendar_id", "start_date", "engagement_type"),
)
V2_LEAVE_BODY = _Body(
    (
        ("leave_type_id", "leaveTypeID"),
        ("description", "description"),
        ("start_date", "startDate"),
        ("end_date", "endDate"),
        (
            "periods",
            "periods",
            _rows(
                (
                    ("period_start_date", "periodStartDate"),
                    ("period_end_date", "periodEndDate"),
                    ("number_of_units", "numberOfUnits", float),
                    ("period_status", "periodStatus"),
                )
            ),
        ),
    ),
    required=("leave_type_id", "description", "start_date", "end_date"),
)
_V2_EMPLOYEE_LEAVE_TYPE = (
    ("leave_type_id", "leaveTypeID"),
    ("schedule_of_accrual", "scheduleOfAccrual"),
    ("maximum_to_accrue", "maximumToAccrue", float),
    ("opening_balance", "openingBalance", float),
    ("rate_accrued_hourly", "rateAccruedHourly", float),
    ("schedule_of_accrual_date", "scheduleOfAccrualDate"),
)
UK_EMPLOYEE_LEAVE_TYPE_BODY = _Body(
    (
        *_V2_EMPLOYEE_LEAVE_TYPE,
        ("hours_accrued_annually", "hoursAccruedAnnually", float),
    ),
    required=("leave_type_id", "schedule_of_accrual"),
)
NZ_EMPLOYEE_LEAVE_TYPE_BODY = _Body(
    (
        *_V2_EMPLOYEE_LEAVE_TYPE,
        ("units_accrued_annually", "unitsAccruedAnnually", float),
        ("type_of_units_to_accrue", "typeOfUnitsToAccrue"),
        ("opening_balance_type_of_units", "openingBalanceTypeOfUnits"),
        ("percentage_of_gross_earnings", "percentageOfGrossEarnings", float),
        ("include_holiday_pay_every_pay", "includeHolidayPayEveryPay"),
        ("show_annual_leave_in_advance", "showAnnualLeaveInAdvance"),
        ("annual_leave_total_amount_paid", "annualLeaveTotalAmountPaid", float),
    ),
    required=("leave_type_id", "schedule_of_accrual"),
)
_V2_BANK_ACCOUNT = (
    ("account_name", "accountName"),
    ("account_number", "accountNumber"),
    ("sort_code", "sortCode"),
)
UK_PAYMENT_METHOD_BODY = _Body(
    (
        ("payment_method", "paymentMethod"),
        ("bank_accounts", "bankAccounts", _rows(_V2_BANK_ACCOUNT)),
    ),
    required=("payment_method",),
)
NZ_PAYMENT_METHOD_BODY = _Body(
    (
        ("payment_method", "paymentMethod"),
        (
            "bank_accounts",
            "bankAccounts",
            _rows(
                (
                    *_V2_BANK_ACCOUNT,
                    ("particulars", "particulars"),
                    ("code", "code"),
                    ("reference", "reference"),
                    ("dollar_amount", "dollarAmount", float),
                    ("calculation_type", "calculationType"),
                )
            ),
        ),
    ),
    required=("payment_method",),
)
_V2_EARNINGS_TEMPLATE = (
    ("earnings_rate_id", "earningsRateID"),
    ("rate_per_unit", "ratePerUnit", float),
    ("number_of_units", "numberOfUnits", float),
    ("fixed_amount", "fixedAmount", float),
    ("name", "name"),
)
V2_EARNINGS_TEMPLATE_BODY = _Body(_V2_EARNINGS_TEMPLATE, required=("earnings_rate_id",))
V2_EARNINGS_TEMPLATES_BODY = _ListBody("earnings_templates", _V2_EARNINGS_TEMPLATE)
_V2_DEDUCTION = (
    ("deduction_name", "deductionName"),
    ("deduction_category", "deductionCategory"),
    ("liability_account_id", "liabilityAccountId"),
    ("standard_amount", "standardAmount", float),
    ("current_record", "currentRecord"),
)
UK_DEDUCTION_BODY = _Body(
    (
        *_V2_DEDUCTION,
        ("calculation_type", "calculationType"),
        ("percentage", "percentage", float),
        ("reduces_super_liability", "reducesSuperLiability"),
        ("reduces_tax_liability", "reducesTaxLiability"),
        ("subject_to_nic", "subjectToNIC"),
        ("subject_to_tax", "subjectToTax"),
        ("is_reduced_by_basic_rate", "isReducedByBasicRate"),
        ("apply_to_pension_calculations", "applyToPensionCalculations"),
        ("is_calculating_on_qualifying_earnings", "isCalculatingOnQualifyingEarnings"),
        ("is_pension", "isPension"),
    ),
    required=("deduction_name", "liability_account_id"),
)
NZ_DEDUCTION_BODY = _Body(
    _V2_DEDUCTION,
    required=("deduction_name", "deduction_category", "liability_account_id"),
)
V2_EARNINGS_RATE_BODY = _Body(
    (
        ("name", "name"),
        ("earnings_type", "earningsType"),
        ("rate_type", "rateType"),
        ("type_of_units", "typeOfUnits"),
        ("expense_account_id", "expenseAccountID"),
        ("rate_per_unit", "ratePerUnit", float),
        ("multiple_of_ordinary_earnings_rate", "multipleOfOrdinaryEarningsRate", float),
        ("fixed_amount", "fixedAmount", float),
        ("current_record", "currentRecord"),
    ),
    required=(
        "name",
        "earnings_type",
        "rate_type",
        "type_of_units",
        "expense_account_id",
    ),
)
_V2_LEAVE_TYPE = (
    ("name", "name"),
    ("is_paid_leave", "isPaidLeave"),
    ("show_on_payslip", "showOnPayslip"),
    ("is_active", "isActive"),
)
_V2_LEAVE_TYPE_REQUIRED = ("name", "is_paid_leave", "show_on_payslip")
UK_LEAVE_TYPE_BODY = _Body(
    (*_V2_LEAVE_TYPE, ("is_statutory_leave", "isStatutoryLeave")),
    required=_V2_LEAVE_TYPE_REQUIRED,
)
NZ_LEAVE_TYPE_BODY = _Body(
    (
        *_V2_LEAVE_TYPE,
        ("type_of_units", "typeOfUnits"),
        ("type_of_units_to_accrue", "typeOfUnitsToAccrue"),
    ),
    required=_V2_LEAVE_TYPE_REQUIRED,
)
_V2_REIMBURSEMENT = (
    ("name", "name"),
    ("account_id", "accountID"),
    ("current_record", "currentRecord"),
)
UK_REIMBURSEMENT_BODY = _Body(_V2_REIMBURSEMENT, required=("name", "account_id"))
NZ_REIMBURSEMENT_BODY = _Body(
    (
        *_V2_REIMBURSEMENT,
        ("reimbursement_category", "reimbursementCategory"),
        ("calculation_type", "calculationType"),
        ("standard_amount", "standardAmount", str),
        ("standard_type_of_units", "standardTypeOfUnits"),
        ("standard_rate_per_unit", "standardRatePerUnit", float),
    ),
    required=("name", "account_id"),
)
_V2_TIMESHEET_LINE = (
    ("date", "date"),
    ("earnings_rate_id", "earningsRateID"),
    ("tracking_item_id", "trackingItemID"),
    ("number_of_units", "numberOfUnits", float),
)
V2_TIMESHEET_BODY = _Body(
    (
        ("payroll_calendar_id", "payrollCalendarID"),
        ("employee_id", "employeeID"),
        ("start_date", "startDate"),
        ("end_date", "endDate"),
        ("timesheet_lines", "timesheetLines", _rows(_V2_TIMESHEET_LINE)),
    ),
    required=("payroll_calendar_id", "employee_id", "start_date", "end_date"),
)
V2_TIMESHEET_LINE_BODY = _Body(
    _V2_TIMESHEET_LINE, required=("date", "earnings_rate_id", "number_of_units")
)
V2_PAY_RUN_CALENDAR_BODY = _Body(
    (
        ("name", "name"),
        ("calendar_type", "calendarType"),
        ("period_start_date", "periodStartDate"),
        ("payment_date", "paymentDate"),
    ),
    required=("name", "calendar_type", "period_start_date", "payment_date"),
)
_V2_SALARY = (
    ("earnings_rate_id", "earningsRateID"),
    ("number_of_units_per_week", "numberOfUnitsPerWeek", float),
    ("rate_per_unit", "ratePerUnit", float),
    ("number_of_units_per_day", "numberOfUnitsPerDay", float),
    ("effective_from", "effectiveFrom"),
    ("annual_salary", "annualSalary", float),
    ("status", "status"),
    ("payment_type", "paymentType"),
)
_V2_SALARY_REQUIRED = (
    "earnings_rate_id",
    "number_of_units_per_week",
    "effective_from",
    "annual_salary",
    "status",
    "payment_type",
)
UK_SALARY_BODY = _Body(_V2_SALARY, required=_V2_SALARY_REQUIRED)
NZ_SALARY_BODY = _Body(
    (
        *_V2_SALARY,
        ("days_per_week", "daysPerWeek", float),
        ("work_pattern_type", "workPatternType"),
    ),
    required=(*_V2_SALARY_REQUIRED, "number_of_units_per_day"),
)
UK_OPENING_BALANCES_BODY = _Body(
    (
        ("statutory_adoption_pay", "statutoryAdoptionPay", float),
        ("statutory_maternity_pay", "statutoryMaternityPay", float),
        ("statutory_paternity_pay", "statutoryPaternityPay", float),
        ("statutory_shared_parental_pay", "statutorySharedParentalPay", float),
        ("statutory_sick_pay", "statutorySickPay", float),
        ("prior_employee_number", "priorEmployeeNumber", float),
    ),
)
UK_SICK_LEAVE_BODY = _Body(
    (
        ("employee_id", "employeeID"),
        ("leave_type_id", "leaveTypeID"),
        ("start_date", "startDate"),
        ("end_date", "endDate"),
        ("work_pattern", "workPattern"),
        ("is_pregnancy_related", "isPregnancyRelated"),
        ("sufficient_notice", "sufficientNotice"),
    ),
    required=(
        "employee_id",
        "leave_type_id",
        "start_date",
        "end_date",
        "work_pattern",
        "is_pregnancy_related",
        "sufficient_notice",
    ),
)
UK_BENEFIT_BODY = _Body(
    (
        ("name", "name"),
        ("category", "category"),
        ("liability_account_id", "liabilityAccountId"),
        ("expense_account_id", "expenseAccountId"),
        ("calculation_type", "calculationType"),
        ("percentage", "percentage", float),
        ("standard_amount", "standardAmount", float),
        ("subject_to_nic", "subjectToNIC"),
        ("subject_to_pension", "subjectToPension"),
        ("subject_to_tax", "subjectToTax"),
        ("is_calculating_on_qualifying_earnings", "isCalculatingOnQualifyingEarnings"),
        ("show_balance_to_employee", "showBalanceToEmployee"),
        ("current_record", "currentRecord"),
    ),
    required=(
        "name",
        "category",
        "liability_account_id",
        "expense_account_id",
        "calculation_type",
        "percentage",
    ),
)
NZ_TAX_BODY = _Body(
    (
        ("ird_number", "irdNumber"),
        ("tax_code", "taxCode"),
        ("special_tax_rate_percentage", "specialTaxRatePercentage", float),
        ("has_special_student_loan_rate", "hasSpecialStudentLoanRate"),
        (
            "special_student_loan_rate_percentage",
            "specialStudentLoanRatePercentage",
            float,
        ),
        ("is_eligible_for_kiwi_saver", "isEligibleForKiwiSaver"),
        ("esct_rate_percentage", "esctRatePercentage", float),
        ("kiwi_saver_contributions", "kiwiSaverContributions"),
        (
            "kiwi_saver_employee_contribution_rate_percentage",
            "kiwiSaverEmployeeContributionRatePercentage",
            float,
        ),
        (
            "kiwi_saver_employer_contribution_rate_percentage",
            "kiwiSaverEmployerContributionRatePercentage",
            float,
        ),
        ("kiwi_saver_opt_out_date", "kiwiSaverOptOutDate"),
        ("has_student_loan_balance", "hasStudentLoanBalance"),
        ("student_loan_balance", "studentLoanBalance", float),
        ("student_loan_as_at", "studentLoanAsAt"),
    ),
)
NZ_OPENING_BALANCES_BODY = _ListBody(
    "opening_balances",
    (
        ("period_end_date", "periodEndDate"),
        ("days_paid", "daysPaid", int),
        ("unpaid_weeks", "unpaidWeeks", int),
        ("gross_earnings", "grossEarnings", float),
    ),
)
NZ_LEAVE_SETUP_BODY = _Body(
    (
        ("include_holiday_pay", "includeHolidayPay"),
        ("holiday_pay_opening_balance", "holidayPayOpeningBalance", float),
        ("annual_leave_opening_balance", "annualLeaveOpeningBalance", float),
        (
            "negative_annual_leave_balance_paid_amount",
            "negativeAnnualLeaveBalancePaidAmount",
            float,
        ),
        ("sick_leave_to_accrue_annually", "SickLeaveToAccrueAnnually", float),
        ("sick_leave_maximum_to_accrue", "SickLeaveMaximumToAccrue", float),
        ("sick_leave_opening_balance", "sickLeaveOpeningBalance", float),
        ("sick_leave_schedule_of_accrual", "SickLeaveScheduleOfAccrual"),
        ("sick_leave_anniversary_date", "SickLeaveAnniversaryDate"),
        ("annual_leave_anniversary_date", "AnnualLeaveAnniversaryDate"),
    ),
)
NZ_SUPERANNUATION_BODY = _Body(
    (
        ("name", "name"),
        ("category", "category"),
        ("liability_account_id", "liabilityAccountId"),
        ("expense_account_id", "expenseAccountId"),
        ("calculation_type", "calculationTypeNZ"),
        ("standard_amount", "standardAmount", float),
        ("percentage", "percentage", float),
        ("company_max", "companyMax", float),
        ("current_record", "currentRecord"),
    ),
    required=("name", "category", "liability_account_id", "expense_account_id"),
)
NZ_PAY_RUN_BODY = _Body(
    (
        ("payroll_calendar_id", "payrollCalendarID"),
        ("period_start_date", "periodStartDate"),
        ("period_end_date", "periodEndDate"),
        ("payment_date", "paymentDate"),
        ("pay_run_type", "payRunType"),
    ),
    required=("payroll_calendar_id",),
)
_NZ_EARNINGS_LINE = (
    ("earnings_line_id", "earningsLineID"),
    ("earnings_rate_id", "earningsRateID"),
    ("rate_per_unit", "ratePerUnit", float),
    ("number_of_units", "numberOfUnits", float),
    ("fixed_amount", "fixedAmount", float),
    ("amount", "amount", float),
)
NZ_PAYSLIP_BODY = _Body(
    (
        ("earnings_lines", "earningsLines", _rows(_NZ_EARNINGS_LINE)),
        ("leave_earnings_lines", "leaveEarningsLines", _rows(_NZ_EARNINGS_LINE)),
        (
            "timesheet_earnings_lines",
            "timesheetEarningsLines",
            _rows(_NZ_EARNINGS_LINE),
        ),
        (
            "deduction_lines",
            "deductionLines",
            _rows(
                (
                    ("deduction_type_id", "deductionTypeID"),
                    ("amount", "amount", float),
                    ("percentage", "percentage", float),
                    ("subject_to_tax", "subjectToTax"),
                )
            ),
        ),
        (
            "reimbursement_lines",
            "reimbursementLines",
            _rows(
                (
                    ("reimbursement_type_id", "reimbursementTypeID"),
                    ("description", "description"),
                    ("amount", "amount", float),
                    ("rate_per_unit", "ratePerUnit", float),
                    ("number_of_units", "numberOfUnits", float),
                )
            ),
        ),
        (
            "superannuation_lines",
            "superannuationLines",
            _rows(
                (
                    ("superannuation_type_id", "superannuationTypeID"),
                    ("amount", "amount", float),
                    ("fixed_amount", "fixedAmount", float),
                    ("percentage", "percentage", float),
                    ("manual_adjustment", "manualAdjustment"),
                )
            ),
        ),
        (
            "statutory_deduction_lines",
            "statutoryDeductionLines",
            _rows(
                (
                    ("statutory_deduction_type_id", "statutoryDeductionTypeID"),
                    ("amount", "amount", float),
                    ("fixed_amount", "fixedAmount", float),
                    ("manual_adjustment", "manualAdjustment"),
                )
            ),
        ),
    ),
)
_WEEKDAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)
NZ_WORKING_PATTERN_BODY = _Body(
    (
        ("effective_from", "effectiveFrom"),
        (
            "working_weeks",
            "workingWeeks",
            _rows(tuple((d, d, float) for d in _WEEKDAYS)),
        ),
    ),
    required=("effective_from", "working_weeks"),
)

_V2_PAGE = ("page", "")
_V2_EMPLOYEE_ONE = f"{PAYROLL_V2}/Employees/{{employee_id}}"
_V2_TIMESHEET = f"{PAYROLL_V2}/Timesheets"
_V2_TIMESHEET_ONE = f"{_V2_TIMESHEET}/{{timesheet_id}}"
_V2_LINE = f"{_V2_TIMESHEET_ONE}/Lines/{{timesheet_line_id}}"
_V2_SALARY_ONE = f"{_V2_EMPLOYEE_ONE}/SalaryAndWages/{{salary_and_wages_id}}"


def _v2_list(path: str, out: str, id_field: str, items: str, **kw) -> _Route:
    return _Route("GET", path, out, id_field, many=True, items=items, **kw)


def _v2_paged(path: str, out: str, id_field: str, items: str, **kw) -> _Route:
    return _v2_list(path, out, id_field, items, paged=_V2_PAGE, **kw)


def _v2_settings(name: str, out: str, id_field: str, items: str, body) -> dict:
    """List, get and create on a /payroll.xro/2.0 settings collection."""
    path = f"{PAYROLL_V2}/{name}"
    one = out[:-1]
    return {
        "list": _v2_paged(path, out, id_field, items),
        "get": _Route("GET", f"{path}/{{{one}_id}}", one, id_field, items=items[:-1]),
        "create": _Route("POST", path, one, id_field, items=items[:-1], body=body),
    }


def _payroll_v2(region: str, bodies: dict, paths: dict) -> dict:
    def cap(verb: str, noun: str) -> str:
        return f"xero.{verb}_payroll_{region}_{noun}"

    routes = {
        cap("list", "employees"): _v2_paged(
            f"{PAYROLL_V2}/Employees",
            "employees",
            "employeeID",
            "employees",
            query=(("filter", "filter"),),
        ),
        cap("get", "employee"): _Route(
            "GET", _V2_EMPLOYEE_ONE, "employee", "employeeID", items="employee"
        ),
        cap("create", "employee"): _Route(
            "POST",
            f"{PAYROLL_V2}/Employees",
            "employee",
            "employeeID",
            items="employee",
            body=bodies["employee"],
        ),
        cap("update", "employee"): _Route(
            "PUT",
            _V2_EMPLOYEE_ONE,
            "employee",
            "employeeID",
            items="employee",
            body=bodies["employee"],
        ),
        cap("create", "employment"): _Route(
            "POST",
            f"{_V2_EMPLOYEE_ONE}/Employment",
            "employment",
            items="employment",
            body=bodies["employment"],
        ),
        cap("get", "employee_tax"): _Route(
            "GET", f"{_V2_EMPLOYEE_ONE}/Tax", "employee_tax", items="employeeTax"
        ),
        cap("list", "employee_leave"): _v2_list(
            f"{_V2_EMPLOYEE_ONE}/Leave", "leave", "leaveID", "leave"
        ),
        cap("create", "employee_leave"): _Route(
            "POST",
            f"{_V2_EMPLOYEE_ONE}/Leave",
            "leave",
            "leaveID",
            items="leave",
            body=V2_LEAVE_BODY,
        ),
        cap("update", "employee_leave"): _Route(
            "PUT",
            f"{_V2_EMPLOYEE_ONE}/Leave/{{leave_id}}",
            "leave",
            "leaveID",
            items="leave",
            body=V2_LEAVE_BODY,
        ),
        cap("delete", "employee_leave"): _Route(
            "DELETE", f"{_V2_EMPLOYEE_ONE}/Leave/{{leave_id}}", "leave", done="deleted"
        ),
        cap("list", "leave_balances"): _v2_list(
            f"{_V2_EMPLOYEE_ONE}/LeaveBalances",
            "leave_balances",
            "leaveTypeID",
            "leaveBalances",
        ),
        cap("list", "leave_periods"): _v2_list(
            f"{_V2_EMPLOYEE_ONE}/LeavePeriods",
            "periods",
            "",
            "periods",
            query=(("start_date", "startDate"), ("end_date", "endDate")),
        ),
        cap("list", "employee_leave_types"): _v2_list(
            f"{_V2_EMPLOYEE_ONE}/LeaveTypes", "leave_types", "leaveTypeID", "leaveTypes"
        ),
        cap("create", "employee_leave_type"): _Route(
            "POST",
            f"{_V2_EMPLOYEE_ONE}/LeaveTypes",
            "leave_type",
            "leaveTypeID",
            items="leaveType",
            body=bodies["employee_leave_type"],
        ),
        cap("get", "payment_method"): _Route(
            "GET",
            f"{_V2_EMPLOYEE_ONE}/PaymentMethods",
            "payment_method",
            items="paymentMethod",
        ),
        cap("create", "payment_method"): _Route(
            "POST",
            f"{_V2_EMPLOYEE_ONE}/PaymentMethods",
            "payment_method",
            items="paymentMethod",
            body=bodies["payment_method"],
        ),
        cap("get", "pay_template"): _Route(
            "GET",
            f"{_V2_EMPLOYEE_ONE}/PayTemplates",
            "pay_template",
            items="payTemplate",
        ),
        cap("create", "earnings_template"): _Route(
            "POST",
            f"{_V2_EMPLOYEE_ONE}/{paths['earnings_template']}",
            "earnings_template",
            "payTemplateEarningID",
            items="earningTemplate",
            body=V2_EARNINGS_TEMPLATE_BODY,
        ),
        cap("update", "earnings_template"): _Route(
            "PUT",
            f"{_V2_EMPLOYEE_ONE}/{paths['earnings_template']}/{{pay_template_earning_id}}",
            "earnings_template",
            "payTemplateEarningID",
            items="earningTemplate",
            body=V2_EARNINGS_TEMPLATE_BODY,
        ),
        cap("delete", "earnings_template"): _Route(
            "DELETE",
            f"{_V2_EMPLOYEE_ONE}/{paths['earnings_template']}/{{pay_template_earning_id}}",
            "earnings_template",
            done="deleted",
        ),
        cap("create", "earnings_templates"): _Route(
            "POST",
            f"{_V2_EMPLOYEE_ONE}/{paths['earnings_templates']}",
            "earnings_templates",
            items="earningTemplates",
            body=V2_EARNINGS_TEMPLATES_BODY,
        ),
        cap("list", "timesheets"): _v2_paged(
            _V2_TIMESHEET,
            "timesheets",
            "timesheetID",
            "timesheets",
            query=(
                ("filter", "filter"),
                ("status", "status"),
                ("start_date", "startDate"),
                ("end_date", "endDate"),
                ("sort", "sort"),
            ),
        ),
        cap("get", "timesheet"): _Route(
            "GET", _V2_TIMESHEET_ONE, "timesheet", "timesheetID", items="timesheet"
        ),
        cap("create", "timesheet"): _Route(
            "POST",
            _V2_TIMESHEET,
            "timesheet",
            "timesheetID",
            items="timesheet",
            body=V2_TIMESHEET_BODY,
        ),
        cap("delete", "timesheet"): _Route(
            "DELETE", _V2_TIMESHEET_ONE, "timesheet", done="deleted"
        ),
        cap("approve", "timesheet"): _Route(
            "POST",
            f"{_V2_TIMESHEET_ONE}/Approve",
            "timesheet",
            "timesheetID",
            items="timesheet",
        ),
        cap("revert", "timesheet"): _Route(
            "POST",
            f"{_V2_TIMESHEET_ONE}/RevertToDraft",
            "timesheet",
            "timesheetID",
            items="timesheet",
        ),
        cap("create", "timesheet_line"): _Route(
            "POST",
            f"{_V2_TIMESHEET_ONE}/Lines",
            "timesheet_line",
            "timesheetLineID",
            items="timesheetLine",
            body=V2_TIMESHEET_LINE_BODY,
        ),
        cap("update", "timesheet_line"): _Route(
            "PUT",
            _V2_LINE,
            "timesheet_line",
            "timesheetLineID",
            items="timesheetLine",
            body=V2_TIMESHEET_LINE_BODY,
        ),
        cap("delete", "timesheet_line"): _Route(
            "DELETE", _V2_LINE, "timesheet_line", done="deleted"
        ),
        cap("list", "salary_and_wages"): _v2_paged(
            f"{_V2_EMPLOYEE_ONE}/SalaryAndWages",
            "salary_and_wages",
            "salaryAndWagesID",
            "salaryAndWages",
        ),
        cap("get", "salary_and_wage"): _Route(
            "GET",
            _V2_SALARY_ONE,
            "salary_and_wage",
            "salaryAndWagesID",
            items="salaryAndWages",
        ),
        cap("create", "salary_and_wage"): _Route(
            "POST",
            f"{_V2_EMPLOYEE_ONE}/SalaryAndWages",
            "salary_and_wage",
            "salaryAndWagesID",
            items="salaryAndWages",
            body=bodies["salary"],
        ),
        cap("update", "salary_and_wage"): _Route(
            "PUT",
            _V2_SALARY_ONE,
            "salary_and_wage",
            "salaryAndWagesID",
            items="salaryAndWages",
            body=bodies["salary"],
        ),
        cap("delete", "salary_and_wage"): _Route(
            "DELETE", _V2_SALARY_ONE, "salary_and_wage", done="deleted"
        ),
        cap("list", "pay_runs"): _v2_paged(
            f"{PAYROLL_V2}/PayRuns",
            "pay_runs",
            "payRunID",
            "payRuns",
            query=(("status", "status"),),
        ),
        cap("get", "pay_run"): _Route(
            "GET",
            f"{PAYROLL_V2}/PayRuns/{{pay_run_id}}",
            "pay_run",
            "payRunID",
            items="payRun",
        ),
        cap("list", "payslips"): _v2_paged(
            f"{PAYROLL_V2}/{paths['payslips']}",
            "payslips",
            "paySlipID",
            "paySlips",
            query=(("pay_run_id", "PayRunID"),),
        ),
        cap("get", "payslip"): _Route(
            "GET",
            f"{PAYROLL_V2}/{paths['payslips']}/{{payslip_id}}",
            "payslip",
            "paySlipID",
            items="paySlip",
        ),
        cap("get", "settings"): _Route(
            "GET", f"{PAYROLL_V2}/Settings", "settings", items="settings"
        ),
        cap("get", "tracking_categories"): _Route(
            "GET",
            f"{PAYROLL_V2}/Settings/{paths['tracking_categories']}",
            "tracking_categories",
            items="trackingCategories",
        ),
    }
    collections = (
        ("Deductions", "deductions", "deductionId", "deductions", bodies["deduction"]),
        (
            "EarningsRates",
            "earnings_rates",
            "earningsRateID",
            "earningsRates",
            V2_EARNINGS_RATE_BODY,
        ),
        (
            "LeaveTypes",
            "leave_types",
            "leaveTypeID",
            "leaveTypes",
            bodies["leave_type"],
        ),
        (
            "Reimbursements",
            "reimbursements",
            "reimbursementID",
            "reimbursements",
            bodies["reimbursement"],
        ),
        (
            "PayRunCalendars",
            "pay_run_calendars",
            "payrollCalendarID",
            "payRunCalendars",
            V2_PAY_RUN_CALENDAR_BODY,
        ),
    )
    for name, out, id_field, items, body in collections:
        ops = _v2_settings(name, out, id_field, items, body)
        routes[cap("list", out)] = ops["list"]
        routes[cap("get", out[:-1])] = ops["get"]
        routes[cap("create", out[:-1])] = ops["create"]
    routes[cap("list", "leave_types")] = _v2_paged(
        f"{PAYROLL_V2}/LeaveTypes",
        "leave_types",
        "leaveTypeID",
        "leaveTypes",
        query=(("active_only", "ActiveOnly"),),
    )
    return routes


ROUTES.update(
    _payroll_v2(
        "uk",
        {
            "employee": UK_EMPLOYEE_BODY,
            "employment": UK_EMPLOYMENT_BODY,
            "employee_leave_type": UK_EMPLOYEE_LEAVE_TYPE_BODY,
            "payment_method": UK_PAYMENT_METHOD_BODY,
            "salary": UK_SALARY_BODY,
            "deduction": UK_DEDUCTION_BODY,
            "leave_type": UK_LEAVE_TYPE_BODY,
            "reimbursement": UK_REIMBURSEMENT_BODY,
        },
        {
            "earnings_template": "PayTemplates/earnings",
            "earnings_templates": "paytemplateearnings",
            "payslips": "Payslips",
            "tracking_categories": "trackingCategories",
        },
    )
)
ROUTES.update(
    _payroll_v2(
        "nz",
        {
            "employee": NZ_EMPLOYEE_BODY,
            "employment": NZ_EMPLOYMENT_BODY,
            "employee_leave_type": NZ_EMPLOYEE_LEAVE_TYPE_BODY,
            "payment_method": NZ_PAYMENT_METHOD_BODY,
            "salary": NZ_SALARY_BODY,
            "deduction": NZ_DEDUCTION_BODY,
            "leave_type": NZ_LEAVE_TYPE_BODY,
            "reimbursement": NZ_REIMBURSEMENT_BODY,
        },
        {
            "earnings_template": "PayTemplates/Earnings",
            "earnings_templates": "PayTemplateEarnings",
            "payslips": "PaySlips",
            "tracking_categories": "TrackingCategories",
        },
    )
)
_UK_OPENING = f"{_V2_EMPLOYEE_ONE}/ukopeningbalances"
_UK_SICK = f"{PAYROLL_V2}/StatutoryLeaves/Sick"
ROUTES.update(
    {
        "xero.get_payroll_uk_opening_balances": _Route(
            "GET", _UK_OPENING, "opening_balances", items="openingBalances"
        ),
        "xero.create_payroll_uk_opening_balances": _Route(
            "POST",
            _UK_OPENING,
            "opening_balances",
            items="openingBalances",
            body=UK_OPENING_BALANCES_BODY,
        ),
        "xero.update_payroll_uk_opening_balances": _Route(
            "PUT",
            _UK_OPENING,
            "opening_balances",
            items="openingBalances",
            body=UK_OPENING_BALANCES_BODY,
        ),
        "xero.get_payroll_uk_employee_leave": _Route(
            "GET",
            f"{_V2_EMPLOYEE_ONE}/Leave/{{leave_id}}",
            "leave",
            "leaveID",
            items="leave",
        ),
        "xero.get_payroll_uk_statutory_leave_balance": _Route(
            "GET",
            f"{_V2_EMPLOYEE_ONE}/StatutoryLeaveBalance",
            "leave_balance",
            query=(("leave_type", "LeaveType"), ("as_of_date", "AsOfDate")),
            items="leaveBalance",
        ),
        "xero.list_payroll_uk_statutory_leaves": _v2_list(
            f"{PAYROLL_V2}/StatutoryLeaves/Summary/{{employee_id}}",
            "statutory_leaves",
            "statutoryLeaveID",
            "statutoryLeaves",
            query=(("active_only", "activeOnly"),),
        ),
        "xero.create_payroll_uk_statutory_sick_leave": _Route(
            "POST",
            _UK_SICK,
            "statutory_sick_leave",
            "statutoryLeaveID",
            items="statutorySickLeave",
            body=UK_SICK_LEAVE_BODY,
        ),
        "xero.get_payroll_uk_statutory_sick_leave": _Route(
            "GET",
            f"{_UK_SICK}/{{statutory_sick_leave_id}}",
            "statutory_sick_leave",
            "statutoryLeaveID",
            items="statutorySickLeave",
        ),
        "xero.list_payroll_uk_benefits": _v2_paged(
            f"{PAYROLL_V2}/Benefits", "benefits", "id", "benefits"
        ),
        "xero.get_payroll_uk_benefit": _Route(
            "GET",
            f"{PAYROLL_V2}/Benefits/{{benefit_id}}",
            "benefit",
            "id",
            items="benefit",
        ),
        "xero.create_payroll_uk_benefit": _Route(
            "POST",
            f"{PAYROLL_V2}/Benefits",
            "benefit",
            "id",
            items="benefit",
            body=UK_BENEFIT_BODY,
        ),
        "xero.list_payroll_uk_earnings_orders": _v2_paged(
            f"{PAYROLL_V2}/EarningsOrders",
            "earnings_orders",
            "id",
            "statutoryDeductions",
        ),
        "xero.get_payroll_uk_earnings_order": _Route(
            "GET",
            f"{PAYROLL_V2}/EarningsOrders/{{earnings_order_id}}",
            "earnings_order",
            "id",
            items="statutoryDeduction",
        ),
    }
)
_NZ_PATTERN = f"{_V2_EMPLOYEE_ONE}/Working-Patterns"
ROUTES.update(
    {
        "xero.update_payroll_nz_employee_tax": _Route(
            "POST",
            f"{_V2_EMPLOYEE_ONE}/Tax",
            "employee_tax",
            items="employeeTax",
            body=NZ_TAX_BODY,
        ),
        "xero.list_payroll_nz_opening_balances": _v2_list(
            f"{_V2_EMPLOYEE_ONE}/OpeningBalances",
            "opening_balances",
            "",
            "openingBalances",
        ),
        "xero.create_payroll_nz_opening_balances": _Route(
            "POST",
            f"{_V2_EMPLOYEE_ONE}/OpeningBalances",
            "opening_balances",
            many=True,
            items="openingBalances",
            body=NZ_OPENING_BALANCES_BODY,
        ),
        "xero.create_payroll_nz_leave_setup": _Route(
            "POST",
            f"{_V2_EMPLOYEE_ONE}/LeaveSetup",
            "leave_setup",
            items="leaveSetup",
            body=NZ_LEAVE_SETUP_BODY,
        ),
        "xero.list_payroll_nz_statutory_deductions": _v2_paged(
            f"{PAYROLL_V2}/StatutoryDeductions",
            "statutory_deductions",
            "id",
            "statutoryDeductions",
        ),
        "xero.get_payroll_nz_statutory_deduction": _Route(
            "GET",
            f"{PAYROLL_V2}/StatutoryDeductions/{{statutory_deduction_id}}",
            "statutory_deduction",
            "id",
            items="statutoryDeduction",
        ),
        "xero.list_payroll_nz_superannuations": _v2_paged(
            f"{PAYROLL_V2}/Superannuations", "superannuations", "id", "benefits"
        ),
        "xero.get_payroll_nz_superannuation": _Route(
            "GET",
            f"{PAYROLL_V2}/Superannuations/{{superannuation_id}}",
            "superannuation",
            "id",
            items="benefit",
        ),
        "xero.create_payroll_nz_superannuation": _Route(
            "POST",
            f"{PAYROLL_V2}/Superannuations",
            "superannuation",
            "id",
            items="benefit",
            body=NZ_SUPERANNUATION_BODY,
        ),
        "xero.create_payroll_nz_pay_run": _Route(
            "POST",
            f"{PAYROLL_V2}/PayRuns",
            "pay_run",
            "payRunID",
            items="payRun",
            body=NZ_PAY_RUN_BODY,
        ),
        "xero.update_payroll_nz_payslip": _Route(
            "PUT",
            f"{PAYROLL_V2}/PaySlips/{{payslip_id}}",
            "payslip",
            "paySlipID",
            items="paySlip",
            body=NZ_PAYSLIP_BODY,
        ),
        "xero.list_payroll_nz_working_patterns": _Route(
            "GET", _NZ_PATTERN, "working_patterns", items="payeeWorkingPatterns"
        ),
        "xero.get_payroll_nz_working_pattern": _Route(
            "GET",
            f"{_NZ_PATTERN}/{{working_pattern_id}}",
            "working_pattern",
            "payeeWorkingPatternID",
            items="payeeWorkingPattern",
        ),
        "xero.create_payroll_nz_working_pattern": _Route(
            "POST",
            _NZ_PATTERN,
            "working_pattern",
            "payeeWorkingPatternID",
            items="payeeWorkingPattern",
            body=NZ_WORKING_PATTERN_BODY,
        ),
        "xero.delete_payroll_nz_working_pattern": _Route(
            "DELETE",
            f"{_NZ_PATTERN}/{{working_pattern_id}}",
            "working_pattern",
            done="deleted",
        ),
    }
)
