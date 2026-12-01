"""QuickBooks Online provider adapter — pure business logic.

Capability map (QBO API v3):
    quickbooks.list_customers     -> GET  /company/{realm}/query?query=SELECT * FROM Customer ...
    quickbooks.get_customer       -> GET  /company/{realm}/customer/{id}
    quickbooks.create_customer    -> POST /company/{realm}/customer
    quickbooks.list_invoices      -> GET  /company/{realm}/query?query=SELECT * FROM Invoice ...
    quickbooks.get_invoice        -> GET  /company/{realm}/invoice/{id}
    quickbooks.create_invoice     -> POST /company/{realm}/invoice
    quickbooks.list_accounts      -> GET  /company/{realm}/query?query=SELECT * FROM Account ...
    quickbooks.get_company_info   -> GET  /company/{realm}/companyinfo/{realm}
    quickbooks.run_query          -> GET  /company/{realm}/query (raw SQL-like)

    Entity families in ``ENTITIES`` expand to typed capabilities:
    list_<plural>   -> GET  /company/{realm}/query?query=SELECT * FROM <Entity> ...
    get_<name>      -> GET  /company/{realm}/<path>/{id}
    create_<name>   -> POST /company/{realm}/<path>
    update_<name>   -> POST /company/{realm}/<path>  (sparse update)
    delete_<name>   -> POST /company/{realm}/<path>?operation=delete
    void_<name>     -> POST /company/{realm}/<path>?operation=void | update&include=void
    send_<name>     -> POST /company/{realm}/<path>/{id}/send

    Reports go to ``/company/{realm}/reports/<Report>``, change data capture
    to ``/company/{realm}/cdc`` and OpenID user info to the Intuit accounts host.
    Entitlements live at ``/manage/entitlements/v3/{realm}`` and only answer
    in XML.

    Payments API v4 (``com.intuit.quickbooks.payment``) lives on
    ``api.intuit.com/quickbooks/v4``: ``payments/charges``,
    ``payments/echecks``, ``payments/txn-requests/{id}/void`` and the
    ``customers/{id}/cards`` and ``customers/{id}/bank-accounts`` wallets.
    Every Payments call carries a ``Request-Id`` header; money movers take it
    from ``idempotency_key``. Only tokens and saved wallet IDs are accepted as
    payment sources, never raw card or bank numbers.

Notes:
    - Auth: OAuth 2.0 (1-hour access token). Token endpoint:
      ``https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer``.
    - Each request includes the company's ``realmId`` in the URL.
    - QBO supports a SQL-like query language; this adapter exposes a generic
      ``run_query`` plus typed helpers for the most common entities.
    - Sandbox base: ``https://sandbox-quickbooks.api.intuit.com``.
    - Every write sends QBO's ``requestid`` query param so a retried POST
      returns the original response instead of creating a duplicate. Money
      movers require the caller-facing ``idempotency_key``; a UUID4 is
      generated when it is omitted.
"""

import os
import re
import uuid
import xml.etree.ElementTree as ET
from functools import partial
from typing import Any, Callable, NamedTuple, Optional

from constellation_connector import (
    BAD_REQUEST,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    OAuth2Client,
    from_credentials,
    probe_verify,
    scrub,
)

PROD_BASE = "https://quickbooks.api.intuit.com/v3"
SANDBOX_BASE = "https://sandbox-quickbooks.api.intuit.com/v3"
TOKEN_ENDPOINT = "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer"

USERINFO_PROD = "https://accounts.platform.intuit.com/v1/openid_connect/userinfo"
USERINFO_SANDBOX = (
    "https://sandbox-accounts.platform.intuit.com/v1/openid_connect/userinfo"
)

ENTITLEMENTS_PROD = "https://quickbooks.api.intuit.com/manage/entitlements/v3"
ENTITLEMENTS_SANDBOX = (
    "https://sandbox-quickbooks.api.intuit.com/manage/entitlements/v3"
)

PAYMENTS_PROD = "https://api.intuit.com/quickbooks/v4"
PAYMENTS_SANDBOX = "https://sandbox.api.intuit.com/quickbooks/v4"

DEFAULT_MINOR_VERSION = "75"
IDEMPOTENCY_KEY_MAX = 50
IDEMPOTENCY_KEY_PATTERN = r"^[A-Za-z0-9._-]+$"
_SEGMENT_RE = re.compile(IDEMPOTENCY_KEY_PATTERN)


class QuickBooksAdapter:
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        minor_version: str = DEFAULT_MINOR_VERSION,
    ):
        self.client_id = client_id or os.environ.get("QBO_CLIENT_ID")
        self.client_secret = client_secret or os.environ.get("QBO_CLIENT_SECRET")
        self.minor_version = minor_version
        self._http_factory = lambda base, session=None: HTTPClient(
            base_url=base, session=session
        )
        self._entity_ops: dict[str, Callable] = {
            "list": self._entity_list,
            "get": self._entity_get,
            "create": self._entity_create,
            "update": self._entity_update,
            "delete": self._entity_delete,
            "void": self._entity_void,
            "send": self._entity_send,
        }
        self._wallet_ops: dict[str, Callable] = {
            "list": self._wallet_list,
            "get": self._wallet_get,
            "create": self._wallet_create,
            "delete": self._wallet_delete,
        }

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "quickbooks.get_company_info", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "quickbooks.list_customers": self._list_customers,
            "quickbooks.get_customer": self._get_customer,
            "quickbooks.create_customer": self._create_customer,
            "quickbooks.list_invoices": self._list_invoices,
            "quickbooks.get_invoice": self._get_invoice,
            "quickbooks.create_invoice": self._create_invoice,
            "quickbooks.list_accounts": self._list_accounts,
            "quickbooks.get_company_info": self._get_company_info,
            "quickbooks.run_query": self._run_query,
            "quickbooks.update_company_info": self._update_company_info,
            "quickbooks.get_preferences": self._get_preferences,
            "quickbooks.update_preferences": self._update_preferences,
            "quickbooks.get_exchange_rate": self._get_exchange_rate,
            "quickbooks.update_exchange_rate": self._update_exchange_rate,
            "quickbooks.create_tax_code": self._create_tax_code,
            "quickbooks.run_report": self._run_report,
            "quickbooks.report_profit_and_loss": partial(
                self._named_report, "ProfitAndLoss"
            ),
            "quickbooks.report_balance_sheet": partial(
                self._named_report, "BalanceSheet"
            ),
            "quickbooks.report_cash_flow": partial(self._named_report, "CashFlow"),
            "quickbooks.list_changes": self._list_changes,
            "quickbooks.get_user_info": self._get_user_info,
            "quickbooks.get_entitlements": self._get_entitlements,
            "quickbooks.create_recurring_transaction": (
                self._create_recurring_transaction
            ),
            "quickbooks.delete_recurring_transaction": (
                self._delete_recurring_transaction
            ),
            "quickbooks.create_charge": self._create_charge,
            "quickbooks.get_charge": self._get_charge,
            "quickbooks.capture_charge": self._capture_charge,
            "quickbooks.refund_charge": self._refund_charge,
            "quickbooks.get_charge_refund": self._get_charge_refund,
            "quickbooks.void_charge": self._void_charge,
            "quickbooks.create_echeck": self._create_echeck,
            "quickbooks.get_echeck": self._get_echeck,
            "quickbooks.refund_echeck": self._refund_echeck,
            "quickbooks.get_echeck_refund": self._get_echeck_refund,
        }
        for kind, wallet in WALLETS.items():
            for op in ("list", "get", "create", "delete"):
                handlers[_wallet_capability_id(op, kind)] = partial(
                    self._wallet_ops[op], wallet
                )
        for ent in ENTITIES:
            for op in ent.ops:
                handlers.setdefault(
                    _capability_id(ent, op), partial(self._entity_ops[op], ent)
                )
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(self, params: dict, credentials: dict) -> tuple[HTTPClient, dict, str]:
        realm = credentials.get("realm_id") or params.get("realm_id")
        if not realm:
            raise ExecutionError(
                BAD_REQUEST, "realm_id required (in credentials or params)"
            )
        realm = _segment(realm, "realm_id")
        base = PROD_BASE if _is_production(params, credentials) else SANDBOX_BASE
        http = self._http_factory(base)
        return http, self._auth_headers(credentials), realm

    def _auth_headers(self, credentials: dict) -> dict:
        oauth = OAuth2Client(
            token=from_credentials(credentials),
            token_endpoint=TOKEN_ENDPOINT,
            client_id=self.client_id,
            client_secret=self.client_secret,
        )
        return {**oauth.auth_header(), "Accept": "application/json"}

    def _post(
        self,
        http: HTTPClient,
        headers: dict,
        realm: str,
        path: str,
        body: dict,
        params: dict,
        query: Optional[dict] = None,
    ) -> dict:
        return http.post(
            f"/company/{realm}/{path}",
            json=body,
            params={
                "minorversion": self.minor_version,
                "requestid": _idempotency_key(params),
                **(query or {}),
            },
            headers={**headers, "Content-Type": "application/json"},
        ).json()

    # -- Query / common path --------------------------------------------------

    def _query(self, http: HTTPClient, headers: dict, realm: str, query: str) -> dict:
        return http.get_json(
            f"/company/{realm}/query",
            params={"query": query, "minorversion": self.minor_version},
            headers=headers,
        )

    # -- Customers ------------------------------------------------------------

    def _list_customers(self, params: dict, credentials: dict) -> dict:
        http, headers, realm = self._http(params, credentials)
        where = params.get("where") or ""
        max_results = _clamp(params.get("max_results", 100), 1, 1000)
        start = int(params.get("start_position", 1))
        clauses = ["SELECT * FROM Customer"]
        if where:
            clauses.append(f"WHERE {where}")
        clauses.append(f"STARTPOSITION {start}")
        clauses.append(f"MAXRESULTS {max_results}")
        resp = self._query(http, headers, realm, " ".join(clauses))
        body = resp.get("QueryResponse") or {}
        return {
            "customers": [_strip_customer(c) for c in body.get("Customer", [])],
            "start_position": body.get("startPosition"),
            "max_results": body.get("maxResults"),
            "total_count": body.get("totalCount"),
        }

    def _get_customer(self, params: dict, credentials: dict) -> dict:
        customer_id = _required(params, "customer_id")
        http, headers, realm = self._http(params, credentials)
        resp = http.get_json(
            f"/company/{realm}/customer/{_segment(customer_id, 'customer_id')}",
            params={"minorversion": self.minor_version},
            headers=headers,
        )
        return {"customer": _strip_customer(resp.get("Customer") or {})}

    def _create_customer(self, params: dict, credentials: dict) -> dict:
        display_name = _required(params, "display_name")
        http, headers, realm = self._http(params, credentials)
        body: dict = {"DisplayName": display_name}
        if params.get("primary_email"):
            body["PrimaryEmailAddr"] = {"Address": params["primary_email"]}
        if params.get("primary_phone"):
            body["PrimaryPhone"] = {"FreeFormNumber": params["primary_phone"]}
        if params.get("company_name"):
            body["CompanyName"] = params["company_name"]
        if params.get("notes"):
            body["Notes"] = params["notes"]
        resp = self._post(http, headers, realm, "customer", body, params)
        return {"customer": _strip_customer(resp.get("Customer") or {})}

    # -- Invoices -------------------------------------------------------------

    def _list_invoices(self, params: dict, credentials: dict) -> dict:
        http, headers, realm = self._http(params, credentials)
        where = params.get("where") or ""
        max_results = _clamp(params.get("max_results", 100), 1, 1000)
        start = int(params.get("start_position", 1))
        clauses = ["SELECT * FROM Invoice"]
        if where:
            clauses.append(f"WHERE {where}")
        clauses.append(f"STARTPOSITION {start}")
        clauses.append(f"MAXRESULTS {max_results}")
        resp = self._query(http, headers, realm, " ".join(clauses))
        body = resp.get("QueryResponse") or {}
        return {
            "invoices": [_strip_invoice(i) for i in body.get("Invoice", [])],
            "start_position": body.get("startPosition"),
            "max_results": body.get("maxResults"),
            "total_count": body.get("totalCount"),
        }

    def _get_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _required(params, "invoice_id")
        http, headers, realm = self._http(params, credentials)
        resp = http.get_json(
            f"/company/{realm}/invoice/{_segment(invoice_id, 'invoice_id')}",
            params={"minorversion": self.minor_version},
            headers=headers,
        )
        return {"invoice": _strip_invoice(resp.get("Invoice") or {})}

    def _create_invoice(self, params: dict, credentials: dict) -> dict:
        customer_ref = _required(params, "customer_id")
        line_items = params.get("line_items") or []
        if not line_items:
            raise ExecutionError(
                BAD_REQUEST, "create_invoice requires at least one line item"
            )
        http, headers, realm = self._http(params, credentials)
        body = {
            "CustomerRef": {"value": str(customer_ref)},
            "Line": [
                {
                    "Amount": float(li["amount"]),
                    "DetailType": li.get("detail_type", "SalesItemLineDetail"),
                    "Description": li.get("description"),
                    "SalesItemLineDetail": {
                        "ItemRef": {"value": str(li["item_id"])}
                        if li.get("item_id")
                        else None,
                        "Qty": li.get("qty"),
                        "UnitPrice": li.get("unit_price"),
                    },
                }
                for li in line_items
            ],
        }
        if params.get("due_date"):
            body["DueDate"] = params["due_date"]
        if params.get("txn_date"):
            body["TxnDate"] = params["txn_date"]
        resp = self._post(http, headers, realm, "invoice", body, params)
        return {"invoice": _strip_invoice(resp.get("Invoice") or {})}

    # -- Accounts / company info ---------------------------------------------

    def _list_accounts(self, params: dict, credentials: dict) -> dict:
        http, headers, realm = self._http(params, credentials)
        where = params.get("where") or ""
        clauses = ["SELECT * FROM Account"]
        if where:
            clauses.append(f"WHERE {where}")
        clauses.append("MAXRESULTS 1000")
        resp = self._query(http, headers, realm, " ".join(clauses))
        body = resp.get("QueryResponse") or {}
        return {
            "accounts": [
                {
                    "id": a.get("Id"),
                    "name": a.get("Name"),
                    "fully_qualified_name": a.get("FullyQualifiedName"),
                    "account_type": a.get("AccountType"),
                    "account_sub_type": a.get("AccountSubType"),
                    "current_balance": a.get("CurrentBalance"),
                    "active": a.get("Active"),
                }
                for a in body.get("Account", [])
            ]
        }

    def _get_company_info(self, params: dict, credentials: dict) -> dict:
        http, headers, realm = self._http(params, credentials)
        resp = http.get_json(
            f"/company/{realm}/companyinfo/{realm}",
            params={"minorversion": self.minor_version},
            headers=headers,
        )
        ci = resp.get("CompanyInfo") or {}
        return {
            "id": ci.get("Id"),
            "sync_token": ci.get("SyncToken"),
            "company_name": ci.get("CompanyName"),
            "legal_name": ci.get("LegalName"),
            "country": ci.get("Country"),
            "fiscal_year_start_month": ci.get("FiscalYearStartMonth"),
            "supported_languages": ci.get("SupportedLanguages"),
            "company_addr": ci.get("CompanyAddr"),
            "email": (ci.get("Email") or {}).get("Address"),
        }

    # -- Raw query ------------------------------------------------------------

    def _run_query(self, params: dict, credentials: dict) -> dict:
        query = _required(params, "query")
        http, headers, realm = self._http(params, credentials)
        resp = self._query(http, headers, realm, query)
        return {"response": resp.get("QueryResponse") or {}}

    # -- Entity families ------------------------------------------------------

    def _entity_list(self, ent: "Entity", params: dict, credentials: dict) -> dict:
        http, headers, realm = self._http(params, credentials)
        where = params.get("where") or ""
        max_results = _clamp(params.get("max_results", 100), 1, 1000)
        start = int(params.get("start_position", 1))
        clauses = [f"SELECT * FROM {ent.name}"]
        if where:
            clauses.append(f"WHERE {where}")
        if params.get("order_by"):
            clauses.append(f"ORDERBY {params['order_by']}")
        clauses.append(f"STARTPOSITION {start}")
        clauses.append(f"MAXRESULTS {max_results}")
        resp = self._query(http, headers, realm, " ".join(clauses))
        body = resp.get("QueryResponse") or {}
        return {
            ent.plural: [_strip_raw(e) for e in body.get(ent.name, [])],
            "start_position": body.get("startPosition"),
            "max_results": body.get("maxResults"),
            "total_count": body.get("totalCount"),
        }

    def _entity_get(self, ent: "Entity", params: dict, credentials: dict) -> dict:
        entity_id = _segment(_required(params, ent.id_param), ent.id_param)
        http, headers, realm = self._http(params, credentials)
        resp = http.get_json(
            f"/company/{realm}/{ent.path}/{entity_id}",
            params={"minorversion": self.minor_version},
            headers=headers,
        )
        return {ent.key: ent.shape(resp.get(ent.name) or {})}

    def _entity_create(self, ent: "Entity", params: dict, credentials: dict) -> dict:
        for name in ent.create_required:
            _required(params, name)
        body = _build_body(ent.fields, params)
        if ent.finish:
            ent.finish(body, params, True)
        http, headers, realm = self._http(params, credentials)
        resp = self._post(http, headers, realm, ent.path, body, params)
        return {ent.key: ent.shape(resp.get(ent.name) or {})}

    def _entity_update(self, ent: "Entity", params: dict, credentials: dict) -> dict:
        entity_id = _segment(_required(params, ent.id_param), ent.id_param)
        sync_token = _required(params, "sync_token")
        body = _build_body(ent.fields, params)
        if ent.finish:
            ent.finish(body, params, False)
        body.update({"Id": entity_id, "SyncToken": str(sync_token), "sparse": True})
        http, headers, realm = self._http(params, credentials)
        resp = self._post(http, headers, realm, ent.path, body, params)
        return {ent.key: ent.shape(resp.get(ent.name) or {})}

    def _entity_delete(self, ent: "Entity", params: dict, credentials: dict) -> dict:
        entity_id = _segment(_required(params, ent.id_param), ent.id_param)
        sync_token = _required(params, "sync_token")
        http, headers, realm = self._http(params, credentials)
        resp = self._post(
            http,
            headers,
            realm,
            ent.path,
            {"Id": entity_id, "SyncToken": str(sync_token)},
            params,
            {"operation": "delete"},
        )
        deleted = resp.get(ent.name) or {}
        return {"id": deleted.get("Id", entity_id), "status": deleted.get("status")}

    def _entity_void(self, ent: "Entity", params: dict, credentials: dict) -> dict:
        entity_id = _segment(_required(params, ent.id_param), ent.id_param)
        sync_token = _required(params, "sync_token")
        body: dict = {"Id": entity_id, "SyncToken": str(sync_token)}
        if ent.name == "Invoice":
            query = {"operation": "void"}
        else:
            query = {"operation": "update", "include": "void"}
            body["sparse"] = True
        http, headers, realm = self._http(params, credentials)
        resp = self._post(http, headers, realm, ent.path, body, params, query)
        return {ent.key: ent.shape(resp.get(ent.name) or {})}

    def _entity_send(self, ent: "Entity", params: dict, credentials: dict) -> dict:
        entity_id = _segment(_required(params, ent.id_param), ent.id_param)
        http, headers, realm = self._http(params, credentials)
        query = {
            "minorversion": self.minor_version,
            "requestid": _idempotency_key(params),
        }
        if params.get("email_to"):
            query["sendTo"] = params["email_to"]
        resp = http.post(
            f"/company/{realm}/{ent.path}/{entity_id}/send",
            params=query,
            headers={**headers, "Content-Type": "application/octet-stream"},
        ).json()
        return {ent.key: ent.shape(resp.get(ent.name) or {})}

    # -- Company settings -----------------------------------------------------

    def _update_company_info(self, params: dict, credentials: dict) -> dict:
        sync_token = _required(params, "sync_token")
        body = _build_body(COMPANY_INFO_FIELDS, params)
        http, headers, realm = self._http(params, credentials)
        current = (
            http.get_json(
                f"/company/{realm}/companyinfo/{realm}",
                params={"minorversion": self.minor_version},
                headers=headers,
            ).get("CompanyInfo")
            or {}
        )
        body.update(
            {"Id": current.get("Id"), "SyncToken": str(sync_token), "sparse": True}
        )
        resp = self._post(http, headers, realm, "companyinfo", body, params)
        return {"company_info": _strip_raw(resp.get("CompanyInfo") or {})}

    def _get_preferences(self, params: dict, credentials: dict) -> dict:
        http, headers, realm = self._http(params, credentials)
        resp = http.get_json(
            f"/company/{realm}/preferences",
            params={"minorversion": self.minor_version},
            headers=headers,
        )
        return {"preferences": _strip_raw(resp.get("Preferences") or {})}

    def _update_preferences(self, params: dict, credentials: dict) -> dict:
        sync_token = _required(params, "sync_token")
        body = {
            key: params[param]
            for param, key in PREFERENCE_SECTIONS.items()
            if isinstance(params.get(param), dict)
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_preferences requires at least one section"
            )
        body.update({"SyncToken": str(sync_token), "sparse": True})
        http, headers, realm = self._http(params, credentials)
        resp = self._post(http, headers, realm, "preferences", body, params)
        return {"preferences": _strip_raw(resp.get("Preferences") or {})}

    def _get_exchange_rate(self, params: dict, credentials: dict) -> dict:
        source = _required(params, "source_currency_code")
        http, headers, realm = self._http(params, credentials)
        query = {"sourcecurrencycode": source, "minorversion": self.minor_version}
        if params.get("as_of_date"):
            query["asofdate"] = params["as_of_date"]
        resp = http.get_json(
            f"/company/{realm}/exchangerate", params=query, headers=headers
        )
        return {"exchange_rate": _strip_raw(resp.get("ExchangeRate") or {})}

    def _update_exchange_rate(self, params: dict, credentials: dict) -> dict:
        body = {
            "SourceCurrencyCode": _required(params, "source_currency_code"),
            "Rate": float(_required(params, "rate")),
            "AsOfDate": _required(params, "as_of_date"),
            "SyncToken": str(_required(params, "sync_token")),
        }
        if params.get("target_currency_code"):
            body["TargetCurrencyCode"] = params["target_currency_code"]
        http, headers, realm = self._http(params, credentials)
        resp = self._post(http, headers, realm, "exchangerate", body, params)
        return {"exchange_rate": _strip_raw(resp.get("ExchangeRate") or {})}

    def _create_tax_code(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        details = params.get("tax_rate_details") or []
        if not details:
            raise ExecutionError(
                BAD_REQUEST, "create_tax_code requires at least one tax rate detail"
            )
        body = {
            "TaxCode": name,
            "TaxRateDetails": [_tax_rate_detail(d) for d in details],
        }
        http, headers, realm = self._http(params, credentials)
        resp = self._post(http, headers, realm, "taxservice/taxcode", body, params)
        return {
            "tax_code": {
                "id": resp.get("TaxCodeId"),
                "name": resp.get("TaxCode"),
                "tax_rate_details": [
                    {
                        "tax_rate_id": d.get("TaxRateId"),
                        "tax_rate_name": d.get("TaxRateName"),
                        "rate_value": d.get("RateValue"),
                        "tax_agency_id": d.get("TaxAgencyId"),
                        "tax_applicable_on": d.get("TaxApplicableOn"),
                    }
                    for d in resp.get("TaxRateDetails") or []
                ],
            }
        }

    # -- Reports / CDC / identity ---------------------------------------------

    def _run_report(self, params: dict, credentials: dict) -> dict:
        report = _required(params, "report")
        if report not in REPORTS:
            raise ExecutionError(BAD_REQUEST, f"unsupported report: {report}")
        return self._named_report(report, params, credentials)

    def _named_report(self, report: str, params: dict, credentials: dict) -> dict:
        http, headers, realm = self._http(params, credentials)
        query = {"minorversion": self.minor_version}
        for param, key in REPORT_PARAMS.items():
            value = params.get(param)
            if value in (None, "", []):
                continue
            if isinstance(value, list):
                query[key] = ",".join(str(v) for v in value)
            elif isinstance(value, bool):
                query[key] = "true" if value else "false"
            else:
                query[key] = str(value)
        resp = http.get_json(
            f"/company/{realm}/reports/{report}", params=query, headers=headers
        )
        return {
            "header": resp.get("Header"),
            "columns": resp.get("Columns"),
            "rows": resp.get("Rows"),
        }

    def _list_changes(self, params: dict, credentials: dict) -> dict:
        entities = params.get("entities") or []
        if not entities:
            raise ExecutionError(BAD_REQUEST, "list_changes requires entities")
        unknown = [e for e in entities if e not in CDC_ENTITIES]
        if unknown:
            raise ExecutionError(
                BAD_REQUEST, f"unsupported CDC entities: {', '.join(unknown)}"
            )
        changed_since = _required(params, "changed_since")
        http, headers, realm = self._http(params, credentials)
        resp = http.get_json(
            f"/company/{realm}/cdc",
            params={
                "entities": ",".join(entities),
                "changedSince": changed_since,
                "minorversion": self.minor_version,
            },
            headers=headers,
        )
        changes: dict = {}
        for cdc in resp.get("CDCResponse") or []:
            for qr in cdc.get("QueryResponse") or []:
                for name, rows in qr.items():
                    if isinstance(rows, list):
                        changes.setdefault(name, []).extend(_strip_raw(r) for r in rows)
        return {"changes": changes}

    def _get_user_info(self, params: dict, credentials: dict) -> dict:
        url = USERINFO_PROD if _is_production(params, credentials) else USERINFO_SANDBOX
        http = self._http_factory("")
        info = http.get_json(url, headers=self._auth_headers(credentials))
        return {
            "sub": info.get("sub"),
            "email": info.get("email"),
            "email_verified": info.get("emailVerified"),
            "given_name": info.get("givenName"),
            "family_name": info.get("familyName"),
        }

    def _get_entitlements(self, params: dict, credentials: dict) -> dict:
        realm = credentials.get("realm_id") or params.get("realm_id")
        if not realm:
            raise ExecutionError(
                BAD_REQUEST, "realm_id required (in credentials or params)"
            )
        realm = _segment(realm, "realm_id")
        prod = _is_production(params, credentials)
        http = self._http_factory(ENTITLEMENTS_PROD if prod else ENTITLEMENTS_SANDBOX)
        headers = {**self._auth_headers(credentials), "Accept": "application/xml"}
        resp = http.get(f"/{realm}", headers=headers)
        return _parse_entitlements(resp.text)

    # -- Recurring transactions -----------------------------------------------

    def _create_recurring_transaction(self, params: dict, credentials: dict) -> dict:
        ent = _recurring_entity(_required(params, "txn_type"))
        txn = params.get("transaction")
        if not isinstance(txn, dict) or not txn:
            raise ExecutionError(BAD_REQUEST, "transaction must be a non-empty object")
        allowed = {f[0] for f in ent.fields} | set(RECURRING_EXTRA.get(ent.key, ()))
        unknown = sorted(set(txn) - allowed)
        if unknown:
            raise ExecutionError(
                BAD_REQUEST,
                f"fields not valid for {ent.name}: {', '.join(unknown)}",
            )
        for name in ent.create_required:
            _required(txn, name)
        body = _build_body(ent.fields, txn)
        if ent.finish:
            ent.finish(body, txn, True)
        info = _compact(
            {
                "Name": _required(params, "name"),
                "RecurType": params.get("recur_type") or "Automated",
                "Active": bool(params.get("active", True)),
                "ScheduleInfo": _schedule(params.get("schedule") or {}),
            }
        )
        body["RecurringInfo"] = info
        http, headers, realm = self._http(params, credentials)
        resp = self._post(
            http, headers, realm, "recurringtransaction", {ent.name: body}, params
        )
        return {
            "recurring_transaction": _strip_raw(resp.get("RecurringTransaction") or {})
        }

    def _delete_recurring_transaction(self, params: dict, credentials: dict) -> dict:
        rt_id = _segment(
            _required(params, "recurring_transaction_id"), "recurring_transaction_id"
        )
        sync_token = _required(params, "sync_token")
        ent = _recurring_entity(_required(params, "txn_type"))
        http, headers, realm = self._http(params, credentials)
        resp = self._post(
            http,
            headers,
            realm,
            "recurringtransaction",
            {ent.name: {"Id": rt_id, "SyncToken": str(sync_token)}},
            params,
            {"operation": "delete"},
        )
        deleted = resp.get("RecurringTransaction") or {}
        return {"id": rt_id, "status": deleted.get("status")}

    # -- Payments API ---------------------------------------------------------

    def _payments(self, params: dict, credentials: dict) -> tuple[HTTPClient, dict]:
        prod = _is_production(params, credentials)
        http = self._http_factory(PAYMENTS_PROD if prod else PAYMENTS_SANDBOX)
        headers = {
            **self._auth_headers(credentials),
            "Request-Id": _idempotency_key(params),
        }
        return http, headers

    def _payments_post(self, path: str, body: dict, params: dict, credentials: dict):
        http, headers = self._payments(params, credentials)
        return http.post(
            path, json=body, headers={**headers, "Content-Type": "application/json"}
        ).json()

    def _payments_get(self, path: str, params: dict, credentials: dict, query=None):
        http, headers = self._payments(params, credentials)
        return http.get_json(path, params=query, headers=headers)

    def _create_charge(self, params: dict, credentials: dict) -> dict:
        body = {
            "amount": _money(_required(params, "amount")),
            "currency": params.get("currency") or "USD",
            **_payment_source(params, "token", "card_id", "cardOnFile"),
        }
        if params.get("capture") is not None:
            body["capture"] = bool(params["capture"])
        if params.get("description"):
            body["description"] = params["description"]
        context = _payment_context(params)
        if context:
            body["context"] = context
        resp = self._payments_post("/payments/charges", body, params, credentials)
        return {"charge": _strip_payment(resp)}

    def _get_charge(self, params: dict, credentials: dict) -> dict:
        charge_id = _segment(_required(params, "charge_id"), "charge_id")
        resp = self._payments_get(f"/payments/charges/{charge_id}", params, credentials)
        return {"charge": _strip_payment(resp)}

    def _capture_charge(self, params: dict, credentials: dict) -> dict:
        charge_id = _segment(_required(params, "charge_id"), "charge_id")
        body = _compact(
            {
                "amount": _money(_required(params, "amount")),
                "description": params.get("description"),
                "context": _payment_context(params) or None,
            }
        )
        resp = self._payments_post(
            f"/payments/charges/{charge_id}/capture", body, params, credentials
        )
        return {"charge": _strip_payment(resp)}

    def _refund_charge(self, params: dict, credentials: dict) -> dict:
        charge_id = _segment(_required(params, "charge_id"), "charge_id")
        resp = self._payments_post(
            f"/payments/charges/{charge_id}/refunds",
            _refund_body(params),
            params,
            credentials,
        )
        return {"refund": _strip_payment(resp)}

    def _get_charge_refund(self, params: dict, credentials: dict) -> dict:
        charge_id = _segment(_required(params, "charge_id"), "charge_id")
        refund_id = _segment(_required(params, "refund_id"), "refund_id")
        resp = self._payments_get(
            f"/payments/charges/{charge_id}/refunds/{refund_id}", params, credentials
        )
        return {"refund": _strip_payment(resp)}

    def _void_charge(self, params: dict, credentials: dict) -> dict:
        request_id = _segment(
            _required(params, "charge_request_id"), "charge_request_id"
        )
        resp = self._payments_post(
            f"/payments/txn-requests/{request_id}/void", {}, params, credentials
        )
        return {"refund": _strip_payment(resp)}

    def _create_echeck(self, params: dict, credentials: dict) -> dict:
        body = {
            "amount": _money(_required(params, "amount")),
            "paymentMode": params.get("payment_mode") or "WEB",
            **_payment_source(params, "token", "bank_account_id", "bankAccountOnFile"),
        }
        if params.get("description"):
            body["description"] = params["description"]
        if params.get("check_number"):
            body["checkNumber"] = str(params["check_number"])
        resp = self._payments_post("/payments/echecks", body, params, credentials)
        return {"echeck": _strip_payment(resp)}

    def _get_echeck(self, params: dict, credentials: dict) -> dict:
        echeck_id = _segment(_required(params, "echeck_id"), "echeck_id")
        resp = self._payments_get(f"/payments/echecks/{echeck_id}", params, credentials)
        return {"echeck": _strip_payment(resp)}

    def _refund_echeck(self, params: dict, credentials: dict) -> dict:
        echeck_id = _segment(_required(params, "echeck_id"), "echeck_id")
        resp = self._payments_post(
            f"/payments/echecks/{echeck_id}/refunds",
            _refund_body(params),
            params,
            credentials,
        )
        return {"refund": _strip_payment(resp)}

    def _get_echeck_refund(self, params: dict, credentials: dict) -> dict:
        echeck_id = _segment(_required(params, "echeck_id"), "echeck_id")
        refund_id = _segment(_required(params, "refund_id"), "refund_id")
        resp = self._payments_get(
            f"/payments/echecks/{echeck_id}/refunds/{refund_id}", params, credentials
        )
        return {"refund": _strip_payment(resp)}

    def _wallet_base(self, wallet: "Wallet", params: dict) -> str:
        customer_id = _segment(_required(params, "customer_id"), "customer_id")
        return f"/customers/{customer_id}/{wallet.path}"

    def _wallet_list(self, wallet: "Wallet", params: dict, credentials: dict) -> dict:
        base = self._wallet_base(wallet, params)
        query = None
        if params.get("count") is not None:
            query = {"count": _clamp(params["count"], 1, 100)}
        resp = self._payments_get(base, params, credentials, query)
        rows = resp if isinstance(resp, list) else []
        return {wallet.plural: [_strip_payment(r) for r in rows]}

    def _wallet_get(self, wallet: "Wallet", params: dict, credentials: dict) -> dict:
        base = self._wallet_base(wallet, params)
        item_id = _segment(_required(params, wallet.id_param), wallet.id_param)
        resp = self._payments_get(f"{base}/{item_id}", params, credentials)
        return {wallet.key: _strip_payment(resp)}

    def _wallet_create(self, wallet: "Wallet", params: dict, credentials: dict) -> dict:
        base = self._wallet_base(wallet, params)
        body = {"value": _required(params, "token")}
        resp = self._payments_post(f"{base}/createFromToken", body, params, credentials)
        return {wallet.key: _strip_payment(resp)}

    def _wallet_delete(self, wallet: "Wallet", params: dict, credentials: dict) -> dict:
        base = self._wallet_base(wallet, params)
        item_id = _segment(_required(params, wallet.id_param), wallet.id_param)
        http, headers = self._payments(params, credentials)
        http.delete(f"{base}/{item_id}", headers=headers)
        return {"id": item_id, "deleted": True}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _strip_customer(c: dict) -> dict:
    addr = c.get("BillAddr") or {}
    return {
        "id": c.get("Id"),
        "display_name": c.get("DisplayName"),
        "company_name": c.get("CompanyName"),
        "given_name": c.get("GivenName"),
        "family_name": c.get("FamilyName"),
        "primary_email": (c.get("PrimaryEmailAddr") or {}).get("Address"),
        "primary_phone": (c.get("PrimaryPhone") or {}).get("FreeFormNumber"),
        "balance": c.get("Balance"),
        "active": c.get("Active"),
        "address": {
            "line1": addr.get("Line1"),
            "city": addr.get("City"),
            "country_sub_division_code": addr.get("CountrySubDivisionCode"),
            "postal_code": addr.get("PostalCode"),
            "country": addr.get("Country"),
        }
        if addr
        else None,
        "sync_token": c.get("SyncToken"),
    }


def _strip_invoice(inv: dict) -> dict:
    return {
        "id": inv.get("Id"),
        "doc_number": inv.get("DocNumber"),
        "txn_date": inv.get("TxnDate"),
        "due_date": inv.get("DueDate"),
        "customer_id": (inv.get("CustomerRef") or {}).get("value"),
        "customer_name": (inv.get("CustomerRef") or {}).get("name"),
        "total_amount": inv.get("TotalAmt"),
        "balance": inv.get("Balance"),
        "currency": (inv.get("CurrencyRef") or {}).get("value"),
        "lines": [
            {
                "id": line.get("Id"),
                "amount": line.get("Amount"),
                "description": line.get("Description"),
                "detail_type": line.get("DetailType"),
            }
            for line in inv.get("Line", [])
        ],
        "sync_token": inv.get("SyncToken"),
    }


def _segment(value: Any, name: str) -> str:
    text = str(value)
    if not _SEGMENT_RE.fullmatch(text) or set(text) == {"."}:
        raise ExecutionError(BAD_REQUEST, f"invalid {name}: {text!r}")
    return text


def _is_production(params: dict, credentials: dict) -> bool:
    env = params.get("environment") or credentials.get("environment") or "sandbox"
    return env.lower() == "production"


def _idempotency_key(params: dict) -> str:
    key = params.get("idempotency_key")
    if key is None:
        return str(uuid.uuid4())
    if not isinstance(key, str) or not key:
        raise ExecutionError(BAD_REQUEST, "idempotency_key must be a non-empty string")
    if len(key) > IDEMPOTENCY_KEY_MAX:
        raise ExecutionError(
            BAD_REQUEST, f"idempotency_key exceeds {IDEMPOTENCY_KEY_MAX} chars"
        )
    return _segment(key, "idempotency_key")


def _strip_raw(obj: dict) -> dict:
    return {k: v for k, v in obj.items() if k not in ("domain", "sparse")}


def _ref(value: Any) -> dict:
    return {"value": str(value)}


def _compact(d: dict) -> dict:
    return {k: v for k, v in d.items() if v is not None}


def _address(addr: dict) -> dict:
    return _compact(
        {
            "Line1": addr.get("line1"),
            "Line2": addr.get("line2"),
            "City": addr.get("city"),
            "CountrySubDivisionCode": addr.get("country_sub_division_code"),
            "PostalCode": addr.get("postal_code"),
            "Country": addr.get("country"),
        }
    )


def _opt_ref(li: dict, name: str) -> Optional[dict]:
    return _ref(li[name]) if li.get(name) else None


def _amount(li: dict) -> float:
    if li.get("amount") is None:
        raise ExecutionError(BAD_REQUEST, "every line item needs an amount")
    return float(li["amount"])


def _sales_lines(items: list) -> list:
    lines = []
    for li in items:
        line = {"Amount": _amount(li), "Description": li.get("description")}
        if li.get("detail_type") == "DescriptionOnly":
            line["DetailType"] = "DescriptionOnly"
            line["DescriptionLineDetail"] = {}
        else:
            line["DetailType"] = "SalesItemLineDetail"
            line["SalesItemLineDetail"] = _compact(
                {
                    "ItemRef": _opt_ref(li, "item_id"),
                    "Qty": li.get("qty"),
                    "UnitPrice": li.get("unit_price"),
                    "TaxCodeRef": _opt_ref(li, "tax_code_id"),
                    "ClassRef": _opt_ref(li, "class_id"),
                    "ServiceDate": li.get("service_date"),
                }
            )
        lines.append(_compact(line))
    return lines


def _expense_lines(items: list) -> list:
    lines = []
    for li in items:
        shared = {
            "CustomerRef": _opt_ref(li, "customer_id"),
            "BillableStatus": li.get("billable_status"),
            "TaxCodeRef": _opt_ref(li, "tax_code_id"),
            "ClassRef": _opt_ref(li, "class_id"),
        }
        if li.get("item_id"):
            detail_type = "ItemBasedExpenseLineDetail"
            detail = {
                "ItemRef": _ref(li["item_id"]),
                "Qty": li.get("qty"),
                "UnitPrice": li.get("unit_price"),
                **shared,
            }
        elif li.get("account_id"):
            detail_type = "AccountBasedExpenseLineDetail"
            detail = {"AccountRef": _ref(li["account_id"]), **shared}
        else:
            raise ExecutionError(
                BAD_REQUEST, "expense line items need an account_id or item_id"
            )
        lines.append(
            _compact(
                {
                    "Amount": _amount(li),
                    "Description": li.get("description"),
                    "DetailType": detail_type,
                    detail_type: _compact(detail),
                }
            )
        )
    return lines


def _journal_lines(items: list) -> list:
    lines = []
    balance = 0.0
    for li in items:
        posting = li.get("posting_type")
        if posting not in ("Debit", "Credit"):
            raise ExecutionError(
                BAD_REQUEST, "journal lines need posting_type Debit or Credit"
            )
        if not li.get("account_id"):
            raise ExecutionError(BAD_REQUEST, "journal lines need an account_id")
        amount = _amount(li)
        balance += amount if posting == "Debit" else -amount
        entity = None
        if li.get("entity_id"):
            entity = {
                "Type": li.get("entity_type") or "Customer",
                "EntityRef": _ref(li["entity_id"]),
            }
        lines.append(
            _compact(
                {
                    "Amount": amount,
                    "Description": li.get("description"),
                    "DetailType": "JournalEntryLineDetail",
                    "JournalEntryLineDetail": _compact(
                        {
                            "PostingType": posting,
                            "AccountRef": _ref(li["account_id"]),
                            "Entity": entity,
                            "ClassRef": _opt_ref(li, "class_id"),
                            "DepartmentRef": _opt_ref(li, "department_id"),
                            "TaxCodeRef": _opt_ref(li, "tax_code_id"),
                        }
                    ),
                }
            )
        )
    if round(balance, 2) != 0:
        raise ExecutionError(
            BAD_REQUEST, "journal entry debits and credits must balance"
        )
    return lines


def _deposit_lines(items: list) -> list:
    lines = []
    for li in items:
        if li.get("txn_id"):
            lines.append(
                {
                    "Amount": _amount(li),
                    "LinkedTxn": [
                        {
                            "TxnId": str(li["txn_id"]),
                            "TxnType": li.get("txn_type") or "Payment",
                        }
                    ],
                }
            )
            continue
        if not li.get("account_id"):
            raise ExecutionError(
                BAD_REQUEST, "deposit line items need an account_id or txn_id"
            )
        lines.append(
            _compact(
                {
                    "Amount": _amount(li),
                    "Description": li.get("description"),
                    "DetailType": "DepositLineDetail",
                    "DepositLineDetail": _compact(
                        {
                            "AccountRef": _ref(li["account_id"]),
                            "ClassRef": _opt_ref(li, "class_id"),
                            "PaymentMethodRef": _opt_ref(li, "payment_method_id"),
                            "CheckNum": li.get("check_num"),
                        }
                    ),
                }
            )
        )
    return lines


def _linked_lines(items: list) -> list:
    lines = []
    for li in items:
        if not li.get("txn_id") or not li.get("txn_type"):
            raise ExecutionError(BAD_REQUEST, "linked lines need txn_id and txn_type")
        lines.append(
            {
                "Amount": _amount(li),
                "LinkedTxn": [{"TxnId": str(li["txn_id"]), "TxnType": li["txn_type"]}],
            }
        )
    return lines


def _adjustment_lines(items: list) -> list:
    lines = []
    for li in items:
        if not li.get("item_id") or li.get("qty_diff") in (None, ""):
            raise ExecutionError(
                BAD_REQUEST, "adjustment lines need item_id and qty_diff"
            )
        lines.append(
            {
                "DetailType": "ItemAdjustmentLineDetail",
                "ItemAdjustmentLineDetail": {
                    "ItemRef": _ref(li["item_id"]),
                    "QtyDiff": float(li["qty_diff"]),
                },
            }
        )
    return lines


def _tax_rate_detail(d: dict) -> dict:
    return _compact(
        {
            "TaxRateId": d.get("tax_rate_id"),
            "TaxRateName": d.get("tax_rate_name"),
            "RateValue": str(d["rate_value"])
            if d.get("rate_value") is not None
            else None,
            "TaxAgencyId": d.get("tax_agency_id"),
            "TaxApplicableOn": d.get("tax_applicable_on"),
        }
    )


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _child_text(node: ET.Element, name: str) -> Optional[str]:
    for child in node:
        if _local(child.tag) == name.lower():
            return (child.text or "").strip()
    return None


def _int_or_none(text: Optional[str]) -> Optional[int]:
    try:
        return int(text) if text not in (None, "") else None
    except ValueError:
        return None


def _flag(text: Optional[str]) -> Optional[bool]:
    if text is None:
        return None
    return text.lower() in ("true", "on")


def _parse_entitlements(text: str) -> dict:
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        raise ExecutionError(UPSTREAM_ERROR, f"unreadable entitlements response: {e}")
    entitlements = []
    thresholds = []
    for node in root.iter():
        tag = _local(node.tag)
        if tag == "entitlement":
            entitlements.append(
                {
                    "id": node.get("id"),
                    "name": _child_text(node, "name"),
                    "enabled": _flag(_child_text(node, "term")),
                }
            )
        elif tag == "threshold":
            thresholds.append(
                {
                    "name": _child_text(node, "name"),
                    "limit": _int_or_none(_child_text(node, "limit")),
                    "enforced": _flag(_child_text(node, "enforced")),
                    "current_count": _int_or_none(_child_text(node, "currentCount")),
                    "above_threshold": _flag(_child_text(node, "aboveThreshold")),
                }
            )
    return {
        "qbo_company": _flag(_child_text(root, "QboCompany")),
        "plan_name": _child_text(root, "PlanName"),
        "max_users": _int_or_none(_child_text(root, "MaxUsers")),
        "current_users": _int_or_none(_child_text(root, "CurrentUsers")),
        "days_remaining_trial": _int_or_none(_child_text(root, "DaysRemainingTrial")),
        "entitlements": entitlements,
        "thresholds": thresholds,
    }


_SCHEDULE_FIELDS = (
    ("interval_type", "IntervalType", "str"),
    ("num_interval", "NumInterval", "int"),
    ("day_of_month", "DayOfMonth", "int"),
    ("day_of_week", "DayOfWeek", "str"),
    ("week_of_month", "WeekOfMonth", "str"),
    ("month_of_year", "MonthOfYear", "str"),
    ("start_date", "StartDate", "str"),
    ("end_date", "EndDate", "str"),
    ("max_occurrences", "MaxOccurrences", "int"),
    ("days_before", "DaysBefore", "int"),
    ("remind_days", "RemindDays", "int"),
)


def _schedule(schedule: dict) -> Optional[dict]:
    if not isinstance(schedule, dict):
        raise ExecutionError(BAD_REQUEST, "schedule must be an object")
    return _build_body(_SCHEDULE_FIELDS, schedule) or None


def _recurring_entity(txn_type: str) -> "Entity":
    ent = RECURRING_ENTITIES.get(txn_type)
    if not ent:
        raise ExecutionError(BAD_REQUEST, f"unsupported recurring txn_type: {txn_type}")
    return ent


def _money(value: Any) -> str:
    try:
        amount = float(value)
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, f"invalid amount: {value!r}")
    if amount <= 0:
        raise ExecutionError(BAD_REQUEST, "amount must be greater than zero")
    return f"{amount:.2f}"


def _payment_source(params: dict, token: str, saved: str, key: str) -> dict:
    has_token, has_saved = bool(params.get(token)), bool(params.get(saved))
    if has_token == has_saved:
        raise ExecutionError(BAD_REQUEST, f"pass exactly one of {token} or {saved}")
    if has_token:
        return {"token": params[token]}
    return {key: str(params[saved])}


def _payment_context(params: dict) -> dict:
    context = {}
    if params.get("is_ecommerce") is not None:
        context["isEcommerce"] = bool(params["is_ecommerce"])
    if params.get("is_mobile") is not None:
        context["mobile"] = bool(params["is_mobile"])
    if params.get("recurring") is not None:
        context["recurring"] = bool(params["recurring"])
    if params.get("tax") is not None:
        context["tax"] = float(params["tax"])
    return context


def _refund_body(params: dict) -> dict:
    body = {"amount": _money(_required(params, "amount"))}
    if params.get("description"):
        body["description"] = params["description"]
    context = _payment_context(params)
    if context:
        body["context"] = context
    return body


def _strip_payment(obj: Any) -> dict:
    if not isinstance(obj, dict):
        return {}
    # token: single-use payment token echoed back on charges and eChecks
    return scrub.drop(obj, ["token"])


class Wallet(NamedTuple):
    key: str
    plural: str
    path: str
    id_param: str


WALLETS = {
    "card": Wallet("card", "cards", "cards", "card_id"),
    "bank_account": Wallet(
        "bank_account", "bank_accounts", "bank-accounts", "bank_account_id"
    ),
}


def _wallet_capability_id(op: str, kind: str) -> str:
    noun = WALLETS[kind].plural if op == "list" else WALLETS[kind].key
    return f"quickbooks.{op}_customer_{noun}"


_LINE_BUILDERS: dict[str, Callable[[list], list]] = {
    "sales_lines": _sales_lines,
    "expense_lines": _expense_lines,
    "journal_lines": _journal_lines,
    "deposit_lines": _deposit_lines,
    "linked_lines": _linked_lines,
    "adjustment_lines": _adjustment_lines,
}


def _build_body(fields: tuple, params: dict) -> dict:
    body: dict = {}
    for param, key, kind in fields:
        value = params.get(param)
        if value is None or value == "":
            continue
        if kind == "str":
            body[key] = value
        elif kind == "num":
            body[key] = float(value)
        elif kind == "int":
            body[key] = int(value)
        elif kind == "bool":
            body[key] = bool(value)
        elif kind == "ref":
            body[key] = _ref(value)
        elif kind == "email":
            body[key] = {"Address": value}
        elif kind == "phone":
            body[key] = {"FreeFormNumber": value}
        elif kind == "web":
            body[key] = {"URI": value}
        elif kind == "memo":
            body[key] = {"value": value}
        elif kind == "addr":
            body[key] = _address(value)
        elif kind.startswith("parent:"):
            body[key] = _ref(value)
            body[kind.split(":", 1)[1]] = True
        elif kind in _LINE_BUILDERS:
            if not value:
                raise ExecutionError(BAD_REQUEST, f"{param} must not be empty")
            body[key] = _LINE_BUILDERS[kind](value)
        else:
            raise ValueError(f"unknown field kind {kind}")
    return body


def _finish_bill_payment(body: dict, params: dict, creating: bool) -> None:
    pay_type = params.get("pay_type")
    if pay_type == "Check":
        if params.get("bank_account_id"):
            body["CheckPayment"] = {"BankAccountRef": _ref(params["bank_account_id"])}
        elif creating:
            raise ExecutionError(
                BAD_REQUEST, "Check bill payments need bank_account_id"
            )
    elif pay_type == "CreditCard":
        if params.get("credit_card_account_id"):
            body["CreditCardPayment"] = {
                "CCAccountRef": _ref(params["credit_card_account_id"])
            }
        elif creating:
            raise ExecutionError(
                BAD_REQUEST, "CreditCard bill payments need credit_card_account_id"
            )


def _finish_purchase(body: dict, params: dict, creating: bool) -> None:
    if params.get("payee_id"):
        body["EntityRef"] = {
            "value": str(params["payee_id"]),
            "type": params.get("payee_type") or "Vendor",
        }


def _finish_time_activity(body: dict, params: dict, creating: bool) -> None:
    if params.get("employee_id"):
        body["NameOf"] = "Employee"
    elif params.get("vendor_id"):
        body["NameOf"] = "Vendor"
    elif creating:
        raise ExecutionError(
            BAD_REQUEST, "time activities need an employee_id or vendor_id"
        )


def _finish_attachable(body: dict, params: dict, creating: bool) -> None:
    if params.get("entity_id"):
        if not params.get("entity_type"):
            raise ExecutionError(BAD_REQUEST, "entity_type is required with entity_id")
        body["AttachableRef"] = [
            {
                "EntityRef": {
                    "type": params["entity_type"],
                    "value": str(params["entity_id"]),
                },
                "IncludeOnSend": bool(params.get("include_on_send", False)),
            }
        ]


class Entity(NamedTuple):
    key: str
    plural: str
    name: str
    path: str
    ops: tuple
    fields: tuple = ()
    create_required: tuple = ()
    shape: Callable[[dict], dict] = _strip_raw
    finish: Optional[Callable[[dict, dict, bool], None]] = None
    id_param: str = ""


def _entity(key: str, plural: str, name: str, path: str, ops: tuple, **kw) -> Entity:
    return Entity(key, plural, name, path, ops, id_param=f"{key}_id", **kw)


def _capability_id(ent: Entity, op: str) -> str:
    noun = ent.plural if op == "list" else ent.key
    return f"quickbooks.{op}_{noun}"


_PARTY = (
    ("display_name", "DisplayName", "str"),
    ("company_name", "CompanyName", "str"),
    ("given_name", "GivenName", "str"),
    ("family_name", "FamilyName", "str"),
    ("primary_email", "PrimaryEmailAddr", "email"),
    ("primary_phone", "PrimaryPhone", "phone"),
    ("mobile_phone", "Mobile", "phone"),
    ("web_addr", "WebAddr", "web"),
    ("active", "Active", "bool"),
)

_TXN = (
    ("txn_date", "TxnDate", "str"),
    ("doc_number", "DocNumber", "str"),
    ("private_note", "PrivateNote", "str"),
    ("currency", "CurrencyRef", "ref"),
    ("exchange_rate", "ExchangeRate", "num"),
)

_SALES_FORM = _TXN + (
    ("customer_id", "CustomerRef", "ref"),
    ("line_items", "Line", "sales_lines"),
    ("customer_memo", "CustomerMemo", "memo"),
    ("bill_email", "BillEmail", "email"),
    ("class_id", "ClassRef", "ref"),
    ("department_id", "DepartmentRef", "ref"),
)

_VENDOR_FORM = _TXN + (
    ("vendor_id", "VendorRef", "ref"),
    ("line_items", "Line", "expense_lines"),
    ("ap_account_id", "APAccountRef", "ref"),
    ("department_id", "DepartmentRef", "ref"),
)

CUSTOMER_UPDATE_FIELDS = _PARTY + (
    ("notes", "Notes", "str"),
    ("bill_address", "BillAddr", "addr"),
    ("ship_address", "ShipAddr", "addr"),
    ("term_id", "SalesTermRef", "ref"),
    ("payment_method_id", "PaymentMethodRef", "ref"),
    ("taxable", "Taxable", "bool"),
)

INVOICE_UPDATE_FIELDS = _SALES_FORM + (
    ("due_date", "DueDate", "str"),
    ("term_id", "SalesTermRef", "ref"),
)

COMPANY_INFO_FIELDS = (
    ("company_name", "CompanyName", "str"),
    ("legal_name", "LegalName", "str"),
    ("company_address", "CompanyAddr", "addr"),
    ("legal_address", "LegalAddr", "addr"),
    ("customer_communication_address", "CustomerCommunicationAddr", "addr"),
    ("email", "Email", "email"),
    ("customer_communication_email", "CustomerCommunicationEmailAddr", "email"),
    ("primary_phone", "PrimaryPhone", "phone"),
    ("web_addr", "WebAddr", "web"),
)

PREFERENCE_SECTIONS = {
    "accounting_info_prefs": "AccountingInfoPrefs",
    "product_and_services_prefs": "ProductAndServicesPrefs",
    "sales_forms_prefs": "SalesFormsPrefs",
    "email_messages_prefs": "EmailMessagesPrefs",
    "vendor_and_purchases_prefs": "VendorAndPurchasesPrefs",
    "time_tracking_prefs": "TimeTrackingPrefs",
    "tax_prefs": "TaxPrefs",
    "currency_prefs": "CurrencyPrefs",
    "report_prefs": "ReportPrefs",
    "other_prefs": "OtherPrefs",
}

REPORTS = (
    "AccountList",
    "AgedPayableDetail",
    "AgedPayables",
    "AgedReceivableDetail",
    "AgedReceivables",
    "BalanceSheet",
    "CashFlow",
    "ClassSales",
    "CustomerBalance",
    "CustomerBalanceDetail",
    "CustomerIncome",
    "CustomerSales",
    "DepartmentSales",
    "FECReport",
    "GeneralLedger",
    "GeneralLedgerFR",
    "InventoryValuationDetail",
    "InventoryValuationSummary",
    "ItemSales",
    "JournalReport",
    "JournalReportFR",
    "ProfitAndLoss",
    "ProfitAndLossDetail",
    "TaxSummary",
    "TransactionList",
    "TransactionListByCustomer",
    "TransactionListByVendor",
    "TransactionListWithSplits",
    "TrialBalance",
    "VendorBalance",
    "VendorBalanceDetail",
    "VendorExpenses",
)

REPORT_PARAMS = {
    "start_date": "start_date",
    "end_date": "end_date",
    "date_macro": "date_macro",
    "accounting_method": "accounting_method",
    "summarize_column_by": "summarize_column_by",
    "customer_ids": "customer",
    "vendor_ids": "vendor",
    "item_ids": "item",
    "class_ids": "class",
    "department_ids": "department",
    "account_ids": "account",
    "aging_method": "aging_method",
    "report_date": "report_date",
    "columns": "columns",
    "group_by": "group_by",
    "sort_by": "sort_by",
    "sort_order": "sort_order",
    "source_account_ids": "source_account",
    "source_account_type": "account_type",
    "journal_codes": "journal_code",
    "attachment_type": "attachmentType",
    "with_qbo_identifier": "withQboIdentifier",
    "add_due_date": "add_due_date",
}

_RW = ("list", "get", "create", "update")
_TXN_OPS = ("list", "get", "create", "update", "delete")

ENTITIES: tuple[Entity, ...] = (
    _entity(
        "customer",
        "customers",
        "Customer",
        "customer",
        ("update",),
        fields=CUSTOMER_UPDATE_FIELDS,
        shape=_strip_customer,
    ),
    _entity(
        "invoice",
        "invoices",
        "Invoice",
        "invoice",
        ("update", "delete", "void", "send"),
        fields=INVOICE_UPDATE_FIELDS,
        shape=_strip_invoice,
    ),
    _entity(
        "account",
        "accounts",
        "Account",
        "account",
        ("get", "create", "update"),
        fields=(
            ("name", "Name", "str"),
            ("account_type", "AccountType", "str"),
            ("account_sub_type", "AccountSubType", "str"),
            ("description", "Description", "str"),
            ("acct_num", "AcctNum", "str"),
            ("parent_id", "ParentRef", "parent:SubAccount"),
            ("currency", "CurrencyRef", "ref"),
            ("tax_code_id", "TaxCodeRef", "ref"),
            ("active", "Active", "bool"),
        ),
        create_required=("name", "account_type"),
    ),
    _entity(
        "vendor",
        "vendors",
        "Vendor",
        "vendor",
        _RW,
        fields=_PARTY
        + (
            ("bill_address", "BillAddr", "addr"),
            ("term_id", "TermRef", "ref"),
            ("acct_num", "AcctNum", "str"),
            ("vendor_1099", "Vendor1099", "bool"),
            ("currency", "CurrencyRef", "ref"),
        ),
        create_required=("display_name",),
    ),
    _entity(
        "employee",
        "employees",
        "Employee",
        "employee",
        _RW,
        fields=(
            ("display_name", "DisplayName", "str"),
            ("given_name", "GivenName", "str"),
            ("family_name", "FamilyName", "str"),
            ("primary_email", "PrimaryEmailAddr", "email"),
            ("primary_phone", "PrimaryPhone", "phone"),
            ("mobile_phone", "Mobile", "phone"),
            ("active", "Active", "bool"),
            ("primary_address", "PrimaryAddr", "addr"),
            ("employee_number", "EmployeeNumber", "str"),
            ("hired_date", "HiredDate", "str"),
            ("released_date", "ReleasedDate", "str"),
            ("billable_time", "BillableTime", "bool"),
            ("bill_rate", "BillRate", "num"),
        ),
        create_required=("given_name",),
    ),
    _entity(
        "item",
        "items",
        "Item",
        "item",
        _RW,
        fields=(
            ("name", "Name", "str"),
            ("type", "Type", "str"),
            ("description", "Description", "str"),
            ("purchase_description", "PurchaseDesc", "str"),
            ("unit_price", "UnitPrice", "num"),
            ("purchase_cost", "PurchaseCost", "num"),
            ("sku", "Sku", "str"),
            ("income_account_id", "IncomeAccountRef", "ref"),
            ("expense_account_id", "ExpenseAccountRef", "ref"),
            ("asset_account_id", "AssetAccountRef", "ref"),
            ("track_qty_on_hand", "TrackQtyOnHand", "bool"),
            ("qty_on_hand", "QtyOnHand", "num"),
            ("inv_start_date", "InvStartDate", "str"),
            ("taxable", "Taxable", "bool"),
            ("parent_id", "ParentRef", "parent:SubItem"),
            ("active", "Active", "bool"),
        ),
        create_required=("name", "type"),
    ),
    _entity(
        "class",
        "classes",
        "Class",
        "class",
        _RW,
        fields=(
            ("name", "Name", "str"),
            ("parent_id", "ParentRef", "parent:SubClass"),
            ("active", "Active", "bool"),
        ),
        create_required=("name",),
    ),
    _entity(
        "department",
        "departments",
        "Department",
        "department",
        _RW,
        fields=(
            ("name", "Name", "str"),
            ("parent_id", "ParentRef", "parent:SubDepartment"),
            ("active", "Active", "bool"),
        ),
        create_required=("name",),
    ),
    _entity(
        "term",
        "terms",
        "Term",
        "term",
        _RW,
        fields=(
            ("name", "Name", "str"),
            ("due_days", "DueDays", "int"),
            ("discount_percent", "DiscountPercent", "num"),
            ("discount_days", "DiscountDays", "int"),
            ("active", "Active", "bool"),
        ),
        create_required=("name",),
    ),
    _entity(
        "payment_method",
        "payment_methods",
        "PaymentMethod",
        "paymentmethod",
        _RW,
        fields=(
            ("name", "Name", "str"),
            ("type", "Type", "str"),
            ("active", "Active", "bool"),
        ),
        create_required=("name",),
    ),
    _entity(
        "tax_agency",
        "tax_agencies",
        "TaxAgency",
        "taxagency",
        ("list", "get", "create"),
        fields=(
            ("display_name", "DisplayName", "str"),
            ("tax_tracked_on_sales", "TaxTrackedOnSales", "bool"),
            ("tax_tracked_on_purchases", "TaxTrackedOnPurchases", "bool"),
        ),
        create_required=("display_name",),
    ),
    _entity("tax_code", "tax_codes", "TaxCode", "taxcode", ("list", "get")),
    _entity("tax_rate", "tax_rates", "TaxRate", "taxrate", ("list", "get")),
    _entity(
        "tax_classification",
        "tax_classifications",
        "TaxClassification",
        "taxclassification",
        ("list",),
    ),
    _entity("tax_payment", "tax_payments", "TaxPayment", "taxpayment", ("list", "get")),
    _entity(
        "company_currency",
        "company_currencies",
        "CompanyCurrency",
        "companycurrency",
        _RW,
        fields=(("code", "Code", "str"), ("active", "Active", "bool")),
        create_required=("code",),
    ),
    _entity(
        "customer_type",
        "customer_types",
        "CustomerType",
        "customertype",
        ("list", "get"),
    ),
    _entity("budget", "budgets", "Budget", "budget", ("list",)),
    _entity(
        "reimburse_charge",
        "reimburse_charges",
        "ReimburseCharge",
        "reimbursecharge",
        ("list", "get"),
    ),
    _entity(
        "journal_code",
        "journal_codes",
        "JournalCode",
        "journalcode",
        _RW,
        fields=(
            ("name", "Name", "str"),
            ("type", "Type", "str"),
            ("description", "Description", "str"),
            ("active", "Active", "bool"),
        ),
        create_required=("name", "type"),
    ),
    _entity(
        "recurring_transaction",
        "recurring_transactions",
        "RecurringTransaction",
        "recurringtransaction",
        ("list", "get"),
    ),
    _entity(
        "exchange_rate", "exchange_rates", "ExchangeRate", "exchangerate", ("list",)
    ),
    _entity(
        "attachable",
        "attachables",
        "Attachable",
        "attachable",
        _TXN_OPS,
        fields=(
            ("note", "Note", "str"),
            ("file_name", "FileName", "str"),
            ("category", "Category", "str"),
        ),
        create_required=("note",),
        finish=_finish_attachable,
    ),
    _entity(
        "estimate",
        "estimates",
        "Estimate",
        "estimate",
        _TXN_OPS + ("send",),
        fields=_SALES_FORM
        + (
            ("expiration_date", "ExpirationDate", "str"),
            ("txn_status", "TxnStatus", "str"),
        ),
        create_required=("customer_id", "line_items"),
    ),
    _entity(
        "sales_receipt",
        "sales_receipts",
        "SalesReceipt",
        "salesreceipt",
        _TXN_OPS + ("void", "send"),
        fields=_SALES_FORM
        + (
            ("deposit_to_account_id", "DepositToAccountRef", "ref"),
            ("payment_method_id", "PaymentMethodRef", "ref"),
            ("payment_ref_num", "PaymentRefNum", "str"),
        ),
        create_required=("line_items",),
    ),
    _entity(
        "credit_memo",
        "credit_memos",
        "CreditMemo",
        "creditmemo",
        _TXN_OPS + ("send",),
        fields=_SALES_FORM,
        create_required=("customer_id", "line_items"),
    ),
    _entity(
        "refund_receipt",
        "refund_receipts",
        "RefundReceipt",
        "refundreceipt",
        _TXN_OPS + ("send",),
        fields=_SALES_FORM
        + (
            ("deposit_to_account_id", "DepositToAccountRef", "ref"),
            ("payment_method_id", "PaymentMethodRef", "ref"),
            ("payment_ref_num", "PaymentRefNum", "str"),
        ),
        create_required=("line_items", "deposit_to_account_id"),
    ),
    _entity(
        "payment",
        "payments",
        "Payment",
        "payment",
        _TXN_OPS + ("void", "send"),
        fields=_TXN
        + (
            ("customer_id", "CustomerRef", "ref"),
            ("total_amount", "TotalAmt", "num"),
            ("line_items", "Line", "linked_lines"),
            ("payment_method_id", "PaymentMethodRef", "ref"),
            ("deposit_to_account_id", "DepositToAccountRef", "ref"),
            ("payment_ref_num", "PaymentRefNum", "str"),
        ),
        create_required=("customer_id", "total_amount"),
    ),
    _entity(
        "deposit",
        "deposits",
        "Deposit",
        "deposit",
        _TXN_OPS,
        fields=_TXN
        + (
            ("deposit_to_account_id", "DepositToAccountRef", "ref"),
            ("line_items", "Line", "deposit_lines"),
            ("department_id", "DepartmentRef", "ref"),
        ),
        create_required=("deposit_to_account_id", "line_items"),
    ),
    _entity(
        "transfer",
        "transfers",
        "Transfer",
        "transfer",
        _TXN_OPS,
        fields=(
            ("from_account_id", "FromAccountRef", "ref"),
            ("to_account_id", "ToAccountRef", "ref"),
            ("amount", "Amount", "num"),
            ("txn_date", "TxnDate", "str"),
            ("private_note", "PrivateNote", "str"),
        ),
        create_required=("from_account_id", "to_account_id", "amount"),
    ),
    _entity(
        "bill",
        "bills",
        "Bill",
        "bill",
        _TXN_OPS,
        fields=_VENDOR_FORM
        + (("due_date", "DueDate", "str"), ("term_id", "SalesTermRef", "ref")),
        create_required=("vendor_id", "line_items"),
    ),
    _entity(
        "bill_payment",
        "bill_payments",
        "BillPayment",
        "billpayment",
        _TXN_OPS + ("void",),
        fields=_TXN
        + (
            ("vendor_id", "VendorRef", "ref"),
            ("total_amount", "TotalAmt", "num"),
            ("pay_type", "PayType", "str"),
            ("line_items", "Line", "linked_lines"),
            ("ap_account_id", "APAccountRef", "ref"),
        ),
        create_required=("vendor_id", "total_amount", "pay_type", "line_items"),
        finish=_finish_bill_payment,
    ),
    _entity(
        "vendor_credit",
        "vendor_credits",
        "VendorCredit",
        "vendorcredit",
        _TXN_OPS,
        fields=_VENDOR_FORM,
        create_required=("vendor_id", "line_items"),
    ),
    _entity(
        "expense",
        "expenses",
        "Purchase",
        "purchase",
        _TXN_OPS,
        fields=_TXN
        + (
            ("account_id", "AccountRef", "ref"),
            ("payment_type", "PaymentType", "str"),
            ("line_items", "Line", "expense_lines"),
            ("payment_method_id", "PaymentMethodRef", "ref"),
            ("credit", "Credit", "bool"),
            ("department_id", "DepartmentRef", "ref"),
        ),
        create_required=("account_id", "payment_type", "line_items"),
        finish=_finish_purchase,
    ),
    _entity(
        "purchase_order",
        "purchase_orders",
        "PurchaseOrder",
        "purchaseorder",
        _TXN_OPS + ("send",),
        fields=_VENDOR_FORM
        + (
            ("due_date", "DueDate", "str"),
            ("po_email", "POEmail", "email"),
            ("po_status", "POStatus", "str"),
            ("memo", "Memo", "str"),
            ("ship_address", "ShipAddr", "addr"),
        ),
        create_required=("vendor_id", "line_items"),
    ),
    _entity(
        "journal_entry",
        "journal_entries",
        "JournalEntry",
        "journalentry",
        _TXN_OPS,
        fields=_TXN
        + (
            ("line_items", "Line", "journal_lines"),
            ("adjustment", "Adjustment", "bool"),
        ),
        create_required=("line_items",),
    ),
    _entity(
        "time_activity",
        "time_activities",
        "TimeActivity",
        "timeactivity",
        _TXN_OPS,
        fields=(
            ("employee_id", "EmployeeRef", "ref"),
            ("vendor_id", "VendorRef", "ref"),
            ("customer_id", "CustomerRef", "ref"),
            ("item_id", "ItemRef", "ref"),
            ("class_id", "ClassRef", "ref"),
            ("txn_date", "TxnDate", "str"),
            ("hours", "Hours", "int"),
            ("minutes", "Minutes", "int"),
            ("start_time", "StartTime", "str"),
            ("end_time", "EndTime", "str"),
            ("description", "Description", "str"),
            ("billable_status", "BillableStatus", "str"),
            ("hourly_rate", "HourlyRate", "num"),
        ),
        finish=_finish_time_activity,
    ),
    _entity(
        "credit_card_payment",
        "credit_card_payments",
        "CreditCardPayment",
        "creditcardpayment",
        _TXN_OPS,
        fields=(
            ("credit_card_account_id", "CreditCardAccountRef", "ref"),
            ("bank_account_id", "BankAccountRef", "ref"),
            ("amount", "Amount", "num"),
            ("vendor_id", "VendorRef", "ref"),
            ("txn_date", "TxnDate", "str"),
            ("private_note", "PrivateNote", "str"),
            ("memo", "Memo", "str"),
        ),
        create_required=("credit_card_account_id", "bank_account_id", "amount"),
    ),
    _entity(
        "inventory_adjustment",
        "inventory_adjustments",
        "InventoryAdjustment",
        "inventoryadjustment",
        ("get", "create", "update", "delete"),
        fields=(
            ("adjust_account_id", "AdjustAccountRef", "ref"),
            ("line_items", "Line", "adjustment_lines"),
            ("txn_date", "TxnDate", "str"),
            ("doc_number", "DocNumber", "str"),
            ("private_note", "PrivateNote", "str"),
        ),
        create_required=("adjust_account_id", "line_items"),
    ),
)

_RECURRING_TYPES = (
    "Bill",
    "CreditMemo",
    "Deposit",
    "Estimate",
    "Invoice",
    "JournalEntry",
    "Purchase",
    "PurchaseOrder",
    "RefundReceipt",
    "SalesReceipt",
    "Transfer",
    "VendorCredit",
)

RECURRING_ENTITIES: dict[str, Entity] = {
    e.name: (
        e._replace(create_required=("customer_id", "line_items"))
        if e.name == "Invoice"
        else e
    )
    for e in ENTITIES
    if e.name in _RECURRING_TYPES
}

RECURRING_EXTRA = {"expense": ("payee_id", "payee_type")}

CDC_ENTITIES = (
    "Account",
    "Attachable",
    "Bill",
    "BillPayment",
    "Budget",
    "Class",
    "CompanyCurrency",
    "CreditCardPayment",
    "CreditMemo",
    "Customer",
    "CustomerType",
    "Department",
    "Deposit",
    "Employee",
    "Estimate",
    "Invoice",
    "Item",
    "JournalEntry",
    "Payment",
    "PaymentMethod",
    "Purchase",
    "PurchaseOrder",
    "RecurringTransaction",
    "RefundReceipt",
    "ReimburseCharge",
    "SalesReceipt",
    "TaxPayment",
    "Term",
    "Transfer",
    "Vendor",
    "VendorCredit",
)
