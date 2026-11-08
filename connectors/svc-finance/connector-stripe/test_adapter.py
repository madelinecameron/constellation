"""Tests for the Stripe adapter."""

import hashlib
import hmac
import time
import uuid

import pytest
from clawband_connector import (
    BAD_REQUEST,
    NOT_FOUND,
    ExecutionError,
    HTTPClient,
)
from clawband_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, V2_API_VERSION, StripeAdapter, _form
from capabilities import CAPABILITIES, _SCOPE_OPTIONS


def _adapter_with(session) -> StripeAdapter:
    adapter = StripeAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "sk_test_x"}


# ---- _form helper -----------------------------------------------------------


class TestFormHelper:
    def test_flat(self):
        assert _form({"amount": 1000, "currency": "usd"}) == {
            "amount": "1000",
            "currency": "usd",
        }

    def test_nested_dict(self):
        out = _form({"metadata": {"order_id": "5"}})
        assert out == {"metadata[order_id]": "5"}

    def test_list_of_strings(self):
        out = _form({"expand": ["customer", "invoice"]})
        assert out == {"expand[0]": "customer", "expand[1]": "invoice"}

    def test_bool(self):
        assert _form({"confirm": True}) == {"confirm": "true"}


# ---- charges ----------------------------------------------------------------


class TestCharges:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"id": "ch_1", "amount": 100, "currency": "usd"}],
                        "has_more": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("stripe.list_charges", {"limit": 5}, _credentials())
        assert result["charges"][0]["id"] == "ch_1"
        params = session.request.call_args.kwargs["params"]
        assert params["limit"] == "5"
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer sk_test_x"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "ch_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.get_charge", {"charge_id": "ch_1"}, _credentials()
        )
        assert result["charge"]["id"] == "ch_1"


# ---- payment intents -------------------------------------------------------


class TestPaymentIntents:
    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "pi_1",
                        "amount": 1000,
                        "currency": "usd",
                        "client_secret": "pi_1_secret_x",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.create_payment_intent",
            {
                "amount": 1000,
                "currency": "usd",
                "metadata": {"order_id": "42"},
                "idempotency_key": "key-1",
            },
            _credentials(),
        )
        assert result["payment_intent"]["id"] == "pi_1"
        kwargs = session.request.call_args.kwargs
        assert kwargs["headers"]["Idempotency-Key"] == "key-1"
        assert kwargs["headers"]["Content-Type"] == "application/x-www-form-urlencoded"
        assert kwargs["data"]["amount"] == "1000"
        assert kwargs["data"]["currency"] == "usd"
        assert kwargs["data"]["metadata[order_id]"] == "42"


# ---- customers --------------------------------------------------------------


class TestCustomers:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [], "has_more": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.list_customers", {"email": "x@y.com"}, _credentials()
        )
        assert result["customers"] == []
        assert session.request.call_args.kwargs["params"]["email"] == "x@y.com"

    def test_create_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("stripe.create_customer", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "cus_1", "email": "x@y.com"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "stripe.create_customer",
            {"email": "x@y.com", "name": "Alice"},
            _credentials(),
        )
        data = session.request.call_args.kwargs["data"]
        assert data["email"] == "x@y.com"
        assert data["name"] == "Alice"


# ---- refund / balance ------------------------------------------------------


class TestRefunds:
    def test_refund_charge(self):
        session = fake_session([FakeResponse(200, json_body={"id": "re_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "stripe.create_refund",
            {"charge": "ch_1", "amount": 500, "reason": "requested_by_customer"},
            _credentials(),
        )
        data = session.request.call_args.kwargs["data"]
        assert data["charge"] == "ch_1"
        assert data["amount"] == "500"
        assert data["reason"] == "requested_by_customer"

    def test_refund_requires_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("stripe.create_refund", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestBalance:
    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"available": [{"amount": 5000, "currency": "usd"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("stripe.get_balance", {}, _credentials())
        assert result["balance"]["available"][0]["amount"] == 5000


# ---- verify -----------------------------------------------------------------


class TestVerify:
    def test_success_issues_one_request(self):
        session = fake_session([FakeResponse(200, json_body={"available": []})])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is True
        assert result["verified_capability_id"] == "stripe.get_balance"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/v1/balance"

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": {"type": "invalid_request_error"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is False
        assert result["error_code"] == "INVALID_TOKEN"
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_safe(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "stripe.get_balance"
        )
        assert not cap.get("destructive")


# ---- payouts / transfers / disputes ---------------------------------------


class TestPayoutTransferDispute:
    def test_create_payout(self):
        session = fake_session([FakeResponse(200, json_body={"id": "po_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.create_payout",
            {"amount": 5000, "currency": "usd", "method": "instant"},
            _credentials(),
        )
        assert result["payout"]["id"] == "po_1"
        data = session.request.call_args.kwargs["data"]
        assert data["amount"] == "5000"
        assert data["method"] == "instant"

    def test_create_transfer(self):
        session = fake_session([FakeResponse(200, json_body={"id": "tr_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.create_transfer",
            {
                "amount": 1000,
                "currency": "usd",
                "destination": "acct_1",
            },
            _credentials(),
        )
        assert result["transfer"]["id"] == "tr_1"
        data = session.request.call_args.kwargs["data"]
        assert data["destination"] == "acct_1"

    def test_submit_dispute_evidence(self):
        session = fake_session([FakeResponse(200, json_body={"id": "dp_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.submit_dispute_evidence",
            {
                "dispute_id": "dp_1",
                "evidence": {"customer_email_address": "x@y.com"},
                "submit": True,
            },
            _credentials(),
        )
        assert result["dispute"]["id"] == "dp_1"
        data = session.request.call_args.kwargs["data"]
        assert data["evidence[customer_email_address]"] == "x@y.com"
        assert data["submit"] == "true"

    def test_missing_amount(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "stripe.create_payout",
                {"currency": "usd"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- webhook verification --------------------------------------------------


class TestVerifyWebhook:
    def _sign(self, secret, ts, body):
        payload = f"{ts}.{body}".encode()
        return hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()

    def test_valid(self):
        adapter = _adapter_with(fake_session([]))
        ts = int(time.time())
        body = '{"id":"evt_1"}'
        sig = self._sign("whsec", ts, body)
        result = adapter.execute(
            "stripe.verify_webhook",
            {
                "payload": body,
                "signature_header": f"t={ts},v1={sig}",
            },
            {"webhook_secret": "whsec"},
        )
        assert result["valid"] is True

    def test_invalid(self):
        adapter = _adapter_with(fake_session([]))
        ts = int(time.time())
        result = adapter.execute(
            "stripe.verify_webhook",
            {
                "payload": "{}",
                "signature_header": f"t={ts},v1=deadbeef",
            },
            {"webhook_secret": "whsec"},
        )
        assert result["valid"] is False

    def test_missing_secret(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "stripe.verify_webhook",
                {"payload": "x", "signature_header": "y"},
                {},
            )
        assert exc.value.code == BAD_REQUEST


# ---- payment intents: get / confirm / cancel ------------------------------


class TestPaymentIntentReadConfirmCancel:
    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "pi_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.get_payment_intent",
            {"payment_intent_id": "pi_1"},
            _credentials(),
        )
        assert result["payment_intent"]["id"] == "pi_1"
        args = session.request.call_args.args
        assert args[0].upper() == "GET"
        assert "/v1/payment_intents/pi_1" in args[1]

    def test_confirm(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "pi_1", "status": "succeeded"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.confirm_payment_intent",
            {
                "payment_intent_id": "pi_1",
                "payment_method": "pm_1",
                "return_url": "https://example.com",
            },
            _credentials(),
        )
        assert result["payment_intent"]["status"] == "succeeded"
        call = session.request.call_args
        assert "/v1/payment_intents/pi_1/confirm" in call.args[1]
        assert call.kwargs["data"]["payment_method"] == "pm_1"
        assert call.kwargs["data"]["return_url"] == "https://example.com"

    def test_cancel(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "pi_1", "status": "canceled"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.cancel_payment_intent",
            {
                "payment_intent_id": "pi_1",
                "cancellation_reason": "requested_by_customer",
            },
            _credentials(),
        )
        assert result["payment_intent"]["status"] == "canceled"
        call = session.request.call_args
        assert "/v1/payment_intents/pi_1/cancel" in call.args[1]
        assert call.kwargs["data"]["cancellation_reason"] == "requested_by_customer"

    def test_get_missing_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("stripe.get_payment_intent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- customers: get / update -----------------------------------------------


class TestCustomerReadUpdate:
    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "cus_1", "email": "x@y.com"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.get_customer", {"customer_id": "cus_1"}, _credentials()
        )
        assert result["customer"]["id"] == "cus_1"

    def test_update(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "cus_1", "name": "Bob"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.update_customer",
            {"customer_id": "cus_1", "name": "Bob"},
            _credentials(),
        )
        assert result["customer"]["name"] == "Bob"
        call = session.request.call_args
        assert "/v1/customers/cus_1" in call.args[1]
        assert call.kwargs["data"]["name"] == "Bob"

    def test_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "stripe.update_customer",
                {"customer_id": "cus_1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- subscriptions: get / cancel -------------------------------------------


class TestSubscriptionReadCancel:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"data": [{"id": "sub_1"}], "has_more": False}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("stripe.list_subscriptions", {}, _credentials())
        assert result["subscriptions"][0]["id"] == "sub_1"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "sub_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.get_subscription",
            {"subscription_id": "sub_1"},
            _credentials(),
        )
        assert result["subscription"]["id"] == "sub_1"

    def test_cancel(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "sub_1", "status": "canceled"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.cancel_subscription",
            {
                "subscription_id": "sub_1",
                "invoice_now": True,
                "prorate": False,
            },
            _credentials(),
        )
        assert result["subscription"]["status"] == "canceled"
        call = session.request.call_args
        assert call.args[0].upper() == "DELETE"
        assert "/v1/subscriptions/sub_1" in call.args[1]
        assert call.kwargs["params"]["invoice_now"] == "true"
        assert call.kwargs["params"]["prorate"] == "false"


# ---- invoices: get / create / finalize / list items ------------------------


class TestInvoicesExtra:
    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "in_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.get_invoice", {"invoice_id": "in_1"}, _credentials()
        )
        assert result["invoice"]["id"] == "in_1"

    def test_create(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "in_1", "customer": "cus_1"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.create_invoice",
            {"customer": "cus_1", "auto_advance": True},
            _credentials(),
        )
        assert result["invoice"]["id"] == "in_1"
        data = session.request.call_args.kwargs["data"]
        assert data["customer"] == "cus_1"
        assert data["auto_advance"] == "true"

    def test_finalize(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "in_1", "status": "open"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.finalize_invoice",
            {"invoice_id": "in_1", "auto_advance": False},
            _credentials(),
        )
        assert result["invoice"]["status"] == "open"
        assert "/v1/invoices/in_1/finalize" in session.request.call_args.args[1]

    def test_list_invoice_items(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "ii_1"}], "has_more": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.list_invoice_items",
            {"invoice": "in_1", "limit": 5},
            _credentials(),
        )
        assert result["invoice_items"][0]["id"] == "ii_1"
        params = session.request.call_args.kwargs["params"]
        assert params["invoice"] == "in_1"
        assert params["limit"] == "5"

    def test_create_requires_customer(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("stripe.create_invoice", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- refunds: list / get ---------------------------------------------------


class TestRefundsReadOnly:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "re_1"}], "has_more": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.list_refunds", {"charge": "ch_1"}, _credentials()
        )
        assert result["refunds"][0]["id"] == "re_1"
        assert session.request.call_args.kwargs["params"]["charge"] == "ch_1"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "re_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.get_refund", {"refund_id": "re_1"}, _credentials()
        )
        assert result["refund"]["id"] == "re_1"


# ---- disputes: list / get --------------------------------------------------


class TestDisputesReadOnly:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "dp_1"}], "has_more": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("stripe.list_disputes", {}, _credentials())
        assert result["disputes"][0]["id"] == "dp_1"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "dp_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.get_dispute", {"dispute_id": "dp_1"}, _credentials()
        )
        assert result["dispute"]["id"] == "dp_1"


# ---- payouts: list / get ---------------------------------------------------


class TestPayoutsReadOnly:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "po_1"}], "has_more": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.list_payouts", {"status": "paid"}, _credentials()
        )
        assert result["payouts"][0]["id"] == "po_1"
        assert session.request.call_args.kwargs["params"]["status"] == "paid"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "po_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.get_payout", {"payout_id": "po_1"}, _credentials()
        )
        assert result["payout"]["id"] == "po_1"


# ---- balance transactions --------------------------------------------------


class TestBalanceTransactions:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"data": [{"id": "txn_1"}], "has_more": False}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.list_balance_transactions",
            {"type": "charge", "payout": "po_1"},
            _credentials(),
        )
        assert result["balance_transactions"][0]["id"] == "txn_1"
        params = session.request.call_args.kwargs["params"]
        assert params["type"] == "charge"
        assert params["payout"] == "po_1"


# ---- products / prices -----------------------------------------------------


class TestProductsPrices:
    def test_list_products(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"data": [{"id": "prod_1"}], "has_more": False}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.list_products", {"active": True}, _credentials()
        )
        assert result["products"][0]["id"] == "prod_1"
        assert session.request.call_args.kwargs["params"]["active"] == "true"

    def test_get_product(self):
        session = fake_session([FakeResponse(200, json_body={"id": "prod_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.get_product", {"product_id": "prod_1"}, _credentials()
        )
        assert result["product"]["id"] == "prod_1"

    def test_list_prices(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"data": [{"id": "price_1"}], "has_more": False}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.list_prices",
            {"product": "prod_1", "currency": "usd"},
            _credentials(),
        )
        assert result["prices"][0]["id"] == "price_1"
        params = session.request.call_args.kwargs["params"]
        assert params["product"] == "prod_1"
        assert params["currency"] == "usd"

    def test_get_price(self):
        session = fake_session([FakeResponse(200, json_body={"id": "price_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.get_price", {"price_id": "price_1"}, _credentials()
        )
        assert result["price"]["id"] == "price_1"


# ---- checkout sessions -----------------------------------------------------


class TestCheckoutSessions:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "cs_1"}], "has_more": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.list_checkout_sessions",
            {"customer": "cus_1"},
            _credentials(),
        )
        assert result["checkout_sessions"][0]["id"] == "cs_1"
        assert session.request.call_args.kwargs["params"]["customer"] == "cus_1"

    def test_create(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "cs_1", "url": "https://stripe.test"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.create_checkout_session",
            {
                "mode": "payment",
                "success_url": "https://ok",
                "cancel_url": "https://cancel",
                "line_items": [{"price": "price_1", "quantity": 1}],
            },
            _credentials(),
        )
        assert result["checkout_session"]["id"] == "cs_1"
        data = session.request.call_args.kwargs["data"]
        assert data["mode"] == "payment"
        assert data["line_items[0][price]"] == "price_1"
        assert data["line_items[0][quantity]"] == "1"

    def test_create_requires_mode(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "stripe.create_checkout_session",
                {},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- payment methods -------------------------------------------------------


class TestPaymentMethods:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "pm_1"}], "has_more": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.list_payment_methods",
            {"customer": "cus_1", "type": "card"},
            _credentials(),
        )
        assert result["payment_methods"][0]["id"] == "pm_1"
        params = session.request.call_args.kwargs["params"]
        assert params["customer"] == "cus_1"
        assert params["type"] == "card"

    def test_list_requires_customer(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("stripe.list_payment_methods", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "pm_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.get_payment_method",
            {"payment_method_id": "pm_1"},
            _credentials(),
        )
        assert result["payment_method"]["id"] == "pm_1"


# ---- setup intents ---------------------------------------------------------


class TestSetupIntents:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"data": [{"id": "seti_1"}], "has_more": False}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.list_setup_intents", {"customer": "cus_1"}, _credentials()
        )
        assert result["setup_intents"][0]["id"] == "seti_1"

    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"id": "seti_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.create_setup_intent",
            {
                "customer": "cus_1",
                "payment_method_types": ["card"],
                "usage": "off_session",
            },
            _credentials(),
        )
        assert result["setup_intent"]["id"] == "seti_1"
        data = session.request.call_args.kwargs["data"]
        assert data["customer"] == "cus_1"
        assert data["payment_method_types[0]"] == "card"
        assert data["usage"] == "off_session"

    def test_create_with_allowed_types(self):
        session = fake_session([FakeResponse(200, json_body={"id": "seti_1"})])
        _adapter_with(session).execute(
            "stripe.create_setup_intent",
            {
                "allowed_payment_method_types": ["card"],
                "excluded_payment_method_types": ["link"],
            },
            _credentials(),
        )
        data = session.request.call_args.kwargs["data"]
        assert data["allowed_payment_method_types[0]"] == "card"
        assert data["excluded_payment_method_types[0]"] == "link"
        assert "payment_method_types[0]" not in data


# ---- events ----------------------------------------------------------------


class TestEvents:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"data": [{"id": "evt_1"}], "has_more": False}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.list_events",
            {"type": "charge.succeeded", "created": {"gte": 1700000000}},
            _credentials(),
        )
        assert result["events"][0]["id"] == "evt_1"
        params = session.request.call_args.kwargs["params"]
        assert params["type"] == "charge.succeeded"
        assert params["created[gte]"] == "1700000000"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "evt_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "stripe.get_event", {"event_id": "evt_1"}, _credentials()
        )
        assert result["event"]["id"] == "evt_1"


# ---- unknown capability ----------------------------------------------------


class TestUnknown:
    def test_unknown(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("stripe.does_not_exist", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- path segments ---------------------------------------------------------


class TestPathSegments:
    def test_id_is_escaped(self):
        session = fake_session([FakeResponse(200, json_body={"id": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "stripe.get_charge", {"charge_id": "ch_1/../account?x=1"}, _credentials()
        )
        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/v1/charges/ch_1%2F..%2Faccount%3Fx%3D1"

    @pytest.mark.parametrize("bad", [".", ".."])
    def test_dot_segments_rejected(self, bad):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("stripe.get_charge", {"charge_id": bad}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- capability declarations -----------------------------------------------


def _walk_props(schema):
    for name, prop in (schema.get("properties") or {}).items():
        yield name, prop


class TestDeclarations:
    def test_ids_unique(self):
        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))

    def test_every_capability_has_a_handler(self):
        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in str(exc)

    def test_each_capability_in_exactly_one_scope(self):
        for cap in CAPABILITIES:
            owners = [
                o["scope"]
                for o in _SCOPE_OPTIONS
                if cap["capability_id"] in o["capabilities"]
            ]
            assert len(owners) == 1, cap["capability_id"]
        listed = {c for o in _SCOPE_OPTIONS for c in o["capabilities"]}
        assert listed == {c["capability_id"] for c in CAPABILITIES}

    def test_destructive_needs_read_write(self):
        read_only = next(o for o in _SCOPE_OPTIONS if o["scope"] == "read_only")
        for cap in CAPABILITIES:
            if cap.get("destructive"):
                assert cap["capability_id"] not in read_only["capabilities"]

    def test_enum_targets_exist(self):
        ids = {c["capability_id"] for c in CAPABILITIES}
        for cap in CAPABILITIES:
            for _, prop in _walk_props(cap["parameter_schema"]):
                if "x-enum-from" in prop:
                    assert prop["x-enum-from"] in ids, cap["capability_id"]

    def test_param_descriptions_are_short_ui_copy(self):
        for cap in CAPABILITIES:
            for name, prop in _walk_props(cap["parameter_schema"]):
                desc = prop.get("description")
                if desc is None:
                    continue
                assert len(desc) <= 100, (cap["capability_id"], name)
                assert "\u2014" not in desc and "\u2013" not in desc


# ---- table-driven checks for helper-backed capabilities --------------------


def _call(capability, params, body=None):
    session = fake_session([FakeResponse(200, json_body=body or {"id": "x"})])
    result = _adapter_with(session).execute(capability, params, _credentials())
    return result, session.request.call_args


def _assert_request(call, method, path, sent=None):
    assert call.args[0].upper() == method
    assert call.args[1] == f"{API_BASE}{path}"
    if sent:
        where = "data" if method == "POST" else "params"
        actual = call.kwargs.get(where) or {}
        for k, v in sent.items():
            assert actual[k] == v, k


PAYMENTS_CASES = [
    (
        "stripe.update_charge",
        {"charge_id": "ch_1", "description": "d", "metadata": {"a": "1"}},
        "POST",
        "/v1/charges/ch_1",
        {"description": "d", "metadata[a]": "1"},
        "charge",
    ),
    (
        "stripe.capture_charge",
        {"charge_id": "ch_1", "amount": 500},
        "POST",
        "/v1/charges/ch_1/capture",
        {"amount": "500"},
        "charge",
    ),
    (
        "stripe.update_payment_intent",
        {
            "payment_intent_id": "pi_1",
            "amount": 700,
            "allowed_payment_method_types": ["card"],
            "excluded_payment_method_types": ["klarna"],
        },
        "POST",
        "/v1/payment_intents/pi_1",
        {
            "amount": "700",
            "allowed_payment_method_types[0]": "card",
            "excluded_payment_method_types[0]": "klarna",
        },
        "payment_intent",
    ),
    (
        "stripe.capture_payment_intent",
        {"payment_intent_id": "pi_1", "amount_to_capture": 300},
        "POST",
        "/v1/payment_intents/pi_1/capture",
        {"amount_to_capture": "300"},
        "payment_intent",
    ),
    (
        "stripe.increment_payment_intent_authorization",
        {"payment_intent_id": "pi_1", "amount": 900},
        "POST",
        "/v1/payment_intents/pi_1/increment_authorization",
        {"amount": "900"},
        "payment_intent",
    ),
    (
        "stripe.apply_payment_intent_customer_balance",
        {"payment_intent_id": "pi_1", "amount": 100, "currency": "usd"},
        "POST",
        "/v1/payment_intents/pi_1/apply_customer_balance",
        {"amount": "100", "currency": "usd"},
        "payment_intent",
    ),
    (
        "stripe.verify_payment_intent_microdeposits",
        {"payment_intent_id": "pi_1", "amounts": [32, 45]},
        "POST",
        "/v1/payment_intents/pi_1/verify_microdeposits",
        {"amounts[0]": "32", "amounts[1]": "45"},
        "payment_intent",
    ),
    (
        "stripe.get_setup_intent",
        {"setup_intent_id": "seti_1"},
        "GET",
        "/v1/setup_intents/seti_1",
        None,
        "setup_intent",
    ),
    (
        "stripe.update_setup_intent",
        {
            "setup_intent_id": "seti_1",
            "payment_method": "pm_1",
            "allowed_payment_method_types": ["us_bank_account"],
        },
        "POST",
        "/v1/setup_intents/seti_1",
        {
            "payment_method": "pm_1",
            "allowed_payment_method_types[0]": "us_bank_account",
        },
        "setup_intent",
    ),
    (
        "stripe.confirm_setup_intent",
        {"setup_intent_id": "seti_1", "payment_method": "pm_1"},
        "POST",
        "/v1/setup_intents/seti_1/confirm",
        {"payment_method": "pm_1"},
        "setup_intent",
    ),
    (
        "stripe.cancel_setup_intent",
        {"setup_intent_id": "seti_1", "cancellation_reason": "abandoned"},
        "POST",
        "/v1/setup_intents/seti_1/cancel",
        {"cancellation_reason": "abandoned"},
        "setup_intent",
    ),
    (
        "stripe.verify_setup_intent_microdeposits",
        {"setup_intent_id": "seti_1", "descriptor_code": "SM11AA"},
        "POST",
        "/v1/setup_intents/seti_1/verify_microdeposits",
        {"descriptor_code": "SM11AA"},
        "setup_intent",
    ),
    (
        "stripe.attach_payment_method",
        {"payment_method_id": "pm_1", "customer": "cus_1"},
        "POST",
        "/v1/payment_methods/pm_1/attach",
        {"customer": "cus_1"},
        "payment_method",
    ),
    (
        "stripe.detach_payment_method",
        {"payment_method_id": "pm_1"},
        "POST",
        "/v1/payment_methods/pm_1/detach",
        None,
        "payment_method",
    ),
    (
        "stripe.update_payment_method",
        {"payment_method_id": "pm_1", "card": {"exp_month": 4, "exp_year": 2030}},
        "POST",
        "/v1/payment_methods/pm_1",
        {"card[exp_month]": "4", "card[exp_year]": "2030"},
        "payment_method",
    ),
    (
        "stripe.get_customer_payment_method",
        {"customer_id": "cus_1", "payment_method_id": "pm_1"},
        "GET",
        "/v1/customers/cus_1/payment_methods/pm_1",
        None,
        "payment_method",
    ),
    (
        "stripe.update_refund",
        {"refund_id": "re_1", "metadata": {"k": "v"}},
        "POST",
        "/v1/refunds/re_1",
        {"metadata[k]": "v"},
        "refund",
    ),
    (
        "stripe.cancel_refund",
        {"refund_id": "re_1"},
        "POST",
        "/v1/refunds/re_1/cancel",
        None,
        "refund",
    ),
    (
        "stripe.get_mandate",
        {"mandate_id": "mandate_1"},
        "GET",
        "/v1/mandates/mandate_1",
        None,
        "mandate",
    ),
    (
        "stripe.get_confirmation_token",
        {"confirmation_token_id": "ctoken_1"},
        "GET",
        "/v1/confirmation_tokens/ctoken_1",
        None,
        "confirmation_token",
    ),
    (
        "stripe.get_payment_method_domain",
        {"payment_method_domain_id": "pmd_1"},
        "GET",
        "/v1/payment_method_domains/pmd_1",
        None,
        "payment_method_domain",
    ),
    (
        "stripe.create_payment_method_domain",
        {"domain_name": "shop.example.com", "enabled": True},
        "POST",
        "/v1/payment_method_domains",
        {"domain_name": "shop.example.com", "enabled": "true"},
        "payment_method_domain",
    ),
    (
        "stripe.update_payment_method_domain",
        {"payment_method_domain_id": "pmd_1", "enabled": False},
        "POST",
        "/v1/payment_method_domains/pmd_1",
        {"enabled": "false"},
        "payment_method_domain",
    ),
    (
        "stripe.validate_payment_method_domain",
        {"payment_method_domain_id": "pmd_1"},
        "POST",
        "/v1/payment_method_domains/pmd_1/validate",
        None,
        "payment_method_domain",
    ),
]


LIST_CASES = [
    (
        "stripe.list_setup_attempts",
        {"setup_intent": "seti_1", "created": {"gte": 1}},
        "/v1/setup_attempts",
        {"setup_intent": "seti_1", "created[gte]": "1"},
        "setup_attempts",
    ),
    (
        "stripe.list_payment_method_domains",
        {"enabled": True, "domain_name": "a.com"},
        "/v1/payment_method_domains",
        {"enabled": "true", "domain_name": "a.com"},
        "payment_method_domains",
    ),
]


SEARCH_CASES = [
    ("stripe.search_charges", "/v1/charges/search", "charges"),
    ("stripe.search_payment_intents", "/v1/payment_intents/search", "payment_intents"),
]


class TestHelperBackedCapabilities:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        PAYMENTS_CASES,
        ids=[c[0] for c in PAYMENTS_CASES],
    )
    def test_payments(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key", LIST_CASES, ids=[c[0] for c in LIST_CASES]
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": True}
        result, call = _call(capability, {**params, "limit": 3}, body)
        _assert_request(call, "GET", path, {**sent, "limit": "3"})
        assert result[key][0]["id"] == "obj_1"
        assert result["has_more"] is True

    @pytest.mark.parametrize(
        "capability,path,key", SEARCH_CASES, ids=[c[0] for c in SEARCH_CASES]
    )
    def test_search(self, capability, path, key):
        body = {"data": [{"id": "obj_1"}], "has_more": True, "next_page": "pg_2"}
        result, call = _call(
            capability, {"query": "status:'succeeded'", "page": "pg_1"}, body
        )
        _assert_request(
            call, "GET", path, {"query": "status:'succeeded'", "page": "pg_1"}
        )
        assert result[key][0]["id"] == "obj_1"
        assert result["next_page"] == "pg_2"

    @pytest.mark.parametrize("capability", [c[0] for c in SEARCH_CASES])
    def test_search_requires_query(self, capability):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, {}, _credentials())
        assert exc.value.code == BAD_REQUEST


IDEMPOTENT_CAPABILITIES = {
    "stripe.capture_charge": {"charge_id": "ch_1"},
    "stripe.capture_payment_intent": {"payment_intent_id": "pi_1"},
    "stripe.increment_payment_intent_authorization": {
        "payment_intent_id": "pi_1",
        "amount": 900,
    },
    "stripe.apply_payment_intent_customer_balance": {"payment_intent_id": "pi_1"},
}


class TestNewMoneyMoverIdempotency:
    @pytest.mark.parametrize("capability", sorted(IDEMPOTENT_CAPABILITIES))
    def test_key_generated_when_omitted(self, capability):
        _, call = _call(capability, IDEMPOTENT_CAPABILITIES[capability])
        assert uuid.UUID(call.kwargs["headers"]["Idempotency-Key"]).version == 4

    @pytest.mark.parametrize("capability", sorted(IDEMPOTENT_CAPABILITIES))
    def test_caller_key_passed_through(self, capability):
        params = {**IDEMPOTENT_CAPABILITIES[capability], "idempotency_key": "k-1"}
        _, call = _call(capability, params)
        assert call.kwargs["headers"]["Idempotency-Key"] == "k-1"

    @pytest.mark.parametrize("capability", sorted(IDEMPOTENT_CAPABILITIES))
    def test_schema_requires_key(self, capability):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability)
        assert "idempotency_key" in cap["parameter_schema"]["required"]
        assert cap.get("destructive") is True

    def test_rejects_oversized_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "stripe.capture_charge",
                {"charge_id": "ch_1", "idempotency_key": "x" * 256},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


CORE_MONEY_MOVERS = {
    "stripe.create_payment_intent": {"amount": 1000, "currency": "usd"},
    "stripe.confirm_payment_intent": {"payment_intent_id": "pi_1"},
    "stripe.create_refund": {"charge": "ch_1"},
    "stripe.create_payout": {"amount": 500, "currency": "usd"},
    "stripe.create_transfer": {
        "amount": 500,
        "currency": "usd",
        "destination": "acct_1",
    },
}


class TestCoreMoneyMoverIdempotency:
    @pytest.mark.parametrize("capability", sorted(CORE_MONEY_MOVERS))
    def test_retry_reuses_generated_key(self, capability):
        session = fake_session(
            [FakeResponse(503, json_body={}), FakeResponse(200, json_body={"id": "x"})]
        )
        _adapter_with(session).execute(
            capability, CORE_MONEY_MOVERS[capability], _credentials()
        )
        keys = [
            c.kwargs["headers"]["Idempotency-Key"]
            for c in session.request.call_args_list
        ]
        assert len(keys) == 2
        assert uuid.UUID(keys[0]).version == 4
        assert keys[0] == keys[1]

    @pytest.mark.parametrize("capability", sorted(CORE_MONEY_MOVERS))
    def test_caller_key_passed_through(self, capability):
        params = {**CORE_MONEY_MOVERS[capability], "idempotency_key": "k-1"}
        _, call = _call(capability, params)
        assert call.kwargs["headers"]["Idempotency-Key"] == "k-1"


class TestPaymentsErrors:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("stripe.update_charge", {"charge_id": "ch_1"}),
            ("stripe.update_payment_intent", {"payment_intent_id": "pi_1"}),
            ("stripe.update_payment_method", {"payment_method_id": "pm_1"}),
            ("stripe.verify_setup_intent_microdeposits", {"setup_intent_id": "s"}),
            ("stripe.attach_payment_method", {"payment_method_id": "pm_1"}),
            ("stripe.list_setup_attempts", {}),
        ],
    )
    def test_missing_fields(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_upstream_404_maps_to_not_found(self):
        session = fake_session(
            [FakeResponse(404, json_body={"error": {"message": "No such"}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "stripe.get_setup_intent", {"setup_intent_id": "seti_x"}, _credentials()
            )
        assert exc.value.code == NOT_FOUND


CUSTOMER_CASES = [
    (
        "stripe.delete_customer",
        {"customer_id": "cus_1"},
        "DELETE",
        "/v1/customers/cus_1",
        None,
        "customer",
    ),
    (
        "stripe.delete_customer_discount",
        {"customer_id": "cus_1"},
        "DELETE",
        "/v1/customers/cus_1/discount",
        None,
        "discount",
    ),
    (
        "stripe.get_customer_balance_transaction",
        {"customer_id": "cus_1", "transaction_id": "cbtxn_1"},
        "GET",
        "/v1/customers/cus_1/balance_transactions/cbtxn_1",
        None,
        "balance_transaction",
    ),
    (
        "stripe.create_customer_balance_transaction",
        {
            "customer_id": "cus_1",
            "amount": -500,
            "currency": "usd",
            "description": "goodwill",
        },
        "POST",
        "/v1/customers/cus_1/balance_transactions",
        {"amount": "-500", "currency": "usd", "description": "goodwill"},
        "balance_transaction",
    ),
    (
        "stripe.update_customer_balance_transaction",
        {"customer_id": "cus_1", "transaction_id": "cbtxn_1", "description": "x"},
        "POST",
        "/v1/customers/cus_1/balance_transactions/cbtxn_1",
        {"description": "x"},
        "balance_transaction",
    ),
    (
        "stripe.get_customer_cash_balance",
        {"customer_id": "cus_1"},
        "GET",
        "/v1/customers/cus_1/cash_balance",
        None,
        "cash_balance",
    ),
    (
        "stripe.update_customer_cash_balance",
        {"customer_id": "cus_1", "settings": {"reconciliation_mode": "manual"}},
        "POST",
        "/v1/customers/cus_1/cash_balance",
        {"settings[reconciliation_mode]": "manual"},
        "cash_balance",
    ),
    (
        "stripe.get_customer_cash_balance_transaction",
        {"customer_id": "cus_1", "transaction_id": "ccsbtxn_1"},
        "GET",
        "/v1/customers/cus_1/cash_balance_transactions/ccsbtxn_1",
        None,
        "cash_balance_transaction",
    ),
    (
        "stripe.create_customer_funding_instructions",
        {
            "customer_id": "cus_1",
            "bank_transfer": {"type": "us_bank_transfer"},
            "currency": "usd",
            "funding_type": "bank_transfer",
        },
        "POST",
        "/v1/customers/cus_1/funding_instructions",
        {"bank_transfer[type]": "us_bank_transfer", "funding_type": "bank_transfer"},
        "funding_instructions",
    ),
    (
        "stripe.get_customer_tax_id",
        {"customer_id": "cus_1", "tax_id": "txi_1"},
        "GET",
        "/v1/customers/cus_1/tax_ids/txi_1",
        None,
        "tax_id",
    ),
    (
        "stripe.create_customer_tax_id",
        {"customer_id": "cus_1", "type": "eu_vat", "value": "DE123456789"},
        "POST",
        "/v1/customers/cus_1/tax_ids",
        {"type": "eu_vat", "value": "DE123456789"},
        "tax_id",
    ),
    (
        "stripe.delete_customer_tax_id",
        {"customer_id": "cus_1", "tax_id": "txi_1"},
        "DELETE",
        "/v1/customers/cus_1/tax_ids/txi_1",
        None,
        "tax_id",
    ),
]

CUSTOMER_LISTS = [
    (
        "stripe.list_customer_balance_transactions",
        {"customer_id": "cus_1", "invoice": "in_1"},
        "/v1/customers/cus_1/balance_transactions",
        {"invoice": "in_1"},
        "balance_transactions",
    ),
    (
        "stripe.list_customer_cash_balance_transactions",
        {"customer_id": "cus_1"},
        "/v1/customers/cus_1/cash_balance_transactions",
        {},
        "cash_balance_transactions",
    ),
    (
        "stripe.list_customer_tax_ids",
        {"customer_id": "cus_1", "starting_after": "txi_0"},
        "/v1/customers/cus_1/tax_ids",
        {"starting_after": "txi_0"},
        "tax_ids",
    ),
]


class TestCustomerExtras:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        CUSTOMER_CASES,
        ids=[c[0] for c in CUSTOMER_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key",
        CUSTOMER_LISTS,
        ids=[c[0] for c in CUSTOMER_LISTS],
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": False}
        result, call = _call(capability, params, body)
        _assert_request(call, "GET", path, sent)
        assert result[key][0]["id"] == "obj_1"

    def test_search(self):
        body = {"data": [{"id": "cus_1"}], "has_more": False, "next_page": None}
        result, call = _call(
            "stripe.search_customers", {"query": "email:'a@b.c'"}, body
        )
        _assert_request(call, "GET", "/v1/customers/search", {"query": "email:'a@b.c'"})
        assert result["customers"][0]["id"] == "cus_1"

    def test_balance_credit_is_idempotent(self):
        _, call = _call(
            "stripe.create_customer_balance_transaction",
            {"customer_id": "cus_1", "amount": -1, "currency": "usd"},
        )
        assert uuid.UUID(call.kwargs["headers"]["Idempotency-Key"]).version == 4

    def test_update_balance_transaction_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "stripe.update_customer_balance_transaction",
                {"customer_id": "cus_1", "transaction_id": "cbtxn_1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


SUBSCRIPTION_CASES = [
    (
        "stripe.create_subscription",
        {
            "customer": "cus_1",
            "items": [{"price": "price_1", "quantity": 2}],
            "trial_period_days": 7,
        },
        "POST",
        "/v1/subscriptions",
        {
            "customer": "cus_1",
            "items[0][price]": "price_1",
            "items[0][quantity]": "2",
            "trial_period_days": "7",
        },
        "subscription",
    ),
    (
        "stripe.update_subscription",
        {"subscription_id": "sub_1", "cancel_at_period_end": True},
        "POST",
        "/v1/subscriptions/sub_1",
        {"cancel_at_period_end": "true"},
        "subscription",
    ),
    (
        "stripe.resume_subscription",
        {"subscription_id": "sub_1", "billing_cycle_anchor": "now"},
        "POST",
        "/v1/subscriptions/sub_1/resume",
        {"billing_cycle_anchor": "now"},
        "subscription",
    ),
    (
        "stripe.delete_subscription_discount",
        {"subscription_id": "sub_1"},
        "DELETE",
        "/v1/subscriptions/sub_1/discount",
        None,
        "discount",
    ),
    (
        "stripe.get_subscription_item",
        {"subscription_item_id": "si_1"},
        "GET",
        "/v1/subscription_items/si_1",
        None,
        "subscription_item",
    ),
    (
        "stripe.create_subscription_item",
        {"subscription": "sub_1", "price": "price_1", "quantity": 1},
        "POST",
        "/v1/subscription_items",
        {"subscription": "sub_1", "price": "price_1", "quantity": "1"},
        "subscription_item",
    ),
    (
        "stripe.update_subscription_item",
        {"subscription_item_id": "si_1", "quantity": 5},
        "POST",
        "/v1/subscription_items/si_1",
        {"quantity": "5"},
        "subscription_item",
    ),
    (
        "stripe.delete_subscription_item",
        {"subscription_item_id": "si_1", "clear_usage": True},
        "DELETE",
        "/v1/subscription_items/si_1",
        {"clear_usage": "true"},
        "subscription_item",
    ),
    (
        "stripe.get_subscription_schedule",
        {"schedule_id": "sub_sched_1"},
        "GET",
        "/v1/subscription_schedules/sub_sched_1",
        None,
        "subscription_schedule",
    ),
    (
        "stripe.create_subscription_schedule",
        {"from_subscription": "sub_1"},
        "POST",
        "/v1/subscription_schedules",
        {"from_subscription": "sub_1"},
        "subscription_schedule",
    ),
    (
        "stripe.update_subscription_schedule",
        {"schedule_id": "sub_sched_1", "end_behavior": "cancel"},
        "POST",
        "/v1/subscription_schedules/sub_sched_1",
        {"end_behavior": "cancel"},
        "subscription_schedule",
    ),
    (
        "stripe.cancel_subscription_schedule",
        {"schedule_id": "sub_sched_1", "prorate": False},
        "POST",
        "/v1/subscription_schedules/sub_sched_1/cancel",
        {"prorate": "false"},
        "subscription_schedule",
    ),
    (
        "stripe.release_subscription_schedule",
        {"schedule_id": "sub_sched_1"},
        "POST",
        "/v1/subscription_schedules/sub_sched_1/release",
        None,
        "subscription_schedule",
    ),
]


class TestSubscriptionExtras:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        SUBSCRIPTION_CASES,
        ids=[c[0] for c in SUBSCRIPTION_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    def test_list_items(self):
        body = {"data": [{"id": "si_1"}], "has_more": False}
        result, call = _call(
            "stripe.list_subscription_items", {"subscription": "sub_1"}, body
        )
        _assert_request(
            call, "GET", "/v1/subscription_items", {"subscription": "sub_1"}
        )
        assert result["subscription_items"][0]["id"] == "si_1"

    def test_list_schedules(self):
        body = {"data": [{"id": "sub_sched_1"}], "has_more": False}
        result, call = _call(
            "stripe.list_subscription_schedules",
            {"customer": "cus_1", "scheduled": True},
            body,
        )
        _assert_request(
            call,
            "GET",
            "/v1/subscription_schedules",
            {"customer": "cus_1", "scheduled": "true"},
        )
        assert result["subscription_schedules"][0]["id"] == "sub_sched_1"

    def test_search(self):
        body = {"data": [], "has_more": False, "next_page": None}
        _, call = _call(
            "stripe.search_subscriptions", {"query": "status:'active'"}, body
        )
        _assert_request(
            call, "GET", "/v1/subscriptions/search", {"query": "status:'active'"}
        )

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("stripe.create_subscription", {"customer": "cus_1"}),
            ("stripe.update_subscription", {"subscription_id": "sub_1"}),
            ("stripe.create_subscription_schedule", {}),
            ("stripe.list_subscription_items", {}),
        ],
    )
    def test_missing_fields(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "stripe.create_subscription",
                {"customer": "cus_1", "items": [{"price": "p"}]},
            ),
            ("stripe.resume_subscription", {"subscription_id": "sub_1"}),
            ("stripe.create_subscription_schedule", {"customer": "cus_1"}),
        ],
    )
    def test_charging_calls_send_idempotency_key(self, capability, params):
        _, call = _call(capability, params)
        assert uuid.UUID(call.kwargs["headers"]["Idempotency-Key"]).version == 4

    def test_update_takes_trial_from_plan_not_trial_days(self):
        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "stripe.update_subscription"
        )
        assert "trial_period_days" not in cap["parameter_schema"]["properties"]
        _, call = _call(
            "stripe.update_subscription",
            {
                "subscription_id": "sub_1",
                "trial_from_plan": True,
                "trial_period_days": 3,
            },
        )
        assert call.kwargs["data"]["trial_from_plan"] == "true"
        assert "trial_period_days" not in call.kwargs["data"]


INVOICING_CASES = [
    (
        "stripe.update_invoice",
        {"invoice_id": "in_1", "footer": "Thanks"},
        "POST",
        "/v1/invoices/in_1",
        {"footer": "Thanks"},
        "invoice",
    ),
    (
        "stripe.delete_invoice",
        {"invoice_id": "in_1"},
        "DELETE",
        "/v1/invoices/in_1",
        None,
        "invoice",
    ),
    (
        "stripe.pay_invoice",
        {"invoice_id": "in_1", "paid_out_of_band": True},
        "POST",
        "/v1/invoices/in_1/pay",
        {"paid_out_of_band": "true"},
        "invoice",
    ),
    (
        "stripe.send_invoice",
        {"invoice_id": "in_1"},
        "POST",
        "/v1/invoices/in_1/send",
        None,
        "invoice",
    ),
    (
        "stripe.void_invoice",
        {"invoice_id": "in_1"},
        "POST",
        "/v1/invoices/in_1/void",
        None,
        "invoice",
    ),
    (
        "stripe.mark_invoice_uncollectible",
        {"invoice_id": "in_1"},
        "POST",
        "/v1/invoices/in_1/mark_uncollectible",
        None,
        "invoice",
    ),
    (
        "stripe.create_invoice_preview",
        {
            "subscription": "sub_1",
            "subscription_details": {"items": [{"id": "si_1", "quantity": 3}]},
        },
        "POST",
        "/v1/invoices/create_preview",
        {"subscription": "sub_1", "subscription_details[items][0][quantity]": "3"},
        "invoice",
    ),
    (
        "stripe.add_invoice_lines",
        {"invoice_id": "in_1", "lines": [{"invoice_item": "ii_1"}]},
        "POST",
        "/v1/invoices/in_1/add_lines",
        {"lines[0][invoice_item]": "ii_1"},
        "invoice",
    ),
    (
        "stripe.update_invoice_lines",
        {"invoice_id": "in_1", "lines": [{"id": "il_1", "description": "x"}]},
        "POST",
        "/v1/invoices/in_1/update_lines",
        {"lines[0][id]": "il_1"},
        "invoice",
    ),
    (
        "stripe.remove_invoice_lines",
        {"invoice_id": "in_1", "lines": [{"id": "il_1", "behavior": "delete"}]},
        "POST",
        "/v1/invoices/in_1/remove_lines",
        {"lines[0][behavior]": "delete"},
        "invoice",
    ),
    (
        "stripe.get_invoice_payment",
        {"invoice_payment_id": "inpay_1"},
        "GET",
        "/v1/invoice_payments/inpay_1",
        None,
        "invoice_payment",
    ),
    (
        "stripe.get_invoice_item",
        {"invoice_item_id": "ii_1"},
        "GET",
        "/v1/invoiceitems/ii_1",
        None,
        "invoice_item",
    ),
    (
        "stripe.create_invoice_item",
        {"customer": "cus_1", "pricing": {"price": "price_1"}, "quantity": 2},
        "POST",
        "/v1/invoiceitems",
        {"customer": "cus_1", "pricing[price]": "price_1", "quantity": "2"},
        "invoice_item",
    ),
    (
        "stripe.update_invoice_item",
        {"invoice_item_id": "ii_1", "description": "d"},
        "POST",
        "/v1/invoiceitems/ii_1",
        {"description": "d"},
        "invoice_item",
    ),
    (
        "stripe.delete_invoice_item",
        {"invoice_item_id": "ii_1"},
        "DELETE",
        "/v1/invoiceitems/ii_1",
        None,
        "invoice_item",
    ),
    (
        "stripe.get_credit_note",
        {"credit_note_id": "cn_1"},
        "GET",
        "/v1/credit_notes/cn_1",
        None,
        "credit_note",
    ),
    (
        "stripe.preview_credit_note",
        {
            "invoice": "in_1",
            "lines": [
                {
                    "type": "invoice_line_item",
                    "invoice_line_item": "il_1",
                    "quantity": 1,
                }
            ],
        },
        "GET",
        "/v1/credit_notes/preview",
        {"invoice": "in_1", "lines[0][invoice_line_item]": "il_1"},
        "credit_note",
    ),
    (
        "stripe.create_credit_note",
        {"invoice": "in_1", "refund_amount": 500, "reason": "order_change"},
        "POST",
        "/v1/credit_notes",
        {"invoice": "in_1", "refund_amount": "500", "reason": "order_change"},
        "credit_note",
    ),
    (
        "stripe.update_credit_note",
        {"credit_note_id": "cn_1", "memo": "m"},
        "POST",
        "/v1/credit_notes/cn_1",
        {"memo": "m"},
        "credit_note",
    ),
    (
        "stripe.void_credit_note",
        {"credit_note_id": "cn_1"},
        "POST",
        "/v1/credit_notes/cn_1/void",
        None,
        "credit_note",
    ),
    ("stripe.get_quote", {"quote_id": "qt_1"}, "GET", "/v1/quotes/qt_1", None, "quote"),
    (
        "stripe.create_quote",
        {"customer": "cus_1", "line_items": [{"price": "price_1", "quantity": 1}]},
        "POST",
        "/v1/quotes",
        {"customer": "cus_1", "line_items[0][price]": "price_1"},
        "quote",
    ),
    (
        "stripe.update_quote",
        {"quote_id": "qt_1", "header": "h"},
        "POST",
        "/v1/quotes/qt_1",
        {"header": "h"},
        "quote",
    ),
    (
        "stripe.finalize_quote",
        {"quote_id": "qt_1", "expires_at": 1900000000},
        "POST",
        "/v1/quotes/qt_1/finalize",
        {"expires_at": "1900000000"},
        "quote",
    ),
    (
        "stripe.accept_quote",
        {"quote_id": "qt_1"},
        "POST",
        "/v1/quotes/qt_1/accept",
        None,
        "quote",
    ),
    (
        "stripe.cancel_quote",
        {"quote_id": "qt_1"},
        "POST",
        "/v1/quotes/qt_1/cancel",
        None,
        "quote",
    ),
]

INVOICING_LISTS = [
    (
        "stripe.list_invoice_lines",
        {"invoice_id": "in_1"},
        "/v1/invoices/in_1/lines",
        {},
        "lines",
    ),
    (
        "stripe.list_invoice_payments",
        {"invoice": "in_1", "status": "paid"},
        "/v1/invoice_payments",
        {"invoice": "in_1", "status": "paid"},
        "invoice_payments",
    ),
    (
        "stripe.list_credit_notes",
        {"customer": "cus_1"},
        "/v1/credit_notes",
        {"customer": "cus_1"},
        "credit_notes",
    ),
    (
        "stripe.list_credit_note_lines",
        {"credit_note_id": "cn_1"},
        "/v1/credit_notes/cn_1/lines",
        {},
        "lines",
    ),
    (
        "stripe.list_credit_note_preview_lines",
        {"invoice": "in_1", "lines": [{"type": "invoice_line_item", "quantity": 1}]},
        "/v1/credit_notes/preview/lines",
        {
            "invoice": "in_1",
            "lines[0][type]": "invoice_line_item",
            "lines[0][quantity]": "1",
        },
        "lines",
    ),
    (
        "stripe.list_quotes",
        {"status": "open"},
        "/v1/quotes",
        {"status": "open"},
        "quotes",
    ),
    (
        "stripe.list_quote_line_items",
        {"quote_id": "qt_1"},
        "/v1/quotes/qt_1/line_items",
        {},
        "line_items",
    ),
    (
        "stripe.list_quote_upfront_line_items",
        {"quote_id": "qt_1"},
        "/v1/quotes/qt_1/computed_upfront_line_items",
        {},
        "line_items",
    ),
]


class TestInvoicing:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        INVOICING_CASES,
        ids=[c[0] for c in INVOICING_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key",
        INVOICING_LISTS,
        ids=[c[0] for c in INVOICING_LISTS],
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": False}
        result, call = _call(capability, params, body)
        _assert_request(call, "GET", path, sent)
        assert result[key][0]["id"] == "obj_1"

    def test_search(self):
        body = {"data": [{"id": "in_1"}], "has_more": False, "next_page": None}
        result, call = _call("stripe.search_invoices", {"query": "status:'open'"}, body)
        _assert_request(call, "GET", "/v1/invoices/search", {"query": "status:'open'"})
        assert result["invoices"][0]["id"] == "in_1"

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("stripe.pay_invoice", {"invoice_id": "in_1"}),
            ("stripe.create_credit_note", {"invoice": "in_1"}),
            ("stripe.accept_quote", {"quote_id": "qt_1"}),
        ],
    )
    def test_money_movers_send_idempotency_key(self, capability, params):
        _, call = _call(capability, params)
        assert uuid.UUID(call.kwargs["headers"]["Idempotency-Key"]).version == 4

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("stripe.create_invoice_preview", {}),
            ("stripe.preview_credit_note", {}),
            ("stripe.list_credit_note_preview_lines", {}),
            ("stripe.add_invoice_lines", {"invoice_id": "in_1"}),
            ("stripe.create_invoice_item", {}),
            ("stripe.update_quote", {"quote_id": "qt_1"}),
        ],
    )
    def test_missing_fields(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST


CATALOG_CASES = [
    (
        "stripe.create_product",
        {"name": "Pro", "default_price_data": {"currency": "usd", "unit_amount": 900}},
        "POST",
        "/v1/products",
        {"name": "Pro", "default_price_data[unit_amount]": "900"},
        "product",
    ),
    (
        "stripe.update_product",
        {"product_id": "prod_1", "active": False},
        "POST",
        "/v1/products/prod_1",
        {"active": "false"},
        "product",
    ),
    (
        "stripe.delete_product",
        {"product_id": "prod_1"},
        "DELETE",
        "/v1/products/prod_1",
        None,
        "product",
    ),
    (
        "stripe.get_product_feature",
        {"product_id": "prod_1", "product_feature_id": "prodft_1"},
        "GET",
        "/v1/products/prod_1/features/prodft_1",
        None,
        "product_feature",
    ),
    (
        "stripe.create_product_feature",
        {"product_id": "prod_1", "entitlement_feature": "feat_1"},
        "POST",
        "/v1/products/prod_1/features",
        {"entitlement_feature": "feat_1"},
        "product_feature",
    ),
    (
        "stripe.delete_product_feature",
        {"product_id": "prod_1", "product_feature_id": "prodft_1"},
        "DELETE",
        "/v1/products/prod_1/features/prodft_1",
        None,
        "product_feature",
    ),
    (
        "stripe.create_price",
        {
            "currency": "usd",
            "product": "prod_1",
            "unit_amount": 1200,
            "recurring": {"interval": "month"},
        },
        "POST",
        "/v1/prices",
        {
            "currency": "usd",
            "product": "prod_1",
            "unit_amount": "1200",
            "recurring[interval]": "month",
        },
        "price",
    ),
    (
        "stripe.update_price",
        {"price_id": "price_1", "lookup_key": "pro_monthly"},
        "POST",
        "/v1/prices/price_1",
        {"lookup_key": "pro_monthly"},
        "price",
    ),
    (
        "stripe.get_coupon",
        {"coupon_id": "SUMMER"},
        "GET",
        "/v1/coupons/SUMMER",
        None,
        "coupon",
    ),
    (
        "stripe.create_coupon",
        {"percent_off": 25, "duration": "once"},
        "POST",
        "/v1/coupons",
        {"percent_off": "25", "duration": "once"},
        "coupon",
    ),
    (
        "stripe.update_coupon",
        {"coupon_id": "SUMMER", "name": "Summer"},
        "POST",
        "/v1/coupons/SUMMER",
        {"name": "Summer"},
        "coupon",
    ),
    (
        "stripe.delete_coupon",
        {"coupon_id": "SUMMER"},
        "DELETE",
        "/v1/coupons/SUMMER",
        None,
        "coupon",
    ),
    (
        "stripe.get_promotion_code",
        {"promotion_code_id": "promo_1"},
        "GET",
        "/v1/promotion_codes/promo_1",
        None,
        "promotion_code",
    ),
    (
        "stripe.create_promotion_code",
        {"coupon": "SUMMER", "code": "SUMMER25", "max_redemptions": 10},
        "POST",
        "/v1/promotion_codes",
        {
            "promotion[type]": "coupon",
            "promotion[coupon]": "SUMMER",
            "code": "SUMMER25",
            "max_redemptions": "10",
        },
        "promotion_code",
    ),
    (
        "stripe.update_promotion_code",
        {"promotion_code_id": "promo_1", "active": False},
        "POST",
        "/v1/promotion_codes/promo_1",
        {"active": "false"},
        "promotion_code",
    ),
    (
        "stripe.get_tax_rate",
        {"tax_rate_id": "txr_1"},
        "GET",
        "/v1/tax_rates/txr_1",
        None,
        "tax_rate",
    ),
    (
        "stripe.create_tax_rate",
        {"display_name": "VAT", "inclusive": False, "percentage": 19, "country": "DE"},
        "POST",
        "/v1/tax_rates",
        {
            "display_name": "VAT",
            "inclusive": "false",
            "percentage": "19",
            "country": "DE",
        },
        "tax_rate",
    ),
    (
        "stripe.update_tax_rate",
        {"tax_rate_id": "txr_1", "active": False},
        "POST",
        "/v1/tax_rates/txr_1",
        {"active": "false"},
        "tax_rate",
    ),
    (
        "stripe.get_tax_code",
        {"tax_code_id": "txcd_10000000"},
        "GET",
        "/v1/tax_codes/txcd_10000000",
        None,
        "tax_code",
    ),
    (
        "stripe.get_shipping_rate",
        {"shipping_rate_id": "shr_1"},
        "GET",
        "/v1/shipping_rates/shr_1",
        None,
        "shipping_rate",
    ),
    (
        "stripe.create_shipping_rate",
        {
            "display_name": "Ground",
            "type": "fixed_amount",
            "fixed_amount": {"amount": 500, "currency": "usd"},
        },
        "POST",
        "/v1/shipping_rates",
        {"display_name": "Ground", "fixed_amount[amount]": "500"},
        "shipping_rate",
    ),
    (
        "stripe.update_shipping_rate",
        {"shipping_rate_id": "shr_1", "active": False},
        "POST",
        "/v1/shipping_rates/shr_1",
        {"active": "false"},
        "shipping_rate",
    ),
]

CATALOG_LISTS = [
    (
        "stripe.list_product_features",
        {"product_id": "prod_1"},
        "/v1/products/prod_1/features",
        {},
        "product_features",
    ),
    (
        "stripe.list_coupons",
        {"created": {"gt": 5}},
        "/v1/coupons",
        {"created[gt]": "5"},
        "coupons",
    ),
    (
        "stripe.list_promotion_codes",
        {"coupon": "SUMMER", "active": True},
        "/v1/promotion_codes",
        {"coupon": "SUMMER", "active": "true"},
        "promotion_codes",
    ),
    (
        "stripe.list_tax_rates",
        {"inclusive": False},
        "/v1/tax_rates",
        {"inclusive": "false"},
        "tax_rates",
    ),
    ("stripe.list_tax_codes", {}, "/v1/tax_codes", {}, "tax_codes"),
    (
        "stripe.list_shipping_rates",
        {"currency": "usd"},
        "/v1/shipping_rates",
        {"currency": "usd"},
        "shipping_rates",
    ),
]


class TestCatalog:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        CATALOG_CASES,
        ids=[c[0] for c in CATALOG_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key",
        CATALOG_LISTS,
        ids=[c[0] for c in CATALOG_LISTS],
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": False}
        result, call = _call(capability, params, body)
        _assert_request(call, "GET", path, sent)
        assert result[key][0]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,path,key",
        [
            ("stripe.search_products", "/v1/products/search", "products"),
            ("stripe.search_prices", "/v1/prices/search", "prices"),
        ],
    )
    def test_search(self, capability, path, key):
        body = {"data": [{"id": "obj_1"}], "has_more": False, "next_page": None}
        result, call = _call(capability, {"query": "active:'true'"}, body)
        _assert_request(call, "GET", path, {"query": "active:'true'"})
        assert result[key][0]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("stripe.create_product", {}),
            ("stripe.create_price", {"currency": "usd"}),
            ("stripe.create_coupon", {"duration": "once"}),
            ("stripe.create_promotion_code", {"code": "X"}),
            ("stripe.create_tax_rate", {"display_name": "VAT"}),
            ("stripe.update_price", {"price_id": "price_1"}),
        ],
    )
    def test_missing_fields(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_custom_coupon_id_with_slash_is_escaped(self):
        _, call = _call("stripe.get_coupon", {"coupon_id": "a/b"})
        assert call.args[1] == f"{API_BASE}/v1/coupons/a%2Fb"


CHECKOUT_CASES = [
    (
        "stripe.get_checkout_session",
        {"checkout_session_id": "cs_1"},
        "GET",
        "/v1/checkout/sessions/cs_1",
        None,
        "checkout_session",
    ),
    (
        "stripe.update_checkout_session",
        {"checkout_session_id": "cs_1", "metadata": {"o": "1"}},
        "POST",
        "/v1/checkout/sessions/cs_1",
        {"metadata[o]": "1"},
        "checkout_session",
    ),
    (
        "stripe.expire_checkout_session",
        {"checkout_session_id": "cs_1"},
        "POST",
        "/v1/checkout/sessions/cs_1/expire",
        None,
        "checkout_session",
    ),
    (
        "stripe.get_payment_link",
        {"payment_link_id": "plink_1"},
        "GET",
        "/v1/payment_links/plink_1",
        None,
        "payment_link",
    ),
    (
        "stripe.create_payment_link",
        {
            "line_items": [{"price": "price_1", "quantity": 1}],
            "allow_promotion_codes": True,
        },
        "POST",
        "/v1/payment_links",
        {"line_items[0][price]": "price_1", "allow_promotion_codes": "true"},
        "payment_link",
    ),
    (
        "stripe.update_payment_link",
        {"payment_link_id": "plink_1", "active": False},
        "POST",
        "/v1/payment_links/plink_1",
        {"active": "false"},
        "payment_link",
    ),
    (
        "stripe.create_billing_portal_session",
        {"customer": "cus_1", "return_url": "https://example.com/account"},
        "POST",
        "/v1/billing_portal/sessions",
        {"customer": "cus_1", "return_url": "https://example.com/account"},
        "billing_portal_session",
    ),
    (
        "stripe.get_billing_portal_configuration",
        {"configuration_id": "bpc_1"},
        "GET",
        "/v1/billing_portal/configurations/bpc_1",
        None,
        "configuration",
    ),
    (
        "stripe.create_billing_portal_configuration",
        {"features": {"invoice_history": {"enabled": True}}},
        "POST",
        "/v1/billing_portal/configurations",
        {"features[invoice_history][enabled]": "true"},
        "configuration",
    ),
    (
        "stripe.update_billing_portal_configuration",
        {"configuration_id": "bpc_1", "name": "n"},
        "POST",
        "/v1/billing_portal/configurations/bpc_1",
        {"name": "n"},
        "configuration",
    ),
    (
        "stripe.get_billing_feedback_option",
        {"feedback_option_id": "bfo_1"},
        "GET",
        "/v1/billing/feedback_options/bfo_1",
        None,
        "feedback_option",
    ),
    (
        "stripe.create_billing_feedback_option",
        {"description": "Too expensive"},
        "POST",
        "/v1/billing/feedback_options",
        {"description": "Too expensive"},
        "feedback_option",
    ),
    (
        "stripe.update_billing_feedback_option",
        {"feedback_option_id": "bfo_1", "description": "Missing features"},
        "POST",
        "/v1/billing/feedback_options/bfo_1",
        {"description": "Missing features"},
        "feedback_option",
    ),
    (
        "stripe.deactivate_billing_feedback_option",
        {"feedback_option_id": "bfo_1"},
        "POST",
        "/v1/billing/feedback_options/bfo_1/deactivate",
        None,
        "feedback_option",
    ),
]

CHECKOUT_LISTS = [
    (
        "stripe.list_billing_feedback_options",
        {"status": "active"},
        "/v1/billing/feedback_options",
        {"status": "active"},
        "feedback_options",
    ),
    (
        "stripe.list_checkout_session_line_items",
        {"checkout_session_id": "cs_1"},
        "/v1/checkout/sessions/cs_1/line_items",
        {},
        "line_items",
    ),
    (
        "stripe.list_payment_links",
        {"active": True},
        "/v1/payment_links",
        {"active": "true"},
        "payment_links",
    ),
    (
        "stripe.list_payment_link_line_items",
        {"payment_link_id": "plink_1"},
        "/v1/payment_links/plink_1/line_items",
        {},
        "line_items",
    ),
    (
        "stripe.list_billing_portal_configurations",
        {"is_default": True},
        "/v1/billing_portal/configurations",
        {"is_default": "true"},
        "configurations",
    ),
]


class TestCheckoutLinksPortal:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        CHECKOUT_CASES,
        ids=[c[0] for c in CHECKOUT_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key",
        CHECKOUT_LISTS,
        ids=[c[0] for c in CHECKOUT_LISTS],
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": False}
        result, call = _call(capability, params, body)
        _assert_request(call, "GET", path, sent)
        assert result[key][0]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("stripe.create_payment_link", {}),
            ("stripe.create_billing_portal_session", {}),
            ("stripe.create_billing_portal_configuration", {}),
            ("stripe.create_billing_feedback_option", {}),
            ("stripe.update_billing_feedback_option", {"feedback_option_id": "bfo_1"}),
            ("stripe.update_checkout_session", {"checkout_session_id": "cs_1"}),
        ],
    )
    def test_missing_fields(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST


MONEY_CASES = [
    (
        "stripe.update_payout",
        {"payout_id": "po_1", "metadata": {"a": "b"}},
        "POST",
        "/v1/payouts/po_1",
        {"metadata[a]": "b"},
        "payout",
    ),
    (
        "stripe.cancel_payout",
        {"payout_id": "po_1"},
        "POST",
        "/v1/payouts/po_1/cancel",
        None,
        "payout",
    ),
    (
        "stripe.reverse_payout",
        {"payout_id": "po_1"},
        "POST",
        "/v1/payouts/po_1/reverse",
        None,
        "payout",
    ),
    (
        "stripe.get_balance_transaction",
        {"balance_transaction_id": "txn_1"},
        "GET",
        "/v1/balance_transactions/txn_1",
        None,
        "balance_transaction",
    ),
    (
        "stripe.get_transfer",
        {"transfer_id": "tr_1"},
        "GET",
        "/v1/transfers/tr_1",
        None,
        "transfer",
    ),
    (
        "stripe.update_transfer",
        {"transfer_id": "tr_1", "description": "d"},
        "POST",
        "/v1/transfers/tr_1",
        {"description": "d"},
        "transfer",
    ),
    (
        "stripe.get_transfer_reversal",
        {"transfer_id": "tr_1", "reversal_id": "trr_1"},
        "GET",
        "/v1/transfers/tr_1/reversals/trr_1",
        None,
        "reversal",
    ),
    (
        "stripe.create_transfer_reversal",
        {"transfer_id": "tr_1", "amount": 100, "refund_application_fee": True},
        "POST",
        "/v1/transfers/tr_1/reversals",
        {"amount": "100", "refund_application_fee": "true"},
        "reversal",
    ),
    (
        "stripe.update_transfer_reversal",
        {"transfer_id": "tr_1", "reversal_id": "trr_1", "metadata": {"k": "v"}},
        "POST",
        "/v1/transfers/tr_1/reversals/trr_1",
        {"metadata[k]": "v"},
        "reversal",
    ),
    (
        "stripe.get_application_fee",
        {"application_fee_id": "fee_1"},
        "GET",
        "/v1/application_fees/fee_1",
        None,
        "application_fee",
    ),
    (
        "stripe.get_application_fee_refund",
        {"application_fee_id": "fee_1", "refund_id": "fr_1"},
        "GET",
        "/v1/application_fees/fee_1/refunds/fr_1",
        None,
        "refund",
    ),
    (
        "stripe.create_application_fee_refund",
        {"application_fee_id": "fee_1", "amount": 50},
        "POST",
        "/v1/application_fees/fee_1/refunds",
        {"amount": "50"},
        "refund",
    ),
    (
        "stripe.update_application_fee_refund",
        {"application_fee_id": "fee_1", "refund_id": "fr_1", "metadata": {"k": "v"}},
        "POST",
        "/v1/application_fees/fee_1/refunds/fr_1",
        {"metadata[k]": "v"},
        "refund",
    ),
    ("stripe.get_topup", {"topup_id": "tu_1"}, "GET", "/v1/topups/tu_1", None, "topup"),
    (
        "stripe.create_topup",
        {"amount": 10000, "currency": "usd", "description": "float"},
        "POST",
        "/v1/topups",
        {"amount": "10000", "currency": "usd"},
        "topup",
    ),
    (
        "stripe.update_topup",
        {"topup_id": "tu_1", "description": "d"},
        "POST",
        "/v1/topups/tu_1",
        {"description": "d"},
        "topup",
    ),
    (
        "stripe.cancel_topup",
        {"topup_id": "tu_1"},
        "POST",
        "/v1/topups/tu_1/cancel",
        None,
        "topup",
    ),
    ("stripe.get_account", {}, "GET", "/v1/account", None, "account"),
    (
        "stripe.get_connected_account",
        {"account_id": "acct_1"},
        "GET",
        "/v1/accounts/acct_1",
        None,
        "account",
    ),
    (
        "stripe.get_country_spec",
        {"country": "US"},
        "GET",
        "/v1/country_specs/US",
        None,
        "country_spec",
    ),
]

MONEY_LISTS = [
    (
        "stripe.list_transfers",
        {"destination": "acct_1"},
        "/v1/transfers",
        {"destination": "acct_1"},
        "transfers",
    ),
    (
        "stripe.list_transfer_reversals",
        {"transfer_id": "tr_1"},
        "/v1/transfers/tr_1/reversals",
        {},
        "reversals",
    ),
    (
        "stripe.list_application_fees",
        {"charge": "ch_1"},
        "/v1/application_fees",
        {"charge": "ch_1"},
        "application_fees",
    ),
    (
        "stripe.list_application_fee_refunds",
        {"application_fee_id": "fee_1"},
        "/v1/application_fees/fee_1/refunds",
        {},
        "refunds",
    ),
    (
        "stripe.list_topups",
        {"status": "pending", "amount": {"gte": 100}},
        "/v1/topups",
        {"status": "pending", "amount[gte]": "100"},
        "topups",
    ),
    ("stripe.list_connected_accounts", {}, "/v1/accounts", {}, "accounts"),
    ("stripe.list_country_specs", {}, "/v1/country_specs", {}, "country_specs"),
]


class TestMoneyMovement:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        MONEY_CASES,
        ids=[c[0] for c in MONEY_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key", MONEY_LISTS, ids=[c[0] for c in MONEY_LISTS]
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": False}
        result, call = _call(capability, params, body)
        _assert_request(call, "GET", path, sent)
        assert result[key][0]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("stripe.reverse_payout", {"payout_id": "po_1"}),
            ("stripe.create_transfer_reversal", {"transfer_id": "tr_1"}),
            ("stripe.create_application_fee_refund", {"application_fee_id": "fee_1"}),
            ("stripe.create_topup", {"amount": 1, "currency": "usd"}),
        ],
    )
    def test_money_movers_send_idempotency_key(self, capability, params):
        _, call = _call(capability, params)
        assert uuid.UUID(call.kwargs["headers"]["Idempotency-Key"]).version == 4
        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability)
        assert "idempotency_key" in cap["parameter_schema"]["required"]

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("stripe.create_topup", {"amount": 1}),
            ("stripe.update_payout", {"payout_id": "po_1"}),
            ("stripe.update_transfer", {"transfer_id": "tr_1"}),
        ],
    )
    def test_missing_fields(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST


OPS_CASES = [
    (
        "stripe.close_dispute",
        {"dispute_id": "dp_1"},
        "POST",
        "/v1/disputes/dp_1/close",
        None,
        "dispute",
    ),
    (
        "stripe.get_early_fraud_warning",
        {"early_fraud_warning_id": "issfr_1"},
        "GET",
        "/v1/radar/early_fraud_warnings/issfr_1",
        None,
        "early_fraud_warning",
    ),
    (
        "stripe.get_review",
        {"review_id": "prv_1"},
        "GET",
        "/v1/reviews/prv_1",
        None,
        "review",
    ),
    (
        "stripe.approve_review",
        {"review_id": "prv_1"},
        "POST",
        "/v1/reviews/prv_1/approve",
        None,
        "review",
    ),
    (
        "stripe.get_value_list",
        {"value_list_id": "rsl_1"},
        "GET",
        "/v1/radar/value_lists/rsl_1",
        None,
        "value_list",
    ),
    (
        "stripe.create_value_list",
        {"alias": "blocked_emails", "name": "Blocked", "item_type": "email"},
        "POST",
        "/v1/radar/value_lists",
        {"alias": "blocked_emails", "item_type": "email"},
        "value_list",
    ),
    (
        "stripe.update_value_list",
        {"value_list_id": "rsl_1", "name": "N"},
        "POST",
        "/v1/radar/value_lists/rsl_1",
        {"name": "N"},
        "value_list",
    ),
    (
        "stripe.delete_value_list",
        {"value_list_id": "rsl_1"},
        "DELETE",
        "/v1/radar/value_lists/rsl_1",
        None,
        "value_list",
    ),
    (
        "stripe.get_value_list_item",
        {"value_list_item_id": "rsli_1"},
        "GET",
        "/v1/radar/value_list_items/rsli_1",
        None,
        "value_list_item",
    ),
    (
        "stripe.create_value_list_item",
        {"value_list": "rsl_1", "value": "a@b.c"},
        "POST",
        "/v1/radar/value_list_items",
        {"value_list": "rsl_1", "value": "a@b.c"},
        "value_list_item",
    ),
    (
        "stripe.delete_value_list_item",
        {"value_list_item_id": "rsli_1"},
        "DELETE",
        "/v1/radar/value_list_items/rsli_1",
        None,
        "value_list_item",
    ),
    (
        "stripe.delete_webhook_endpoint",
        {"webhook_endpoint_id": "we_1"},
        "DELETE",
        "/v1/webhook_endpoints/we_1",
        None,
        "webhook_endpoint",
    ),
    ("stripe.get_file", {"file_id": "file_1"}, "GET", "/v1/files/file_1", None, "file"),
    (
        "stripe.get_file_link",
        {"file_link_id": "link_1"},
        "GET",
        "/v1/file_links/link_1",
        None,
        "file_link",
    ),
    (
        "stripe.create_file_link",
        {"file": "file_1", "expires_at": 1900000000},
        "POST",
        "/v1/file_links",
        {"file": "file_1", "expires_at": "1900000000"},
        "file_link",
    ),
    (
        "stripe.update_file_link",
        {"file_link_id": "link_1", "expires_at": "now"},
        "POST",
        "/v1/file_links/link_1",
        {"expires_at": "now"},
        "file_link",
    ),
]

OPS_LISTS = [
    (
        "stripe.list_early_fraud_warnings",
        {"charge": "ch_1"},
        "/v1/radar/early_fraud_warnings",
        {"charge": "ch_1"},
        "early_fraud_warnings",
    ),
    ("stripe.list_reviews", {}, "/v1/reviews", {}, "reviews"),
    (
        "stripe.list_value_lists",
        {"alias": "blocked_emails"},
        "/v1/radar/value_lists",
        {"alias": "blocked_emails"},
        "value_lists",
    ),
    (
        "stripe.list_value_list_items",
        {"value_list": "rsl_1"},
        "/v1/radar/value_list_items",
        {"value_list": "rsl_1"},
        "value_list_items",
    ),
    (
        "stripe.list_files",
        {"purpose": "dispute_evidence"},
        "/v1/files",
        {"purpose": "dispute_evidence"},
        "files",
    ),
    (
        "stripe.list_file_links",
        {"file": "file_1", "expired": False},
        "/v1/file_links",
        {"file": "file_1", "expired": "false"},
        "file_links",
    ),
]


class TestOps:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        OPS_CASES,
        ids=[c[0] for c in OPS_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key", OPS_LISTS, ids=[c[0] for c in OPS_LISTS]
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": False}
        result, call = _call(capability, params, body)
        _assert_request(call, "GET", path, sent)
        assert result[key][0]["id"] == "obj_1"


class TestWebhookEndpointSecretScrub:
    ENDPOINT = {"id": "we_1", "url": "https://x.test/hook", "secret": "whsec_abc"}

    def test_create_drops_secret(self):
        result, call = _call(
            "stripe.create_webhook_endpoint",
            {"url": "https://x.test/hook", "enabled_events": ["charge.succeeded"]},
            self.ENDPOINT,
        )
        _assert_request(
            call,
            "POST",
            "/v1/webhook_endpoints",
            {"url": "https://x.test/hook", "enabled_events[0]": "charge.succeeded"},
        )
        assert result["webhook_endpoint"]["id"] == "we_1"
        assert "secret" not in result["webhook_endpoint"]

    def test_payload_version_is_not_the_request_version(self):
        _, call = _call(
            "stripe.create_webhook_endpoint",
            {
                "url": "https://x.test/hook",
                "enabled_events": ["charge.succeeded"],
                "api_version": "2019-02-19",
            },
            self.ENDPOINT,
        )
        assert call.kwargs["data"]["api_version"] == "2019-02-19"
        assert "Stripe-Version" not in call.kwargs["headers"]

    def test_update_drops_secret(self):
        result, call = _call(
            "stripe.update_webhook_endpoint",
            {"webhook_endpoint_id": "we_1", "disabled": True},
            self.ENDPOINT,
        )
        _assert_request(
            call, "POST", "/v1/webhook_endpoints/we_1", {"disabled": "true"}
        )
        assert "secret" not in result["webhook_endpoint"]

    def test_get_drops_secret(self):
        result, call = _call(
            "stripe.get_webhook_endpoint",
            {"webhook_endpoint_id": "we_1"},
            self.ENDPOINT,
        )
        _assert_request(call, "GET", "/v1/webhook_endpoints/we_1")
        assert result["webhook_endpoint"]["url"] == "https://x.test/hook"
        assert "secret" not in result["webhook_endpoint"]

    def test_list_drops_secret(self):
        body = {"data": [self.ENDPOINT], "has_more": False}
        result, call = _call("stripe.list_webhook_endpoints", {}, body)
        _assert_request(call, "GET", "/v1/webhook_endpoints")
        assert result["webhook_endpoints"][0]["id"] == "we_1"
        assert "secret" not in result["webhook_endpoints"][0]

    def test_create_requires_events(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "stripe.create_webhook_endpoint", {"url": "https://x"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


BILLING_USAGE_CASES = [
    (
        "stripe.get_billing_meter",
        {"meter_id": "mtr_1"},
        "GET",
        "/v1/billing/meters/mtr_1",
        None,
        "meter",
    ),
    (
        "stripe.create_billing_meter",
        {
            "display_name": "API calls",
            "event_name": "api_requests",
            "default_aggregation": {"formula": "sum"},
        },
        "POST",
        "/v1/billing/meters",
        {"event_name": "api_requests", "default_aggregation[formula]": "sum"},
        "meter",
    ),
    (
        "stripe.update_billing_meter",
        {"meter_id": "mtr_1", "display_name": "Calls"},
        "POST",
        "/v1/billing/meters/mtr_1",
        {"display_name": "Calls"},
        "meter",
    ),
    (
        "stripe.deactivate_billing_meter",
        {"meter_id": "mtr_1"},
        "POST",
        "/v1/billing/meters/mtr_1/deactivate",
        None,
        "meter",
    ),
    (
        "stripe.reactivate_billing_meter",
        {"meter_id": "mtr_1"},
        "POST",
        "/v1/billing/meters/mtr_1/reactivate",
        None,
        "meter",
    ),
    (
        "stripe.create_billing_meter_event",
        {
            "event_name": "api_requests",
            "payload": {"stripe_customer_id": "cus_1", "value": "5"},
            "identifier": "evt-1",
        },
        "POST",
        "/v1/billing/meter_events",
        {
            "event_name": "api_requests",
            "payload[stripe_customer_id]": "cus_1",
            "payload[value]": "5",
            "identifier": "evt-1",
        },
        "meter_event",
    ),
    (
        "stripe.create_billing_meter_event_adjustment",
        {
            "event_name": "api_requests",
            "cancel": {"identifier": "evt-1"},
            "type": "cancel",
        },
        "POST",
        "/v1/billing/meter_event_adjustments",
        {"cancel[identifier]": "evt-1", "type": "cancel"},
        "meter_event_adjustment",
    ),
    (
        "stripe.get_billing_credit_grant",
        {"credit_grant_id": "credgr_1"},
        "GET",
        "/v1/billing/credit_grants/credgr_1",
        None,
        "credit_grant",
    ),
    (
        "stripe.create_billing_credit_grant",
        {
            "customer": "cus_1",
            "amount": {
                "type": "monetary",
                "monetary": {"currency": "usd", "value": 500},
            },
            "applicability_config": {"scope": {"price_type": "metered"}},
            "category": "paid",
        },
        "POST",
        "/v1/billing/credit_grants",
        {
            "customer": "cus_1",
            "amount[monetary][value]": "500",
            "applicability_config[scope][price_type]": "metered",
            "category": "paid",
        },
        "credit_grant",
    ),
    (
        "stripe.update_billing_credit_grant",
        {"credit_grant_id": "credgr_1", "expires_at": 1900000000},
        "POST",
        "/v1/billing/credit_grants/credgr_1",
        {"expires_at": "1900000000"},
        "credit_grant",
    ),
    (
        "stripe.expire_billing_credit_grant",
        {"credit_grant_id": "credgr_1"},
        "POST",
        "/v1/billing/credit_grants/credgr_1/expire",
        None,
        "credit_grant",
    ),
    (
        "stripe.void_billing_credit_grant",
        {"credit_grant_id": "credgr_1"},
        "POST",
        "/v1/billing/credit_grants/credgr_1/void",
        None,
        "credit_grant",
    ),
    (
        "stripe.get_billing_credit_balance_summary",
        {
            "customer": "cus_1",
            "filter": {"type": "credit_grant", "credit_grant": "credgr_1"},
        },
        "GET",
        "/v1/billing/credit_balance_summary",
        {"customer": "cus_1", "filter[credit_grant]": "credgr_1"},
        "credit_balance_summary",
    ),
    (
        "stripe.get_billing_credit_balance_transaction",
        {"credit_balance_transaction_id": "cbtxn_1"},
        "GET",
        "/v1/billing/credit_balance_transactions/cbtxn_1",
        None,
        "credit_balance_transaction",
    ),
    (
        "stripe.get_billing_alert",
        {"alert_id": "alrt_1"},
        "GET",
        "/v1/billing/alerts/alrt_1",
        None,
        "alert",
    ),
    (
        "stripe.create_billing_alert",
        {
            "alert_type": "usage_threshold",
            "title": "High usage",
            "usage_threshold": {
                "gte": 1000,
                "meter": "mtr_1",
                "recurrence": "one_time",
            },
        },
        "POST",
        "/v1/billing/alerts",
        {"alert_type": "usage_threshold", "usage_threshold[gte]": "1000"},
        "alert",
    ),
    (
        "stripe.activate_billing_alert",
        {"alert_id": "alrt_1"},
        "POST",
        "/v1/billing/alerts/alrt_1/activate",
        None,
        "alert",
    ),
    (
        "stripe.deactivate_billing_alert",
        {"alert_id": "alrt_1"},
        "POST",
        "/v1/billing/alerts/alrt_1/deactivate",
        None,
        "alert",
    ),
    (
        "stripe.archive_billing_alert",
        {"alert_id": "alrt_1"},
        "POST",
        "/v1/billing/alerts/alrt_1/archive",
        None,
        "alert",
    ),
]

BILLING_USAGE_LISTS = [
    (
        "stripe.list_billing_meters",
        {"status": "active"},
        "/v1/billing/meters",
        {"status": "active"},
        "meters",
    ),
    (
        "stripe.list_billing_meter_event_summaries",
        {"meter_id": "mtr_1", "customer": "cus_1", "start_time": 1, "end_time": 2},
        "/v1/billing/meters/mtr_1/event_summaries",
        {"customer": "cus_1", "start_time": 1, "end_time": 2},
        "event_summaries",
    ),
    (
        "stripe.list_billing_credit_grants",
        {"customer": "cus_1"},
        "/v1/billing/credit_grants",
        {"customer": "cus_1"},
        "credit_grants",
    ),
    (
        "stripe.list_billing_credit_balance_transactions",
        {"customer": "cus_1", "credit_grant": "credgr_1"},
        "/v1/billing/credit_balance_transactions",
        {"customer": "cus_1", "credit_grant": "credgr_1"},
        "credit_balance_transactions",
    ),
    (
        "stripe.list_billing_alerts",
        {"meter": "mtr_1"},
        "/v1/billing/alerts",
        {"meter": "mtr_1"},
        "alerts",
    ),
]


class TestBillingUsage:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        BILLING_USAGE_CASES,
        ids=[c[0] for c in BILLING_USAGE_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key",
        BILLING_USAGE_LISTS,
        ids=[c[0] for c in BILLING_USAGE_LISTS],
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": True}
        result, call = _call(capability, {**params, "limit": 3}, body)
        _assert_request(call, "GET", path, {**sent, "limit": "3"})
        assert result[key][0]["id"] == "obj_1"
        assert result["has_more"] is True

    def test_meter_event_adjustment_defaults_type(self):
        _, call = _call(
            "stripe.create_billing_meter_event_adjustment",
            {"event_name": "api_requests", "cancel": {"identifier": "evt-1"}},
        )
        assert call.kwargs["data"]["type"] == "cancel"

    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "stripe.create_billing_meter_event",
                {
                    "event_name": "api_requests",
                    "payload": {"stripe_customer_id": "cus_1", "value": "5"},
                    "identifier": "evt-1",
                },
            ),
            (
                "stripe.create_billing_credit_grant",
                {
                    "customer": "cus_1",
                    "amount": {
                        "type": "monetary",
                        "monetary": {"currency": "usd", "value": 500},
                    },
                    "applicability_config": {"scope": {"price_type": "metered"}},
                    "category": "paid",
                },
            ),
        ],
    )
    def test_money_movers_send_idempotency_key(self, capability, params):
        params = {k: v for k, v in params.items() if k != "idempotency_key"}
        _, call = _call(capability, params)
        assert uuid.UUID(call.kwargs["headers"]["Idempotency-Key"]).version == 4
        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability)
        assert "idempotency_key" in cap["parameter_schema"]["required"]
        assert cap.get("destructive") is True

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("stripe.list_billing_meter_event_summaries", {"meter_id": "mtr_1"}),
            ("stripe.list_billing_credit_balance_transactions", {}),
            ("stripe.get_billing_credit_balance_summary", {"customer": "cus_1"}),
            ("stripe.create_billing_meter_event", {"event_name": "e"}),
            ("stripe.update_billing_credit_grant", {"credit_grant_id": "credgr_1"}),
        ],
    )
    def test_missing_fields(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST


BILLING_EXTRAS_CASES = [
    (
        "stripe.get_test_clock",
        {"test_clock_id": "clock_1"},
        "GET",
        "/v1/test_helpers/test_clocks/clock_1",
        None,
        "test_clock",
    ),
    (
        "stripe.create_test_clock",
        {"frozen_time": 1700000000, "name": "renewal"},
        "POST",
        "/v1/test_helpers/test_clocks",
        {"frozen_time": "1700000000", "name": "renewal"},
        "test_clock",
    ),
    (
        "stripe.advance_test_clock",
        {"test_clock_id": "clock_1", "frozen_time": 1800000000},
        "POST",
        "/v1/test_helpers/test_clocks/clock_1/advance",
        {"frozen_time": "1800000000"},
        "test_clock",
    ),
    (
        "stripe.delete_test_clock",
        {"test_clock_id": "clock_1"},
        "DELETE",
        "/v1/test_helpers/test_clocks/clock_1",
        None,
        "test_clock",
    ),
    (
        "stripe.get_entitlement_feature",
        {"feature_id": "feat_1"},
        "GET",
        "/v1/entitlements/features/feat_1",
        None,
        "feature",
    ),
    (
        "stripe.create_entitlement_feature",
        {"lookup_key": "sso", "name": "SSO"},
        "POST",
        "/v1/entitlements/features",
        {"lookup_key": "sso", "name": "SSO"},
        "feature",
    ),
    (
        "stripe.update_entitlement_feature",
        {"feature_id": "feat_1", "active": False},
        "POST",
        "/v1/entitlements/features/feat_1",
        {"active": "false"},
        "feature",
    ),
    (
        "stripe.get_active_entitlement",
        {"active_entitlement_id": "ent_1"},
        "GET",
        "/v1/entitlements/active_entitlements/ent_1",
        None,
        "active_entitlement",
    ),
    (
        "stripe.get_invoice_rendering_template",
        {"template_id": "inrtem_1", "version": 2},
        "GET",
        "/v1/invoice_rendering_templates/inrtem_1",
        {"version": "2"},
        "invoice_rendering_template",
    ),
    (
        "stripe.archive_invoice_rendering_template",
        {"template_id": "inrtem_1"},
        "POST",
        "/v1/invoice_rendering_templates/inrtem_1/archive",
        None,
        "invoice_rendering_template",
    ),
    (
        "stripe.unarchive_invoice_rendering_template",
        {"template_id": "inrtem_1"},
        "POST",
        "/v1/invoice_rendering_templates/inrtem_1/unarchive",
        None,
        "invoice_rendering_template",
    ),
    (
        "stripe.update_invoice_line",
        {"invoice_id": "in_1", "line_item_id": "il_1", "quantity": 3},
        "POST",
        "/v1/invoices/in_1/lines/il_1",
        {"quantity": "3"},
        "line_item",
    ),
    (
        "stripe.attach_invoice_payment",
        {"invoice_id": "in_1", "payment_intent": "pi_1"},
        "POST",
        "/v1/invoices/in_1/attach_payment",
        {"payment_intent": "pi_1"},
        "invoice",
    ),
]

BILLING_EXTRAS_LISTS = [
    ("stripe.list_test_clocks", {}, "/v1/test_helpers/test_clocks", {}, "test_clocks"),
    (
        "stripe.list_entitlement_features",
        {"lookup_key": "sso", "archived": False},
        "/v1/entitlements/features",
        {"lookup_key": "sso", "archived": "false"},
        "features",
    ),
    (
        "stripe.list_active_entitlements",
        {"customer": "cus_1"},
        "/v1/entitlements/active_entitlements",
        {"customer": "cus_1"},
        "active_entitlements",
    ),
    (
        "stripe.list_invoice_rendering_templates",
        {"status": "active"},
        "/v1/invoice_rendering_templates",
        {"status": "active"},
        "invoice_rendering_templates",
    ),
]


class TestBillingExtras:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        BILLING_EXTRAS_CASES,
        ids=[c[0] for c in BILLING_EXTRAS_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key",
        BILLING_EXTRAS_LISTS,
        ids=[c[0] for c in BILLING_EXTRAS_LISTS],
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": True}
        result, call = _call(capability, {**params, "limit": 3}, body)
        _assert_request(call, "GET", path, {**sent, "limit": "3"})
        assert result[key][0]["id"] == "obj_1"
        assert result["has_more"] is True

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("stripe.attach_invoice_payment", {"invoice_id": "in_1"}),
            (
                "stripe.update_invoice_line",
                {"invoice_id": "in_1", "line_item_id": "il_1"},
            ),
            ("stripe.list_active_entitlements", {}),
            ("stripe.advance_test_clock", {"test_clock_id": "clock_1"}),
        ],
    )
    def test_missing_fields(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_template_without_version_sends_no_query(self):
        _, call = _call(
            "stripe.get_invoice_rendering_template", {"template_id": "inrtem_1"}
        )
        assert not call.kwargs.get("params")


PMC_CASES = [
    (
        "stripe.get_payment_method_configuration",
        {"payment_method_configuration_id": "pmc_1"},
        "GET",
        "/v1/payment_method_configurations/pmc_1",
        None,
        "payment_method_configuration",
    ),
    (
        "stripe.create_payment_method_configuration",
        {
            "name": "Default",
            "payment_methods": {"card": {"display_preference": {"preference": "on"}}},
        },
        "POST",
        "/v1/payment_method_configurations",
        {"name": "Default", "card[display_preference][preference]": "on"},
        "payment_method_configuration",
    ),
    (
        "stripe.update_payment_method_configuration",
        {
            "payment_method_configuration_id": "pmc_1",
            "payment_methods": {
                "klarna": {"display_preference": {"preference": "off"}}
            },
        },
        "POST",
        "/v1/payment_method_configurations/pmc_1",
        {"klarna[display_preference][preference]": "off"},
        "payment_method_configuration",
    ),
]

PMC_LISTS = [
    (
        "stripe.list_payment_method_configurations",
        {"application": "ca_1"},
        "/v1/payment_method_configurations",
        {"application": "ca_1"},
        "payment_method_configurations",
    ),
    (
        "stripe.list_payment_intent_amount_details_line_items",
        {"payment_intent_id": "pi_1"},
        "/v1/payment_intents/pi_1/amount_details_line_items",
        {},
        "line_items",
    ),
]


class TestPaymentMethodConfigurations:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        PMC_CASES,
        ids=[c[0] for c in PMC_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key", PMC_LISTS, ids=[c[0] for c in PMC_LISTS]
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": True}
        result, call = _call(capability, {**params, "limit": 3}, body)
        _assert_request(call, "GET", path, {**sent, "limit": "3"})
        assert result[key][0]["id"] == "obj_1"
        assert result["has_more"] is True

    @pytest.mark.parametrize(
        "payment_methods",
        [{"name": {"x": 1}}, {"active": {}}, "card"],
    )
    def test_configuration_rejects_bad_methods(self, payment_methods):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "stripe.create_payment_method_configuration",
                {"name": "n", "payment_methods": payment_methods},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_configuration_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "stripe.update_payment_method_configuration",
                {"payment_method_configuration_id": "pmc_1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


TAX_CASES = [
    (
        "stripe.get_tax_location",
        {"location_id": "taxloc_1"},
        "GET",
        "/v1/tax/locations/taxloc_1",
        None,
        "location",
    ),
    (
        "stripe.create_tax_location",
        {"address": {"country": "US", "state": "CA"}, "description": "Hall"},
        "POST",
        "/v1/tax/locations",
        {
            "type": "performance",
            "address[country]": "US",
            "address[state]": "CA",
            "description": "Hall",
        },
        "location",
    ),
    (
        "stripe.create_tax_calculation",
        {
            "currency": "usd",
            "customer": "cus_1",
            "line_items": [{"amount": 1000, "reference": "sku1"}],
        },
        "POST",
        "/v1/tax/calculations",
        {"currency": "usd", "line_items[0][amount]": "1000"},
        "calculation",
    ),
    (
        "stripe.get_tax_calculation",
        {"calculation_id": "taxcalc_1"},
        "GET",
        "/v1/tax/calculations/taxcalc_1",
        None,
        "calculation",
    ),
    (
        "stripe.create_tax_transaction_from_calculation",
        {"calculation": "taxcalc_1", "reference": "order-1"},
        "POST",
        "/v1/tax/transactions/create_from_calculation",
        {"calculation": "taxcalc_1", "reference": "order-1"},
        "transaction",
    ),
    (
        "stripe.create_tax_transaction_reversal",
        {"mode": "full", "original_transaction": "tax_1", "reference": "refund-1"},
        "POST",
        "/v1/tax/transactions/create_reversal",
        {"mode": "full", "original_transaction": "tax_1"},
        "transaction",
    ),
    (
        "stripe.get_tax_transaction",
        {"transaction_id": "tax_1"},
        "GET",
        "/v1/tax/transactions/tax_1",
        None,
        "transaction",
    ),
    (
        "stripe.get_tax_registration",
        {"registration_id": "taxreg_1"},
        "GET",
        "/v1/tax/registrations/taxreg_1",
        None,
        "registration",
    ),
    (
        "stripe.create_tax_registration",
        {
            "active_from": "now",
            "country": "US",
            "country_options": {"us": {"state": "CA", "type": "state_sales_tax"}},
        },
        "POST",
        "/v1/tax/registrations",
        {"country": "US", "country_options[us][state]": "CA"},
        "registration",
    ),
    (
        "stripe.update_tax_registration",
        {"registration_id": "taxreg_1", "expires_at": "now"},
        "POST",
        "/v1/tax/registrations/taxreg_1",
        {"expires_at": "now"},
        "registration",
    ),
    ("stripe.get_tax_settings", {}, "GET", "/v1/tax/settings", None, "settings"),
    (
        "stripe.update_tax_settings",
        {"defaults": {"tax_behavior": "exclusive"}},
        "POST",
        "/v1/tax/settings",
        {"defaults[tax_behavior]": "exclusive"},
        "settings",
    ),
    (
        "stripe.get_tax_id",
        {"tax_id": "txi_1"},
        "GET",
        "/v1/tax_ids/txi_1",
        None,
        "tax_id",
    ),
    (
        "stripe.create_tax_id",
        {"type": "eu_vat", "value": "DE123456789"},
        "POST",
        "/v1/tax_ids",
        {"type": "eu_vat", "value": "DE123456789"},
        "tax_id",
    ),
    (
        "stripe.delete_tax_id",
        {"tax_id": "txi_1"},
        "DELETE",
        "/v1/tax_ids/txi_1",
        None,
        "tax_id",
    ),
]

TAX_LISTS = [
    (
        "stripe.list_tax_locations",
        {},
        "/v1/tax/locations",
        {"type": "performance"},
        "locations",
    ),
    (
        "stripe.list_tax_calculation_line_items",
        {"calculation_id": "taxcalc_1"},
        "/v1/tax/calculations/taxcalc_1/line_items",
        {},
        "line_items",
    ),
    (
        "stripe.list_tax_transaction_line_items",
        {"transaction_id": "tax_1"},
        "/v1/tax/transactions/tax_1/line_items",
        {},
        "line_items",
    ),
    (
        "stripe.list_tax_registrations",
        {"status": "active"},
        "/v1/tax/registrations",
        {"status": "active"},
        "registrations",
    ),
    (
        "stripe.list_tax_ids",
        {"owner": {"type": "customer", "customer": "cus_1"}},
        "/v1/tax_ids",
        {"owner[type]": "customer", "owner[customer]": "cus_1"},
        "tax_ids",
    ),
]


class TestStripeTax:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        TAX_CASES,
        ids=[c[0] for c in TAX_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key", TAX_LISTS, ids=[c[0] for c in TAX_LISTS]
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": True}
        result, call = _call(capability, {**params, "limit": 3}, body)
        _assert_request(call, "GET", path, {**sent, "limit": "3"})
        assert result[key][0]["id"] == "obj_1"
        assert result["has_more"] is True

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("stripe.create_tax_calculation", {"currency": "usd", "line_items": [{}]}),
            ("stripe.create_tax_transaction_from_calculation", {"calculation": "c"}),
            ("stripe.update_tax_settings", {}),
            ("stripe.update_tax_registration", {"registration_id": "taxreg_1"}),
        ],
    )
    def test_missing_fields(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST


IDENTITY_CASES = [
    (
        "stripe.get_identity_verification_session",
        {"verification_session_id": "vs_1"},
        "GET",
        "/v1/identity/verification_sessions/vs_1",
        None,
        "verification_session",
    ),
    (
        "stripe.create_identity_verification_session",
        {"type": "document", "client_reference_id": "user-1"},
        "POST",
        "/v1/identity/verification_sessions",
        {"type": "document", "client_reference_id": "user-1"},
        "verification_session",
    ),
    (
        "stripe.update_identity_verification_session",
        {"verification_session_id": "vs_1", "type": "id_number"},
        "POST",
        "/v1/identity/verification_sessions/vs_1",
        {"type": "id_number"},
        "verification_session",
    ),
    (
        "stripe.cancel_identity_verification_session",
        {"verification_session_id": "vs_1"},
        "POST",
        "/v1/identity/verification_sessions/vs_1/cancel",
        None,
        "verification_session",
    ),
    (
        "stripe.redact_identity_verification_session",
        {"verification_session_id": "vs_1", "idempotency_key": "k1"},
        "POST",
        "/v1/identity/verification_sessions/vs_1/redact",
        None,
        "verification_session",
    ),
    (
        "stripe.get_identity_verification_report",
        {"verification_report_id": "vr_1"},
        "GET",
        "/v1/identity/verification_reports/vr_1",
        None,
        "verification_report",
    ),
]

IDENTITY_LISTS = [
    (
        "stripe.list_identity_verification_sessions",
        {"status": "verified"},
        "/v1/identity/verification_sessions",
        {"status": "verified"},
        "verification_sessions",
    ),
    (
        "stripe.list_identity_verification_reports",
        {"verification_session": "vs_1"},
        "/v1/identity/verification_reports",
        {"verification_session": "vs_1"},
        "verification_reports",
    ),
]


class TestIdentity:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        IDENTITY_CASES,
        ids=[c[0] for c in IDENTITY_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key",
        IDENTITY_LISTS,
        ids=[c[0] for c in IDENTITY_LISTS],
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": True}
        result, call = _call(capability, {**params, "limit": 3}, body)
        _assert_request(call, "GET", path, {**sent, "limit": "3"})
        assert result[key][0]["id"] == "obj_1"
        assert result["has_more"] is True

    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "stripe.redact_identity_verification_session",
                {"verification_session_id": "vs_1", "idempotency_key": "k1"},
            ),
        ],
    )
    def test_money_movers_send_idempotency_key(self, capability, params):
        params = {k: v for k, v in params.items() if k != "idempotency_key"}
        _, call = _call(capability, params)
        assert uuid.UUID(call.kwargs["headers"]["Idempotency-Key"]).version == 4
        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability)
        assert "idempotency_key" in cap["parameter_schema"]["required"]
        assert cap.get("destructive") is True

    SESSION = {
        "id": "vs_1",
        "url": "https://verify.stripe.com/x",
        "client_secret": "vs_1_secret_x",
    }

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("stripe.create_identity_verification_session", {"type": "document"}),
            (
                "stripe.get_identity_verification_session",
                {"verification_session_id": "vs_1"},
            ),
            (
                "stripe.cancel_identity_verification_session",
                {"verification_session_id": "vs_1"},
            ),
            (
                "stripe.redact_identity_verification_session",
                {"verification_session_id": "vs_1"},
            ),
            (
                "stripe.update_identity_verification_session",
                {"verification_session_id": "vs_1", "type": "document"},
            ),
        ],
    )
    def test_session_drops_client_secret(self, capability, params):
        result, _ = _call(capability, params, self.SESSION)
        assert result["verification_session"]["url"] == "https://verify.stripe.com/x"
        assert "client_secret" not in result["verification_session"]

    def test_list_drops_client_secret(self):
        body = {"data": [self.SESSION], "has_more": False}
        result, _ = _call("stripe.list_identity_verification_sessions", {}, body)
        assert "client_secret" not in result["verification_sessions"][0]

    def test_create_requires_type_or_flow(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "stripe.create_identity_verification_session", {}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


REPORTING_CASES = [
    (
        "stripe.get_report_type",
        {"report_type_id": "balance.summary.1"},
        "GET",
        "/v1/reporting/report_types/balance.summary.1",
        None,
        "report_type",
    ),
    (
        "stripe.get_report_run",
        {"report_run_id": "frr_1"},
        "GET",
        "/v1/reporting/report_runs/frr_1",
        None,
        "report_run",
    ),
    (
        "stripe.create_report_run",
        {
            "report_type": "balance.summary.1",
            "parameters": {"interval_start": 1, "interval_end": 2},
        },
        "POST",
        "/v1/reporting/report_runs",
        {"report_type": "balance.summary.1", "parameters[interval_end]": "2"},
        "report_run",
    ),
    (
        "stripe.get_scheduled_query_run",
        {"scheduled_query_run_id": "sqr_1"},
        "GET",
        "/v1/sigma/scheduled_query_runs/sqr_1",
        None,
        "scheduled_query_run",
    ),
]

REPORTING_LISTS = [
    (
        "stripe.list_report_runs",
        {"created": {"gte": 5}},
        "/v1/reporting/report_runs",
        {"created[gte]": "5"},
        "report_runs",
    ),
    (
        "stripe.list_scheduled_query_runs",
        {},
        "/v1/sigma/scheduled_query_runs",
        {},
        "scheduled_query_runs",
    ),
]


class TestReporting:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        REPORTING_CASES,
        ids=[c[0] for c in REPORTING_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key",
        REPORTING_LISTS,
        ids=[c[0] for c in REPORTING_LISTS],
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": True}
        result, call = _call(capability, {**params, "limit": 3}, body)
        _assert_request(call, "GET", path, {**sent, "limit": "3"})
        assert result[key][0]["id"] == "obj_1"
        assert result["has_more"] is True

    def test_list_report_types_sends_no_paging(self):
        body = {"data": [{"id": "balance.summary.1"}], "has_more": False}
        result, call = _call("stripe.list_report_types", {"limit": 5}, body)
        _assert_request(call, "GET", "/v1/reporting/report_types")
        assert not call.kwargs.get("params")
        assert result["report_types"][0]["id"] == "balance.summary.1"


TERMINAL_CASES = [
    (
        "stripe.get_terminal_location",
        {"location_id": "tml_1"},
        "GET",
        "/v1/terminal/locations/tml_1",
        None,
        "location",
    ),
    (
        "stripe.create_terminal_location",
        {"display_name": "HQ", "address": {"country": "US", "line1": "1 Main"}},
        "POST",
        "/v1/terminal/locations",
        {"display_name": "HQ", "address[country]": "US"},
        "location",
    ),
    (
        "stripe.update_terminal_location",
        {"location_id": "tml_1", "display_name": "Store"},
        "POST",
        "/v1/terminal/locations/tml_1",
        {"display_name": "Store"},
        "location",
    ),
    (
        "stripe.delete_terminal_location",
        {"location_id": "tml_1"},
        "DELETE",
        "/v1/terminal/locations/tml_1",
        None,
        "location",
    ),
    (
        "stripe.get_terminal_reader",
        {"reader_id": "tmr_1"},
        "GET",
        "/v1/terminal/readers/tmr_1",
        None,
        "reader",
    ),
    (
        "stripe.create_terminal_reader",
        {"registration_code": "puppies-plug-could", "location": "tml_1"},
        "POST",
        "/v1/terminal/readers",
        {"registration_code": "puppies-plug-could", "location": "tml_1"},
        "reader",
    ),
    (
        "stripe.update_terminal_reader",
        {"reader_id": "tmr_1", "label": "Front desk"},
        "POST",
        "/v1/terminal/readers/tmr_1",
        {"label": "Front desk"},
        "reader",
    ),
    (
        "stripe.delete_terminal_reader",
        {"reader_id": "tmr_1"},
        "DELETE",
        "/v1/terminal/readers/tmr_1",
        None,
        "reader",
    ),
    (
        "stripe.process_terminal_payment_intent",
        {"reader_id": "tmr_1", "payment_intent": "pi_1"},
        "POST",
        "/v1/terminal/readers/tmr_1/process_payment_intent",
        {"payment_intent": "pi_1"},
        "reader",
    ),
    (
        "stripe.process_terminal_setup_intent",
        {"reader_id": "tmr_1", "setup_intent": "seti_1", "allow_redisplay": "always"},
        "POST",
        "/v1/terminal/readers/tmr_1/process_setup_intent",
        {"setup_intent": "seti_1", "allow_redisplay": "always"},
        "reader",
    ),
    (
        "stripe.collect_terminal_payment_method",
        {"reader_id": "tmr_1", "payment_intent": "pi_1"},
        "POST",
        "/v1/terminal/readers/tmr_1/collect_payment_method",
        {"payment_intent": "pi_1"},
        "reader",
    ),
    (
        "stripe.confirm_terminal_payment_intent",
        {"reader_id": "tmr_1", "payment_intent": "pi_1"},
        "POST",
        "/v1/terminal/readers/tmr_1/confirm_payment_intent",
        {"payment_intent": "pi_1"},
        "reader",
    ),
    (
        "stripe.refund_terminal_payment",
        {"reader_id": "tmr_1", "payment_intent": "pi_1", "amount": 100},
        "POST",
        "/v1/terminal/readers/tmr_1/refund_payment",
        {"payment_intent": "pi_1", "amount": "100"},
        "reader",
    ),
    (
        "stripe.set_terminal_reader_display",
        {"reader_id": "tmr_1", "type": "cart", "cart": {"currency": "usd", "total": 5}},
        "POST",
        "/v1/terminal/readers/tmr_1/set_reader_display",
        {"type": "cart", "cart[total]": "5"},
        "reader",
    ),
    (
        "stripe.collect_terminal_inputs",
        {"reader_id": "tmr_1", "inputs": [{"type": "email"}]},
        "POST",
        "/v1/terminal/readers/tmr_1/collect_inputs",
        {"inputs[0][type]": "email"},
        "reader",
    ),
    (
        "stripe.cancel_terminal_reader_action",
        {"reader_id": "tmr_1"},
        "POST",
        "/v1/terminal/readers/tmr_1/cancel_action",
        None,
        "reader",
    ),
    (
        "stripe.get_terminal_configuration",
        {"configuration_id": "tmc_1"},
        "GET",
        "/v1/terminal/configurations/tmc_1",
        None,
        "configuration",
    ),
    (
        "stripe.create_terminal_configuration",
        {"name": "Store", "offline": {"enabled": True}},
        "POST",
        "/v1/terminal/configurations",
        {"name": "Store", "offline[enabled]": "true"},
        "configuration",
    ),
    (
        "stripe.update_terminal_configuration",
        {"configuration_id": "tmc_1", "tipping": {"usd": {"percentages": [15, 20]}}},
        "POST",
        "/v1/terminal/configurations/tmc_1",
        {"tipping[usd][percentages][1]": "20"},
        "configuration",
    ),
    (
        "stripe.delete_terminal_configuration",
        {"configuration_id": "tmc_1"},
        "DELETE",
        "/v1/terminal/configurations/tmc_1",
        None,
        "configuration",
    ),
]

TERMINAL_LISTS = [
    ("stripe.list_terminal_locations", {}, "/v1/terminal/locations", {}, "locations"),
    (
        "stripe.list_terminal_readers",
        {"location": "tml_1", "status": "online"},
        "/v1/terminal/readers",
        {"location": "tml_1", "status": "online"},
        "readers",
    ),
    (
        "stripe.list_terminal_configurations",
        {"is_account_default": True},
        "/v1/terminal/configurations",
        {"is_account_default": "true"},
        "configurations",
    ),
]


class TestTerminal:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        TERMINAL_CASES,
        ids=[c[0] for c in TERMINAL_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key",
        TERMINAL_LISTS,
        ids=[c[0] for c in TERMINAL_LISTS],
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": True}
        result, call = _call(capability, {**params, "limit": 3}, body)
        _assert_request(call, "GET", path, {**sent, "limit": "3"})
        assert result[key][0]["id"] == "obj_1"
        assert result["has_more"] is True

    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "stripe.process_terminal_payment_intent",
                {"reader_id": "tmr_1", "payment_intent": "pi_1"},
            ),
            (
                "stripe.confirm_terminal_payment_intent",
                {"reader_id": "tmr_1", "payment_intent": "pi_1"},
            ),
            (
                "stripe.refund_terminal_payment",
                {"reader_id": "tmr_1", "payment_intent": "pi_1", "amount": 100},
            ),
        ],
    )
    def test_money_movers_send_idempotency_key(self, capability, params):
        params = {k: v for k, v in params.items() if k != "idempotency_key"}
        _, call = _call(capability, params)
        assert uuid.UUID(call.kwargs["headers"]["Idempotency-Key"]).version == 4
        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability)
        assert "idempotency_key" in cap["parameter_schema"]["required"]
        assert cap.get("destructive") is True

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("stripe.refund_terminal_payment", {"reader_id": "tmr_1"}),
            ("stripe.process_terminal_payment_intent", {"reader_id": "tmr_1"}),
            ("stripe.update_terminal_configuration", {"configuration_id": "tmc_1"}),
            ("stripe.create_terminal_location", {"display_name": "HQ"}),
        ],
    )
    def test_missing_fields(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_reader_id_is_escaped(self):
        _, call = _call(
            "stripe.cancel_terminal_reader_action", {"reader_id": "tmr_1/../x"}
        )
        assert (
            call.args[1]
            == f"{API_BASE}/v1/terminal/readers/tmr_1%2F..%2Fx/cancel_action"
        )


FINANCIAL_CONNECTIONS_CASES = [
    (
        "stripe.get_financial_connections_account",
        {"account_id": "fca_1"},
        "GET",
        "/v1/financial_connections/accounts/fca_1",
        None,
        "account",
    ),
    (
        "stripe.disconnect_financial_connections_account",
        {"account_id": "fca_1"},
        "POST",
        "/v1/financial_connections/accounts/fca_1/disconnect",
        None,
        "account",
    ),
    (
        "stripe.refresh_financial_connections_account",
        {"account_id": "fca_1", "features": ["balance"]},
        "POST",
        "/v1/financial_connections/accounts/fca_1/refresh",
        {"features[0]": "balance"},
        "account",
    ),
    (
        "stripe.subscribe_financial_connections_account",
        {"account_id": "fca_1", "features": ["transactions"]},
        "POST",
        "/v1/financial_connections/accounts/fca_1/subscribe",
        {"features[0]": "transactions"},
        "account",
    ),
    (
        "stripe.unsubscribe_financial_connections_account",
        {"account_id": "fca_1", "features": ["transactions"]},
        "POST",
        "/v1/financial_connections/accounts/fca_1/unsubscribe",
        {"features[0]": "transactions"},
        "account",
    ),
    (
        "stripe.get_financial_connections_transaction",
        {"transaction_id": "fctxn_1"},
        "GET",
        "/v1/financial_connections/transactions/fctxn_1",
        None,
        "transaction",
    ),
    (
        "stripe.get_financial_connections_session",
        {"session_id": "fcsess_1"},
        "GET",
        "/v1/financial_connections/sessions/fcsess_1",
        None,
        "session",
    ),
]

FINANCIAL_CONNECTIONS_LISTS = [
    (
        "stripe.list_financial_connections_accounts",
        {"account_holder": {"customer": "cus_1"}},
        "/v1/financial_connections/accounts",
        {"account_holder[customer]": "cus_1"},
        "accounts",
    ),
    (
        "stripe.list_financial_connections_account_owners",
        {"account_id": "fca_1", "ownership": "fcaowns_1"},
        "/v1/financial_connections/accounts/fca_1/owners",
        {"ownership": "fcaowns_1"},
        "owners",
    ),
    (
        "stripe.list_financial_connections_transactions",
        {"account": "fca_1", "transacted_at": {"gte": 10}},
        "/v1/financial_connections/transactions",
        {"account": "fca_1", "transacted_at[gte]": "10"},
        "transactions",
    ),
]


class TestFinancialConnections:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        FINANCIAL_CONNECTIONS_CASES,
        ids=[c[0] for c in FINANCIAL_CONNECTIONS_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key",
        FINANCIAL_CONNECTIONS_LISTS,
        ids=[c[0] for c in FINANCIAL_CONNECTIONS_LISTS],
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": True}
        result, call = _call(capability, {**params, "limit": 3}, body)
        _assert_request(call, "GET", path, {**sent, "limit": "3"})
        assert result[key][0]["id"] == "obj_1"
        assert result["has_more"] is True

    def test_session_drops_client_secret(self):
        result, _ = _call(
            "stripe.get_financial_connections_session",
            {"session_id": "fcsess_1"},
            {"id": "fcsess_1", "client_secret": "fcsess_1_secret_x"},
        )
        assert result["session"]["id"] == "fcsess_1"
        assert "client_secret" not in result["session"]

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("stripe.list_financial_connections_transactions", {}),
            (
                "stripe.list_financial_connections_account_owners",
                {"account_id": "fca_1"},
            ),
            ("stripe.refresh_financial_connections_account", {"account_id": "fca_1"}),
        ],
    )
    def test_missing_fields(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST


CLIMATE_CASES = [
    (
        "stripe.get_climate_order",
        {"order_id": "climorder_1"},
        "GET",
        "/v1/climate/orders/climorder_1",
        None,
        "order",
    ),
    (
        "stripe.create_climate_order",
        {"product": "climsku_1", "metric_tons": "0.5", "idempotency_key": "k1"},
        "POST",
        "/v1/climate/orders",
        {"product": "climsku_1", "metric_tons": "0.5"},
        "order",
    ),
    (
        "stripe.update_climate_order",
        {"order_id": "climorder_1", "beneficiary": {"public_name": "Acme"}},
        "POST",
        "/v1/climate/orders/climorder_1",
        {"beneficiary[public_name]": "Acme"},
        "order",
    ),
    (
        "stripe.cancel_climate_order",
        {"order_id": "climorder_1"},
        "POST",
        "/v1/climate/orders/climorder_1/cancel",
        None,
        "order",
    ),
    (
        "stripe.get_climate_product",
        {"product_id": "climsku_1"},
        "GET",
        "/v1/climate/products/climsku_1",
        None,
        "product",
    ),
    (
        "stripe.get_climate_supplier",
        {"supplier_id": "climsup_1"},
        "GET",
        "/v1/climate/suppliers/climsup_1",
        None,
        "supplier",
    ),
]

CLIMATE_LISTS = [
    ("stripe.list_climate_orders", {}, "/v1/climate/orders", {}, "orders"),
    ("stripe.list_climate_products", {}, "/v1/climate/products", {}, "products"),
    ("stripe.list_climate_suppliers", {}, "/v1/climate/suppliers", {}, "suppliers"),
]


class TestClimate:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        CLIMATE_CASES,
        ids=[c[0] for c in CLIMATE_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key",
        CLIMATE_LISTS,
        ids=[c[0] for c in CLIMATE_LISTS],
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": True}
        result, call = _call(capability, {**params, "limit": 3}, body)
        _assert_request(call, "GET", path, {**sent, "limit": "3"})
        assert result[key][0]["id"] == "obj_1"
        assert result["has_more"] is True

    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "stripe.create_climate_order",
                {"product": "climsku_1", "metric_tons": "0.5", "idempotency_key": "k1"},
            ),
        ],
    )
    def test_money_movers_send_idempotency_key(self, capability, params):
        params = {k: v for k, v in params.items() if k != "idempotency_key"}
        _, call = _call(capability, params)
        assert uuid.UUID(call.kwargs["headers"]["Idempotency-Key"]).version == 4
        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability)
        assert "idempotency_key" in cap["parameter_schema"]["required"]
        assert cap.get("destructive") is True

    def test_create_order_requires_amount_or_tons(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "stripe.create_climate_order", {"product": "climsku_1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


CONNECT_CASES = [
    (
        "stripe.create_connected_account",
        {"type": "express", "country": "US", "email": "a@b.c"},
        "POST",
        "/v1/accounts",
        {"type": "express", "country": "US", "email": "a@b.c"},
        "account",
    ),
    (
        "stripe.update_connected_account",
        {"account_id": "acct_1", "business_profile": {"name": "Shop"}},
        "POST",
        "/v1/accounts/acct_1",
        {"business_profile[name]": "Shop"},
        "account",
    ),
    (
        "stripe.delete_connected_account",
        {"account_id": "acct_1"},
        "DELETE",
        "/v1/accounts/acct_1",
        None,
        "account",
    ),
    (
        "stripe.reject_connected_account",
        {"account_id": "acct_1", "reason": "fraud_other"},
        "POST",
        "/v1/accounts/acct_1/reject",
        {"reason": "fraud_other"},
        "account",
    ),
    (
        "stripe.unreject_connected_account",
        {"account_id": "acct_1"},
        "POST",
        "/v1/accounts/acct_1/unreject",
        None,
        "account",
    ),
    (
        "stripe.get_account_capability",
        {"account_id": "acct_1", "capability": "card_payments"},
        "GET",
        "/v1/accounts/acct_1/capabilities/card_payments",
        None,
        "capability",
    ),
    (
        "stripe.update_account_capability",
        {"account_id": "acct_1", "capability": "transfers", "requested": True},
        "POST",
        "/v1/accounts/acct_1/capabilities/transfers",
        {"requested": "true"},
        "capability",
    ),
    (
        "stripe.get_account_person",
        {"account_id": "acct_1", "person_id": "person_1"},
        "GET",
        "/v1/accounts/acct_1/persons/person_1",
        None,
        "person",
    ),
    (
        "stripe.create_account_person",
        {"account_id": "acct_1", "first_name": "Ada", "relationship": {"owner": True}},
        "POST",
        "/v1/accounts/acct_1/persons",
        {"first_name": "Ada", "relationship[owner]": "true"},
        "person",
    ),
    (
        "stripe.update_account_person",
        {"account_id": "acct_1", "person_id": "person_1", "email": "a@b.c"},
        "POST",
        "/v1/accounts/acct_1/persons/person_1",
        {"email": "a@b.c"},
        "person",
    ),
    (
        "stripe.delete_account_person",
        {"account_id": "acct_1", "person_id": "person_1"},
        "DELETE",
        "/v1/accounts/acct_1/persons/person_1",
        None,
        "person",
    ),
    (
        "stripe.get_external_account",
        {"account_id": "acct_1", "external_account_id": "ba_1"},
        "GET",
        "/v1/accounts/acct_1/external_accounts/ba_1",
        None,
        "external_account",
    ),
    (
        "stripe.create_external_account",
        {"account_id": "acct_1", "external_account": "btok_1"},
        "POST",
        "/v1/accounts/acct_1/external_accounts",
        {"external_account": "btok_1"},
        "external_account",
    ),
    (
        "stripe.update_external_account",
        {
            "account_id": "acct_1",
            "external_account_id": "ba_1",
            "default_for_currency": True,
        },
        "POST",
        "/v1/accounts/acct_1/external_accounts/ba_1",
        {"default_for_currency": "true"},
        "external_account",
    ),
    (
        "stripe.delete_external_account",
        {"account_id": "acct_1", "external_account_id": "ba_1"},
        "DELETE",
        "/v1/accounts/acct_1/external_accounts/ba_1",
        None,
        "external_account",
    ),
    (
        "stripe.create_account_link",
        {
            "account": "acct_1",
            "type": "account_onboarding",
            "return_url": "https://x.test",
        },
        "POST",
        "/v1/account_links",
        {"account": "acct_1", "type": "account_onboarding"},
        "account_link",
    ),
    (
        "stripe.create_login_link",
        {"account_id": "acct_1"},
        "POST",
        "/v1/accounts/acct_1/login_links",
        None,
        "login_link",
    ),
    (
        "stripe.get_balance_settings",
        {},
        "GET",
        "/v1/balance_settings",
        None,
        "balance_settings",
    ),
    (
        "stripe.update_balance_settings",
        {"payments": {"payouts": {"schedule": {"interval": "daily"}}}},
        "POST",
        "/v1/balance_settings",
        {"payments[payouts][schedule][interval]": "daily"},
        "balance_settings",
    ),
]

CONNECT_LISTS = [
    (
        "stripe.list_account_persons",
        {"account_id": "acct_1", "relationship": {"owner": True}},
        "/v1/accounts/acct_1/persons",
        {"relationship[owner]": "true"},
        "persons",
    ),
    (
        "stripe.list_external_accounts",
        {"account_id": "acct_1", "object": "bank_account"},
        "/v1/accounts/acct_1/external_accounts",
        {"object": "bank_account"},
        "external_accounts",
    ),
]


class TestConnectAccounts:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        CONNECT_CASES,
        ids=[c[0] for c in CONNECT_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key",
        CONNECT_LISTS,
        ids=[c[0] for c in CONNECT_LISTS],
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": True}
        result, call = _call(capability, {**params, "limit": 3}, body)
        _assert_request(call, "GET", path, {**sent, "limit": "3"})
        assert result[key][0]["id"] == "obj_1"
        assert result["has_more"] is True

    def test_list_capabilities_sends_no_paging(self):
        body = {"data": [{"id": "card_payments"}], "has_more": False}
        result, call = _call(
            "stripe.list_account_capabilities", {"account_id": "acct_1"}, body
        )
        _assert_request(call, "GET", "/v1/accounts/acct_1/capabilities")
        assert not call.kwargs.get("params")
        assert result["capabilities"][0]["id"] == "card_payments"

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("stripe.update_connected_account", {"account_id": "acct_1"}),
            ("stripe.reject_connected_account", {"account_id": "acct_1"}),
            ("stripe.create_account_link", {"account": "acct_1"}),
            ("stripe.update_account_person", {"account_id": "a", "person_id": "p"}),
            ("stripe.update_balance_settings", {}),
        ],
    )
    def test_missing_fields(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestV2Events:
    DEST = {
        "id": "ed_1",
        "type": "webhook_endpoint",
        "webhook_endpoint": {"url": "https://x.test/h", "signing_secret": "whsec_1"},
    }

    def test_list_events(self):
        body = {
            "data": [{"id": "evt_1"}],
            "next_page_url": "/v2/core/events?page=pg_2&limit=5",
        }
        result, call = _call(
            "stripe.list_v2_events",
            {"object_id": "mtr_1", "types": ["a.b"], "limit": 5, "page": "pg_1"},
            body,
        )
        _assert_request(
            call,
            "GET",
            "/v2/core/events",
            {"object_id": "mtr_1", "types": ["a.b"], "limit": "5", "page": "pg_1"},
        )
        assert call.kwargs["headers"]["Stripe-Version"] == V2_API_VERSION
        assert result["events"][0]["id"] == "evt_1"
        assert result["next_page"] == "pg_2"

    def test_list_events_last_page(self):
        result, _ = _call(
            "stripe.list_v2_events", {}, {"data": [], "next_page_url": None}
        )
        assert result["next_page"] is None

    def test_get_event_honours_v2_pinned_version(self):
        session = fake_session([FakeResponse(200, json_body={"id": "evt_1"})])
        creds = {**_credentials(), "v2_api_version": "2027-01-01.x"}
        result = _adapter_with(session).execute(
            "stripe.get_v2_event", {"event_id": "evt_1"}, creds
        )
        call = session.request.call_args
        _assert_request(call, "GET", "/v2/core/events/evt_1")
        assert call.kwargs["headers"]["Stripe-Version"] == "2027-01-01.x"
        assert result["event"]["id"] == "evt_1"

    def test_v1_pin_does_not_reach_v2(self):
        session = fake_session([FakeResponse(200, json_body={"id": "evt_1"})])
        creds = {**_credentials(), "api_version": "2024-06-20"}
        _adapter_with(session).execute(
            "stripe.get_v2_event", {"event_id": "evt_1"}, creds
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Stripe-Version"] == V2_API_VERSION

    def test_create_sends_json_and_drops_secret(self):
        params = {
            "name": "Hooks",
            "type": "webhook_endpoint",
            "event_payload": "thin",
            "enabled_events": ["v1.billing.meter.error_report_triggered"],
            "webhook_endpoint": {"url": "https://x.test/h"},
        }
        result, call = _call("stripe.create_event_destination", params, self.DEST)
        _assert_request(call, "POST", "/v2/core/event_destinations")
        assert call.kwargs["json"] == params
        assert "data" not in call.kwargs
        assert result["event_destination"]["webhook_endpoint"] == {
            "url": "https://x.test/h"
        }

    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "stripe.create_event_destination",
                {
                    "name": "n",
                    "type": "webhook_endpoint",
                    "event_payload": "thin",
                    "enabled_events": ["e"],
                    "include": ["webhook_endpoint.signing_secret"],
                },
            ),
            (
                "stripe.update_event_destination",
                {
                    "event_destination_id": "ed_1",
                    "include": ["webhook_endpoint.signing_secret"],
                },
            ),
            ("stripe.update_event_destination", {"event_destination_id": "ed_1"}),
            ("stripe.create_event_destination", {"name": "n"}),
        ],
    )
    def test_rejects_bad_writes(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        result, call = _call(
            "stripe.update_event_destination",
            {"event_destination_id": "ed_1", "name": "N"},
            self.DEST,
        )
        _assert_request(call, "POST", "/v2/core/event_destinations/ed_1")
        assert call.kwargs["json"] == {"name": "N"}
        assert "signing_secret" not in result["event_destination"]["webhook_endpoint"]

    @pytest.mark.parametrize("action", ["disable", "enable"])
    def test_toggle(self, action):
        result, call = _call(
            f"stripe.{action}_event_destination",
            {"event_destination_id": "ed_1"},
            self.DEST,
        )
        _assert_request(call, "POST", f"/v2/core/event_destinations/ed_1/{action}")
        assert "signing_secret" not in result["event_destination"]["webhook_endpoint"]

    def test_ping(self):
        result, call = _call(
            "stripe.ping_event_destination",
            {"event_destination_id": "ed_1"},
            {"id": "evt_1", "type": "v2.core.event_destination.ping"},
        )
        _assert_request(call, "POST", "/v2/core/event_destinations/ed_1/ping")
        assert call.kwargs["json"] == {}
        assert call.kwargs["headers"]["Stripe-Version"] == V2_API_VERSION
        assert result["event"]["type"] == "v2.core.event_destination.ping"

    def test_delete(self):
        result, call = _call(
            "stripe.delete_event_destination",
            {"event_destination_id": "ed_1"},
            {"id": "ed_1"},
        )
        _assert_request(call, "DELETE", "/v2/core/event_destinations/ed_1")
        assert result["event_destination"]["id"] == "ed_1"

    def test_get_and_list_drop_secret(self):
        result, call = _call(
            "stripe.get_event_destination",
            {"event_destination_id": "ed_1", "include": ["webhook_endpoint.url"]},
            self.DEST,
        )
        _assert_request(
            call,
            "GET",
            "/v2/core/event_destinations/ed_1",
            {"include": ["webhook_endpoint.url"]},
        )
        assert "signing_secret" not in result["event_destination"]["webhook_endpoint"]
        body = {"data": [self.DEST], "next_page_url": None}
        result, call = _call("stripe.list_event_destinations", {}, body)
        _assert_request(call, "GET", "/v2/core/event_destinations")
        assert (
            "signing_secret" not in result["event_destinations"][0]["webhook_endpoint"]
        )


TEST_HELPERS_CASES = [
    (
        "stripe.fund_test_customer_cash_balance",
        {"customer_id": "cus_1", "amount": 500, "currency": "usd"},
        "POST",
        "/v1/test_helpers/customers/cus_1/fund_cash_balance",
        {"amount": "500", "currency": "usd"},
        "customer_cash_balance_transaction",
    ),
    (
        "stripe.expire_test_refund",
        {"refund_id": "re_1"},
        "POST",
        "/v1/test_helpers/refunds/re_1/expire",
        None,
        "refund",
    ),
    (
        "stripe.present_test_terminal_payment_method",
        {"reader_id": "tmr_1", "type": "card_present"},
        "POST",
        "/v1/test_helpers/terminal/readers/tmr_1/present_payment_method",
        {"type": "card_present"},
        "reader",
    ),
    (
        "stripe.create_test_confirmation_token",
        {"payment_method": "pm_card_visa"},
        "POST",
        "/v1/test_helpers/confirmation_tokens",
        {"payment_method": "pm_card_visa"},
        "confirmation_token",
    ),
]


class TestTestHelpers:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        TEST_HELPERS_CASES,
        ids=[c[0] for c in TEST_HELPERS_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "stripe.fund_test_customer_cash_balance",
                {"customer_id": "cus_1", "amount": 500, "currency": "usd"},
            ),
        ],
    )
    def test_money_movers_send_idempotency_key(self, capability, params):
        params = {k: v for k, v in params.items() if k != "idempotency_key"}
        _, call = _call(capability, params)
        assert uuid.UUID(call.kwargs["headers"]["Idempotency-Key"]).version == 4
        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability)
        assert "idempotency_key" in cap["parameter_schema"]["required"]
        assert cap.get("destructive") is True


PLANS_CASES = [
    ("stripe.get_plan", {"plan_id": "gold"}, "GET", "/v1/plans/gold", None, "plan"),
    (
        "stripe.create_plan",
        {"currency": "usd", "interval": "month", "product": "prod_1", "amount": 1200},
        "POST",
        "/v1/plans",
        {"currency": "usd", "interval": "month", "product": "prod_1", "amount": "1200"},
        "plan",
    ),
    (
        "stripe.update_plan",
        {"plan_id": "gold", "active": False},
        "POST",
        "/v1/plans/gold",
        {"active": "false"},
        "plan",
    ),
    (
        "stripe.delete_plan",
        {"plan_id": "gold"},
        "DELETE",
        "/v1/plans/gold",
        None,
        "plan",
    ),
    (
        "stripe.pause_subscription",
        {"subscription_id": "sub_1", "type": "subscription"},
        "POST",
        "/v1/subscriptions/sub_1/pause",
        {"type": "subscription"},
        "subscription",
    ),
    (
        "stripe.migrate_subscription",
        {"subscription_id": "sub_1", "billing_mode": {"type": "flexible"}},
        "POST",
        "/v1/subscriptions/sub_1/migrate",
        {"billing_mode[type]": "flexible"},
        "subscription",
    ),
]

PLANS_LISTS = [
    (
        "stripe.list_plans",
        {"product": "prod_1", "active": True, "created": {"gte": 1}},
        "/v1/plans",
        {"product": "prod_1", "active": "true", "created[gte]": "1"},
        "plans",
    ),
]


class TestPlansAndSubscriptionModes:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        PLANS_CASES,
        ids=[c[0] for c in PLANS_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key", PLANS_LISTS, ids=[c[0] for c in PLANS_LISTS]
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": True}
        result, call = _call(capability, {**params, "limit": 3}, body)
        _assert_request(call, "GET", path, {**sent, "limit": "3"})
        assert result[key][0]["id"] == "obj_1"
        assert result["has_more"] is True


TERMINAL_EXTRAS_CASES = [
    (
        "stripe.create_terminal_onboarding_link",
        {
            "link_type": "apple_terms_and_conditions",
            "link_options": {"apple_terms_and_conditions": {"allow_relinking": True}},
        },
        "POST",
        "/v1/terminal/onboarding_links",
        {
            "link_type": "apple_terms_and_conditions",
            "link_options[apple_terms_and_conditions][allow_relinking]": "true",
        },
        "onboarding_link",
    ),
    (
        "stripe.succeed_test_terminal_input_collection",
        {"reader_id": "tmr_1", "skip_non_required_inputs": "none"},
        "POST",
        "/v1/test_helpers/terminal/readers/tmr_1/succeed_input_collection",
        {"skip_non_required_inputs": "none"},
        "reader",
    ),
    (
        "stripe.timeout_test_terminal_input_collection",
        {"reader_id": "tmr_1"},
        "POST",
        "/v1/test_helpers/terminal/readers/tmr_1/timeout_input_collection",
        None,
        "reader",
    ),
]


class TestTerminalExtras:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        TERMINAL_EXTRAS_CASES,
        ids=[c[0] for c in TERMINAL_EXTRAS_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"


PAYMENT_RECORDS_CASES = [
    (
        "stripe.get_payment_record",
        {"payment_record_id": "pr_1"},
        "GET",
        "/v1/payment_records/pr_1",
        None,
        "payment_record",
    ),
    (
        "stripe.report_payment",
        {
            "amount_requested": {"currency": "usd", "value": 1000},
            "initiated_at": 1730253453,
            "payment_method_details": {"type": "custom"},
            "processor_details": {"type": "custom"},
            "outcome": "guaranteed",
        },
        "POST",
        "/v1/payment_records/report_payment",
        {
            "amount_requested[value]": "1000",
            "initiated_at": "1730253453",
            "payment_method_details[type]": "custom",
            "processor_details[type]": "custom",
            "outcome": "guaranteed",
        },
        "payment_record",
    ),
    (
        "stripe.report_payment_attempt",
        {"payment_record_id": "pr_1", "initiated_at": 1730253425},
        "POST",
        "/v1/payment_records/pr_1/report_payment_attempt",
        {"initiated_at": "1730253425"},
        "payment_record",
    ),
    (
        "stripe.report_payment_attempt_canceled",
        {"payment_record_id": "pr_1", "canceled_at": 5},
        "POST",
        "/v1/payment_records/pr_1/report_payment_attempt_canceled",
        {"canceled_at": "5"},
        "payment_record",
    ),
    (
        "stripe.report_payment_attempt_failed",
        {"payment_record_id": "pr_1", "failed_at": 5},
        "POST",
        "/v1/payment_records/pr_1/report_payment_attempt_failed",
        {"failed_at": "5"},
        "payment_record",
    ),
    (
        "stripe.report_payment_attempt_guaranteed",
        {"payment_record_id": "pr_1", "guaranteed_at": 5},
        "POST",
        "/v1/payment_records/pr_1/report_payment_attempt_guaranteed",
        {"guaranteed_at": "5"},
        "payment_record",
    ),
    (
        "stripe.report_payment_attempt_informational",
        {"payment_record_id": "pr_1", "description": "d"},
        "POST",
        "/v1/payment_records/pr_1/report_payment_attempt_informational",
        {"description": "d"},
        "payment_record",
    ),
    (
        "stripe.report_payment_refund",
        {
            "payment_record_id": "pr_1",
            "outcome": "refunded",
            "processor_details": {"type": "custom"},
            "amount": {"currency": "usd", "value": 1000},
        },
        "POST",
        "/v1/payment_records/pr_1/report_refund",
        {
            "outcome": "refunded",
            "processor_details[type]": "custom",
            "amount[value]": "1000",
        },
        "payment_record",
    ),
    (
        "stripe.get_payment_attempt_record",
        {"payment_attempt_record_id": "par_1"},
        "GET",
        "/v1/payment_attempt_records/par_1",
        None,
        "payment_attempt_record",
    ),
]

PAYMENT_RECORDS_LISTS = [
    (
        "stripe.list_payment_records",
        {"created_after": 1700000000, "ending_before": "pr_9"},
        "/v1/payment_records",
        {"created_after": 1700000000, "ending_before": "pr_9"},
        "payment_records",
    ),
    (
        "stripe.list_payment_attempt_records",
        {"payment_record": "pr_1"},
        "/v1/payment_attempt_records",
        {"payment_record": "pr_1"},
        "payment_attempt_records",
    ),
]


class TestPaymentRecords:
    @pytest.mark.parametrize(
        "capability,params,method,path,sent,key",
        PAYMENT_RECORDS_CASES,
        ids=[c[0] for c in PAYMENT_RECORDS_CASES],
    )
    def test_calls(self, capability, params, method, path, sent, key):
        result, call = _call(capability, params, {"id": "obj_1"})
        _assert_request(call, method, path, sent)
        assert result[key]["id"] == "obj_1"

    @pytest.mark.parametrize(
        "capability,params,path,sent,key",
        PAYMENT_RECORDS_LISTS,
        ids=[c[0] for c in PAYMENT_RECORDS_LISTS],
    )
    def test_lists(self, capability, params, path, sent, key):
        body = {"data": [{"id": "obj_1"}], "has_more": True}
        result, call = _call(capability, {**params, "limit": 3}, body)
        _assert_request(call, "GET", path, {**sent, "limit": "3"})
        assert result[key][0]["id"] == "obj_1"
        assert result["has_more"] is True

    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "stripe.report_payment",
                {
                    "amount_requested": {"currency": "usd", "value": 1000},
                    "initiated_at": 1730253453,
                    "payment_method_details": {"type": "custom"},
                    "processor_details": {"type": "custom"},
                    "outcome": "guaranteed",
                },
            ),
            (
                "stripe.report_payment_attempt",
                {"payment_record_id": "pr_1", "initiated_at": 1730253425},
            ),
            (
                "stripe.report_payment_refund",
                {
                    "payment_record_id": "pr_1",
                    "outcome": "refunded",
                    "processor_details": {"type": "custom"},
                    "amount": {"currency": "usd", "value": 1000},
                },
            ),
        ],
    )
    def test_money_movers_send_idempotency_key(self, capability, params):
        params = {k: v for k, v in params.items() if k != "idempotency_key"}
        _, call = _call(capability, params)
        assert uuid.UUID(call.kwargs["headers"]["Idempotency-Key"]).version == 4
        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability)
        assert "idempotency_key" in cap["parameter_schema"]["required"]
        assert cap.get("destructive") is True

    def test_attempt_list_requires_payment_record(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("stripe.list_payment_attempt_records", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_attempt_records_page_forward_only(self):
        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "stripe.list_payment_attempt_records"
        )
        assert "ending_before" not in cap["parameter_schema"]["properties"]
        _, call = _call(
            "stripe.list_payment_attempt_records",
            {
                "payment_record": "pr_1",
                "starting_after": "pa_1",
                "ending_before": "pa_9",
            },
            {"data": []},
        )
        assert call.kwargs["params"]["starting_after"] == "pa_1"
        assert "ending_before" not in call.kwargs["params"]

    def test_report_payment_rejects_missing_amount(self):
        adapter = _adapter_with(fake_session([]))
        params = {
            "initiated_at": 1,
            "payment_method_details": {"type": "custom"},
            "processor_details": {"type": "custom"},
        }
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("stripe.report_payment", params, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestAccountsV2:
    def test_list_accounts(self):
        body = {
            "data": [{"id": "acct_1"}],
            "next_page_url": "/v2/core/accounts?page=p2",
        }
        result, call = _call(
            "stripe.list_v2_accounts",
            {"applied_configurations": ["customer"], "closed": False, "limit": 2},
            body,
        )
        _assert_request(
            call,
            "GET",
            "/v2/core/accounts",
            {"applied_configurations": ["customer"], "closed": "false", "limit": "2"},
        )
        assert call.kwargs["headers"]["Stripe-Version"] == V2_API_VERSION
        assert result["accounts"][0]["id"] == "acct_1"
        assert result["next_page"] == "p2"

    def test_get_account_with_include(self):
        result, call = _call(
            "stripe.get_v2_account",
            {"account_id": "acct_1", "include": ["identity"]},
            {"id": "acct_1"},
        )
        _assert_request(
            call, "GET", "/v2/core/accounts/acct_1", {"include": ["identity"]}
        )
        assert result["account"]["id"] == "acct_1"

    def test_create_account_sends_json(self):
        params = {
            "display_name": "Furever",
            "identity": {"country": "us", "entity_type": "company"},
            "include": ["identity"],
            "idempotency_key": "k1",
        }
        result, call = _call("stripe.create_v2_account", params, {"id": "acct_1"})
        _assert_request(call, "POST", "/v2/core/accounts")
        assert call.kwargs["json"] == {
            "display_name": "Furever",
            "identity": {"country": "us", "entity_type": "company"},
            "include": ["identity"],
        }
        assert call.kwargs["headers"]["Idempotency-Key"] == "k1"
        assert result["account"]["id"] == "acct_1"

    def test_update_account(self):
        _, call = _call(
            "stripe.update_v2_account",
            {"account_id": "acct_1", "contact_email": "a@x.test"},
            {"id": "acct_1"},
        )
        _assert_request(call, "POST", "/v2/core/accounts/acct_1")
        assert call.kwargs["json"] == {"contact_email": "a@x.test"}

    def test_close_account(self):
        _, call = _call(
            "stripe.close_v2_account",
            {"account_id": "acct_1", "applied_configurations": ["merchant"]},
            {"id": "acct_1"},
        )
        _assert_request(call, "POST", "/v2/core/accounts/acct_1/close")
        assert call.kwargs["json"] == {"applied_configurations": ["merchant"]}

    def test_persons_crud(self):
        body = {"data": [{"id": "person_1"}], "next_page_url": None}
        result, call = _call(
            "stripe.list_v2_account_persons", {"account_id": "acct_1"}, body
        )
        _assert_request(call, "GET", "/v2/core/accounts/acct_1/persons")
        assert result["persons"][0]["id"] == "person_1"
        assert result["next_page"] is None

        ids = {"account_id": "acct_1", "person_id": "person_1"}
        result, call = _call("stripe.get_v2_account_person", ids, {"id": "person_1"})
        _assert_request(call, "GET", "/v2/core/accounts/acct_1/persons/person_1")
        assert result["person"]["id"] == "person_1"

        _, call = _call(
            "stripe.create_v2_account_person",
            {
                "account_id": "acct_1",
                "given_name": "Jenny",
                "relationship": {"owner": True},
            },
            {"id": "person_1"},
        )
        _assert_request(call, "POST", "/v2/core/accounts/acct_1/persons")
        assert call.kwargs["json"] == {
            "given_name": "Jenny",
            "relationship": {"owner": True},
        }

        _, call = _call(
            "stripe.update_v2_account_person",
            {**ids, "surname": "Rosen"},
            {"id": "person_1"},
        )
        _assert_request(call, "POST", "/v2/core/accounts/acct_1/persons/person_1")
        assert call.kwargs["json"] == {"surname": "Rosen"}

        result, call = _call("stripe.delete_v2_account_person", ids, {"id": "person_1"})
        _assert_request(call, "DELETE", "/v2/core/accounts/acct_1/persons/person_1")
        assert result["person"]["id"] == "person_1"

    def test_account_link(self):
        use_case = {
            "type": "account_onboarding",
            "account_onboarding": {"refresh_url": "https://x.test/r"},
        }
        result, call = _call(
            "stripe.create_v2_account_link",
            {"account": "acct_1", "use_case": use_case},
            {"url": "https://connect.stripe.com/x"},
        )
        _assert_request(call, "POST", "/v2/core/account_links")
        assert call.kwargs["json"] == {"account": "acct_1", "use_case": use_case}
        assert result["account_link"]["url"] == "https://connect.stripe.com/x"

    def test_person_path_is_escaped(self):
        _, call = _call(
            "stripe.get_v2_account_person",
            {"account_id": "acct_1", "person_id": "../x"},
            {"id": "p"},
        )
        assert call.args[1] == f"{API_BASE}/v2/core/accounts/acct_1/persons/..%2Fx"

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("stripe.update_v2_account", {"account_id": "acct_1"}),
            (
                "stripe.update_v2_account_person",
                {"account_id": "acct_1", "person_id": "p"},
            ),
            ("stripe.create_v2_account_link", {"account": "acct_1"}),
            ("stripe.get_v2_account", {"account_id": ".."}),
        ],
    )
    def test_rejects_bad_calls(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestV2MeterEvents:
    def test_meter_event_sends_json_and_key(self):
        params = {
            "event_name": "ai_search_api",
            "payload": {"stripe_customer_id": "cus_1", "value": "25"},
            "identifier": "idmp_1",
            "timestamp": "2026-10-01T00:00:00Z",
        }
        result, call = _call(
            "stripe.create_v2_billing_meter_event", params, {"identifier": "idmp_1"}
        )
        _assert_request(call, "POST", "/v2/billing/meter_events")
        assert call.kwargs["json"] == params
        headers = call.kwargs["headers"]
        assert headers["Stripe-Version"] == V2_API_VERSION
        assert uuid.UUID(headers["Idempotency-Key"]).version == 4
        assert result["meter_event"]["identifier"] == "idmp_1"

    def test_adjustment(self):
        params = {
            "event_name": "ai_search_api",
            "type": "cancel",
            "cancel": {"identifier": "idmp_1"},
            "idempotency_key": "k1",
        }
        result, call = _call(
            "stripe.create_v2_billing_meter_event_adjustment", params, {"id": "adj_1"}
        )
        _assert_request(call, "POST", "/v2/billing/meter_event_adjustments")
        assert call.kwargs["json"] == {
            "event_name": "ai_search_api",
            "type": "cancel",
            "cancel": {"identifier": "idmp_1"},
        }
        assert call.kwargs["headers"]["Idempotency-Key"] == "k1"
        assert result["meter_event_adjustment"]["id"] == "adj_1"

    @pytest.mark.parametrize(
        "capability",
        [
            "stripe.create_v2_billing_meter_event",
            "stripe.create_v2_billing_meter_event_adjustment",
        ],
    )
    def test_requires_idempotency_key_in_schema(self, capability):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability)
        assert "idempotency_key" in cap["parameter_schema"]["required"]
        assert cap.get("destructive") is True

    def test_meter_event_requires_payload(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "stripe.create_v2_billing_meter_event",
                {"event_name": "e"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_events_created_filter(self):
        body = {"data": [], "next_page_url": None}
        _, call = _call(
            "stripe.list_v2_events",
            {"created": {"gte": "2026-10-01T00:00:00Z", "lt": "2026-10-02T00:00:00Z"}},
            body,
        )
        _assert_request(
            call,
            "GET",
            "/v2/core/events",
            {
                "created[gte]": "2026-10-01T00:00:00Z",
                "created[lt]": "2026-10-02T00:00:00Z",
            },
        )
