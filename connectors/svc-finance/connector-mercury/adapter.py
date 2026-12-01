"""Mercury (banking for startups) provider adapter — pure business logic.

Capability map:
    mercury.list_accounts              -> GET /api/v1/accounts
    mercury.get_account                -> GET /api/v1/account/{id}
    mercury.list_transactions          -> GET /api/v1/account/{id}/transactions
    mercury.get_transaction            -> GET /api/v1/account/{id}/transaction/{txn_id}
    mercury.list_statements            -> GET /api/v1/account/{id}/statements
    mercury.get_statement              -> GET /api/v1/account/{id}/statements (paged lookup)
    mercury.list_cards                 -> GET /api/v1/account/{id}/cards
    mercury.list_recipients            -> GET /api/v1/recipients
    mercury.get_recipient              -> GET /api/v1/recipient/{id}
    mercury.list_treasury_accounts     -> GET /api/v1/treasury
    mercury.list_treasury_transactions -> GET /api/v1/treasury/{id}/transactions
    mercury.list_treasury_statements   -> GET /api/v1/treasury/{id}/statements
    mercury.send_money                 -> POST /api/v1/account/{id}/transactions
    mercury.create_internal_transfer   -> POST /api/v1/transfer
    mercury.request_transfer           -> POST /api/v1/request-transfer
    mercury.list_send_money_requests   -> GET /api/v1/request-send-money
    mercury.get_send_money_request     -> GET /api/v1/request-send-money/{id}
    mercury.list_transfer_requests     -> GET /api/v1/request-transfer
    mercury.get_transfer_request       -> GET /api/v1/request-transfer/{id}
    mercury.list_all_transactions      -> GET /api/v1/transactions
    mercury.get_transaction_by_id      -> GET /api/v1/transaction/{id}
    mercury.update_transaction         -> PATCH /api/v1/transaction/{id}
    mercury.list_categories            -> GET /api/v1/categories
    mercury.create_category            -> POST /api/v1/categories
    mercury.update_category            -> POST /api/v1/categories/{id}
    mercury.delete_category            -> DELETE /api/v1/categories/{id}
    mercury.list_merchants             -> GET /api/v1/merchants
    mercury.create_recipient           -> POST /api/v1/recipients
    mercury.update_recipient           -> POST /api/v1/recipient/{id}
    mercury.delete_recipient           -> DELETE /api/v1/recipient/{id}
    mercury.list_recipient_attachments -> GET /api/v1/recipients/attachments
    mercury.list_recipient_invites     -> GET /api/v1/recipients/invites
    mercury.get_recipient_invite       -> GET /api/v1/recipients/invites/{id}
    mercury.create_recipient_invite    -> POST /api/v1/recipients/invites
    mercury.delete_recipient_invite    -> DELETE /api/v1/recipients/invites/{id}
    mercury.get_organization           -> GET /api/v1/organization
    mercury.list_users                 -> GET /api/v1/users
    mercury.get_user                   -> GET /api/v1/users/{id}
    mercury.list_credit_accounts       -> GET /api/v1/credit
    mercury.list_credit_statements     -> GET /api/v1/credit/{id}/statements
    mercury.list_safes                 -> GET /api/v1/safes
    mercury.get_safe                   -> GET /api/v1/safes/{id}
    mercury.list_events                -> GET /api/v1/events
    mercury.get_event                  -> GET /api/v1/events/{id}
    mercury.list_all_cards             -> GET /api/v1/cards
    mercury.get_card                   -> GET /api/v1/cards/{id}
    mercury.create_card                -> POST /api/v1/cards
    mercury.update_card                -> POST /api/v1/cards/{id}
    mercury.freeze_card                -> POST /api/v1/cards/{id}/freeze
    mercury.unfreeze_card              -> POST /api/v1/cards/{id}/unfreeze
    mercury.cancel_card                -> POST /api/v1/cards/{id}/cancel
    mercury.list_webhooks              -> GET /api/v1/webhooks
    mercury.get_webhook                -> GET /api/v1/webhooks/{id}
    mercury.create_webhook             -> POST /api/v1/webhooks
    mercury.update_webhook             -> POST /api/v1/webhooks/{id}
    mercury.verify_webhook             -> POST /api/v1/webhooks/{id}/verify
    mercury.delete_webhook             -> DELETE /api/v1/webhooks/{id}
    mercury.list_customers             -> GET /api/v1/ar/customers
    mercury.get_customer               -> GET /api/v1/ar/customers/{id}
    mercury.create_customer            -> POST /api/v1/ar/customers
    mercury.update_customer            -> POST /api/v1/ar/customers/{id}
    mercury.delete_customer            -> DELETE /api/v1/ar/customers/{id}
    mercury.list_invoices              -> GET /api/v1/ar/invoices
    mercury.get_invoice                -> GET /api/v1/ar/invoices/{id}
    mercury.create_invoice             -> POST /api/v1/ar/invoices
    mercury.update_invoice             -> POST /api/v1/ar/invoices/{id}
    mercury.cancel_invoice             -> POST /api/v1/ar/invoices/{id}/cancel
    mercury.list_invoice_attachments   -> GET /api/v1/ar/invoices/{id}/attachments
    mercury.get_invoice_attachment     -> GET /api/v1/ar/attachments/{id}
    mercury.list_budgets               -> GET /api/v1/spend/budgets
    mercury.get_budget                 -> GET /api/v1/spend/budgets/{id}
    mercury.create_budget              -> POST /api/v1/spend/budgets
    mercury.update_budget              -> POST /api/v1/spend/budgets/{id}
    mercury.archive_budget             -> POST /api/v1/spend/budgets/{id}/archive
    mercury.assign_transaction_to_budget -> POST /api/v1/spend/budgets/{id}/assign-transaction
    mercury.list_budget_expenditures   -> GET /api/v1/spend/budgets/{id}/expenditures
    mercury.list_budget_members        -> GET /api/v1/spend/budgets/{id}/members
    mercury.request_send_money         -> POST /api/v1/account/{id}/request-send-money

Notes:
    - Auth: Bearer API key from the dashboard. Pass as ``access_token``.
    - ``request_send_money`` is marked ``write`` in annotations.py: it only
      requests a payment, which still needs approval in Mercury.
"""

from typing import Any
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    NOT_FOUND,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://api.mercury.com"

_STATEMENT_LOOKUP_MAX_PAGES = 20

_PAYMENT_METHODS = {
    "ach": "ach",
    "check": "check",
    "domestic_wire": "domesticWire",
    "international_wire": "internationalWire",
    "real_time_payment": "realTimePayment",
}


class MercuryAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "mercury.list_accounts", credentials, params={"limit": 1}
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "mercury.list_accounts": self._list_accounts,
            "mercury.get_account": self._get_account,
            "mercury.list_transactions": self._list_transactions,
            "mercury.get_transaction": self._get_transaction,
            "mercury.list_statements": self._list_statements,
            "mercury.get_statement": self._get_statement,
            "mercury.list_cards": self._list_cards,
            "mercury.list_recipients": self._list_recipients,
            "mercury.get_recipient": self._get_recipient,
            "mercury.list_treasury_accounts": self._list_treasury_accounts,
            "mercury.list_treasury_transactions": self._list_treasury_transactions,
            "mercury.list_treasury_statements": self._list_treasury_statements,
            "mercury.request_send_money": self._request_send_money,
            "mercury.send_money": self._send_money,
            "mercury.create_internal_transfer": self._create_internal_transfer,
            "mercury.request_transfer": self._request_transfer,
            "mercury.list_send_money_requests": self._list_send_money_requests,
            "mercury.get_send_money_request": self._get_send_money_request,
            "mercury.list_transfer_requests": self._list_transfer_requests,
            "mercury.get_transfer_request": self._get_transfer_request,
            "mercury.list_all_transactions": self._list_all_transactions,
            "mercury.get_transaction_by_id": self._get_transaction_by_id,
            "mercury.update_transaction": self._update_transaction,
            "mercury.list_categories": self._list_categories,
            "mercury.create_category": self._create_category,
            "mercury.update_category": self._update_category,
            "mercury.delete_category": self._delete_category,
            "mercury.list_merchants": self._list_merchants,
            "mercury.create_recipient": self._create_recipient,
            "mercury.update_recipient": self._update_recipient,
            "mercury.delete_recipient": self._delete_recipient,
            "mercury.list_recipient_attachments": self._list_recipient_attachments,
            "mercury.list_recipient_invites": self._list_recipient_invites,
            "mercury.get_recipient_invite": self._get_recipient_invite,
            "mercury.create_recipient_invite": self._create_recipient_invite,
            "mercury.delete_recipient_invite": self._delete_recipient_invite,
            "mercury.get_organization": self._get_organization,
            "mercury.list_users": self._list_users,
            "mercury.get_user": self._get_user,
            "mercury.list_credit_accounts": self._list_credit_accounts,
            "mercury.list_credit_statements": self._list_credit_statements,
            "mercury.list_safes": self._list_safes,
            "mercury.get_safe": self._get_safe,
            "mercury.list_events": self._list_events,
            "mercury.get_event": self._get_event,
            "mercury.list_all_cards": self._list_all_cards,
            "mercury.get_card": self._get_card,
            "mercury.create_card": self._create_card,
            "mercury.update_card": self._update_card,
            "mercury.freeze_card": self._freeze_card,
            "mercury.unfreeze_card": self._unfreeze_card,
            "mercury.cancel_card": self._cancel_card,
            "mercury.list_webhooks": self._list_webhooks,
            "mercury.get_webhook": self._get_webhook,
            "mercury.create_webhook": self._create_webhook,
            "mercury.update_webhook": self._update_webhook,
            "mercury.verify_webhook": self._verify_webhook,
            "mercury.delete_webhook": self._delete_webhook,
            "mercury.list_customers": self._list_customers,
            "mercury.get_customer": self._get_customer,
            "mercury.create_customer": self._create_customer,
            "mercury.update_customer": self._update_customer,
            "mercury.delete_customer": self._delete_customer,
            "mercury.list_invoices": self._list_invoices,
            "mercury.get_invoice": self._get_invoice,
            "mercury.create_invoice": self._create_invoice,
            "mercury.update_invoice": self._update_invoice,
            "mercury.cancel_invoice": self._cancel_invoice,
            "mercury.list_invoice_attachments": self._list_invoice_attachments,
            "mercury.get_invoice_attachment": self._get_invoice_attachment,
            "mercury.list_budgets": self._list_budgets,
            "mercury.get_budget": self._get_budget,
            "mercury.create_budget": self._create_budget,
            "mercury.update_budget": self._update_budget,
            "mercury.archive_budget": self._archive_budget,
            "mercury.assign_transaction_to_budget": self._assign_transaction_to_budget,
            "mercury.list_budget_expenditures": self._list_budget_expenditures,
            "mercury.list_budget_members": self._list_budget_members,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        return self._http_factory(), {"Authorization": f"Bearer {token}"}

    # -- Accounts -------------------------------------------------------------

    def _list_accounts(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get_json(
            "/api/v1/accounts", params=_page_query(params), headers=headers
        )
        return {
            "accounts": [_strip_account(a) for a in resp.get("accounts", [])],
            "page": resp.get("page"),
        }

    def _get_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        http, headers = self._http(credentials)
        a = http.get_json(f"/api/v1/account/{account_id}", headers=headers)
        return {"account": _strip_account(a)}

    # -- Transactions ---------------------------------------------------------

    def _list_transactions(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "limit": str(_clamp(_number(params, "limit", int, 100), 1, 500)),
            "offset": str(_number(params, "offset", int, 0)),
        }
        for src in ("start", "end", "status", "search", "order"):
            if params.get(src):
                query[src] = params[src]
        for src, dst in (
            ("request_id", "requestId"),
            ("mercury_category", "mercuryCategory"),
            ("category_id", "categoryId"),
        ):
            if params.get(src):
                query[dst] = params[src]
        resp = http.get_json(
            f"/api/v1/account/{account_id}/transactions",
            params=query,
            headers=headers,
        )
        return {
            "transactions": [_strip_txn(t) for t in resp.get("transactions", [])],
            "total": resp.get("total"),
        }

    def _get_transaction(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        txn_id = _seg(params, "transaction_id")
        http, headers = self._http(credentials)
        t = http.get_json(
            f"/api/v1/account/{account_id}/transaction/{txn_id}", headers=headers
        )
        return {"transaction": _strip_txn(t)}

    # -- Statements -----------------------------------------------------------

    def _list_statements(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        http, headers = self._http(credentials)
        query = {k: params[k] for k in ("start", "end") if params.get(k)}
        query.update(_page_query(params))
        resp = http.get_json(
            f"/api/v1/account/{account_id}/statements",
            params=query,
            headers=headers,
        )
        return {"statements": resp.get("statements", resp), "page": resp.get("page")}

    def _get_statement(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        statement_id = _required(params, "statement_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {"limit": "1000"}
        for _ in range(_STATEMENT_LOOKUP_MAX_PAGES):
            resp = http.get_json(
                f"/api/v1/account/{account_id}/statements",
                params=query,
                headers=headers,
            )
            for statement in resp.get("statements") or []:
                if statement.get("id") == statement_id:
                    return {"statement": statement}
            next_page = (resp.get("page") or {}).get("nextPage")
            if not next_page:
                break
            query["start_after"] = next_page
        raise ExecutionError(NOT_FOUND, f"statement not found: {statement_id}")

    # -- Cards ----------------------------------------------------------------

    def _list_cards(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        http, headers = self._http(credentials)
        resp = http.get_json(f"/api/v1/account/{account_id}/cards", headers=headers)
        return {"cards": resp.get("cards", resp)}

    # -- Recipients -----------------------------------------------------------

    def _list_recipients(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get_json(
            "/api/v1/recipients", params=_page_query(params), headers=headers
        )
        return {"recipients": resp.get("recipients", resp), "page": resp.get("page")}

    def _get_recipient(self, params: dict, credentials: dict) -> dict:
        recipient_id = _seg(params, "recipient_id")
        http, headers = self._http(credentials)
        resp = http.get_json(f"/api/v1/recipient/{recipient_id}", headers=headers)
        return {"recipient": resp}

    # -- Treasury -------------------------------------------------------------

    def _list_treasury_accounts(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get_json(
            "/api/v1/treasury", params=_page_query(params), headers=headers
        )
        return {
            "treasury_accounts": resp.get("accounts", resp),
            "page": resp.get("page"),
        }

    def _list_treasury_transactions(self, params: dict, credentials: dict) -> dict:
        treasury_id = _seg(params, "treasury_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "limit": str(_clamp(_number(params, "limit", int, 100), 1, 500)),
        }
        if params.get("order"):
            query["order"] = params["order"]
        if params.get("cursor") is not None:
            query["cursor"] = str(_number(params, "cursor", int))
        resp = http.get_json(
            f"/api/v1/treasury/{treasury_id}/transactions",
            params=query,
            headers=headers,
        )
        return {
            "transactions": resp.get("transactions", resp),
            "cursor": resp.get("cursor"),
        }

    def _list_treasury_statements(self, params: dict, credentials: dict) -> dict:
        treasury_id = _seg(params, "treasury_id")
        http, headers = self._http(credentials)
        query = _page_query(params)
        if params.get("document_type"):
            query["documentType"] = params["document_type"]
        resp = http.get_json(
            f"/api/v1/treasury/{treasury_id}/statements",
            params=query,
            headers=headers,
        )
        return {"statements": resp.get("statements", resp), "page": resp.get("page")}

    # -- Send money (destructive) --------------------------------------------

    def _request_send_money(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        recipient_id = _required(params, "recipient_id")
        amount = _number(params, "amount")
        http, headers = self._http(credentials)
        body: dict[str, Any] = {
            "recipientId": recipient_id,
            "amount": float(amount),
        }
        for src, dst in (
            ("payment_method", "paymentMethod"),
            ("note", "note"),
            ("external_memo", "externalMemo"),
            ("idempotency_key", "idempotencyKey"),
        ):
            if params.get(src):
                body[dst] = params[src]
        _apply_payment_options(body, params)
        resp = http.post(
            f"/api/v1/account/{account_id}/request-send-money",
            json=body,
            headers=headers,
        ).json()
        return {"payment": resp}

    # -- Money movement (destructive) -----------------------------------------

    def _send_money(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        body: dict[str, Any] = {
            "recipientId": _required(params, "recipient_id"),
            "amount": _number(params, "amount"),
            "paymentMethod": _payment_method(_required(params, "payment_method")),
            "idempotencyKey": _dedup_key(params),
        }
        body.update(
            _pick(params, (("note", "note"), ("external_memo", "externalMemo")))
        )
        purpose = _purpose(params)
        if purpose:
            body["purpose"] = purpose
        http, headers = self._http(credentials)
        resp = http.post(
            f"/api/v1/account/{account_id}/transactions",
            json=body,
            headers=headers,
            extra_ok_statuses={409},
        )
        return {
            "transaction": _strip_txn(resp.json() if resp.content else {}),
            "duplicate": resp.status_code == 409,
        }

    def _create_internal_transfer(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.post_json(
            "/api/v1/transfer", json=_transfer_body(params), headers=headers
        )
        resp = resp or {}
        return {
            "credit_transaction": _strip_txn(resp.get("creditTransaction") or {}),
            "debit_transaction": _strip_txn(resp.get("debitTransaction") or {}),
        }

    def _request_transfer(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.post_json(
            "/api/v1/request-transfer", json=_transfer_body(params), headers=headers
        )
        return {"request": resp}

    # -- Approval requests ----------------------------------------------------

    def _list_send_money_requests(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, order=False)
        query.update(_pick(params, (("account_id", "accountId"), ("status", "status"))))
        http, headers = self._http(credentials)
        resp = http.get_json(
            "/api/v1/request-send-money", params=query, headers=headers
        )
        return {"requests": resp.get("requests", []), "page": resp.get("page")}

    def _get_send_money_request(self, params: dict, credentials: dict) -> dict:
        request_id = _seg(params, "request_id")
        http, headers = self._http(credentials)
        resp = http.get_json(
            f"/api/v1/request-send-money/{request_id}", headers=headers
        )
        return {"request": resp}

    def _list_transfer_requests(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params)
        query.update(
            _pick(
                params,
                (
                    ("source_account_id", "sourceAccountId"),
                    ("destination_account_id", "destinationAccountId"),
                    ("status", "status"),
                ),
            )
        )
        http, headers = self._http(credentials)
        resp = http.get_json("/api/v1/request-transfer", params=query, headers=headers)
        return {"requests": resp.get("requests", []), "page": resp.get("page")}

    def _get_transfer_request(self, params: dict, credentials: dict) -> dict:
        request_id = _seg(params, "request_id")
        http, headers = self._http(credentials)
        resp = http.get_json(f"/api/v1/request-transfer/{request_id}", headers=headers)
        return {"request": resp}

    # -- Organization-wide transactions ---------------------------------------

    def _list_all_transactions(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params)
        query.update(
            _pick(
                params,
                (
                    ("start", "start"),
                    ("end", "end"),
                    ("posted_start", "postedStart"),
                    ("posted_end", "postedEnd"),
                    ("search", "search"),
                    ("mercury_category", "mercuryCategory"),
                    ("category_id", "categoryId"),
                    ("status", "status"),
                    ("account_ids", "accountId"),
                    ("card_ids", "cardId"),
                ),
            )
        )
        http, headers = self._http(credentials)
        resp = http.get_json("/api/v1/transactions", params=query, headers=headers)
        return {
            "transactions": [_strip_txn(t) for t in resp.get("transactions", [])],
            "page": resp.get("page"),
        }

    def _get_transaction_by_id(self, params: dict, credentials: dict) -> dict:
        txn_id = _seg(params, "transaction_id")
        http, headers = self._http(credentials)
        t = http.get_json(f"/api/v1/transaction/{txn_id}", headers=headers)
        return {"transaction": _strip_txn(t)}

    def _update_transaction(self, params: dict, credentials: dict) -> dict:
        txn_id = _seg(params, "transaction_id")
        body: dict[str, Any] = {}
        if "note" in params:
            body["note"] = params["note"] or None
        if params.get("clear_category"):
            body["categoryId"] = None
        elif params.get("category_id"):
            body["categoryId"] = params["category_id"]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "provide note, category_id or clear_category"
            )
        http, headers = self._http(credentials)
        t = http.patch(
            f"/api/v1/transaction/{txn_id}", json=body, headers=headers
        ).json()
        return {"transaction": _strip_txn(t)}

    # -- Categories -----------------------------------------------------------

    def _list_categories(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get_json(
            "/api/v1/categories", params=_page_query(params), headers=headers
        )
        return {"categories": resp.get("categories", []), "page": resp.get("page")}

    def _create_category(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name")}
        body.update(_category_flags(params, default=True))
        http, headers = self._http(credentials)
        resp = http.post_json("/api/v1/categories", json=body, headers=headers)
        return {"category": resp}

    def _update_category(self, params: dict, credentials: dict) -> dict:
        category_id = _seg(params, "category_id")
        body = _pick(params, (("name", "name"),))
        body.update(_category_flags(params))
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to update")
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/api/v1/categories/{category_id}", json=body, headers=headers
        )
        return {"category": resp}

    def _delete_category(self, params: dict, credentials: dict) -> dict:
        category_id = _seg(params, "category_id")
        http, headers = self._http(credentials)
        http.delete(f"/api/v1/categories/{category_id}", headers=headers)
        return {"deleted": True, "category_id": params["category_id"]}

    # -- Merchants ------------------------------------------------------------

    def _list_merchants(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params)
        query.update(_pick(params, (("search", "search"),)))
        http, headers = self._http(credentials)
        resp = http.get_json("/api/v1/merchants", params=query, headers=headers)
        return {"merchants": resp.get("data", []), "page": resp.get("page")}

    # -- Recipient management -------------------------------------------------

    def _create_recipient(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        _required(params, "emails")
        http, headers = self._http(credentials)
        resp = http.post_json(
            "/api/v1/recipients", json=_recipient_body(params), headers=headers
        )
        return {"recipient": resp}

    def _update_recipient(self, params: dict, credentials: dict) -> dict:
        recipient_id = _seg(params, "recipient_id")
        body = _recipient_body(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to update")
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/api/v1/recipient/{recipient_id}", json=body, headers=headers
        )
        return {"recipient": resp}

    def _delete_recipient(self, params: dict, credentials: dict) -> dict:
        recipient_id = _seg(params, "recipient_id")
        http, headers = self._http(credentials)
        http.delete(f"/api/v1/recipient/{recipient_id}", headers=headers)
        return {"deleted": True, "recipient_id": params["recipient_id"]}

    def _list_recipient_attachments(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get_json(
            "/api/v1/recipients/attachments",
            params=_page_query(params),
            headers=headers,
        )
        return {
            "attachments": resp.get("attachments", []),
            "page": resp.get("page"),
            "total": resp.get("total"),
        }

    # -- Recipient invites ----------------------------------------------------

    def _list_recipient_invites(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params)
        query.update(_pick(params, (("status", "status"),)))
        http, headers = self._http(credentials)
        resp = http.get_json(
            "/api/v1/recipients/invites", params=query, headers=headers
        )
        return {"invites": resp.get("invites", []), "page": resp.get("page")}

    def _get_recipient_invite(self, params: dict, credentials: dict) -> dict:
        invite_id = _seg(params, "invite_id")
        http, headers = self._http(credentials)
        resp = http.get_json(f"/api/v1/recipients/invites/{invite_id}", headers=headers)
        return {"invite": resp}

    def _create_recipient_invite(self, params: dict, credentials: dict) -> dict:
        methods = _required(params, "payment_methods")
        if not isinstance(methods, list):
            raise ExecutionError(BAD_REQUEST, "payment_methods must be a list")
        body: dict[str, Any] = {
            "contactEmail": _required(params, "contact_email"),
            "paymentMethods": [_payment_method(m) for m in methods],
            "requireTaxDocument": bool(params.get("require_tax_document", False)),
            "sendEmail": bool(params.get("send_email", False)),
        }
        body.update(
            _pick(
                params,
                (
                    ("recipient_id", "recipientId"),
                    ("name", "name"),
                    ("notes", "notes"),
                    ("organization_name_on_request", "organizationNameOnRequest"),
                ),
            )
        )
        if not body.get("recipientId") and not body.get("name"):
            raise ExecutionError(BAD_REQUEST, "provide recipient_id or name")
        http, headers = self._http(credentials)
        resp = http.post_json("/api/v1/recipients/invites", json=body, headers=headers)
        return {"invite": resp}

    def _delete_recipient_invite(self, params: dict, credentials: dict) -> dict:
        invite_id = _seg(params, "invite_id")
        http, headers = self._http(credentials)
        http.delete(f"/api/v1/recipients/invites/{invite_id}", headers=headers)
        return {"deleted": True, "invite_id": params["invite_id"]}

    # -- Organization and users -----------------------------------------------

    def _get_organization(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get_json("/api/v1/organization", headers=headers)
        return {"organization": resp.get("organization", resp)}

    def _list_users(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get_json(
            "/api/v1/users", params=_page_query(params), headers=headers
        )
        return {"users": resp.get("users", []), "page": resp.get("page")}

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        http, headers = self._http(credentials)
        resp = http.get_json(f"/api/v1/users/{user_id}", headers=headers)
        return {"user": resp}

    # -- Credit ---------------------------------------------------------------

    def _list_credit_accounts(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get_json("/api/v1/credit", headers=headers)
        return {"credit_accounts": resp.get("accounts", [])}

    def _list_credit_statements(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "credit_account_id")
        query = _page_query(params, max_limit=100)
        query.update(_pick(params, (("start", "start"), ("end", "end"))))
        http, headers = self._http(credentials)
        resp = http.get_json(
            f"/api/v1/credit/{account_id}/statements", params=query, headers=headers
        )
        return {"statements": resp.get("statements", []), "page": resp.get("page")}

    # -- SAFEs ----------------------------------------------------------------

    def _list_safes(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get_json("/api/v1/safes", headers=headers)
        return {"safes": resp if isinstance(resp, list) else resp.get("safes", [])}

    def _get_safe(self, params: dict, credentials: dict) -> dict:
        safe_id = _seg(params, "safe_id")
        http, headers = self._http(credentials)
        resp = http.get_json(f"/api/v1/safes/{safe_id}", headers=headers)
        return {"safe": resp}

    # -- Events ---------------------------------------------------------------

    def _list_events(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params)
        query.update(
            _pick(
                params,
                (("resource_type", "resourceType"), ("resource_id", "resourceId")),
            )
        )
        http, headers = self._http(credentials)
        resp = http.get_json("/api/v1/events", params=query, headers=headers)
        return {"events": resp.get("events", []), "page": resp.get("page")}

    def _get_event(self, params: dict, credentials: dict) -> dict:
        event_id = _seg(params, "event_id")
        http, headers = self._http(credentials)
        resp = http.get_json(f"/api/v1/events/{event_id}", headers=headers)
        return {"event": resp}

    # -- Card issuing ---------------------------------------------------------

    def _list_all_cards(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params)
        query.update(
            _pick(
                params,
                (
                    ("account_ids", "accountId"),
                    ("status", "status"),
                    ("type", "type"),
                    ("kind", "kind"),
                    ("user_id", "userId"),
                ),
            )
        )
        if params.get("is_agent_card") is not None:
            query["isAgentCard"] = "true" if params["is_agent_card"] else "false"
        http, headers = self._http(credentials)
        resp = http.get_json("/api/v1/cards", params=query, headers=headers)
        return {"cards": resp.get("cards", []), "page": resp.get("page")}

    def _get_card(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        http, headers = self._http(credentials)
        resp = http.get_json(f"/api/v1/cards/{card_id}", headers=headers)
        return {"card": resp}

    def _create_card(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "userId": _required(params, "user_id"),
            "kind": _required(params, "kind"),
            "type": params.get("type") or "virtual",
        }
        body.update(
            _pick(params, (("account_id", "accountId"), ("nickname", "nickname")))
        )
        if params.get("spend_limit") is not None:
            body["spendLimit"] = _camel_keys(params["spend_limit"])
        http, headers = self._http(credentials)
        resp = http.post_json("/api/v1/cards", json=body, headers=headers)
        return {"card": resp}

    def _update_card(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        body: dict[str, Any] = {}
        if "nickname" in params:
            body["nickname"] = params["nickname"] or None
        if params.get("spend_limit") is not None:
            body["spendLimit"] = _camel_keys(params["spend_limit"])
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide nickname or spend_limit")
        http, headers = self._http(credentials)
        resp = http.post_json(f"/api/v1/cards/{card_id}", json=body, headers=headers)
        return {"card": resp}

    def _freeze_card(self, params: dict, credentials: dict) -> dict:
        return self._card_action(params, credentials, "freeze")

    def _unfreeze_card(self, params: dict, credentials: dict) -> dict:
        return self._card_action(params, credentials, "unfreeze")

    def _cancel_card(self, params: dict, credentials: dict) -> dict:
        return self._card_action(params, credentials, "cancel")

    def _card_action(self, params: dict, credentials: dict, action: str) -> dict:
        card_id = _seg(params, "card_id")
        http, headers = self._http(credentials)
        resp = http.post_json(f"/api/v1/cards/{card_id}/{action}", headers=headers)
        return {"card": resp}

    # -- Webhooks -------------------------------------------------------------

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _page_query(params)
        query.update(_pick(params, (("status", "status"),)))
        http, headers = self._http(credentials)
        resp = http.get_json("/api/v1/webhooks", params=query, headers=headers)
        return {
            "webhooks": [_strip_webhook(w) for w in resp.get("webhooks", [])],
            "page": resp.get("page"),
        }

    def _get_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        http, headers = self._http(credentials)
        resp = http.get_json(f"/api/v1/webhooks/{webhook_id}", headers=headers)
        return {"webhook": _strip_webhook(resp)}

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"url": _required(params, "url")}
        body.update(_webhook_filters(params))
        http, headers = self._http(credentials)
        resp = http.post_json("/api/v1/webhooks", json=body, headers=headers)
        return {"webhook": _strip_webhook(resp)}

    def _update_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        body = _pick(params, (("url", "url"), ("status", "status")))
        body.update(_webhook_filters(params))
        if params.get("subscribe_all_events"):
            body["eventTypes"] = None
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to update")
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/api/v1/webhooks/{webhook_id}", json=body, headers=headers
        )
        return {"webhook": _strip_webhook(resp)}

    def _verify_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        body = _pick(params, (("event_type", "eventType"),))
        http, headers = self._http(credentials)
        http.post(f"/api/v1/webhooks/{webhook_id}/verify", json=body, headers=headers)
        return {"verified": True, "webhook_id": params["webhook_id"]}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        http, headers = self._http(credentials)
        http.delete(f"/api/v1/webhooks/{webhook_id}", headers=headers)
        return {"deleted": True, "webhook_id": params["webhook_id"]}

    # -- Accounts receivable: customers ---------------------------------------

    def _list_customers(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get_json(
            "/api/v1/ar/customers", params=_page_query(params), headers=headers
        )
        return {"customers": resp.get("customers", []), "page": resp.get("page")}

    def _get_customer(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        http, headers = self._http(credentials)
        resp = http.get_json(f"/api/v1/ar/customers/{customer_id}", headers=headers)
        return {"customer": resp}

    def _create_customer(self, params: dict, credentials: dict) -> dict:
        body = _customer_body(params)
        http, headers = self._http(credentials)
        resp = http.post_json("/api/v1/ar/customers", json=body, headers=headers)
        return {"customer": resp}

    def _update_customer(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        body = _customer_body(params)
        body["resendOpenInvoices"] = bool(params.get("resend_open_invoices", False))
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/api/v1/ar/customers/{customer_id}", json=body, headers=headers
        )
        return {"customer": resp}

    def _delete_customer(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        http, headers = self._http(credentials)
        http.delete(f"/api/v1/ar/customers/{customer_id}", headers=headers)
        return {"deleted": True, "customer_id": params["customer_id"]}

    # -- Accounts receivable: invoices ----------------------------------------

    def _list_invoices(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get_json(
            "/api/v1/ar/invoices", params=_page_query(params), headers=headers
        )
        return {"invoices": resp.get("invoices", []), "page": resp.get("page")}

    def _get_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        http, headers = self._http(credentials)
        resp = http.get_json(f"/api/v1/ar/invoices/{invoice_id}", headers=headers)
        return {"invoice": resp}

    def _create_invoice(self, params: dict, credentials: dict) -> dict:
        body = _invoice_body(params)
        body["customerId"] = _required(params, "customer_id")
        body["destinationAccountId"] = _required(params, "destination_account_id")
        body.update(
            _pick(
                params,
                (
                    ("currency_code", "currencyCode"),
                    ("send_email_option", "sendEmailOption"),
                ),
            )
        )
        http, headers = self._http(credentials)
        resp = http.post_json("/api/v1/ar/invoices", json=body, headers=headers)
        return {"invoice": resp}

    def _update_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        _required(params, "invoice_number")
        for name in (
            "credit_card_enabled",
            "ach_debit_enabled",
            "use_real_account_number",
        ):
            if params.get(name) is None:
                raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
        if not isinstance(_required(params, "cc_emails"), list):
            raise ExecutionError(BAD_REQUEST, "cc_emails must be a list")
        body = _invoice_body(params)
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/api/v1/ar/invoices/{invoice_id}", json=body, headers=headers
        )
        return {"invoice": resp}

    def _cancel_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        http, headers = self._http(credentials)
        http.post(f"/api/v1/ar/invoices/{invoice_id}/cancel", headers=headers)
        return {"cancelled": True, "invoice_id": params["invoice_id"]}

    def _list_invoice_attachments(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        http, headers = self._http(credentials)
        resp = http.get_json(
            f"/api/v1/ar/invoices/{invoice_id}/attachments", headers=headers
        )
        return {"attachments": resp.get("attachments", [])}

    def _get_invoice_attachment(self, params: dict, credentials: dict) -> dict:
        attachment_id = _seg(params, "attachment_id")
        http, headers = self._http(credentials)
        resp = http.get_json(f"/api/v1/ar/attachments/{attachment_id}", headers=headers)
        return {"attachment": resp}

    # -- Budgets --------------------------------------------------------------

    def _list_budgets(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get_json(
            "/api/v1/spend/budgets", params=_page_query(params), headers=headers
        )
        return {"budgets": resp.get("budgets", []), "page": resp.get("page")}

    def _get_budget(self, params: dict, credentials: dict) -> dict:
        budget_id = _seg(params, "budget_id")
        http, headers = self._http(credentials)
        resp = http.get_json(f"/api/v1/spend/budgets/{budget_id}", headers=headers)
        return {"budget": resp}

    def _create_budget(self, params: dict, credentials: dict) -> dict:
        body = {"frequency": _required(params, "frequency")}
        body.update(_budget_fields(params))
        http, headers = self._http(credentials)
        resp = http.post_json(
            "/api/v1/spend/budgets",
            json=body,
            headers=_with_idempotency(headers, params),
        )
        return {"budget": resp}

    def _update_budget(self, params: dict, credentials: dict) -> dict:
        budget_id = _seg(params, "budget_id")
        body = _pick(params, (("frequency", "frequency"),))
        body.update(_budget_fields(params))
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to update")
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/api/v1/spend/budgets/{budget_id}",
            json=body,
            headers=_with_idempotency(headers, params),
        )
        return {"budget": resp}

    def _archive_budget(self, params: dict, credentials: dict) -> dict:
        budget_id = _seg(params, "budget_id")
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/api/v1/spend/budgets/{budget_id}/archive",
            headers=_with_idempotency(headers, params),
        )
        return {"archived": True, "budget_id": params["budget_id"], "budget": resp}

    def _assign_transaction_to_budget(self, params: dict, credentials: dict) -> dict:
        budget_id = _seg(params, "budget_id")
        body: dict[str, Any] = {"transactionId": _required(params, "transaction_id")}
        if params.get("allow_overspend") is not None:
            body["allowOverspend"] = bool(params["allow_overspend"])
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/api/v1/spend/budgets/{budget_id}/assign-transaction",
            json=body,
            headers=_with_idempotency(headers, params),
        )
        return {"assignment": resp}

    def _list_budget_expenditures(self, params: dict, credentials: dict) -> dict:
        budget_id = _seg(params, "budget_id")
        http, headers = self._http(credentials)
        resp = http.get_json(
            f"/api/v1/spend/budgets/{budget_id}/expenditures",
            params=_page_query(params),
            headers=headers,
        )
        return {"expenditures": resp.get("expenditures", []), "page": resp.get("page")}

    def _list_budget_members(self, params: dict, credentials: dict) -> dict:
        budget_id = _seg(params, "budget_id")
        http, headers = self._http(credentials)
        resp = http.get_json(
            f"/api/v1/spend/budgets/{budget_id}/members",
            params=_page_query(params),
            headers=headers,
        )
        return {"members": resp.get("members", []), "page": resp.get("page")}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _seg(params: dict, name: str) -> str:
    value = _required(params, name)
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a string")
    text = str(value)
    if text in (".", "..") or any(c in text for c in "/?#\\"):
        raise ExecutionError(BAD_REQUEST, f"{name} contains invalid characters")
    return quote(text, safe="")


def _page_query(
    params: dict, max_limit: int = 1000, order: bool = True
) -> dict[str, str]:
    query: dict[str, str] = {}
    if params.get("limit") is not None:
        query["limit"] = str(_clamp(_number(params, "limit", int), 1, max_limit))
    keys = ("order", "start_at", "start_after", "end_before")
    for key in keys if order else keys[1:]:
        if params.get(key):
            query[key] = str(params[key])
    return query


def _payment_method(value: str) -> str:
    method = _PAYMENT_METHODS.get(value)
    if method is None and value in _PAYMENT_METHODS.values():
        method = value
    if method is None:
        raise ExecutionError(BAD_REQUEST, f"unsupported payment_method: {value}")
    return method


def _purpose(params: dict) -> dict | None:
    category = params.get("purpose_category")
    if not category:
        return None
    simple = {"category": category}
    if params.get("purpose_info"):
        simple["additionalInfo"] = params["purpose_info"]
    return {"simple": simple}


def _apply_payment_options(body: dict, params: dict) -> None:
    if body.get("paymentMethod"):
        body["paymentMethod"] = _payment_method(body["paymentMethod"])
    purpose = _purpose(params)
    if purpose:
        body["purpose"] = purpose
    if params.get("charge_type"):
        body["chargeType"] = params["charge_type"]


def _strip_account(a: dict) -> dict:
    return {
        "id": a.get("id"),
        "name": a.get("name"),
        "nickname": a.get("nickname"),
        "kind": a.get("kind"),
        "type": a.get("type"),
        "status": a.get("status"),
        "currency": a.get("currency"),
        "available_balance": a.get("availableBalance"),
        "current_balance": a.get("currentBalance"),
        "account_number": a.get("accountNumber"),
        "routing_number": a.get("routingNumber"),
        "created_at": a.get("createdAt"),
    }


def _strip_txn(t: dict) -> dict:
    return {
        "id": t.get("id"),
        "amount": t.get("amount"),
        "kind": t.get("kind"),
        "status": t.get("status"),
        "posted_at": t.get("postedAt"),
        "created_at": t.get("createdAt"),
        "estimated_delivery_date": t.get("estimatedDeliveryDate"),
        "fee_id": t.get("feeId"),
        "note": t.get("note"),
        "external_memo": t.get("externalMemo"),
        "counterparty_id": t.get("counterpartyId"),
        "counterparty_name": t.get("counterpartyName"),
        "counterparty_nickname": t.get("counterpartyNickname"),
        "counterparty_account_number": t.get("counterpartyNickname"),
        "details": t.get("details"),
        "account_id": t.get("accountId"),
        "bank_description": t.get("bankDescription"),
        "card_id": t.get("cardId"),
        "check_number": t.get("checkNumber"),
        "category_data": t.get("categoryData"),
        "mercury_category": t.get("mercuryCategory"),
        "merchant": t.get("merchant"),
        "request_id": t.get("requestId"),
        "failed_at": t.get("failedAt"),
        "reason_for_failure": t.get("reasonForFailure"),
        "tracking_number": t.get("trackingNumber"),
        "attachments": t.get("attachments"),
        "dashboard_link": t.get("dashboardLink"),
    }


def _pick(params: dict, mapping) -> dict:
    return {dst: params[src] for src, dst in mapping if params.get(src) is not None}


def _number(params: dict, name: str, cast=float, default=None):
    value = params.get(name)
    if value in (None, ""):
        value = default
    if value is None:
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    if isinstance(value, bool):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a number")
    try:
        return cast(value)
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a number") from None


def _dedup_key(params: dict) -> str:
    key = _required(params, "idempotency_key")
    if not isinstance(key, str):
        raise ExecutionError(BAD_REQUEST, "idempotency_key must be a string")
    return key


def _transfer_body(params: dict) -> dict:
    body: dict[str, Any] = {
        "sourceAccountId": _required(params, "source_account_id"),
        "destinationAccountId": _required(params, "destination_account_id"),
        "amount": _number(params, "amount"),
        "idempotencyKey": _dedup_key(params),
    }
    if params.get("note"):
        body["note"] = params["note"]
    return body


def _category_flags(params: dict, default: bool | None = None) -> dict:
    flags = {}
    for src, dst in (
        ("visible_for_card_spend", "visibleForCardSpend"),
        ("visible_for_reimbursements", "visibleForReimbursements"),
        ("visible_for_other", "visibleForOther"),
    ):
        value = params.get(src, default)
        if value is not None:
            flags[dst] = bool(value)
    return flags


def _camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(part[:1].upper() + part[1:] for part in rest)


def _camel_keys(value: Any) -> Any:
    if isinstance(value, dict):
        return {_camel(k): _camel_keys(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_camel_keys(v) for v in value]
    return value


_RECIPIENT_FIELDS = (
    "name",
    "nickname",
    "emails",
    "contact_email",
    "electronic_routing_info",
    "domestic_wire_routing_info",
    "real_time_payment_routing_info",
    "check_info",
)


def _recipient_body(params: dict) -> dict:
    return {
        _camel(field): _camel_keys(params[field])
        for field in _RECIPIENT_FIELDS
        if params.get(field) is not None
    }


def _webhook_filters(params: dict) -> dict:
    return _pick(
        params, (("event_types", "eventTypes"), ("filter_paths", "filterPaths"))
    )


def _strip_webhook(payload: Any) -> Any:
    # secret / secretKey: the webhook HMAC signing key.
    return scrub.drop(payload, ["secret", "secretKey"])


def _customer_body(params: dict) -> dict:
    body: dict[str, Any] = {
        "name": _required(params, "name"),
        "email": _required(params, "email"),
    }
    if params.get("address") is not None:
        body["address"] = _camel_keys(params["address"])
    return body


def _invoice_body(params: dict) -> dict:
    line_items = _required(params, "line_items")
    if not isinstance(line_items, list) or not line_items:
        raise ExecutionError(BAD_REQUEST, "line_items must be a non-empty list")
    body: dict[str, Any] = {
        "invoiceDate": _required(params, "invoice_date"),
        "dueDate": _required(params, "due_date"),
        "lineItems": _camel_keys(line_items),
        "ccEmails": params.get("cc_emails") or [],
        "creditCardEnabled": bool(params.get("credit_card_enabled", False)),
        "achDebitEnabled": bool(params.get("ach_debit_enabled", False)),
        "useRealAccountNumber": bool(params.get("use_real_account_number", False)),
    }
    body.update(
        _pick(
            params,
            (
                ("invoice_number", "invoiceNumber"),
                ("payer_memo", "payerMemo"),
                ("internal_note", "internalNote"),
                ("po_number", "poNumber"),
                ("service_period_start_date", "servicePeriodStartDate"),
                ("service_period_end_date", "servicePeriodEndDate"),
            ),
        )
    )
    return body


def _budget_fields(params: dict) -> dict:
    return _pick(
        params,
        (
            ("name", "name"),
            ("description", "description"),
            ("amount_per_user_per_period", "amountPerUserPerPeriod"),
            ("start_date", "startDate"),
            ("end_date", "endDate"),
        ),
    )


def _with_idempotency(headers: dict, params: dict) -> dict:
    key = params.get("idempotency_key")
    if not key:
        return headers
    return {**headers, "Idempotency-Key": str(key)}
