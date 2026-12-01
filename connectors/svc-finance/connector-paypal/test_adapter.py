"""Tests for the PayPal adapter."""

import json
import uuid

import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import LIVE_BASE, SANDBOX_BASE, PayPalAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> PayPalAdapter:
    adapter = PayPalAdapter()
    bound = session
    adapter._http_factory = lambda base, session=None: HTTPClient(
        base_url=base, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(**overrides) -> dict:
    base = {"access_token": "TOK"}
    base.update(overrides)
    return base


# ---- env / auth ------------------------------------------------------------


class TestEnvironment:
    def test_sandbox_default(self):
        session = fake_session([FakeResponse(200, json_body={"id": "X"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.create_order",
            {"amount": 10},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url.startswith(SANDBOX_BASE)

    def test_live(self):
        session = fake_session([FakeResponse(200, json_body={"id": "X"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.create_order",
            {"amount": 10, "environment": "live"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url.startswith(LIVE_BASE)

    def test_request_id_header(self):
        session = fake_session([FakeResponse(200, json_body={"id": "X"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.create_order",
            {"amount": 10, "request_id": "rid-1"},
            _credentials(),
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["PayPal-Request-Id"] == "rid-1"


# ---- orders ----------------------------------------------------------------


class TestOrders:
    def test_create_synthesizes_unit(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "ORDER1",
                        "status": "CREATED",
                        "intent": "CAPTURE",
                        "links": [
                            {
                                "rel": "approve",
                                "href": "https://www.sandbox.paypal.com/checkoutnow?token=ORDER1",
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.create_order",
            {"amount": 12.50, "currency_code": "USD"},
            _credentials(),
        )
        assert result["order"]["id"] == "ORDER1"
        body = session.request.call_args.kwargs["json"]
        assert body["intent"] == "CAPTURE"
        assert body["purchase_units"][0]["amount"] == {
            "currency_code": "USD",
            "value": "12.5",
        }

    def test_create_with_explicit_units(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "X", "status": "CREATED"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.create_order",
            {
                "purchase_units": [
                    {
                        "amount": {"currency_code": "USD", "value": "100.00"},
                        "description": "x",
                    }
                ]
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["purchase_units"][0]["description"] == "x"

    def test_bad_intent(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "paypal.create_order",
                {"intent": "WHATEVER", "amount": 5},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_order(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "X", "status": "APPROVED"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("paypal.get_order", {"order_id": "X"}, _credentials())
        assert result["order"]["status"] == "APPROVED"

    def test_capture(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "X", "status": "COMPLETED"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.capture_order", {"order_id": "X"}, _credentials()
        )
        assert result["order"]["status"] == "COMPLETED"
        url = session.request.call_args.args[1]
        assert url.endswith("/v2/checkout/orders/X/capture")


# ---- transactions / payouts ------------------------------------------------


class TestReporting:
    def test_list_transactions(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "transaction_details": [
                            {"transaction_info": {"transaction_id": "T1"}}
                        ],
                        "total_pages": 1,
                        "total_items": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.list_transactions",
            {
                "start_date": "2026-04-01T00:00:00Z",
                "end_date": "2026-04-30T23:59:59Z",
            },
            _credentials(),
        )
        assert len(result["transactions"]) == 1

    def test_list_transactions_forwards_page_and_filters(self):
        session = _ok({"transaction_details": [], "total_pages": 3})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.list_transactions",
            {
                "start_date": "2026-04-01T00:00:00Z",
                "end_date": "2026-04-30T23:59:59Z",
                "page": 2,
                "transaction_status": "S",
                "transaction_amount": "[500 TO 1005]",
                "transaction_currency": "EUR",
                "balance_affecting_records_only": "N",
                "store_id": "",
            },
            _credentials(),
        )
        method, url, kw = _sent(session)
        assert method == "GET"
        assert url.endswith("/v1/reporting/transactions")
        assert kw["params"] == {
            "start_date": "2026-04-01T00:00:00Z",
            "end_date": "2026-04-30T23:59:59Z",
            "fields": "all",
            "page_size": "100",
            "page": "2",
            "transaction_status": "S",
            "transaction_amount": "[500 TO 1005]",
            "transaction_currency": "EUR",
            "balance_affecting_records_only": "N",
        }
        assert result["total_pages"] == 3


class TestPayouts:
    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "batch_header": {
                            "payout_batch_id": "BATCH1",
                            "batch_status": "PENDING",
                            "sender_batch_header": {"sender_batch_id": "abc"},
                        },
                        "items": [{"payout_item_id": "I1"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.create_payout",
            {
                "sender_batch_id": "abc",
                "items": [{"amount": 50, "receiver": "alice@example.com"}],
            },
            _credentials(),
        )
        assert result["payout"]["batch_id"] == "BATCH1"
        body = session.request.call_args.kwargs["json"]
        assert body["sender_batch_header"]["sender_batch_id"] == "abc"
        assert body["items"][0]["amount"] == {"value": "50", "currency": "USD"}

    def test_create_no_items(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("paypal.create_payout", {"items": []}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "batch_header": {
                            "payout_batch_id": "BATCH1",
                            "batch_status": "SUCCESS",
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.get_payout", {"batch_id": "BATCH1"}, _credentials()
        )
        assert result["payout"]["status"] == "SUCCESS"


# ---- auth -----------------------------------------------------------------


class TestAuth:
    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("paypal.create_order", {"amount": 5}, {})
        assert exc.value.code == BAD_REQUEST


# ---- verify ----------------------------------------------------------------


class TestVerify:
    def test_verify_ok_with_one_userinfo_request(self):
        session = fake_session([FakeResponse(200, json_body={"user_id": "PPID-1"})])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "paypal.get_userinfo"
        assert result["error_code"] == ""
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{SANDBOX_BASE}/v1/identity/oauth2/userinfo"
        assert call.kwargs["params"] == {"schema": "paypalv1.1"}

    def test_verify_live_environment(self):
        session = fake_session([FakeResponse(200, json_body={"user_id": "PPID-1"})])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials(environment="live"))
        assert result["verified"] is True
        url = session.request.call_args.args[1]
        assert url.startswith(LIVE_BASE)

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": "invalid_token"})]
        )
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert result["verified_capability_id"] == "paypal.get_userinfo"
        assert session.request.call_count == 1

    def test_verify_probe_is_declared_and_not_destructive(self):
        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        assert "paypal.get_userinfo" in by_id
        assert not by_id["paypal.get_userinfo"].get("destructive")


# ---- shared helpers for expanded coverage ---------------------------------


def _ok(body=None, status=200):
    return fake_session([FakeResponse(status, json_body=body)])


def _sent(session):
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


# ---- capability declarations ----------------------------------------------


class TestDeclarations:
    def test_every_capability_has_a_handler(self):
        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as e:
                assert "unknown capability" not in e.message

    def test_ids_are_unique(self):
        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))

    def test_payout_scope_has_no_services_segment(self):
        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        for cid in ("paypal.get_payout_item", "paypal.cancel_payout_item"):
            assert by_id[cid]["required_scopes"] == [
                "https://uri.paypal.com/payments/payouts"
            ]

    def test_every_capability_listed_under_a_service_scope(self):
        options = CAPABILITIES[0]["scope_options"]
        for cap in CAPABILITIES:
            cid = cap["capability_id"]
            holders = [o["scope"] for o in options if cid in o["capabilities"]]
            assert "openid" in holders
            for scope in cap["required_scopes"]:
                assert scope in holders

    def test_param_descriptions_are_ui_copy(self):
        def walk(node):
            if isinstance(node, dict):
                desc = node.get("description")
                if isinstance(desc, str):
                    assert len(desc) <= 100, desc
                    assert "—" not in desc and "–" not in desc, desc
                for value in node.values():
                    walk(value)
            elif isinstance(node, list):
                for value in node:
                    walk(value)

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"])

    def test_writes_are_not_read(self):
        reads = ("get_", "list_", "search_")
        read_only_posts = {"generate_invoice_qr_code", "verify_webhook_signature"}
        for cap in CAPABILITIES:
            action = cap["capability_id"].split(".", 1)[1]
            if action in read_only_posts or action.startswith(reads):
                assert cap["effect"] == "read", cap["capability_id"]
                assert not cap.get("destructive"), cap["capability_id"]
            else:
                assert cap["effect"] in ("write", "destructive"), cap["capability_id"]


# ---- orders (expanded) -----------------------------------------------------


class TestOrderActions:
    def test_update_order_sends_patch(self):
        session = _ok(status=204)
        adapter = _adapter_with(session)
        ops = [{"op": "replace", "path": "/purchase_units/@reference_id=='d'/amount"}]
        result = adapter.execute(
            "paypal.update_order",
            {"order_id": "O1", "operations": ops},
            _credentials(),
        )
        method, url, kw = _sent(session)
        assert method == "PATCH"
        assert url == f"{SANDBOX_BASE}/v2/checkout/orders/O1"
        assert kw["json"] == ops
        assert result == {"order_id": "O1", "updated": True}

    def test_update_order_rejects_bad_op(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "paypal.update_order",
                {"order_id": "O1", "operations": [{"op": "drop", "path": "/x"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("bad", ["../x", "a/b", "id?x=1", "", "x" * 129])
    def test_path_ids_are_validated(self, bad):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("paypal.get_capture", {"capture_id": bad}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_confirm_payment_source(self):
        session = _ok({"id": "O1", "status": "APPROVED"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.confirm_order_payment_source",
            {"order_id": "O1", "payment_source": {"paypal": {}}},
            _credentials(),
        )
        method, url, kw = _sent(session)
        assert method == "POST"
        assert url.endswith("/v2/checkout/orders/O1/confirm-payment-source")
        assert kw["json"] == {"payment_source": {"paypal": {}}}
        assert result["order"]["status"] == "APPROVED"

    def test_authorize_order_generates_request_id(self):
        session = _ok({"id": "O1", "status": "COMPLETED", "intent": "AUTHORIZE"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.authorize_order", {"order_id": "O1"}, _credentials()
        )
        method, url, kw = _sent(session)
        assert method == "POST"
        assert url.endswith("/v2/checkout/orders/O1/authorize")
        assert uuid.UUID(kw["headers"]["PayPal-Request-Id"]).version == 4
        assert result["order"]["intent"] == "AUTHORIZE"

    def test_add_tracking(self):
        session = _ok({"id": "O1", "status": "COMPLETED"})
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.add_order_tracking",
            {
                "order_id": "O1",
                "capture_id": "C1",
                "tracking_number": "1Z",
                "carrier": "UPS",
                "notify_payer": False,
            },
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v2/checkout/orders/O1/track")
        assert kw["json"] == {
            "capture_id": "C1",
            "tracking_number": "1Z",
            "carrier": "UPS",
            "notify_payer": False,
        }

    def test_update_tracker(self):
        session = _ok(status=204)
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.update_order_tracker",
            {
                "order_id": "O1",
                "tracker_id": "C1-1Z",
                "operations": [
                    {"op": "replace", "path": "/status", "value": "CANCELLED"}
                ],
            },
            _credentials(),
        )
        method, url, _ = _sent(session)
        assert method == "PATCH"
        assert url.endswith("/v2/checkout/orders/O1/trackers/C1-1Z")


# ---- payments v2 -----------------------------------------------------------


class TestPayments:
    def test_get_authorization_flattens_links(self):
        session = _ok(
            {
                "id": "A1",
                "status": "CREATED",
                "links": [{"rel": "capture", "href": "https://x/capture"}],
            }
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.get_authorization", {"authorization_id": "A1"}, _credentials()
        )
        method, url, _ = _sent(session)
        assert method == "GET"
        assert url.endswith("/v2/payments/authorizations/A1")
        assert result["authorization"]["links"] == {"capture": "https://x/capture"}

    def test_capture_authorization_partial(self):
        session = _ok({"id": "C1", "status": "COMPLETED"}, status=201)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.capture_authorization",
            {
                "authorization_id": "A1",
                "amount": "5.00",
                "currency_code": "EUR",
                "final_capture": False,
                "request_id": "cap-1",
            },
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v2/payments/authorizations/A1/capture")
        assert kw["json"] == {
            "final_capture": False,
            "amount": {"currency_code": "EUR", "value": "5.00"},
        }
        assert kw["headers"]["PayPal-Request-Id"] == "cap-1"
        assert result["capture"]["id"] == "C1"

    def test_reauthorize(self):
        session = _ok({"id": "A2", "status": "CREATED"}, status=201)
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.reauthorize_authorization",
            {"authorization_id": "A1", "amount": 10},
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v2/payments/authorizations/A1/reauthorize")
        assert kw["json"] == {"amount": {"currency_code": "USD", "value": "10"}}
        assert "PayPal-Request-Id" in kw["headers"]

    def test_void_handles_no_content(self):
        session = _ok(status=204)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.void_authorization", {"authorization_id": "A1"}, _credentials()
        )
        method, url, kw = _sent(session)
        assert method == "POST"
        assert url.endswith("/v2/payments/authorizations/A1/void")
        assert "json" not in kw
        assert result["voided"] is True

    def test_get_capture(self):
        session = _ok({"id": "C1", "status": "COMPLETED"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.get_capture", {"capture_id": "C1"}, _credentials()
        )
        assert _sent(session)[1].endswith("/v2/payments/captures/C1")
        assert result["capture"]["status"] == "COMPLETED"

    def test_refund_full_sends_empty_body(self):
        session = _ok({"id": "R1", "status": "COMPLETED"}, status=201)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.refund_capture", {"capture_id": "C1"}, _credentials()
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v2/payments/captures/C1/refund")
        assert kw["json"] == {}
        assert uuid.UUID(kw["headers"]["PayPal-Request-Id"]).version == 4
        assert result["refund"]["id"] == "R1"

    def test_refund_rejects_oversized_request_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "paypal.refund_capture",
                {"capture_id": "C1", "request_id": "x" * 109},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_refund(self):
        session = _ok({"id": "R1"})
        adapter = _adapter_with(session)
        adapter.execute("paypal.get_refund", {"refund_id": "R1"}, _credentials())
        assert _sent(session)[1].endswith("/v2/payments/refunds/R1")


class TestPayoutItems:
    def test_get_item(self):
        session = _ok({"payout_item_id": "I1", "transaction_status": "UNCLAIMED"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.get_payout_item", {"payout_item_id": "I1"}, _credentials()
        )
        method, url, _ = _sent(session)
        assert method == "GET"
        assert url.endswith("/v1/payments/payouts-item/I1")
        assert result["payout_item"]["transaction_status"] == "UNCLAIMED"

    def test_cancel_item(self):
        session = _ok({"payout_item_id": "I1", "transaction_status": "RETURNED"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.cancel_payout_item", {"payout_item_id": "I1"}, _credentials()
        )
        method, url, _ = _sent(session)
        assert method == "POST"
        assert url.endswith("/v1/payments/payouts-item/I1/cancel")
        assert result["payout_item"]["transaction_status"] == "RETURNED"


class TestBalancesAndIdentity:
    def test_get_balances(self):
        session = _ok(
            {
                "balances": [{"currency": "USD", "primary": True}],
                "account_id": "ACC",
                "as_of_time": "2026-10-01T00:00:00Z",
            }
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.get_balances",
            {"currency_code": "USD"},
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/reporting/balances")
        assert kw["params"] == {"currency_code": "USD"}
        assert result["balances"][0]["currency"] == "USD"
        assert result["account_id"] == "ACC"

    def test_get_userinfo(self):
        session = _ok(
            {"user_id": "https://www.paypal.com/webapps/auth/identity/user/X"}
        )
        adapter = _adapter_with(session)
        result = adapter.execute("paypal.get_userinfo", {}, _credentials())
        _, url, kw = _sent(session)
        assert url.endswith("/v1/identity/oauth2/userinfo")
        assert kw["params"] == {"schema": "paypalv1.1"}
        assert "user_id" in result["user"]


# ---- invoicing -------------------------------------------------------------


class TestInvoicing:
    def test_list_invoices(self):
        session = _ok(
            {
                "items": [{"id": "INV2-AAAA", "links": [{"rel": "self", "href": "h"}]}],
                "total_items": 1,
                "total_pages": 1,
            }
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.list_invoices",
            {"page": 2, "page_size": 500, "total_required": True},
            _credentials(),
        )
        method, url, kw = _sent(session)
        assert method == "GET"
        assert url.endswith("/v2/invoicing/invoices")
        assert kw["params"] == {
            "page": "2",
            "page_size": "100",
            "total_required": "true",
        }
        assert result["invoices"][0] == {"id": "INV2-AAAA", "links": {"self": "h"}}
        assert result["total_items"] == 1

    def test_search_invoices(self):
        session = _ok({"items": [], "total_items": 0})
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.search_invoices",
            {"status": ["SENT"], "recipient_email": "b@example.com", "page_size": 5},
            _credentials(),
        )
        method, url, kw = _sent(session)
        assert method == "POST"
        assert url.endswith("/v2/invoicing/search-invoices")
        assert kw["json"] == {"recipient_email": "b@example.com", "status": ["SENT"]}
        assert kw["params"] == {"page_size": "5"}

    def test_get_invoice(self):
        session = _ok({"id": "INV2-AAAA", "status": "DRAFT"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.get_invoice", {"invoice_id": "INV2-AAAA"}, _credentials()
        )
        assert _sent(session)[1].endswith("/v2/invoicing/invoices/INV2-AAAA")
        assert result["invoice"]["status"] == "DRAFT"

    def test_create_invoice(self):
        session = _ok({"id": "INV2-AAAA", "status": "DRAFT"}, status=201)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.create_invoice",
            {
                "detail": {"currency_code": "USD"},
                "items": [{"name": "x", "quantity": "1"}],
            },
            _credentials(),
        )
        method, url, kw = _sent(session)
        assert method == "POST"
        assert url.endswith("/v2/invoicing/invoices")
        assert kw["json"] == {
            "detail": {"currency_code": "USD"},
            "items": [{"name": "x", "quantity": "1"}],
        }
        assert kw["headers"]["Prefer"] == "return=representation"
        assert result["invoice"]["id"] == "INV2-AAAA"

    def test_update_invoice(self):
        session = _ok({"id": "INV2-AAAA"})
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.update_invoice",
            {
                "invoice_id": "INV2-AAAA",
                "detail": {"currency_code": "USD"},
                "send_to_recipient": False,
            },
            _credentials(),
        )
        method, url, kw = _sent(session)
        assert method == "PUT"
        assert url.endswith("/v2/invoicing/invoices/INV2-AAAA")
        assert kw["json"]["id"] == "INV2-AAAA"
        assert kw["params"] == {"send_to_recipient": "false"}
        assert kw["headers"]["Prefer"] == "return=representation"

    def test_delete_invoice(self):
        session = _ok(status=204)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.delete_invoice", {"invoice_id": "INV2-AAAA"}, _credentials()
        )
        assert _sent(session)[0] == "DELETE"
        assert result["deleted"] is True

    @pytest.mark.parametrize("action", ["send", "remind", "cancel"])
    def test_notify_actions(self, action):
        session = _ok(status=204)
        adapter = _adapter_with(session)
        result = adapter.execute(
            f"paypal.{action}_invoice",
            {"invoice_id": "INV2-AAAA", "subject": "Hi", "send_to_invoicer": True},
            _credentials(),
        )
        method, url, kw = _sent(session)
        assert method == "POST"
        assert url.endswith(f"/v2/invoicing/invoices/INV2-AAAA/{action}")
        assert kw["json"] == {"subject": "Hi", "send_to_invoicer": True}
        assert result["status"] == action

    def test_record_payment(self):
        session = _ok({"payment_id": "EXTR-1"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.record_invoice_payment",
            {
                "invoice_id": "INV2-AAAA",
                "method": "CASH",
                "amount": "10.00",
                "payment_date": "2026-10-01",
            },
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v2/invoicing/invoices/INV2-AAAA/payments")
        assert kw["json"] == {
            "method": "CASH",
            "payment_date": "2026-10-01",
            "amount": {"currency_code": "USD", "value": "10.00"},
        }
        assert result["payment_id"] == "EXTR-1"

    def test_delete_payment(self):
        session = _ok(status=204)
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.delete_invoice_payment",
            {"invoice_id": "INV2-AAAA", "transaction_id": "EXTR-1"},
            _credentials(),
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/v2/invoicing/invoices/INV2-AAAA/payments/EXTR-1")

    def test_record_and_delete_refund(self):
        session = fake_session(
            [FakeResponse(200, json_body={"refund_id": "EXTR-R"}), FakeResponse(204)]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.record_invoice_refund",
            {"invoice_id": "INV2-AAAA", "method": "BANK_TRANSFER", "amount": 3},
            _credentials(),
        )
        assert result["refund_id"] == "EXTR-R"
        adapter.execute(
            "paypal.delete_invoice_refund",
            {"invoice_id": "INV2-AAAA", "transaction_id": "EXTR-R"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith("/v2/invoicing/invoices/INV2-AAAA/refunds")
        assert first.kwargs["json"]["amount"] == {"currency_code": "USD", "value": "3"}
        assert second.args[0] == "DELETE"
        assert second.args[1].endswith("/refunds/EXTR-R")

    def test_qr_code_parses_multipart(self):
        text = (
            "--b1\r\nContent-Type: application/json\r\n\r\niVBORw0KGgo=\r\n--b1--\r\n"
        )
        session = fake_session([FakeResponse(200, text=text)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.generate_invoice_qr_code",
            {"invoice_id": "INV2-AAAA", "width": 1000, "action": "pay"},
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v2/invoicing/invoices/INV2-AAAA/generate-qr-code")
        assert kw["json"] == {"width": 500, "height": 500, "action": "pay"}
        assert result["qr_code_base64"] == "iVBORw0KGgo="

    def test_generate_number(self):
        session = _ok({"invoice_number": "0042"})
        adapter = _adapter_with(session)
        result = adapter.execute("paypal.generate_invoice_number", {}, _credentials())
        assert _sent(session)[1].endswith("/v2/invoicing/generate-next-invoice-number")
        assert result == {"invoice_number": "0042"}

    def test_templates_crud(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"templates": [{"id": "TEMP-1"}]}),
                FakeResponse(200, json_body={"id": "TEMP-1", "name": "Std"}),
                FakeResponse(201, json_body={"id": "TEMP-2", "name": "New"}),
                FakeResponse(200, json_body={"id": "TEMP-2", "name": "Renamed"}),
                FakeResponse(204),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "paypal.list_invoice_templates", {"page_size": 250}, _credentials()
        )
        assert listed["templates"] == [{"id": "TEMP-1"}]
        adapter.execute(
            "paypal.get_invoice_template", {"template_id": "TEMP-1"}, _credentials()
        )
        adapter.execute(
            "paypal.create_invoice_template",
            {"name": "New", "default_template": False},
            _credentials(),
        )
        adapter.execute(
            "paypal.update_invoice_template",
            {"template_id": "TEMP-2", "name": "Renamed"},
            _credentials(),
        )
        deleted = adapter.execute(
            "paypal.delete_invoice_template", {"template_id": "TEMP-2"}, _credentials()
        )
        calls = [(c.args[0], c.args[1]) for c in session.request.call_args_list]
        assert calls == [
            ("GET", f"{SANDBOX_BASE}/v2/invoicing/templates"),
            ("GET", f"{SANDBOX_BASE}/v2/invoicing/templates/TEMP-1"),
            ("POST", f"{SANDBOX_BASE}/v2/invoicing/templates"),
            ("PUT", f"{SANDBOX_BASE}/v2/invoicing/templates/TEMP-2"),
            ("DELETE", f"{SANDBOX_BASE}/v2/invoicing/templates/TEMP-2"),
        ]
        assert session.request.call_args_list[0].kwargs["params"] == {
            "page_size": "100"
        }
        assert session.request.call_args_list[2].kwargs["json"] == {
            "name": "New",
            "default_template": False,
        }
        for i in (2, 3):
            headers = session.request.call_args_list[i].kwargs["headers"]
            assert headers["Prefer"] == "return=representation"
        assert deleted["deleted"] is True


# ---- catalog / plans / subscriptions ---------------------------------------


class TestCatalogProducts:
    def test_list(self):
        session = _ok({"products": [{"id": "PROD-1"}], "total_items": 1})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.list_products", {"page_size": 50}, _credentials()
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/catalogs/products")
        assert kw["params"] == {"page_size": "20"}
        assert result["products"] == [{"id": "PROD-1"}]

    def test_get(self):
        session = _ok({"id": "PROD-1", "name": "Gym"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.get_product", {"product_id": "PROD-1"}, _credentials()
        )
        assert _sent(session)[1].endswith("/v1/catalogs/products/PROD-1")
        assert result["product"]["name"] == "Gym"

    def test_create_asks_for_representation(self):
        session = _ok({"id": "PROD-1"}, status=201)
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.create_product",
            {"name": "Gym", "type": "SERVICE", "category": "SOFTWARE"},
            _credentials(),
        )
        method, url, kw = _sent(session)
        assert method == "POST"
        assert kw["json"] == {"name": "Gym", "type": "SERVICE", "category": "SOFTWARE"}
        assert kw["headers"]["Prefer"] == "return=representation"

    def test_update(self):
        session = _ok(status=204)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.update_product",
            {
                "product_id": "PROD-1",
                "operations": [{"op": "replace", "path": "/description", "value": "x"}],
            },
            _credentials(),
        )
        method, url, kw = _sent(session)
        assert method == "PATCH"
        assert kw["json"] == [{"op": "replace", "path": "/description", "value": "x"}]
        assert result["updated"] is True


class TestPlans:
    def test_list_by_product(self):
        session = _ok({"plans": [{"id": "P-1"}], "total_items": 1})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.list_plans", {"product_id": "PROD-1"}, _credentials()
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/billing/plans")
        assert kw["params"] == {"product_id": "PROD-1"}
        assert result["plans"] == [{"id": "P-1"}]

    def test_create(self):
        session = _ok({"id": "P-1", "status": "ACTIVE"}, status=201)
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.create_plan",
            {
                "product_id": "PROD-1",
                "name": "Monthly",
                "billing_cycles": [{"sequence": 1}],
                "payment_preferences": {"auto_bill_outstanding": True},
                "request_id": "plan-1",
            },
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/billing/plans")
        assert kw["json"]["billing_cycles"] == [{"sequence": 1}]
        assert kw["headers"]["PayPal-Request-Id"] == "plan-1"

    def test_missing_cycles(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "paypal.create_plan",
                {"product_id": "PROD-1", "name": "x", "payment_preferences": {}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,suffix,status",
        [
            ("paypal.activate_plan", "/activate", "ACTIVE"),
            ("paypal.deactivate_plan", "/deactivate", "INACTIVE"),
        ],
    )
    def test_state_changes(self, capability, suffix, status):
        session = _ok(status=204)
        adapter = _adapter_with(session)
        result = adapter.execute(capability, {"plan_id": "P-1"}, _credentials())
        method, url, _ = _sent(session)
        assert method == "POST"
        assert url.endswith(f"/v1/billing/plans/P-1{suffix}")
        assert result["status"] == status

    def test_get_and_update(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "P-1"}), FakeResponse(204)]
        )
        adapter = _adapter_with(session)
        adapter.execute("paypal.get_plan", {"plan_id": "P-1"}, _credentials())
        adapter.execute(
            "paypal.update_plan",
            {
                "plan_id": "P-1",
                "operations": [{"op": "replace", "path": "/name", "value": "y"}],
            },
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args == ("GET", f"{SANDBOX_BASE}/v1/billing/plans/P-1")
        assert second.args == ("PATCH", f"{SANDBOX_BASE}/v1/billing/plans/P-1")

    def test_update_pricing(self):
        session = _ok(status=204)
        adapter = _adapter_with(session)
        schemes = [{"billing_cycle_sequence": 1, "pricing_scheme": {}}]
        adapter.execute(
            "paypal.update_plan_pricing",
            {"plan_id": "P-1", "pricing_schemes": schemes},
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/billing/plans/P-1/update-pricing-schemes")
        assert kw["json"] == {"pricing_schemes": schemes}


class TestSubscriptions:
    def test_list_joins_filters(self):
        session = _ok({"subscriptions": [{"id": "I-1"}]})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.list_subscriptions",
            {"plan_ids": ["P-1", "P-2"], "statuses": ["ACTIVE"], "page": 1},
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/billing/subscriptions")
        assert kw["params"] == {
            "page": "1",
            "plan_ids": "P-1,P-2",
            "statuses": "ACTIVE",
        }
        assert result["subscriptions"] == [{"id": "I-1"}]

    def test_get(self):
        session = _ok({"id": "I-1", "status": "ACTIVE"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.get_subscription",
            {"subscription_id": "I-1", "fields": "plan"},
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/billing/subscriptions/I-1")
        assert kw["params"] == {"fields": "plan"}
        assert result["subscription"]["status"] == "ACTIVE"

    def test_create(self):
        session = _ok(
            {
                "id": "I-1",
                "status": "APPROVAL_PENDING",
                "links": [{"rel": "approve", "href": "https://approve"}],
            },
            status=201,
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.create_subscription",
            {"plan_id": "P-1", "custom_id": "c1"},
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/billing/subscriptions")
        assert kw["json"] == {"plan_id": "P-1", "custom_id": "c1"}
        assert result["subscription"]["links"]["approve"] == "https://approve"

    def test_update(self):
        session = _ok(status=204)
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.update_subscription",
            {
                "subscription_id": "I-1",
                "operations": [{"op": "replace", "path": "/custom_id", "value": "x"}],
            },
            _credentials(),
        )
        assert _sent(session)[0] == "PATCH"

    def test_revise(self):
        session = _ok({"plan_id": "P-2", "links": []})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.revise_subscription",
            {"subscription_id": "I-1", "plan_id": "P-2"},
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/billing/subscriptions/I-1/revise")
        assert kw["json"] == {"plan_id": "P-2"}
        assert result["revision"]["plan_id"] == "P-2"

    def test_revise_requires_a_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "paypal.revise_subscription", {"subscription_id": "I-1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("action", ["suspend", "cancel"])
    def test_reason_required(self, action):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                f"paypal.{action}_subscription",
                {"subscription_id": "I-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("action", ["suspend", "cancel", "activate"])
    def test_state_actions(self, action):
        session = _ok(status=204)
        adapter = _adapter_with(session)
        result = adapter.execute(
            f"paypal.{action}_subscription",
            {"subscription_id": "I-1", "reason": "because"},
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith(f"/v1/billing/subscriptions/I-1/{action}")
        assert kw["json"] == {"reason": "because"}
        assert result["done"] is True

    def test_capture(self):
        session = _ok({"id": "TX1", "status": "COMPLETED"}, status=202)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.capture_subscription",
            {"subscription_id": "I-1", "note": "balance", "amount": "9.99"},
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/billing/subscriptions/I-1/capture")
        assert kw["json"] == {
            "note": "balance",
            "capture_type": "OUTSTANDING_BALANCE",
            "amount": {"currency_code": "USD", "value": "9.99"},
        }
        assert uuid.UUID(kw["headers"]["PayPal-Request-Id"]).version == 4
        assert result["transaction"]["id"] == "TX1"

    def test_transactions(self):
        session = _ok({"transactions": [{"id": "TX1"}], "total_items": 1})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.list_subscription_transactions",
            {
                "subscription_id": "I-1",
                "start_time": "2026-01-01T00:00:00Z",
                "end_time": "2026-10-01T00:00:00Z",
            },
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/billing/subscriptions/I-1/transactions")
        assert kw["params"]["start_time"] == "2026-01-01T00:00:00Z"
        assert result["transactions"] == [{"id": "TX1"}]


# ---- disputes --------------------------------------------------------------


def _multipart_input(kw):
    name, (filename, payload, content_type) = next(iter(kw["files"].items()))
    assert name == "input"
    assert filename is None
    assert content_type == "application/json"
    return json.loads(payload)


class TestDisputes:
    def test_list_extracts_next_page_token(self):
        session = _ok(
            {
                "items": [{"dispute_id": "PP-D-1", "status": "OPEN"}],
                "links": [
                    {
                        "rel": "next",
                        "href": "https://api-m.paypal.com/v1/customer/disputes"
                        "?page_size=10&next_page_token=ABC%3D",
                    }
                ],
            }
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.list_disputes",
            {"dispute_state": ["REQUIRED_ACTION", "APPEALABLE"], "page_size": 99},
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/customer/disputes")
        assert kw["params"] == {
            "dispute_state": "REQUIRED_ACTION,APPEALABLE",
            "page_size": "50",
        }
        assert result["disputes"] == [{"dispute_id": "PP-D-1", "status": "OPEN"}]
        assert result["next_page_token"] == "ABC="

    def test_list_without_next(self):
        session = _ok({"items": []})
        adapter = _adapter_with(session)
        result = adapter.execute("paypal.list_disputes", {}, _credentials())
        assert result == {"disputes": [], "next_page_token": None}

    def test_get(self):
        session = _ok(
            {"dispute_id": "PP-D-1", "reason": "MERCHANDISE_OR_SERVICE_NOT_RECEIVED"}
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.get_dispute", {"dispute_id": "PP-D-1"}, _credentials()
        )
        assert _sent(session)[1].endswith("/v1/customer/disputes/PP-D-1")
        assert result["dispute"]["dispute_id"] == "PP-D-1"

    def test_update(self):
        session = _ok(status=204)
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.update_dispute",
            {
                "dispute_id": "PP-D-1",
                "operations": [
                    {"op": "add", "path": "/communication_details", "value": {}}
                ],
            },
            _credentials(),
        )
        method, url, _ = _sent(session)
        assert method == "PATCH"
        assert url.endswith("/v1/customer/disputes/PP-D-1")

    def test_provide_evidence_is_multipart(self):
        session = _ok({"links": [{"rel": "self", "href": "h"}]})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.provide_dispute_evidence",
            {
                "dispute_id": "PP-D-1",
                "evidences": [
                    {
                        "evidence_type": "PROOF_OF_FULFILLMENT",
                        "evidence_info": {"tracking_info": [{"tracking_number": "1Z"}]},
                        "documents": ["ignored"],
                    }
                ],
            },
            _credentials(),
        )
        method, url, kw = _sent(session)
        assert method == "POST"
        assert url.endswith("/v1/customer/disputes/PP-D-1/provide-evidence")
        assert "json" not in kw
        assert "Content-Type" not in kw["headers"]
        assert _multipart_input(kw) == {
            "evidences": [
                {
                    "evidence_type": "PROOF_OF_FULFILLMENT",
                    "evidence_info": {"tracking_info": [{"tracking_number": "1Z"}]},
                }
            ]
        }
        assert result["action"] == "provide-evidence"

    def test_evidence_requires_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "paypal.appeal_dispute",
                {"dispute_id": "PP-D-1", "evidences": [{"notes": "x"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_appeal(self):
        session = _ok({})
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.appeal_dispute",
            {
                "dispute_id": "PP-D-1",
                "evidences": [{"evidence_type": "OTHER", "notes": "n"}],
            },
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/customer/disputes/PP-D-1/appeal")
        assert _multipart_input(kw)["evidences"][0]["notes"] == "n"

    def test_accept_claim_partial_refund(self):
        session = _ok({})
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.accept_dispute_claim",
            {
                "dispute_id": "PP-D-1",
                "note": "sorry",
                "accept_claim_type": "PARTIAL_REFUND",
                "refund_amount": "4.00",
            },
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/customer/disputes/PP-D-1/accept-claim")
        assert _multipart_input(kw) == {
            "note": "sorry",
            "accept_claim_type": "PARTIAL_REFUND",
            "refund_amount": {"currency_code": "USD", "value": "4.00"},
        }

    def test_make_offer_is_json(self):
        session = _ok({})
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.make_dispute_offer",
            {
                "dispute_id": "PP-D-1",
                "note": "half",
                "offer_type": "REFUND",
                "offer_amount": 5,
                "currency_code": "EUR",
            },
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/customer/disputes/PP-D-1/make-offer")
        assert kw["json"] == {
            "note": "half",
            "offer_type": "REFUND",
            "offer_amount": {"currency_code": "EUR", "value": "5"},
        }

    @pytest.mark.parametrize(
        "capability,action,params,payload",
        [
            (
                "paypal.send_dispute_message",
                "send-message",
                {"message": "hi"},
                {"message": "hi"},
            ),
            (
                "paypal.acknowledge_dispute_return",
                "acknowledge-return-item",
                {"acknowledgement_type": "ITEM_RECEIVED"},
                {"acknowledgement_type": "ITEM_RECEIVED"},
            ),
            (
                "paypal.provide_dispute_supporting_info",
                "provide-supporting-info",
                {"notes": "more"},
                {"notes": "more"},
            ),
        ],
    )
    def test_multipart_actions(self, capability, action, params, payload):
        session = _ok({})
        adapter = _adapter_with(session)
        adapter.execute(capability, {"dispute_id": "PP-D-1", **params}, _credentials())
        _, url, kw = _sent(session)
        assert url.endswith(f"/v1/customer/disputes/PP-D-1/{action}")
        assert _multipart_input(kw) == payload

    @pytest.mark.parametrize(
        "capability,action,params",
        [
            ("paypal.escalate_dispute", "escalate", {"note": "n"}),
            ("paypal.accept_dispute_offer", "accept-offer", {"note": "ok"}),
            ("paypal.deny_dispute_offer", "deny-offer", {"note": "no"}),
        ],
    )
    def test_buyer_actions(self, capability, action, params):
        session = _ok({})
        adapter = _adapter_with(session)
        result = adapter.execute(
            capability, {"dispute_id": "PP-D-1", **params}, _credentials()
        )
        _, url, kw = _sent(session)
        assert url.endswith(f"/v1/customer/disputes/PP-D-1/{action}")
        assert kw["json"] == params
        assert result["action"] == action

    def test_deny_offer_requires_note(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "paypal.deny_dispute_offer", {"dispute_id": "PP-D-1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


# ---- webhooks --------------------------------------------------------------


class TestWebhooks:
    def test_list(self):
        session = _ok({"webhooks": [{"id": "WH1", "url": "https://x"}]})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.list_webhooks", {"anchor_type": "ACCOUNT"}, _credentials()
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/notifications/webhooks")
        assert kw["params"] == {"anchor_type": "ACCOUNT"}
        assert result["webhooks"][0]["id"] == "WH1"

    def test_create_wraps_event_names(self):
        session = _ok({"id": "WH1"}, status=201)
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.create_webhook",
            {
                "url": "https://example.com/hook",
                "event_types": ["PAYMENT.CAPTURE.COMPLETED"],
            },
            _credentials(),
        )
        method, url, kw = _sent(session)
        assert method == "POST"
        assert kw["json"] == {
            "url": "https://example.com/hook",
            "event_types": [{"name": "PAYMENT.CAPTURE.COMPLETED"}],
        }

    def test_create_rejects_empty_event_types(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "paypal.create_webhook",
                {"url": "https://example.com/hook", "event_types": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_update_delete(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": "WH1"}),
                FakeResponse(200, json_body={"id": "WH1", "url": "https://y"}),
                FakeResponse(204),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("paypal.get_webhook", {"webhook_id": "WH1"}, _credentials())
        updated = adapter.execute(
            "paypal.update_webhook",
            {
                "webhook_id": "WH1",
                "operations": [{"op": "replace", "path": "/url", "value": "https://y"}],
            },
            _credentials(),
        )
        deleted = adapter.execute(
            "paypal.delete_webhook", {"webhook_id": "WH1"}, _credentials()
        )
        calls = [c.args for c in session.request.call_args_list]
        path = f"{SANDBOX_BASE}/v1/notifications/webhooks/WH1"
        assert calls == [("GET", path), ("PATCH", path), ("DELETE", path)]
        assert updated["webhook"]["url"] == "https://y"
        assert deleted["deleted"] is True

    def test_event_type_lists(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"event_types": [{"name": "A"}]}),
                FakeResponse(200, json_body={"event_types": [{"name": "B"}]}),
            ]
        )
        adapter = _adapter_with(session)
        subscribed = adapter.execute(
            "paypal.list_webhook_subscriptions", {"webhook_id": "WH1"}, _credentials()
        )
        available = adapter.execute(
            "paypal.list_webhook_event_types", {}, _credentials()
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith("/v1/notifications/webhooks/WH1/event-types")
        assert second.args[1].endswith("/v1/notifications/webhooks-event-types")
        assert subscribed["event_types"] == [{"name": "A"}]
        assert available["event_types"] == [{"name": "B"}]

    def test_list_and_get_events(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"events": [{"id": "WH-EV-1"}], "count": 1}
                ),
                FakeResponse(200, json_body={"id": "WH-EV-1"}),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "paypal.list_webhook_events",
            {"page_size": 1000, "event_type": "PAYMENT.CAPTURE.COMPLETED"},
            _credentials(),
        )
        adapter.execute(
            "paypal.get_webhook_event", {"event_id": "WH-EV-1"}, _credentials()
        )
        first, second = session.request.call_args_list
        assert first.kwargs["params"] == {
            "event_type": "PAYMENT.CAPTURE.COMPLETED",
            "page_size": "300",
        }
        assert second.args[1].endswith("/v1/notifications/webhooks-events/WH-EV-1")
        assert listed["count"] == 1

    def test_resend_validates_webhook_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "paypal.resend_webhook_event",
                {"event_id": "WH-EV-1", "webhook_ids": ["../x"]},
                _credentials(),
            )

    def test_resend(self):
        session = _ok({"id": "WH-EV-1"}, status=202)
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.resend_webhook_event",
            {"event_id": "WH-EV-1", "webhook_ids": ["WH1"]},
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/notifications/webhooks-events/WH-EV-1/resend")
        assert kw["json"] == {"webhook_ids": ["WH1"]}

    def test_verify_signature(self):
        session = _ok({"verification_status": "SUCCESS"})
        adapter = _adapter_with(session)
        params = {
            "auth_algo": "SHA256withRSA",
            "cert_url": "https://api.paypal.com/v1/notifications/certs/CERT",
            "transmission_id": "t1",
            "transmission_sig": "sig",
            "transmission_time": "2026-10-01T00:00:00Z",
            "webhook_id": "WH1",
            "webhook_event": {"id": "WH-EV-1"},
        }
        result = adapter.execute(
            "paypal.verify_webhook_signature", params, _credentials()
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/notifications/verify-webhook-signature")
        assert kw["json"] == params
        assert result == {"verification_status": "SUCCESS", "verified": True}

    def test_simulate_needs_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "paypal.simulate_webhook_event",
                {"event_type": "PAYMENT.CAPTURE.COMPLETED"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_simulate(self):
        session = _ok({"id": "WH-EV-2"}, status=202)
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.simulate_webhook_event",
            {"event_type": "PAYMENT.CAPTURE.COMPLETED", "webhook_id": "WH1"},
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/notifications/simulate-event")
        assert kw["json"] == {
            "event_type": "PAYMENT.CAPTURE.COMPLETED",
            "webhook_id": "WH1",
        }

    def test_lookups(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"webhooks_lookups": [{"id": "WL1"}]}),
                FakeResponse(201, json_body={"id": "WL2"}),
                FakeResponse(200, json_body={"id": "WL2"}),
                FakeResponse(204),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute("paypal.list_webhook_lookups", {}, _credentials())
        created = adapter.execute("paypal.create_webhook_lookup", {}, _credentials())
        adapter.execute(
            "paypal.get_webhook_lookup", {"lookup_id": "WL2"}, _credentials()
        )
        adapter.execute(
            "paypal.delete_webhook_lookup", {"lookup_id": "WL2"}, _credentials()
        )
        calls = [c.args for c in session.request.call_args_list]
        base = f"{SANDBOX_BASE}/v1/notifications/webhooks-lookup"
        assert calls == [
            ("GET", base),
            ("POST", base),
            ("GET", f"{base}/WL2"),
            ("DELETE", f"{base}/WL2"),
        ]
        assert listed["lookups"] == [{"id": "WL1"}]
        assert created["lookup"]["id"] == "WL2"


# ---- vault -----------------------------------------------------------------


class TestVault:
    def test_list_tokens(self):
        session = _ok(
            {
                "customer": {"id": "cust_123"},
                "payment_tokens": [
                    {"id": "tok_1", "links": [{"rel": "self", "href": "h"}]}
                ],
                "total_items": 1,
            }
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.list_payment_tokens",
            {"customer_id": "cust_123", "page_size": 10},
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v3/vault/payment-tokens")
        assert kw["params"] == {"customer_id": "cust_123", "page_size": "5"}
        assert result["payment_tokens"] == [{"id": "tok_1", "links": {"self": "h"}}]

    def test_list_requires_customer(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("paypal.list_payment_tokens", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_token_crud(self):
        session = fake_session(
            [
                FakeResponse(201, json_body={"id": "tok_1"}),
                FakeResponse(200, json_body={"id": "tok_1"}),
                FakeResponse(204),
            ]
        )
        adapter = _adapter_with(session)
        source = {"token": {"id": "st_1", "type": "SETUP_TOKEN"}}
        adapter.execute(
            "paypal.create_payment_token",
            {"payment_source": source, "request_id": "v-1"},
            _credentials(),
        )
        adapter.execute(
            "paypal.get_payment_token", {"payment_token_id": "tok_1"}, _credentials()
        )
        deleted = adapter.execute(
            "paypal.delete_payment_token", {"payment_token_id": "tok_1"}, _credentials()
        )
        create, get, delete = session.request.call_args_list
        assert create.args == ("POST", f"{SANDBOX_BASE}/v3/vault/payment-tokens")
        assert create.kwargs["json"] == {"payment_source": source}
        assert create.kwargs["headers"]["PayPal-Request-Id"] == "v-1"
        assert get.args == ("GET", f"{SANDBOX_BASE}/v3/vault/payment-tokens/tok_1")
        assert delete.args == (
            "DELETE",
            f"{SANDBOX_BASE}/v3/vault/payment-tokens/tok_1",
        )
        assert deleted["deleted"] is True

    def test_setup_tokens(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "st_1",
                        "status": "PAYER_ACTION_REQUIRED",
                        "links": [{"rel": "approve", "href": "https://approve"}],
                    },
                ),
                FakeResponse(200, json_body={"id": "st_1", "status": "APPROVED"}),
            ]
        )
        adapter = _adapter_with(session)
        created = adapter.execute(
            "paypal.create_setup_token",
            {"payment_source": {"paypal": {"usage_type": "MERCHANT"}}},
            _credentials(),
        )
        got = adapter.execute(
            "paypal.get_setup_token", {"setup_token_id": "st_1"}, _credentials()
        )
        create, get = session.request.call_args_list
        assert create.args[1].endswith("/v3/vault/setup-tokens")
        assert get.args[1].endswith("/v3/vault/setup-tokens/st_1")
        assert created["setup_token"]["links"]["approve"] == "https://approve"
        assert got["setup_token"]["status"] == "APPROVED"


# ---- shipment tracking -----------------------------------------------------


class TestShippingTrackers:
    def test_add_batch(self):
        session = _ok(
            {
                "tracker_identifiers": [
                    {"transaction_id": "TX1", "tracking_number": "1Z", "links": []}
                ],
                "errors": [],
            }
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.add_shipping_trackers",
            {
                "trackers": [
                    {
                        "transaction_id": "TX1",
                        "tracking_number": "1Z",
                        "status": "SHIPPED",
                        "carrier": "UPS",
                        "bogus": "dropped",
                    }
                ]
            },
            _credentials(),
        )
        method, url, kw = _sent(session)
        assert method == "POST"
        assert url.endswith("/v1/shipping/trackers-batch")
        assert kw["json"] == {
            "trackers": [
                {
                    "transaction_id": "TX1",
                    "tracking_number": "1Z",
                    "status": "SHIPPED",
                    "carrier": "UPS",
                }
            ]
        }
        assert result["tracker_identifiers"][0]["transaction_id"] == "TX1"

    def test_add_requires_status(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "paypal.add_shipping_trackers",
                {"trackers": [{"transaction_id": "TX1"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = _ok({"trackers": [{"transaction_id": "TX1", "status": "SHIPPED"}]})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.list_shipping_trackers", {"transaction_id": "TX1"}, _credentials()
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/shipping/trackers")
        assert kw["params"] == {"transaction_id": "TX1"}
        assert result["trackers"][0]["status"] == "SHIPPED"

    def test_list_single_object_response(self):
        session = _ok({"transaction_id": "TX1", "status": "SHIPPED"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.list_shipping_trackers",
            {"transaction_id": "TX1", "tracking_number": "1Z"},
            _credentials(),
        )
        assert result["trackers"] == [{"transaction_id": "TX1", "status": "SHIPPED"}]

    def test_get_and_update(self):
        session = fake_session(
            [FakeResponse(200, json_body={"transaction_id": "TX1"}), FakeResponse(204)]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.get_shipping_tracker", {"tracker_id": "TX1-1Z"}, _credentials()
        )
        result = adapter.execute(
            "paypal.update_shipping_tracker",
            {
                "tracker_id": "TX1-1Z",
                "transaction_id": "TX1",
                "tracking_number": "1Z",
                "status": "DELIVERED",
            },
            _credentials(),
        )
        get, put = session.request.call_args_list
        assert get.args == ("GET", f"{SANDBOX_BASE}/v1/shipping/trackers/TX1-1Z")
        assert put.args == ("PUT", f"{SANDBOX_BASE}/v1/shipping/trackers/TX1-1Z")
        assert put.kwargs["json"] == {
            "transaction_id": "TX1",
            "tracking_number": "1Z",
            "status": "DELIVERED",
        }
        assert result["updated"] is True


class TestReportingSummaries:
    def test_balance_net_summary(self):
        session = _ok({"balance_summary": {}, "net_activity": {}})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.get_balance_net_summary",
            {"from_date": "2026-09-01", "to_date": "2026-09-30"},
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/reporting/get-balance-net-summary")
        assert kw["params"] == {
            "from_date": "2026-09-01",
            "to_date": "2026-09-30",
            "locale": "en_US",
        }
        assert "net_activity" in result["summary"]

    def test_daily_summary(self):
        session = _ok({"summaries": [{"date": "2026-09-01"}], "currencies": ["USD"]})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.get_daily_summary",
            {"from_date": "2026-09-01", "to_date": "2026-09-02", "locale": "de_DE"},
            _credentials(),
        )
        _, url, kw = _sent(session)
        assert url.endswith("/v1/reporting/get-daily-summary")
        assert kw["params"]["locale"] == "de_DE"
        assert result == {"summaries": [{"date": "2026-09-01"}], "currencies": ["USD"]}

    def test_summary_requires_dates(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "paypal.get_daily_summary", {"from_date": "2026-09-01"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestInvoiceConditionalRules:
    def test_list_and_get(self):
        rule_id = "CR-11FF-A725-27C6999C-A699-33CD614E75ED"
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"rules": [{"conditional_rule_id": rule_id}]}
                ),
                FakeResponse(200, json_body={"conditional_rule_id": rule_id}),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "paypal.list_invoice_conditional_rules",
            {"invoice_id": "INV2-AAAA"},
            _credentials(),
        )
        got = adapter.execute(
            "paypal.get_invoice_conditional_rule",
            {"invoice_id": "INV2-AAAA", "conditional_rule_id": rule_id},
            _credentials(),
        )
        first, second = session.request.call_args_list
        base = f"{SANDBOX_BASE}/v2/invoicing/invoices/INV2-AAAA/conditional-rules"
        assert first.args == ("GET", base)
        assert second.args == ("GET", f"{base}/{rule_id}")
        assert listed["rules"][0]["conditional_rule_id"] == rule_id
        assert got["rule"]["conditional_rule_id"] == rule_id


class TestSingleShippingTracker:
    def test_add_single(self):
        session = _ok(
            {
                "tracker_identifiers": [
                    {"transaction_id": "TX1", "tracking_number": "1Z", "links": []}
                ],
                "errors": [],
            }
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.add_shipping_tracker",
            {
                "transaction_id": "TX1",
                "tracking_number": "1Z",
                "status": "SHIPPED",
                "carrier": "UPS",
                "environment": "sandbox",
            },
            _credentials(),
        )
        method, url, kw = _sent(session)
        assert method == "POST"
        assert url == f"{SANDBOX_BASE}/v1/shipping/trackers"
        assert kw["json"] == {
            "trackers": [
                {
                    "transaction_id": "TX1",
                    "tracking_number": "1Z",
                    "status": "SHIPPED",
                    "carrier": "UPS",
                }
            ]
        }
        assert result["tracker_identifiers"][0]["tracking_number"] == "1Z"

    def test_add_single_requires_transaction(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "paypal.add_shipping_tracker", {"status": "SHIPPED"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


_LINK_ITEMS = [
    {"name": "T-shirt", "unit_amount": {"currency_code": "USD", "value": "20.00"}}
]


class TestPaymentLinks:
    def test_list(self):
        session = _ok(
            {
                "resources": [
                    {
                        "id": "PLB-ABC",
                        "payment_link": "https://www.paypal.com/ncp/payment/ABC",
                        "links": [{"rel": "self", "href": "https://self"}],
                    }
                ],
                "total_items": 1,
                "links": [
                    {
                        "rel": "next",
                        "href": "https://api-m.paypal.com/v1/checkout/"
                        "payment-resources?page_token=NXT&page_size=5",
                    }
                ],
            }
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.list_payment_links",
            {"page_size": 500, "total_required": True},
            _credentials(),
        )
        method, url, kw = _sent(session)
        assert method == "GET"
        assert url == f"{SANDBOX_BASE}/v1/checkout/payment-resources"
        assert kw["params"] == {"page_size": "100", "total_required": "true"}
        assert result["payment_links"][0]["links"] == {"self": "https://self"}
        assert result["total_items"] == 1
        assert result["next_page_token"] == "NXT"

    def test_list_passes_page_token(self):
        session = _ok({"resources": []})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.list_payment_links", {"page_token": "NXT"}, _credentials()
        )
        _, _, kw = _sent(session)
        assert kw["params"] == {"page_token": "NXT"}
        assert result["next_page_token"] is None

    def test_create_defaults_and_request_id(self):
        session = _ok({"id": "PLB-ABC", "payment_link": "https://pay", "links": []})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "paypal.create_payment_link",
            {"line_items": _LINK_ITEMS, "return_url": "https://shop/thanks"},
            _credentials(),
        )
        method, url, kw = _sent(session)
        assert method == "POST"
        assert url == f"{SANDBOX_BASE}/v1/checkout/payment-resources"
        assert kw["json"] == {
            "integration_mode": "LINK",
            "type": "BUY_NOW",
            "line_items": _LINK_ITEMS,
            "return_url": "https://shop/thanks",
        }
        uuid.UUID(kw["headers"]["PayPal-Request-Id"])
        assert result["payment_link"]["payment_link"] == "https://pay"

    def test_create_uses_given_request_id(self):
        session = _ok({"id": "PLB-ABC"})
        adapter = _adapter_with(session)
        adapter.execute(
            "paypal.create_payment_link",
            {"line_items": _LINK_ITEMS, "request_id": "link-1"},
            _credentials(),
        )
        _, _, kw = _sent(session)
        assert kw["headers"]["PayPal-Request-Id"] == "link-1"

    @pytest.mark.parametrize(
        "items", [[], [{"unit_amount": {}}], [{"name": "x"}] * 21, "x"]
    )
    def test_create_rejects_bad_line_items(self, items):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "paypal.create_payment_link", {"line_items": items}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_update_delete(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": "PLB-ABC", "status": "ACTIVE"}),
                FakeResponse(204),
                FakeResponse(204),
            ]
        )
        adapter = _adapter_with(session)
        got = adapter.execute(
            "paypal.get_payment_link", {"payment_link_id": "PLB-ABC"}, _credentials()
        )
        updated = adapter.execute(
            "paypal.update_payment_link",
            {
                "payment_link_id": "PLB-ABC",
                "line_items": _LINK_ITEMS,
                "reusable": "MULTIPLE",
            },
            _credentials(),
        )
        deleted = adapter.execute(
            "paypal.delete_payment_link",
            {"payment_link_id": "PLB-ABC"},
            _credentials(),
        )
        get, put, delete = session.request.call_args_list
        base = f"{SANDBOX_BASE}/v1/checkout/payment-resources/PLB-ABC"
        assert get.args == ("GET", base)
        assert put.args == ("PUT", base)
        assert delete.args == ("DELETE", base)
        assert put.kwargs["json"] == {
            "integration_mode": "LINK",
            "type": "BUY_NOW",
            "line_items": _LINK_ITEMS,
            "reusable": "MULTIPLE",
        }
        assert got["payment_link"]["status"] == "ACTIVE"
        assert updated == {"payment_link_id": "PLB-ABC", "updated": True}
        assert deleted == {"payment_link_id": "PLB-ABC", "deleted": True}

    def test_rejects_bad_link_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "paypal.get_payment_link",
                {"payment_link_id": "../orders"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


@pytest.mark.parametrize(
    "capability, key",
    [
        ("paypal.capture_order", "order_id"),
        ("paypal.get_order", "order_id"),
        ("paypal.get_payout", "batch_id"),
    ],
)
def test_rejects_path_traversal_in_id(capability, key):
    session = fake_session([])
    with pytest.raises(ExecutionError) as exc:
        _adapter_with(session).execute(
            capability, {key: "X/../../../v1/payments/payouts"}, _credentials()
        )
    assert exc.value.code == BAD_REQUEST
    session.request.assert_not_called()
