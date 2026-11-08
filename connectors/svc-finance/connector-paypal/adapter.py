"""PayPal provider adapter.

Covers Orders v2, Payments v2, Payouts, Transaction Search, Identity,
Invoicing v2, Catalog Products, Subscriptions, Disputes, Webhooks, Vault,
Add Tracking and Payment Links. The full capability map lives in
``docs/paypal.md``.

Notes:
    - Auth: OAuth 2.0 client_credentials. Tokens last ~9 hours; pass them
      directly via ``credentials.access_token``. The adapter doesn't refresh —
      the caller is expected to mint a new token when expired.
    - Two environments: live (``api-m.paypal.com``) and sandbox.
    - Idempotency via the ``PayPal-Request-Id`` header.
"""

import json
import re
import uuid
from typing import Any
from urllib.parse import parse_qs, urlparse

from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

MAX_REQUEST_ID = 108
_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
_PATCH_OPS = ("add", "replace", "remove", "move", "copy", "test")

_REPRESENTATION = {"Prefer": "return=representation"}
_TRANSACTION_FILTERS = (
    "transaction_id",
    "transaction_type",
    "transaction_status",
    "transaction_amount",
    "transaction_currency",
    "payment_instrument_type",
    "store_id",
    "terminal_id",
    "balance_affecting_records_only",
)

LIVE_BASE = "https://api-m.paypal.com"
SANDBOX_BASE = "https://api-m.sandbox.paypal.com"


class PayPalAdapter:
    def __init__(self):
        self._http_factory = lambda base, session=None: HTTPClient(
            base_url=base, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "paypal.create_order": self._create_order,
            "paypal.get_order": self._get_order,
            "paypal.capture_order": self._capture_order,
            "paypal.list_transactions": self._list_transactions,
            "paypal.create_payout": self._create_payout,
            "paypal.get_payout": self._get_payout,
            "paypal.update_order": self._update_order,
            "paypal.confirm_order_payment_source": self._confirm_order_payment_source,
            "paypal.authorize_order": self._authorize_order,
            "paypal.add_order_tracking": self._add_order_tracking,
            "paypal.update_order_tracker": self._update_order_tracker,
            "paypal.get_authorization": self._get_authorization,
            "paypal.capture_authorization": self._capture_authorization,
            "paypal.reauthorize_authorization": self._reauthorize_authorization,
            "paypal.void_authorization": self._void_authorization,
            "paypal.get_capture": self._get_capture,
            "paypal.refund_capture": self._refund_capture,
            "paypal.get_refund": self._get_refund,
            "paypal.get_payout_item": self._get_payout_item,
            "paypal.cancel_payout_item": self._cancel_payout_item,
            "paypal.get_balances": self._get_balances,
            "paypal.get_balance_net_summary": self._get_balance_net_summary,
            "paypal.get_daily_summary": self._get_daily_summary,
            "paypal.get_userinfo": self._get_userinfo,
            "paypal.list_invoices": self._list_invoices,
            "paypal.search_invoices": self._search_invoices,
            "paypal.get_invoice": self._get_invoice,
            "paypal.create_invoice": self._create_invoice,
            "paypal.update_invoice": self._update_invoice,
            "paypal.delete_invoice": self._delete_invoice,
            "paypal.send_invoice": self._send_invoice,
            "paypal.remind_invoice": self._remind_invoice,
            "paypal.cancel_invoice": self._cancel_invoice,
            "paypal.record_invoice_payment": self._record_invoice_payment,
            "paypal.delete_invoice_payment": self._delete_invoice_payment,
            "paypal.record_invoice_refund": self._record_invoice_refund,
            "paypal.delete_invoice_refund": self._delete_invoice_refund,
            "paypal.generate_invoice_qr_code": self._generate_invoice_qr_code,
            "paypal.generate_invoice_number": self._generate_invoice_number,
            "paypal.list_invoice_conditional_rules": (
                self._list_invoice_conditional_rules
            ),
            "paypal.get_invoice_conditional_rule": self._get_invoice_conditional_rule,
            "paypal.list_invoice_templates": self._list_invoice_templates,
            "paypal.get_invoice_template": self._get_invoice_template,
            "paypal.create_invoice_template": self._create_invoice_template,
            "paypal.update_invoice_template": self._update_invoice_template,
            "paypal.delete_invoice_template": self._delete_invoice_template,
            "paypal.list_products": self._list_products,
            "paypal.get_product": self._get_product,
            "paypal.create_product": self._create_product,
            "paypal.update_product": self._update_product,
            "paypal.list_plans": self._list_plans,
            "paypal.get_plan": self._get_plan,
            "paypal.create_plan": self._create_plan,
            "paypal.update_plan": self._update_plan,
            "paypal.activate_plan": self._activate_plan,
            "paypal.deactivate_plan": self._deactivate_plan,
            "paypal.update_plan_pricing": self._update_plan_pricing,
            "paypal.list_subscriptions": self._list_subscriptions,
            "paypal.get_subscription": self._get_subscription,
            "paypal.create_subscription": self._create_subscription,
            "paypal.update_subscription": self._update_subscription,
            "paypal.revise_subscription": self._revise_subscription,
            "paypal.suspend_subscription": self._suspend_subscription,
            "paypal.cancel_subscription": self._cancel_subscription,
            "paypal.activate_subscription": self._activate_subscription,
            "paypal.capture_subscription": self._capture_subscription,
            "paypal.list_subscription_transactions": (
                self._list_subscription_transactions
            ),
            "paypal.list_disputes": self._list_disputes,
            "paypal.get_dispute": self._get_dispute,
            "paypal.update_dispute": self._update_dispute,
            "paypal.provide_dispute_evidence": self._provide_dispute_evidence,
            "paypal.appeal_dispute": self._appeal_dispute,
            "paypal.accept_dispute_claim": self._accept_dispute_claim,
            "paypal.make_dispute_offer": self._make_dispute_offer,
            "paypal.send_dispute_message": self._send_dispute_message,
            "paypal.acknowledge_dispute_return": self._acknowledge_dispute_return,
            "paypal.provide_dispute_supporting_info": (
                self._provide_dispute_supporting_info
            ),
            "paypal.escalate_dispute": self._escalate_dispute,
            "paypal.accept_dispute_offer": self._accept_dispute_offer,
            "paypal.deny_dispute_offer": self._deny_dispute_offer,
            "paypal.list_webhooks": self._list_webhooks,
            "paypal.get_webhook": self._get_webhook,
            "paypal.create_webhook": self._create_webhook,
            "paypal.update_webhook": self._update_webhook,
            "paypal.delete_webhook": self._delete_webhook,
            "paypal.list_webhook_subscriptions": self._list_webhook_subscriptions,
            "paypal.list_webhook_event_types": self._list_webhook_event_types,
            "paypal.list_webhook_events": self._list_webhook_events,
            "paypal.get_webhook_event": self._get_webhook_event,
            "paypal.resend_webhook_event": self._resend_webhook_event,
            "paypal.verify_webhook_signature": self._verify_webhook_signature,
            "paypal.simulate_webhook_event": self._simulate_webhook_event,
            "paypal.list_webhook_lookups": self._list_webhook_lookups,
            "paypal.get_webhook_lookup": self._get_webhook_lookup,
            "paypal.create_webhook_lookup": self._create_webhook_lookup,
            "paypal.delete_webhook_lookup": self._delete_webhook_lookup,
            "paypal.list_payment_tokens": self._list_payment_tokens,
            "paypal.get_payment_token": self._get_payment_token,
            "paypal.create_payment_token": self._create_payment_token,
            "paypal.delete_payment_token": self._delete_payment_token,
            "paypal.create_setup_token": self._create_setup_token,
            "paypal.get_setup_token": self._get_setup_token,
            "paypal.add_shipping_trackers": self._add_shipping_trackers,
            "paypal.list_shipping_trackers": self._list_shipping_trackers,
            "paypal.get_shipping_tracker": self._get_shipping_tracker,
            "paypal.update_shipping_tracker": self._update_shipping_tracker,
            "paypal.add_shipping_tracker": self._add_shipping_tracker,
            "paypal.list_payment_links": self._list_payment_links,
            "paypal.get_payment_link": self._get_payment_link,
            "paypal.create_payment_link": self._create_payment_link,
            "paypal.update_payment_link": self._update_payment_link,
            "paypal.delete_payment_link": self._delete_payment_link,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "paypal.get_userinfo", credentials)

    def _http(self, params: dict, credentials: dict) -> tuple[HTTPClient, dict]:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        env = (
            params.get("environment") or credentials.get("environment") or "sandbox"
        ).lower()
        base = LIVE_BASE if env == "live" else SANDBOX_BASE
        http = self._http_factory(base)
        headers = {"Authorization": f"Bearer {token}"}
        if params.get("request_id"):
            headers["PayPal-Request-Id"] = params["request_id"]
        return http, headers

    def _call(
        self,
        method: str,
        path: str,
        params: dict,
        credentials: dict,
        body: Any = None,
        query: dict | None = None,
        request_id: bool = False,
        extra_headers: dict | None = None,
    ) -> dict:
        http, headers = self._http(params, credentials)
        if request_id:
            headers = _ensure_request_id(params, headers)
        if extra_headers:
            headers = {**headers, **extra_headers}
        kwargs: dict = {"headers": headers}
        if query:
            kwargs["params"] = query
        if body is not None:
            kwargs["json"] = body
            kwargs["headers"] = {**headers, "Content-Type": "application/json"}
        resp = http.request(method, path, **kwargs)
        return resp.json() if resp.content else {}

    # -- Orders ---------------------------------------------------------------

    def _create_order(self, params: dict, credentials: dict) -> dict:
        intent = params.get("intent", "CAPTURE")
        if intent not in ("CAPTURE", "AUTHORIZE"):
            raise ExecutionError(BAD_REQUEST, "intent must be CAPTURE or AUTHORIZE")
        units = params.get("purchase_units")
        if not units:
            # Convenience: synthesize a single unit from amount + currency.
            amount = _required(params, "amount")
            currency = params.get("currency_code", "USD")
            units = [{"amount": {"currency_code": currency, "value": str(amount)}}]
        body = {"intent": intent, "purchase_units": units}
        if params.get("application_context"):
            body["application_context"] = params["application_context"]
        if params.get("payment_source"):
            body["payment_source"] = params["payment_source"]
        http, headers = self._http(params, credentials)
        resp = http.post(
            "/v2/checkout/orders",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"order": _strip_order(resp)}

    def _get_order(self, params: dict, credentials: dict) -> dict:
        order_id = _required(params, "order_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v2/checkout/orders/{order_id}", headers=headers)
        return {"order": _strip_order(resp)}

    def _capture_order(self, params: dict, credentials: dict) -> dict:
        order_id = _required(params, "order_id")
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v2/checkout/orders/{order_id}/capture",
            json={},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"order": _strip_order(resp)}

    def _update_order(self, params: dict, credentials: dict) -> dict:
        order_id = _seg(params, "order_id")
        self._call(
            "PATCH",
            f"/v2/checkout/orders/{order_id}",
            params,
            credentials,
            body=_patch_ops(params),
        )
        return {"order_id": order_id, "updated": True}

    def _confirm_order_payment_source(self, params: dict, credentials: dict) -> dict:
        order_id = _seg(params, "order_id")
        body = {"payment_source": _required(params, "payment_source")}
        body.update(_pick(params, "processing_instruction", "application_context"))
        resp = self._call(
            "POST",
            f"/v2/checkout/orders/{order_id}/confirm-payment-source",
            params,
            credentials,
            body=body,
        )
        return {"order": _strip_order(resp)}

    def _authorize_order(self, params: dict, credentials: dict) -> dict:
        order_id = _seg(params, "order_id")
        body = _pick(params, "payment_source")
        resp = self._call(
            "POST",
            f"/v2/checkout/orders/{order_id}/authorize",
            params,
            credentials,
            body=body,
            request_id=True,
        )
        return {"order": _strip_order(resp)}

    def _add_order_tracking(self, params: dict, credentials: dict) -> dict:
        order_id = _seg(params, "order_id")
        body = {
            "capture_id": _required(params, "capture_id"),
            "tracking_number": _required(params, "tracking_number"),
            "carrier": _required(params, "carrier"),
        }
        body.update(_pick(params, "carrier_name_other", "notify_payer", "items"))
        resp = self._call(
            "POST",
            f"/v2/checkout/orders/{order_id}/track",
            params,
            credentials,
            body=body,
        )
        return {"order": _strip_order(resp)}

    def _update_order_tracker(self, params: dict, credentials: dict) -> dict:
        order_id = _seg(params, "order_id")
        tracker_id = _seg(params, "tracker_id")
        self._call(
            "PATCH",
            f"/v2/checkout/orders/{order_id}/trackers/{tracker_id}",
            params,
            credentials,
            body=_patch_ops(params),
        )
        return {"order_id": order_id, "tracker_id": tracker_id, "updated": True}

    # -- Payments -------------------------------------------------------------

    def _get_authorization(self, params: dict, credentials: dict) -> dict:
        auth_id = _seg(params, "authorization_id")
        resp = self._call(
            "GET", f"/v2/payments/authorizations/{auth_id}", params, credentials
        )
        return {"authorization": _strip_links(resp)}

    def _capture_authorization(self, params: dict, credentials: dict) -> dict:
        auth_id = _seg(params, "authorization_id")
        body = _pick(
            params, "invoice_id", "final_capture", "note_to_payer", "soft_descriptor"
        )
        amount = _money(params)
        if amount:
            body["amount"] = amount
        resp = self._call(
            "POST",
            f"/v2/payments/authorizations/{auth_id}/capture",
            params,
            credentials,
            body=body,
            request_id=True,
        )
        return {"capture": _strip_links(resp)}

    def _reauthorize_authorization(self, params: dict, credentials: dict) -> dict:
        auth_id = _seg(params, "authorization_id")
        body = {}
        amount = _money(params)
        if amount:
            body["amount"] = amount
        resp = self._call(
            "POST",
            f"/v2/payments/authorizations/{auth_id}/reauthorize",
            params,
            credentials,
            body=body,
            request_id=True,
        )
        return {"authorization": _strip_links(resp)}

    def _void_authorization(self, params: dict, credentials: dict) -> dict:
        auth_id = _seg(params, "authorization_id")
        resp = self._call(
            "POST",
            f"/v2/payments/authorizations/{auth_id}/void",
            params,
            credentials,
            request_id=True,
        )
        return {"authorization_id": auth_id, "voided": True, "authorization": resp}

    def _get_capture(self, params: dict, credentials: dict) -> dict:
        capture_id = _seg(params, "capture_id")
        resp = self._call(
            "GET", f"/v2/payments/captures/{capture_id}", params, credentials
        )
        return {"capture": _strip_links(resp)}

    def _refund_capture(self, params: dict, credentials: dict) -> dict:
        capture_id = _seg(params, "capture_id")
        body = _pick(params, "invoice_id", "custom_id", "note_to_payer")
        amount = _money(params)
        if amount:
            body["amount"] = amount
        resp = self._call(
            "POST",
            f"/v2/payments/captures/{capture_id}/refund",
            params,
            credentials,
            body=body,
            request_id=True,
        )
        return {"refund": _strip_links(resp)}

    def _get_refund(self, params: dict, credentials: dict) -> dict:
        refund_id = _seg(params, "refund_id")
        resp = self._call(
            "GET", f"/v2/payments/refunds/{refund_id}", params, credentials
        )
        return {"refund": _strip_links(resp)}

    # -- Reporting ------------------------------------------------------------

    def _list_transactions(self, params: dict, credentials: dict) -> dict:
        start = _required(params, "start_date")
        end = _required(params, "end_date")
        http, headers = self._http(params, credentials)
        query: dict[str, str] = {
            "start_date": start,
            "end_date": end,
            "fields": params.get("fields", "all"),
            "page_size": str(_clamp(params.get("page_size", 100), 1, 500)),
        }
        if params.get("page") is not None:
            query["page"] = str(_clamp(params["page"], 1, 2_147_483_647))
        for key in _TRANSACTION_FILTERS:
            if params.get(key):
                query[key] = params[key]
        resp = http.get_json(
            "/v1/reporting/transactions", params=query, headers=headers
        )
        return {
            "transactions": resp.get("transaction_details", []),
            "total_pages": resp.get("total_pages"),
            "total_items": resp.get("total_items"),
        }

    def _get_balances(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "as_of_time", "currency_code")
        resp = self._call(
            "GET", "/v1/reporting/balances", params, credentials, query=query
        )
        return {
            "balances": resp.get("balances", []),
            "account_id": resp.get("account_id"),
            "as_of_time": resp.get("as_of_time"),
            "last_refresh_time": resp.get("last_refresh_time"),
        }

    def _summary_query(self, params: dict) -> dict:
        return {
            "from_date": _required(params, "from_date"),
            "to_date": _required(params, "to_date"),
            "locale": params.get("locale") or "en_US",
        }

    def _get_balance_net_summary(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "GET",
            "/v1/reporting/get-balance-net-summary",
            params,
            credentials,
            query=self._summary_query(params),
        )
        return {"summary": resp}

    def _get_daily_summary(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "GET",
            "/v1/reporting/get-daily-summary",
            params,
            credentials,
            query=self._summary_query(params),
        )
        return {
            "summaries": resp.get("summaries", []),
            "currencies": resp.get("currencies", []),
        }

    # -- Identity -------------------------------------------------------------

    def _get_userinfo(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "GET",
            "/v1/identity/oauth2/userinfo",
            params,
            credentials,
            query={"schema": "paypalv1.1"},
        )
        return {"user": resp}

    # -- Payouts --------------------------------------------------------------

    def _create_payout(self, params: dict, credentials: dict) -> dict:
        items = params.get("items") or []
        if not items:
            raise ExecutionError(BAD_REQUEST, "create_payout requires items")
        sender_batch_id = params.get("sender_batch_id")
        body: dict = {
            "sender_batch_header": {
                "email_subject": params.get("email_subject", "You have a payout"),
                "email_message": params.get("email_message", ""),
            },
            "items": [
                {
                    "recipient_type": it.get("recipient_type", "EMAIL"),
                    "amount": {
                        "value": str(it["amount"]),
                        "currency": it.get("currency", "USD"),
                    },
                    "receiver": it["receiver"],
                    "note": it.get("note"),
                    "sender_item_id": it.get("sender_item_id"),
                }
                for it in items
            ],
        }
        if sender_batch_id:
            body["sender_batch_header"]["sender_batch_id"] = sender_batch_id
        http, headers = self._http(params, credentials)
        resp = http.post(
            "/v1/payments/payouts",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"payout": _strip_payout(resp)}

    def _get_payout(self, params: dict, credentials: dict) -> dict:
        batch_id = _required(params, "batch_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v1/payments/payouts/{batch_id}", headers=headers)
        return {"payout": _strip_payout(resp)}

    def _get_payout_item(self, params: dict, credentials: dict) -> dict:
        item_id = _seg(params, "payout_item_id")
        resp = self._call(
            "GET", f"/v1/payments/payouts-item/{item_id}", params, credentials
        )
        return {"payout_item": _strip_links(resp)}

    def _cancel_payout_item(self, params: dict, credentials: dict) -> dict:
        item_id = _seg(params, "payout_item_id")
        resp = self._call(
            "POST", f"/v1/payments/payouts-item/{item_id}/cancel", params, credentials
        )
        return {"payout_item": _strip_links(resp)}

    # -- Invoicing ------------------------------------------------------------

    def _list_invoices(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, 100)
        if params.get("fields"):
            query["fields"] = params["fields"]
        resp = self._call(
            "GET", "/v2/invoicing/invoices", params, credentials, query=query
        )
        return _invoice_page(resp)

    def _search_invoices(self, params: dict, credentials: dict) -> dict:
        body = _pick(
            params,
            "recipient_email",
            "recipient_first_name",
            "recipient_last_name",
            "recipient_business_name",
            "invoice_number",
            "status",
            "reference",
            "currency_code",
            "memo",
            "archived",
            "fields",
            "total_amount_range",
            "invoice_date_range",
            "due_date_range",
            "payment_date_range",
            "creation_date_range",
        )
        resp = self._call(
            "POST",
            "/v2/invoicing/search-invoices",
            params,
            credentials,
            body=body,
            query=_page_query(params, 100),
        )
        return _invoice_page(resp)

    def _get_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        resp = self._call(
            "GET", f"/v2/invoicing/invoices/{invoice_id}", params, credentials
        )
        return {"invoice": _strip_links(resp)}

    def _create_invoice(self, params: dict, credentials: dict) -> dict:
        body = {"detail": _required(params, "detail")}
        body.update(_invoice_fields(params))
        resp = self._call(
            "POST",
            "/v2/invoicing/invoices",
            params,
            credentials,
            body=body,
            extra_headers=_REPRESENTATION,
        )
        return {"invoice": _strip_links(resp)}

    def _update_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        body = {"id": invoice_id, "detail": _required(params, "detail")}
        body.update(_invoice_fields(params))
        query = {}
        for flag in ("send_to_recipient", "send_to_invoicer"):
            if params.get(flag) is not None:
                query[flag] = _bool(params[flag])
        resp = self._call(
            "PUT",
            f"/v2/invoicing/invoices/{invoice_id}",
            params,
            credentials,
            body=body,
            query=query,
            extra_headers=_REPRESENTATION,
        )
        return {"invoice": _strip_links(resp)}

    def _delete_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        self._call(
            "DELETE", f"/v2/invoicing/invoices/{invoice_id}", params, credentials
        )
        return {"invoice_id": invoice_id, "deleted": True}

    def _invoice_notify(self, action: str, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        body = _pick(
            params,
            "subject",
            "note",
            "send_to_invoicer",
            "send_to_recipient",
            "additional_recipients",
        )
        resp = self._call(
            "POST",
            f"/v2/invoicing/invoices/{invoice_id}/{action}",
            params,
            credentials,
            body=body,
        )
        return {"invoice_id": invoice_id, "status": action, "response": resp}

    def _send_invoice(self, params: dict, credentials: dict) -> dict:
        return self._invoice_notify("send", params, credentials)

    def _remind_invoice(self, params: dict, credentials: dict) -> dict:
        return self._invoice_notify("remind", params, credentials)

    def _cancel_invoice(self, params: dict, credentials: dict) -> dict:
        return self._invoice_notify("cancel", params, credentials)

    def _record_invoice_payment(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        body = {"method": _required(params, "method")}
        body.update(_pick(params, "payment_date", "note", "payment_id"))
        amount = _money(params)
        if amount:
            body["amount"] = amount
        resp = self._call(
            "POST",
            f"/v2/invoicing/invoices/{invoice_id}/payments",
            params,
            credentials,
            body=body,
        )
        return {"invoice_id": invoice_id, "payment_id": resp.get("payment_id")}

    def _delete_invoice_payment(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        tx_id = _seg(params, "transaction_id")
        self._call(
            "DELETE",
            f"/v2/invoicing/invoices/{invoice_id}/payments/{tx_id}",
            params,
            credentials,
        )
        return {"invoice_id": invoice_id, "transaction_id": tx_id, "deleted": True}

    def _record_invoice_refund(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        body = {"method": _required(params, "method")}
        body.update(_pick(params, "refund_date"))
        amount = _money(params)
        if amount:
            body["amount"] = amount
        resp = self._call(
            "POST",
            f"/v2/invoicing/invoices/{invoice_id}/refunds",
            params,
            credentials,
            body=body,
        )
        return {"invoice_id": invoice_id, "refund_id": resp.get("refund_id")}

    def _delete_invoice_refund(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        tx_id = _seg(params, "transaction_id")
        self._call(
            "DELETE",
            f"/v2/invoicing/invoices/{invoice_id}/refunds/{tx_id}",
            params,
            credentials,
        )
        return {"invoice_id": invoice_id, "transaction_id": tx_id, "deleted": True}

    def _generate_invoice_qr_code(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        body = {
            "width": _clamp(params.get("width", 500), 150, 500),
            "height": _clamp(params.get("height", 500), 150, 500),
        }
        if params.get("action"):
            body["action"] = params["action"]
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v2/invoicing/invoices/{invoice_id}/generate-qr-code",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        return {"invoice_id": invoice_id, "qr_code_base64": _qr_payload(resp.text)}

    def _generate_invoice_number(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "POST",
            "/v2/invoicing/generate-next-invoice-number",
            params,
            credentials,
            body={},
        )
        return {"invoice_number": resp.get("invoice_number")}

    def _list_invoice_conditional_rules(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        resp = self._call(
            "GET",
            f"/v2/invoicing/invoices/{invoice_id}/conditional-rules",
            params,
            credentials,
        )
        return {"rules": [_strip_links(r) for r in resp.get("rules", [])]}

    def _get_invoice_conditional_rule(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        rule_id = _seg(params, "conditional_rule_id")
        resp = self._call(
            "GET",
            f"/v2/invoicing/invoices/{invoice_id}/conditional-rules/{rule_id}",
            params,
            credentials,
        )
        return {"rule": _strip_links(resp)}

    def _list_invoice_templates(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, 100)
        if params.get("fields"):
            query["fields"] = params["fields"]
        resp = self._call(
            "GET", "/v2/invoicing/templates", params, credentials, query=query
        )
        return {
            "templates": [_strip_links(t) for t in resp.get("templates", [])],
        }

    def _get_invoice_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        resp = self._call(
            "GET", f"/v2/invoicing/templates/{template_id}", params, credentials
        )
        return {"template": _strip_links(resp)}

    def _create_invoice_template(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name")}
        body.update(_template_fields(params))
        resp = self._call(
            "POST",
            "/v2/invoicing/templates",
            params,
            credentials,
            body=body,
            extra_headers=_REPRESENTATION,
        )
        return {"template": _strip_links(resp)}

    def _update_invoice_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        body = {"name": _required(params, "name")}
        body.update(_template_fields(params))
        resp = self._call(
            "PUT",
            f"/v2/invoicing/templates/{template_id}",
            params,
            credentials,
            body=body,
            extra_headers=_REPRESENTATION,
        )
        return {"template": _strip_links(resp)}

    def _delete_invoice_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        self._call(
            "DELETE", f"/v2/invoicing/templates/{template_id}", params, credentials
        )
        return {"template_id": template_id, "deleted": True}

    # -- Catalog products -----------------------------------------------------

    def _list_products(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "GET",
            "/v1/catalogs/products",
            params,
            credentials,
            query=_page_query(params, 20),
        )
        return {
            "products": [_strip_links(p) for p in resp.get("products", [])],
            "total_items": resp.get("total_items"),
            "total_pages": resp.get("total_pages"),
        }

    def _get_product(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        resp = self._call(
            "GET", f"/v1/catalogs/products/{product_id}", params, credentials
        )
        return {"product": _strip_links(resp)}

    def _create_product(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name"), "type": _required(params, "type")}
        body.update(
            _pick(params, "id", "description", "category", "image_url", "home_url")
        )
        resp = self._call(
            "POST",
            "/v1/catalogs/products",
            params,
            credentials,
            body=body,
            extra_headers=_REPRESENTATION,
        )
        return {"product": _strip_links(resp)}

    def _update_product(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        self._call(
            "PATCH",
            f"/v1/catalogs/products/{product_id}",
            params,
            credentials,
            body=_patch_ops(params),
        )
        return {"product_id": product_id, "updated": True}

    # -- Billing plans --------------------------------------------------------

    def _list_plans(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, 20)
        if params.get("product_id"):
            query["product_id"] = _seg(params, "product_id")
        resp = self._call("GET", "/v1/billing/plans", params, credentials, query=query)
        return {
            "plans": [_strip_links(p) for p in resp.get("plans", [])],
            "total_items": resp.get("total_items"),
            "total_pages": resp.get("total_pages"),
        }

    def _get_plan(self, params: dict, credentials: dict) -> dict:
        plan_id = _seg(params, "plan_id")
        resp = self._call("GET", f"/v1/billing/plans/{plan_id}", params, credentials)
        return {"plan": _strip_links(resp)}

    def _create_plan(self, params: dict, credentials: dict) -> dict:
        body = {
            "product_id": _required(params, "product_id"),
            "name": _required(params, "name"),
            "billing_cycles": _required(params, "billing_cycles"),
            "payment_preferences": _required(params, "payment_preferences"),
        }
        body.update(
            _pick(params, "status", "description", "taxes", "quantity_supported")
        )
        resp = self._call(
            "POST",
            "/v1/billing/plans",
            params,
            credentials,
            body=body,
            extra_headers=_REPRESENTATION,
        )
        return {"plan": _strip_links(resp)}

    def _update_plan(self, params: dict, credentials: dict) -> dict:
        plan_id = _seg(params, "plan_id")
        self._call(
            "PATCH",
            f"/v1/billing/plans/{plan_id}",
            params,
            credentials,
            body=_patch_ops(params),
        )
        return {"plan_id": plan_id, "updated": True}

    def _activate_plan(self, params: dict, credentials: dict) -> dict:
        plan_id = _seg(params, "plan_id")
        self._call("POST", f"/v1/billing/plans/{plan_id}/activate", params, credentials)
        return {"plan_id": plan_id, "status": "ACTIVE"}

    def _deactivate_plan(self, params: dict, credentials: dict) -> dict:
        plan_id = _seg(params, "plan_id")
        self._call(
            "POST", f"/v1/billing/plans/{plan_id}/deactivate", params, credentials
        )
        return {"plan_id": plan_id, "status": "INACTIVE"}

    def _update_plan_pricing(self, params: dict, credentials: dict) -> dict:
        plan_id = _seg(params, "plan_id")
        schemes = _required(params, "pricing_schemes")
        self._call(
            "POST",
            f"/v1/billing/plans/{plan_id}/update-pricing-schemes",
            params,
            credentials,
            body={"pricing_schemes": schemes},
        )
        return {"plan_id": plan_id, "updated": True}

    # -- Subscriptions --------------------------------------------------------

    def _list_subscriptions(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, 20)
        query.update(
            _pick(
                params,
                "created_after",
                "created_before",
                "status_updated_after",
                "status_updated_before",
            )
        )
        if params.get("plan_ids"):
            query["plan_ids"] = ",".join(params["plan_ids"])
        if params.get("statuses"):
            query["statuses"] = ",".join(params["statuses"])
        resp = self._call(
            "GET", "/v1/billing/subscriptions", params, credentials, query=query
        )
        return {
            "subscriptions": [_strip_links(s) for s in resp.get("subscriptions", [])],
        }

    def _get_subscription(self, params: dict, credentials: dict) -> dict:
        sub_id = _seg(params, "subscription_id")
        query = _pick(params, "fields")
        resp = self._call(
            "GET",
            f"/v1/billing/subscriptions/{sub_id}",
            params,
            credentials,
            query=query,
        )
        return {"subscription": _strip_links(resp)}

    def _create_subscription(self, params: dict, credentials: dict) -> dict:
        body = {"plan_id": _required(params, "plan_id")}
        body.update(
            _pick(
                params,
                "start_time",
                "quantity",
                "shipping_amount",
                "subscriber",
                "auto_renewal",
                "application_context",
                "custom_id",
                "plan",
            )
        )
        resp = self._call(
            "POST",
            "/v1/billing/subscriptions",
            params,
            credentials,
            body=body,
            extra_headers=_REPRESENTATION,
        )
        return {"subscription": _strip_links(resp)}

    def _update_subscription(self, params: dict, credentials: dict) -> dict:
        sub_id = _seg(params, "subscription_id")
        self._call(
            "PATCH",
            f"/v1/billing/subscriptions/{sub_id}",
            params,
            credentials,
            body=_patch_ops(params),
        )
        return {"subscription_id": sub_id, "updated": True}

    def _revise_subscription(self, params: dict, credentials: dict) -> dict:
        sub_id = _seg(params, "subscription_id")
        body = _pick(
            params,
            "plan_id",
            "quantity",
            "shipping_amount",
            "shipping_address",
            "application_context",
            "plan",
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "revise_subscription needs a change")
        resp = self._call(
            "POST",
            f"/v1/billing/subscriptions/{sub_id}/revise",
            params,
            credentials,
            body=body,
        )
        return {"subscription_id": sub_id, "revision": _strip_links(resp)}

    def _subscription_state(
        self, action: str, params: dict, credentials: dict, reason_required: bool
    ) -> dict:
        sub_id = _seg(params, "subscription_id")
        reason = (
            _required(params, "reason") if reason_required else params.get("reason")
        )
        body = {"reason": reason} if reason else {}
        self._call(
            "POST",
            f"/v1/billing/subscriptions/{sub_id}/{action}",
            params,
            credentials,
            body=body,
        )
        return {"subscription_id": sub_id, "action": action, "done": True}

    def _suspend_subscription(self, params: dict, credentials: dict) -> dict:
        return self._subscription_state("suspend", params, credentials, True)

    def _cancel_subscription(self, params: dict, credentials: dict) -> dict:
        return self._subscription_state("cancel", params, credentials, True)

    def _activate_subscription(self, params: dict, credentials: dict) -> dict:
        return self._subscription_state("activate", params, credentials, False)

    def _capture_subscription(self, params: dict, credentials: dict) -> dict:
        sub_id = _seg(params, "subscription_id")
        _required(params, "amount")
        body = {
            "note": _required(params, "note"),
            "capture_type": "OUTSTANDING_BALANCE",
            "amount": _money(params),
        }
        resp = self._call(
            "POST",
            f"/v1/billing/subscriptions/{sub_id}/capture",
            params,
            credentials,
            body=body,
            request_id=True,
        )
        return {"subscription_id": sub_id, "transaction": _strip_links(resp)}

    def _list_subscription_transactions(self, params: dict, credentials: dict) -> dict:
        sub_id = _seg(params, "subscription_id")
        query = {
            "start_time": _required(params, "start_time"),
            "end_time": _required(params, "end_time"),
        }
        resp = self._call(
            "GET",
            f"/v1/billing/subscriptions/{sub_id}/transactions",
            params,
            credentials,
            query=query,
        )
        return {
            "transactions": resp.get("transactions", []),
            "total_items": resp.get("total_items"),
            "total_pages": resp.get("total_pages"),
        }

    # -- Disputes -------------------------------------------------------------

    def _list_disputes(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            "disputed_transaction_id",
            "start_time",
            "create_time_after",
            "create_time_before",
            "update_time_after",
            "update_time_before",
            "next_page_token",
        )
        if params.get("dispute_state"):
            query["dispute_state"] = ",".join(params["dispute_state"])
        if params.get("page_size") is not None:
            query["page_size"] = str(_clamp(params["page_size"], 1, 50))
        resp = self._call(
            "GET", "/v1/customer/disputes", params, credentials, query=query
        )
        return {
            "disputes": [_strip_links(d) for d in resp.get("items", [])],
            "next_page_token": _next_page_token(resp),
        }

    def _get_dispute(self, params: dict, credentials: dict) -> dict:
        dispute_id = _seg(params, "dispute_id")
        resp = self._call(
            "GET", f"/v1/customer/disputes/{dispute_id}", params, credentials
        )
        return {"dispute": _strip_links(resp)}

    def _update_dispute(self, params: dict, credentials: dict) -> dict:
        dispute_id = _seg(params, "dispute_id")
        self._call(
            "PATCH",
            f"/v1/customer/disputes/{dispute_id}",
            params,
            credentials,
            body=_patch_ops(params),
        )
        return {"dispute_id": dispute_id, "updated": True}

    def _dispute_action(
        self, action: str, params: dict, credentials: dict, payload: dict
    ) -> dict:
        dispute_id = _seg(params, "dispute_id")
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v1/customer/disputes/{dispute_id}/{action}",
            headers=headers,
            files={"input": (None, json.dumps(payload), "application/json")},
        )
        body = resp.json() if resp.content else {}
        return {
            "dispute_id": dispute_id,
            "action": action,
            "result": _strip_links(body),
        }

    def _dispute_json_action(
        self, action: str, params: dict, credentials: dict, body: dict
    ) -> dict:
        dispute_id = _seg(params, "dispute_id")
        resp = self._call(
            "POST",
            f"/v1/customer/disputes/{dispute_id}/{action}",
            params,
            credentials,
            body=body,
        )
        return {
            "dispute_id": dispute_id,
            "action": action,
            "result": _strip_links(resp),
        }

    def _provide_dispute_evidence(self, params: dict, credentials: dict) -> dict:
        payload = {"evidences": _evidences(params)}
        payload.update(_pick(params, "return_shipping_address"))
        return self._dispute_action("provide-evidence", params, credentials, payload)

    def _appeal_dispute(self, params: dict, credentials: dict) -> dict:
        payload = {"evidences": _evidences(params)}
        return self._dispute_action("appeal", params, credentials, payload)

    def _accept_dispute_claim(self, params: dict, credentials: dict) -> dict:
        payload = {"note": _required(params, "note")}
        payload.update(
            _pick(
                params,
                "accept_claim_type",
                "accept_claim_reason",
                "invoice_id",
                "return_shipping_address",
            )
        )
        refund = _money(params, "refund_amount")
        if refund:
            payload["refund_amount"] = refund
        return self._dispute_action("accept-claim", params, credentials, payload)

    def _make_dispute_offer(self, params: dict, credentials: dict) -> dict:
        body = {
            "note": _required(params, "note"),
            "offer_type": _required(params, "offer_type"),
        }
        body.update(_pick(params, "invoice_id", "return_shipping_address"))
        offer = _money(params, "offer_amount")
        if offer:
            body["offer_amount"] = offer
        return self._dispute_json_action("make-offer", params, credentials, body)

    def _send_dispute_message(self, params: dict, credentials: dict) -> dict:
        payload = {"message": _required(params, "message")}
        return self._dispute_action("send-message", params, credentials, payload)

    def _acknowledge_dispute_return(self, params: dict, credentials: dict) -> dict:
        payload = _pick(params, "note", "acknowledgement_type")
        return self._dispute_action(
            "acknowledge-return-item", params, credentials, payload
        )

    def _provide_dispute_supporting_info(self, params: dict, credentials: dict) -> dict:
        payload = {"notes": _required(params, "notes")}
        return self._dispute_action(
            "provide-supporting-info", params, credentials, payload
        )

    def _escalate_dispute(self, params: dict, credentials: dict) -> dict:
        body = {"note": _required(params, "note")}
        body.update(_pick(params, "buyer_escalation_reason"))
        return self._dispute_json_action("escalate", params, credentials, body)

    def _accept_dispute_offer(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, "note")
        return self._dispute_json_action("accept-offer", params, credentials, body)

    def _deny_dispute_offer(self, params: dict, credentials: dict) -> dict:
        body = {"note": _required(params, "note")}
        return self._dispute_json_action("deny-offer", params, credentials, body)

    # -- Webhooks -------------------------------------------------------------

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "anchor_type")
        resp = self._call(
            "GET", "/v1/notifications/webhooks", params, credentials, query=query
        )
        return {"webhooks": [_strip_links(w) for w in resp.get("webhooks", [])]}

    def _get_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        resp = self._call(
            "GET", f"/v1/notifications/webhooks/{webhook_id}", params, credentials
        )
        return {"webhook": _strip_links(resp)}

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        body = {
            "url": _required(params, "url"),
            "event_types": _event_types(params),
        }
        resp = self._call(
            "POST", "/v1/notifications/webhooks", params, credentials, body=body
        )
        return {"webhook": _strip_links(resp)}

    def _update_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        resp = self._call(
            "PATCH",
            f"/v1/notifications/webhooks/{webhook_id}",
            params,
            credentials,
            body=_patch_ops(params),
        )
        return {"webhook": _strip_links(resp)}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        self._call(
            "DELETE", f"/v1/notifications/webhooks/{webhook_id}", params, credentials
        )
        return {"webhook_id": webhook_id, "deleted": True}

    def _list_webhook_subscriptions(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        resp = self._call(
            "GET",
            f"/v1/notifications/webhooks/{webhook_id}/event-types",
            params,
            credentials,
        )
        return {"event_types": resp.get("event_types", [])}

    def _list_webhook_event_types(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "GET", "/v1/notifications/webhooks-event-types", params, credentials
        )
        return {"event_types": resp.get("event_types", [])}

    def _list_webhook_events(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "start_time", "end_time", "transaction_id", "event_type")
        if params.get("page_size") is not None:
            query["page_size"] = str(_clamp(params["page_size"], 1, 300))
        resp = self._call(
            "GET",
            "/v1/notifications/webhooks-events",
            params,
            credentials,
            query=query,
        )
        return {
            "events": [_strip_links(e) for e in resp.get("events", [])],
            "count": resp.get("count"),
        }

    def _get_webhook_event(self, params: dict, credentials: dict) -> dict:
        event_id = _seg(params, "event_id")
        resp = self._call(
            "GET", f"/v1/notifications/webhooks-events/{event_id}", params, credentials
        )
        return {"event": _strip_links(resp)}

    def _resend_webhook_event(self, params: dict, credentials: dict) -> dict:
        event_id = _seg(params, "event_id")
        body = {}
        if params.get("webhook_ids"):
            body["webhook_ids"] = [
                _seg({"webhook_id": w}, "webhook_id") for w in params["webhook_ids"]
            ]
        resp = self._call(
            "POST",
            f"/v1/notifications/webhooks-events/{event_id}/resend",
            params,
            credentials,
            body=body,
        )
        return {"event": _strip_links(resp)}

    def _verify_webhook_signature(self, params: dict, credentials: dict) -> dict:
        body = {
            name: _required(params, name)
            for name in (
                "auth_algo",
                "cert_url",
                "transmission_id",
                "transmission_sig",
                "transmission_time",
                "webhook_id",
                "webhook_event",
            )
        }
        resp = self._call(
            "POST",
            "/v1/notifications/verify-webhook-signature",
            params,
            credentials,
            body=body,
        )
        status = resp.get("verification_status")
        return {"verification_status": status, "verified": status == "SUCCESS"}

    def _simulate_webhook_event(self, params: dict, credentials: dict) -> dict:
        body = {"event_type": _required(params, "event_type")}
        if params.get("webhook_id"):
            body["webhook_id"] = _seg(params, "webhook_id")
        body.update(_pick(params, "url", "resource_version"))
        if "webhook_id" not in body and "url" not in body:
            raise ExecutionError(BAD_REQUEST, "simulate needs webhook_id or url")
        resp = self._call(
            "POST",
            "/v1/notifications/simulate-event",
            params,
            credentials,
            body=body,
        )
        return {"event": _strip_links(resp)}

    def _list_webhook_lookups(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "GET", "/v1/notifications/webhooks-lookup", params, credentials
        )
        return {"lookups": [_strip_links(x) for x in resp.get("webhooks_lookups", [])]}

    def _get_webhook_lookup(self, params: dict, credentials: dict) -> dict:
        lookup_id = _seg(params, "lookup_id")
        resp = self._call(
            "GET",
            f"/v1/notifications/webhooks-lookup/{lookup_id}",
            params,
            credentials,
        )
        return {"lookup": _strip_links(resp)}

    def _create_webhook_lookup(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "POST", "/v1/notifications/webhooks-lookup", params, credentials, body={}
        )
        return {"lookup": _strip_links(resp)}

    def _delete_webhook_lookup(self, params: dict, credentials: dict) -> dict:
        lookup_id = _seg(params, "lookup_id")
        self._call(
            "DELETE",
            f"/v1/notifications/webhooks-lookup/{lookup_id}",
            params,
            credentials,
        )
        return {"lookup_id": lookup_id, "deleted": True}

    # -- Vault (payment method tokens) ----------------------------------------

    def _list_payment_tokens(self, params: dict, credentials: dict) -> dict:
        query = {"customer_id": _seg(params, "customer_id")}
        query.update(_page_query(params, 5))
        resp = self._call(
            "GET", "/v3/vault/payment-tokens", params, credentials, query=query
        )
        return {
            "customer": resp.get("customer"),
            "payment_tokens": [_strip_links(t) for t in resp.get("payment_tokens", [])],
            "total_items": resp.get("total_items"),
            "total_pages": resp.get("total_pages"),
        }

    def _get_payment_token(self, params: dict, credentials: dict) -> dict:
        token_id = _seg(params, "payment_token_id")
        resp = self._call(
            "GET", f"/v3/vault/payment-tokens/{token_id}", params, credentials
        )
        return {"payment_token": _strip_links(resp)}

    def _create_payment_token(self, params: dict, credentials: dict) -> dict:
        body = {"payment_source": _required(params, "payment_source")}
        body.update(_pick(params, "customer"))
        resp = self._call(
            "POST", "/v3/vault/payment-tokens", params, credentials, body=body
        )
        return {"payment_token": _strip_links(resp)}

    def _delete_payment_token(self, params: dict, credentials: dict) -> dict:
        token_id = _seg(params, "payment_token_id")
        self._call(
            "DELETE", f"/v3/vault/payment-tokens/{token_id}", params, credentials
        )
        return {"payment_token_id": token_id, "deleted": True}

    def _create_setup_token(self, params: dict, credentials: dict) -> dict:
        body = {"payment_source": _required(params, "payment_source")}
        body.update(_pick(params, "customer"))
        resp = self._call(
            "POST", "/v3/vault/setup-tokens", params, credentials, body=body
        )
        return {"setup_token": _strip_links(resp)}

    def _get_setup_token(self, params: dict, credentials: dict) -> dict:
        token_id = _seg(params, "setup_token_id")
        resp = self._call(
            "GET", f"/v3/vault/setup-tokens/{token_id}", params, credentials
        )
        return {"setup_token": _strip_links(resp)}

    # -- Shipment tracking (Add Tracking v1) ----------------------------------

    def _add_shipping_trackers(self, params: dict, credentials: dict) -> dict:
        trackers = params.get("trackers")
        if not isinstance(trackers, list) or not trackers:
            raise ExecutionError(BAD_REQUEST, "trackers must be a non-empty list")
        body = {"trackers": [_tracker(t) for t in trackers]}
        resp = self._call(
            "POST", "/v1/shipping/trackers-batch", params, credentials, body=body
        )
        return {
            "tracker_identifiers": [
                _strip_links(t) for t in resp.get("tracker_identifiers", [])
            ],
            "errors": resp.get("errors", []),
        }

    def _list_shipping_trackers(self, params: dict, credentials: dict) -> dict:
        query = {"transaction_id": _required(params, "transaction_id")}
        query.update(_pick(params, "tracking_number"))
        resp = self._call(
            "GET", "/v1/shipping/trackers", params, credentials, query=query
        )
        trackers = resp.get("trackers")
        if trackers is None:
            trackers = [resp] if resp.get("transaction_id") else []
        return {"trackers": [_strip_links(t) for t in trackers]}

    def _get_shipping_tracker(self, params: dict, credentials: dict) -> dict:
        tracker_id = _seg(params, "tracker_id")
        resp = self._call(
            "GET", f"/v1/shipping/trackers/{tracker_id}", params, credentials
        )
        return {"tracker": _strip_links(resp)}

    def _update_shipping_tracker(self, params: dict, credentials: dict) -> dict:
        tracker_id = _seg(params, "tracker_id")
        self._call(
            "PUT",
            f"/v1/shipping/trackers/{tracker_id}",
            params,
            credentials,
            body=_tracker(params),
        )
        return {"tracker_id": tracker_id, "updated": True}

    def _add_shipping_tracker(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "POST",
            "/v1/shipping/trackers",
            params,
            credentials,
            body={"trackers": [_tracker(params)]},
        )
        return {
            "tracker_identifiers": [
                _strip_links(t) for t in resp.get("tracker_identifiers", [])
            ],
            "errors": resp.get("errors", []),
        }

    # -- Payment links (Payment Links and Buttons v1) -------------------------

    def _list_payment_links(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "page_token")
        if params.get("page_size") is not None:
            query["page_size"] = str(_clamp(params["page_size"], 1, 100))
        if params.get("total_required") is not None:
            query["total_required"] = _bool(params["total_required"])
        resp = self._call(
            "GET", "/v1/checkout/payment-resources", params, credentials, query=query
        )
        return {
            "payment_links": [_strip_links(r) for r in resp.get("resources", [])],
            "total_items": resp.get("total_items"),
            "total_pages": resp.get("total_pages"),
            "next_page_token": _next_page_token(resp, "page_token"),
        }

    def _get_payment_link(self, params: dict, credentials: dict) -> dict:
        link_id = _seg(params, "payment_link_id")
        resp = self._call(
            "GET", f"/v1/checkout/payment-resources/{link_id}", params, credentials
        )
        return {"payment_link": _strip_links(resp)}

    def _create_payment_link(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "POST",
            "/v1/checkout/payment-resources",
            params,
            credentials,
            body=_payment_link_body(params),
            request_id=True,
        )
        return {"payment_link": _strip_links(resp)}

    def _update_payment_link(self, params: dict, credentials: dict) -> dict:
        link_id = _seg(params, "payment_link_id")
        self._call(
            "PUT",
            f"/v1/checkout/payment-resources/{link_id}",
            params,
            credentials,
            body=_payment_link_body(params),
        )
        return {"payment_link_id": link_id, "updated": True}

    def _delete_payment_link(self, params: dict, credentials: dict) -> dict:
        link_id = _seg(params, "payment_link_id")
        self._call(
            "DELETE", f"/v1/checkout/payment-resources/{link_id}", params, credentials
        )
        return {"payment_link_id": link_id, "deleted": True}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _strip_order(o: dict) -> dict:
    links = {link.get("rel"): link.get("href") for link in (o.get("links") or [])}
    return {
        "id": o.get("id"),
        "status": o.get("status"),
        "intent": o.get("intent"),
        "create_time": o.get("create_time"),
        "update_time": o.get("update_time"),
        "purchase_units": o.get("purchase_units", []),
        "payer": o.get("payer"),
        "links": links,
    }


def _strip_payout(p: dict) -> dict:
    header = p.get("batch_header") or {}
    return {
        "batch_id": header.get("payout_batch_id"),
        "status": header.get("batch_status"),
        "sender_batch_id": (header.get("sender_batch_header") or {}).get(
            "sender_batch_id"
        ),
        "amount": header.get("amount"),
        "fees": header.get("fees"),
        "items": p.get("items", []),
    }


def _seg(params: dict, name: str) -> str:
    value = _required(params, name)
    if not isinstance(value, str) or not _ID_RE.fullmatch(value):
        raise ExecutionError(BAD_REQUEST, f"{name} is not a valid PayPal ID")
    return value


def _pick(params: dict, *names: str) -> dict:
    return {n: params[n] for n in names if params.get(n) not in (None, "")}


def _bool(value: Any) -> str:
    return "true" if value else "false"


def _money(
    params: dict, amount_key: str = "amount", currency_key: str = "currency_code"
) -> dict | None:
    if params.get(amount_key) in (None, ""):
        return None
    return {
        "currency_code": params.get(currency_key) or "USD",
        "value": str(params[amount_key]),
    }


def _patch_ops(params: dict) -> list:
    ops = params.get("operations")
    if not isinstance(ops, list) or not ops:
        raise ExecutionError(BAD_REQUEST, "operations must be a non-empty list")
    out = []
    for op in ops:
        if not isinstance(op, dict) or op.get("op") not in _PATCH_OPS:
            raise ExecutionError(BAD_REQUEST, f"op must be one of {_PATCH_OPS}")
        path = op.get("path")
        if not isinstance(path, str) or not path.startswith("/"):
            raise ExecutionError(BAD_REQUEST, "patch path must start with /")
        out.append({k: op[k] for k in ("op", "path", "value", "from") if k in op})
    return out


def _ensure_request_id(params: dict, headers: dict) -> dict:
    rid = params.get("request_id")
    if rid is None:
        rid = str(uuid.uuid4())
    elif not isinstance(rid, str) or not rid or len(rid) > MAX_REQUEST_ID:
        raise ExecutionError(
            BAD_REQUEST, f"request_id must be 1-{MAX_REQUEST_ID} chars"
        )
    return {**headers, "PayPal-Request-Id": rid}


def _page_query(params: dict, max_size: int) -> dict:
    query: dict[str, str] = {}
    if params.get("page") is not None:
        query["page"] = str(_clamp(params["page"], 1, 10_000_000))
    if params.get("page_size") is not None:
        query["page_size"] = str(_clamp(params["page_size"], 1, max_size))
    if params.get("total_required") is not None:
        query["total_required"] = _bool(params["total_required"])
    return query


def _strip_links(resource: dict) -> dict:
    if not isinstance(resource, dict):
        return resource
    out = {k: v for k, v in resource.items() if k != "links"}
    if resource.get("links"):
        out["links"] = {link.get("rel"): link.get("href") for link in resource["links"]}
    return out


def _invoice_fields(params: dict) -> dict:
    return _pick(
        params,
        "invoicer",
        "primary_recipients",
        "additional_recipients",
        "items",
        "configuration",
        "amount",
    )


def _template_fields(params: dict) -> dict:
    return _pick(
        params, "default_template", "template_info", "settings", "unit_of_measure"
    )


def _invoice_page(resp: dict) -> dict:
    return {
        "invoices": [_strip_links(i) for i in resp.get("items", [])],
        "total_items": resp.get("total_items"),
        "total_pages": resp.get("total_pages"),
    }


def _qr_payload(text: str) -> str:
    # The QR endpoint answers with a multipart body; the base64 PNG is the last
    # non-empty line that is not a part boundary or header.
    lines = [line.strip() for line in (text or "").splitlines()]
    body = [
        line for line in lines if line and not line.startswith("--") and ":" not in line
    ]
    return body[-1] if body else ""


def _evidences(params: dict) -> list:
    evidences = params.get("evidences")
    if not isinstance(evidences, list) or not evidences:
        raise ExecutionError(BAD_REQUEST, "evidences must be a non-empty list")
    out = []
    for ev in evidences:
        if not isinstance(ev, dict) or not ev.get("evidence_type"):
            raise ExecutionError(BAD_REQUEST, "each evidence needs an evidence_type")
        out.append(
            {k: ev[k] for k in ("evidence_type", "evidence_info", "notes") if k in ev}
        )
    return out


def _next_page_token(resp: dict, key: str = "next_page_token") -> str | None:
    for link in resp.get("links") or []:
        if link.get("rel") == "next" and link.get("href"):
            token = parse_qs(urlparse(link["href"]).query).get(key)
            if token:
                return token[0]
    return None


def _event_types(params: dict) -> list:
    names = params.get("event_types")
    if not isinstance(names, list) or not names:
        raise ExecutionError(BAD_REQUEST, "event_types must be a non-empty list")
    if not all(isinstance(n, str) and n for n in names):
        raise ExecutionError(BAD_REQUEST, "event_types must be event names")
    return [{"name": n} for n in names]


_TRACKER_FIELDS = (
    "transaction_id",
    "tracking_number",
    "status",
    "carrier",
    "carrier_name_other",
    "tracking_number_type",
    "tracking_url",
    "shipment_date",
    "notify_buyer",
)


def _tracker(source: Any) -> dict:
    if not isinstance(source, dict):
        raise ExecutionError(BAD_REQUEST, "each tracker must be an object")
    _required(source, "transaction_id")
    _required(source, "status")
    return _pick(source, *_TRACKER_FIELDS)


def _payment_link_body(params: dict) -> dict:
    items = params.get("line_items")
    if not isinstance(items, list) or not 1 <= len(items) <= 20:
        raise ExecutionError(BAD_REQUEST, "line_items must list 1 to 20 items")
    if not all(isinstance(i, dict) and i.get("name") for i in items):
        raise ExecutionError(BAD_REQUEST, "each line item needs a name")
    body = {
        "integration_mode": params.get("integration_mode") or "LINK",
        "type": params.get("type") or "BUY_NOW",
        "line_items": items,
    }
    body.update(_pick(params, "reusable", "return_url"))
    return body
