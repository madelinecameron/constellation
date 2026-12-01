"""Tests for the Wise adapter."""

import base64
import uuid

import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import LIVE_BASE, SANDBOX_BASE, WiseAdapter
from capabilities import _SCOPE_OPTIONS, CAPABILITIES


def _adapter_with(session) -> WiseAdapter:
    adapter = WiseAdapter()
    bound = session
    adapter._http_factory = lambda base, session=None: HTTPClient(
        base_url=base, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "TOK"}


class TestEnvironment:
    def test_sandbox_default(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("wise.list_profiles", {}, _credentials())
        assert session.request.call_args.args[1] == (
            "https://api.wise-sandbox.com/v2/profiles"
        )

    def test_live(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("wise.list_profiles", {"environment": "live"}, _credentials())
        assert session.request.call_args.args[1].startswith(LIVE_BASE)

    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("wise.list_profiles", {}, {})
        assert exc.value.code == BAD_REQUEST


class TestProfilesAndBalances:
    def test_profiles(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 1, "type": "PERSONAL", "userId": 99}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("wise.list_profiles", {}, _credentials())
        assert result["profiles"][0]["type"] == "PERSONAL"

    def test_balances(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": 11,
                            "currency": "USD",
                            "amount": {"value": 1000, "currency": "USD"},
                            "type": "STANDARD",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.list_balances", {"profile_id": 1}, _credentials()
        )
        assert result["balances"][0]["amount_value"] == 1000


class TestQuotes:
    def test_create_source_amount(self):
        session = fake_session([FakeResponse(200, json_body={"id": "Q1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.create_quote",
            {
                "profile_id": 1,
                "source_currency": "USD",
                "target_currency": "EUR",
                "source_amount": 100,
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["sourceAmount"] == 100.0
        assert body["targetCurrency"] == "EUR"
        assert "targetAccount" not in body

    def test_create_with_target_account(self):
        session = fake_session([FakeResponse(200, json_body={"id": "Q1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.create_quote",
            {
                "profile_id": 1,
                "source_currency": "USD",
                "target_currency": "BRL",
                "target_amount": 50,
                "target_account": 7,
                "payment_metadata": {"transferNature": "MOVING_MONEY"},
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["targetAccount"] == 7
        assert body["paymentMetadata"] == {"transferNature": "MOVING_MONEY"}

    def test_create_no_amount(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.create_quote",
                {
                    "profile_id": 1,
                    "source_currency": "USD",
                    "target_currency": "EUR",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestTransfers:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": 5,
                            "status": "outgoing_payment_sent",
                            "sourceValue": 100,
                            "sourceCurrency": "USD",
                            "targetValue": 90,
                            "targetCurrency": "EUR",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("wise.list_transfers", {}, _credentials())
        assert result["transfers"][0]["target_currency"] == "EUR"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": 5, "status": "OK"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.get_transfer", {"transfer_id": 5}, _credentials()
        )
        assert result["transfer"]["id"] == 5


class TestNewCapabilities:
    def test_get_profile(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 1, "type": "BUSINESS"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("wise.get_profile", {"profile_id": 1}, _credentials())
        assert result["profile"]["type"] == "BUSINESS"

    def test_get_quote(self):
        session = fake_session([FakeResponse(200, json_body={"id": "Q1", "rate": 0.9})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.get_quote", {"profile_id": 1, "quote_id": "Q1"}, _credentials()
        )
        assert result["quote"]["id"] == "Q1"

    def test_get_recipient(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 7, "currency": "EUR"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.get_recipient", {"recipient_id": 7}, _credentials()
        )
        assert result["recipient"]["currency"] == "EUR"

    def test_create_recipient(self):
        session = fake_session([FakeResponse(200, json_body={"id": 8})])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.create_recipient",
            {
                "profile_id": 1,
                "currency": "EUR",
                "type": "iban",
                "account_holder_name": "Bob",
                "details": {"iban": "DE..."},
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["accountHolderName"] == "Bob"
        assert body["details"]["iban"] == "DE..."

    def test_create_transfer(self):
        session = fake_session([FakeResponse(200, json_body={"id": 9})])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.create_transfer",
            {
                "target_account": 7,
                "quote_uuid": "qu-1",
                "customer_transaction_id": "ctx-1",
                "details": {"reference": "invoice 1"},
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["quoteUuid"] == "qu-1"
        assert body["customerTransactionId"] == "ctx-1"

    def test_fund_transfer(self):
        session = fake_session([FakeResponse(200, json_body={"status": "COMPLETED"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.fund_transfer",
            {"profile_id": 1, "transfer_id": 9},
            _credentials(),
        )
        assert result["funding"]["status"] == "COMPLETED"

    def test_cancel_transfer(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 9, "status": "cancelled"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.cancel_transfer",
            {"transfer_id": 9},
            _credentials(),
        )
        assert result["transfer"]["status"] == "cancelled"

    def test_list_currencies(self):
        session = fake_session([FakeResponse(200, json_body=[{"code": "USD"}])])
        adapter = _adapter_with(session)
        result = adapter.execute("wise.list_currencies", {}, _credentials())
        assert result["currencies"][0]["code"] == "USD"

    def test_create_transfer_missing(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.create_transfer",
                {"target_account": 1},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestRecipients:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "content": [
                            {
                                "id": 1,
                                "currency": "USD",
                                "country": "US",
                                "type": "ach",
                                "accountHolderName": "Alice Roberts",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.list_recipients", {"profile_id": 1}, _credentials()
        )
        assert result["recipients"][0]["account_holder_name"] == "Alice Roberts"


class TestBalanceAccounts:
    def test_get_balance(self):
        session = fake_session([FakeResponse(200, json_body={"id": 11})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.get_balance", {"profile_id": 1, "balance_id": 11}, _credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/v4/profiles/1/balances/11")
        assert result["balance"]["id"] == 11

    def test_path_segment_escaped(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.get_balance",
            {"profile_id": "1/../x", "balance_id": 11},
            _credentials(),
        )
        assert (
            "/v4/profiles/1%2F..%2Fx/balances/11" in session.request.call_args.args[1]
        )

    def test_dot_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.get_balance",
                {"profile_id": "..", "balance_id": 1},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_balance_sends_idempotence_header(self):
        session = fake_session([FakeResponse(201, json_body={"id": 12})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.create_balance",
            {"profile_id": 1, "currency": "EUR", "idempotency_key": "k-1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v4/profiles/1/balances")
        assert call.kwargs["headers"]["X-idempotence-uuid"] == "k-1"
        assert call.kwargs["json"] == {"currency": "EUR", "type": "STANDARD"}
        assert result["idempotency_key"] == "k-1"

    def test_create_balance_generates_key(self):
        session = fake_session([FakeResponse(201, json_body={"id": 12})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.create_balance", {"profile_id": 1, "currency": "EUR"}, _credentials()
        )
        sent = session.request.call_args.kwargs["headers"]["X-idempotence-uuid"]
        assert uuid.UUID(sent).version == 4
        assert result["idempotency_key"] == sent

    def test_create_savings_requires_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.create_balance",
                {"profile_id": 1, "currency": "EUR", "type": "SAVINGS"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_balance_rejects_empty_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.create_balance",
                {"profile_id": 1, "currency": "EUR", "idempotency_key": ""},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_balance(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.delete_balance", {"profile_id": 1, "balance_id": 11}, _credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/v4/profiles/1/balances/11")
        assert result["deleted"] is True

    def test_move_balance_with_quote(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": 30, "state": "COMPLETED"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.move_balance",
            {"profile_id": 1, "quote_id": "q-1", "idempotency_key": "mv-1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v2/profiles/1/balance-movements")
        assert call.kwargs["json"] == {"quoteId": "q-1"}
        assert call.kwargs["headers"]["X-idempotence-uuid"] == "mv-1"
        assert result["movement"]["state"] == "COMPLETED"

    def test_move_balance_with_amount(self):
        session = fake_session([FakeResponse(201, json_body={"id": 31})])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.move_balance",
            {
                "profile_id": 1,
                "source_balance_id": 11,
                "target_balance_id": 12,
                "amount": 10,
                "currency": "EUR",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["amount"] == {"value": 10.0, "currency": "EUR"}
        assert body["sourceBalanceId"] == 11

    def test_move_balance_requires_quote_or_amount(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("wise.move_balance", {"profile_id": 1}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_balance_capacity(self):
        session = fake_session([FakeResponse(200, json_body={"hasLimit": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.get_balance_capacity",
            {"profile_id": 1, "currency": "EUR"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v1/profiles/1/balance-capacity")
        assert call.kwargs["params"] == {"currency": "EUR"}
        assert result["capacity"]["hasLimit"] is True

    def test_total_funds(self):
        session = fake_session(
            [FakeResponse(200, json_body={"totalWorth": {"value": 5}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.get_total_funds", {"profile_id": 1, "currency": "GBP"}, _credentials()
        )
        assert session.request.call_args.args[1].endswith(
            "/v1/profiles/1/total-funds/GBP"
        )
        assert result["total_funds"]["totalWorth"]["value"] == 5

    def test_excess_money_account(self):
        session = fake_session([FakeResponse(200, json_body={"recipientId": 7})])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.set_excess_money_account",
            {"profile_id": 1, "recipient_id": 7},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v1/profiles/1/excess-money-account")
        assert call.kwargs["json"] == {"recipientId": 7}

    def test_hold_limit_breaches(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": 3}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.list_hold_limit_breaches",
            {"profile_id": 1, "state": "OPEN"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v1/profiles/1/balances/hold-limit-breach")
        assert call.kwargs["params"] == {"state": "OPEN"}
        assert result["hold_limit_breaches"][0]["id"] == 3

    def test_close_hold_limit_breach(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.close_hold_limit_breach",
            {"profile_id": 1, "hold_limit_breach_id": 3, "target_recipient_id": 7},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v1/profiles/1/balances/hold-limit-breach/3")
        assert call.kwargs["json"] == {"targetRecipientId": 7, "state": "CLOSED"}
        assert result["closed"] is True


class TestActivitiesAndAccountDetails:
    def test_activities(self):
        session = fake_session(
            [FakeResponse(200, json_body={"cursor": "c2", "activities": [{"id": "a"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.list_activities",
            {"profile_id": 1, "next_cursor": "c1", "size": 500},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v1/profiles/1/activities")
        assert call.kwargs["params"] == {"nextCursor": "c1", "size": "100"}
        assert result == {"activities": [{"id": "a"}], "next_cursor": "c2"}

    def test_multi_currency_account(self):
        session = fake_session([FakeResponse(200, json_body={"id": 9})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.get_multi_currency_account", {"profile_id": 1}, _credentials()
        )
        assert session.request.call_args.args[1].endswith(
            "/v4/profiles/1/multi-currency-account"
        )
        assert result["multi_currency_account"]["id"] == 9

    def test_eligibility(self):
        session = fake_session([FakeResponse(200, json_body={"eligible": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.get_multi_currency_account_eligibility",
            {"country": "US", "state": "NY"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v4/multi-currency-account/eligibility")
        assert call.kwargs["params"] == {"country": "US", "state": "NY"}
        assert result["eligibility"]["eligible"] is True

    def test_eligibility_requires_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.get_multi_currency_account_eligibility", {}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_available_and_payin_currencies(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=["EUR", "USD"]),
                FakeResponse(200, json_body=["GBP"]),
            ]
        )
        adapter = _adapter_with(session)
        avail = adapter.execute(
            "wise.list_available_balance_currencies", {"profile_id": 1}, _credentials()
        )
        payin = adapter.execute(
            "wise.list_payin_currencies", {"profile_id": 1}, _credentials()
        )
        urls = [c.args[1] for c in session.request.call_args_list]
        assert urls[0].endswith(
            "/v2/borderless-accounts-configuration/profiles/1/available-currencies"
        )
        assert urls[1].endswith(
            "/v2/borderless-accounts-configuration/profiles/1/payin-currencies"
        )
        assert avail["currencies"] == ["EUR", "USD"]
        assert payin["currencies"] == ["GBP"]

    def test_account_details(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 1, "currency": {"code": "EUR"}}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.list_account_details", {"profile_id": 1}, _credentials()
        )
        assert session.request.call_args.args[1].endswith(
            "/v1/profiles/1/account-details"
        )
        assert result["account_details"][0]["id"] == 1

    def test_account_details_orders(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"status": "PENDING_USER"}]),
                FakeResponse(200, json_body={"status": "DONE"}),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "wise.list_account_details_orders",
            {"profile_id": 1, "currency": "EUR"},
            _credentials(),
        )
        created = adapter.execute(
            "wise.create_account_details_order",
            {"profile_id": 1, "currency": "EUR"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith("/v3/profiles/1/account-details-orders")
        assert first.kwargs["params"] == {"currency": "EUR"}
        assert second.args[0] == "POST"
        assert second.args[1].endswith("/v1/profiles/1/account-details-orders")
        assert second.kwargs["json"] == {"currency": "EUR"}
        assert listed["orders"][0]["status"] == "PENDING_USER"
        assert created["order"]["status"] == "DONE"

    def test_create_bank_details(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": 4}])])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.create_bank_details",
            {"profile_id": 1, "balance_id": 11},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v3/profiles/1/bank-details")
        assert call.kwargs["json"] == {"targetAccountId": 11}

    def test_return_payment(self):
        session = fake_session([FakeResponse(201, json_body={"id": 77})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.return_account_details_payment",
            {"profile_id": 1, "payment_id": 55, "reason": "CLOSED_ACCOUNT"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith(
            "/v1/profiles/1/account-details/payments/55/returns"
        )
        assert call.kwargs["json"] == {"reason": "CLOSED_ACCOUNT"}
        assert result["return"]["id"] == 77


class TestRatesAndComparison:
    def test_rates(self):
        session = fake_session([FakeResponse(200, json_body=[{"rate": 1.1}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.get_rates",
            {"source": "EUR", "target": "USD", "from": "2024-01-01", "group": "day"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v1/rates")
        assert call.kwargs["params"] == {
            "source": "EUR",
            "target": "USD",
            "from": "2024-01-01",
            "group": "day",
        }
        assert result["rates"][0]["rate"] == 1.1

    def test_comparison(self):
        session = fake_session([FakeResponse(200, json_body={"providers": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.get_comparison",
            {
                "source_currency": "GBP",
                "target_currency": "EUR",
                "send_amount": 100,
                "include_wise": False,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v4/comparisons")
        assert call.kwargs["params"] == {
            "sourceCurrency": "GBP",
            "targetCurrency": "EUR",
            "sendAmount": 100,
            "includeWise": "false",
        }

    def test_comparison_requires_amount(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.get_comparison",
                {"source_currency": "GBP", "target_currency": "EUR"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestCapabilitySchemas:
    def test_every_capability_has_a_handler_and_scope(self):
        adapter = WiseAdapter()
        scoped = set(_SCOPE_OPTIONS[0]["capabilities"])
        for cap in CAPABILITIES:
            assert cap["capability_id"] in scoped
            name = "_" + cap["capability_id"].split(".", 1)[1]
            assert callable(getattr(adapter, name))

    def test_descriptions_are_short_ui_copy(self):
        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"]["properties"].items():
                text = prop.get("description")
                if text is None:
                    continue
                assert len(text) <= 100, (cap["capability_id"], name)
                assert "\u2014" not in text and "\u2013" not in text

    def test_idempotent_mutations_require_key(self):
        for cap in CAPABILITIES:
            props = cap["parameter_schema"]["properties"]
            if "idempotency_key" in props:
                assert "idempotency_key" in cap["parameter_schema"]["required"]
                assert cap["effect"] != "read"


class TestQuoteAndRecipientExtras:
    def test_update_quote(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "q1", "payOut": "SWIFT"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.update_quote",
            {"profile_id": 1, "quote_id": "q1", "target_account": 7},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.args[1].endswith("/v3/profiles/1/quotes/q1")
        assert call.kwargs["json"] == {"targetAccount": 7}
        assert call.kwargs["headers"]["Content-Type"] == "application/merge-patch+json"
        assert result["quote"]["payOut"] == "SWIFT"

    def test_update_quote_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.update_quote", {"profile_id": 1, "quote_id": "q1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_quote_account_requirements(self):
        session = fake_session([FakeResponse(200, json_body=[{"type": "iban"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.get_quote_account_requirements",
            {"quote_id": "q1", "address_required": True},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v1/quotes/q1/account-requirements")
        assert call.kwargs["params"] == {"addressRequired": "true"}
        assert result["requirements"][0]["type"] == "iban"

    def test_refresh_quote_account_requirements(self):
        session = fake_session([FakeResponse(200, json_body=[{"type": "iban"}])])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.refresh_quote_account_requirements",
            {
                "quote_id": "q1",
                "profile_id": 1,
                "type": "iban",
                "details": {"legalType": "PRIVATE"},
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "profile": 1,
            "type": "iban",
            "details": {"legalType": "PRIVATE"},
        }

    def test_compatibility(self):
        session = fake_session([FakeResponse(200, json_body={"compatible": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.check_recipient_compatibility",
            {"recipient_id": 7, "quote_id": "q1"},
            _credentials(),
        )
        assert session.request.call_args.args[1].endswith(
            "/v2/accounts/7/quotes/q1/compatibility"
        )
        assert result["compatibility"]["compatible"] is True

    def test_accept_confirmations(self):
        session = fake_session([FakeResponse(200, json_body={"id": 7})])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.accept_recipient_confirmations",
            {"recipient_id": 7, "quote_id": "q1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.args[1].endswith("/v2/accounts/7/confirmations")
        assert call.kwargs["params"] == {"quoteId": "q1"}
        assert call.kwargs["json"] == {"acceptedOutcomes": True}

    def test_deactivate_recipient(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 7, "active": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.deactivate_recipient", {"recipient_id": 7}, _credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/v2/accounts/7")
        assert result["recipient"]["active"] is False


class TestTransferExtras:
    def test_payments(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": 1}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.list_transfer_payments", {"transfer_id": 9}, _credentials()
        )
        assert session.request.call_args.args[1].endswith("/v1/transfers/9/payments")
        assert result["payments"] == [{"id": 1}]

    def test_delivery_estimate_timezone_query(self):
        session = fake_session(
            [FakeResponse(200, json_body={"estimatedDeliveryDate": "2024-01-01"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.get_delivery_estimate",
            {"transfer_id": 9, "timezone": "Europe/London"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v1/delivery-estimates/9")
        assert call.kwargs["params"] == {"timezone": "Europe/London"}
        assert "timezone" not in call.kwargs["headers"]
        assert result["delivery_estimate"]["estimatedDeliveryDate"] == "2024-01-01"

    def test_payout_info_and_deposit_details(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"bankingPartnerName": "X"}),
                FakeResponse(200, json_body={"payinBank": {}}),
            ]
        )
        adapter = _adapter_with(session)
        payout = adapter.execute(
            "wise.get_transfer_payout_info", {"transfer_id": 9}, _credentials()
        )
        deposit = adapter.execute(
            "wise.get_transfer_deposit_details",
            {"profile_id": 1, "transfer_id": 9},
            _credentials(),
        )
        urls = [c.args[1] for c in session.request.call_args_list]
        assert urls[0].endswith("/v2/transfers/9/invoices/bankingpartner")
        assert urls[1].endswith(
            "/v1/profiles/1/transfers/9/deposit-details/bank-transfer"
        )
        assert payout["payout_info"]["bankingPartnerName"] == "X"
        assert "payinBank" in deposit["deposit_details"]

    @pytest.mark.parametrize(
        "capability,suffix,key",
        [
            ("wise.get_transfer_receipt", "/v1/transfers/9/receipt.pdf", "receipt"),
            (
                "wise.get_transfer_us_combined_receipt",
                "/v1/transfers/9/us-combined-receipt.pdf",
                "receipt",
            ),
            ("wise.get_transfer_noc", "/v1/transfers/9/documents/noc", "certificate"),
        ],
    )
    def test_documents_base64(self, capability, suffix, key):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    content=b"%PDF-1.4",
                    text="",
                    headers={"Content-Type": "application/pdf"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(capability, {"transfer_id": 9}, _credentials())
        assert session.request.call_args.args[1].endswith(suffix)
        assert result[key] == {
            "content_type": "application/pdf",
            "size_bytes": 8,
            "content_base64": base64.b64encode(b"%PDF-1.4").decode(),
        }

    def test_document_too_large(self, monkeypatch):
        import adapter as adapter_module

        monkeypatch.setattr(adapter_module, "MAX_DOCUMENT_BYTES", 4)
        session = fake_session([FakeResponse(200, content=b"%PDF-1.4", text="")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.get_transfer_receipt", {"transfer_id": 9}, _credentials()
            )
        assert exc.value.code == UPSTREAM_ERROR

    def test_third_party_transfer(self):
        session = fake_session(
            [
                FakeResponse(
                    201, json_body={"id": 50, "status": "incoming_payment_waiting"}
                ),
                FakeResponse(200, json_body={"id": 50}),
            ]
        )
        adapter = _adapter_with(session)
        created = adapter.execute(
            "wise.create_third_party_transfer",
            {
                "profile_id": 1,
                "original_transfer_id": "otid-1",
                "target_account": 7,
                "quote_id": "q1",
                "details": {"reference": "inv"},
                "originator": {"legalEntityType": "PRIVATE"},
            },
            _credentials(),
        )
        fetched = adapter.execute(
            "wise.get_third_party_transfer",
            {"profile_id": 1, "transfer_id": 50},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith("/v2/profiles/1/third-party-transfers")
        assert first.kwargs["json"]["originalTransferId"] == "otid-1"
        assert first.kwargs["json"]["quote"] == "q1"
        assert second.args[1].endswith("/v2/profiles/1/third-party-transfers/50")
        assert created["transfer"]["id"] == fetched["transfer"]["id"] == 50

    def test_third_party_transfer_requires_original_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.create_third_party_transfer",
                {
                    "profile_id": 1,
                    "target_account": 7,
                    "quote_id": "q1",
                    "details": {},
                    "originator": {},
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_paynow(self):
        session = fake_session([FakeResponse(200, json_body={"qrCode": "abc"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.create_paynow_payment",
            {"profile_id": 1, "payin_session_id": "ps-1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v1/profiles/1/payin-sessions/ps-1/paynow")
        assert result["paynow"]["qrCode"] == "abc"


class TestBatchGroups:
    def test_create_and_get(self):
        session = fake_session(
            [
                FakeResponse(201, json_body={"id": "bg-1", "version": 0}),
                FakeResponse(200, json_body={"id": "bg-1", "status": "NEW"}),
            ]
        )
        adapter = _adapter_with(session)
        created = adapter.execute(
            "wise.create_batch_group",
            {"profile_id": 1, "source_currency": "GBP", "name": "payroll"},
            _credentials(),
        )
        fetched = adapter.execute(
            "wise.get_batch_group",
            {"profile_id": 1, "batch_group_id": "bg-1"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith("/v3/profiles/1/batch-groups")
        assert first.kwargs["json"] == {"sourceCurrency": "GBP", "name": "payroll"}
        assert second.args[1].endswith("/v3/profiles/1/batch-groups/bg-1")
        assert created["batch_group"]["version"] == 0
        assert fetched["batch_group"]["status"] == "NEW"

    def test_update(self):
        session = fake_session([FakeResponse(200, json_body={"status": "COMPLETED"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.update_batch_group",
            {
                "profile_id": 1,
                "batch_group_id": "bg-1",
                "status": "COMPLETED",
                "version": "3",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"status": "COMPLETED", "version": 3}

    def test_add_transfer(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": 5, "status": "incoming_payment_waiting"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.create_batch_transfer",
            {
                "profile_id": 1,
                "batch_group_id": "bg-1",
                "target_account": 7,
                "quote_uuid": "q1",
                "customer_transaction_id": "ctx-1",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v3/profiles/1/batch-groups/bg-1/transfers")
        assert call.kwargs["json"]["customerTransactionId"] == "ctx-1"
        assert result["transfer"]["id"] == 5

    def test_add_transfer_requires_transaction_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.create_batch_transfer",
                {
                    "profile_id": 1,
                    "batch_group_id": "bg-1",
                    "target_account": 7,
                    "quote_uuid": "q1",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_fund_from_balance(self):
        session = fake_session([FakeResponse(200, json_body={"status": "COMPLETED"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.fund_batch_group",
            {"profile_id": 1, "batch_group_id": "bg-1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v3/profiles/1/batch-payments/bg-1/payments")
        assert call.kwargs["json"] == {"type": "BALANCE"}
        assert result["funding"]["status"] == "COMPLETED"

    def test_direct_debit_initiation(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": 44, "status": "NEW"}),
                FakeResponse(200, json_body={"id": 44, "status": "PROCESSING"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.create_batch_payment_initiation",
            {
                "profile_id": 1,
                "batch_group_id": "bg-1",
                "direct_debit_account_id": 3,
                "reference": "B1",
            },
            _credentials(),
        )
        got = adapter.execute(
            "wise.get_batch_payment_initiation",
            {"profile_id": 1, "batch_group_id": "bg-1", "payment_initiation_id": 44},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith(
            "/v1/profiles/1/batch-groups/bg-1/payment-initiations"
        )
        assert first.kwargs["json"] == {
            "type": "DIRECT_DEBIT",
            "accountId": 3,
            "reference": "B1",
        }
        assert second.args[1].endswith(
            "/v1/profiles/1/batch-groups/bg-1/payment-initiations/44"
        )
        assert got["payment_initiation"]["status"] == "PROCESSING"


class TestDirectDebitAccounts:
    def test_list(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": 3}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.list_direct_debit_accounts", {"profile_id": 1}, _credentials()
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v1/profiles/1/direct-debit-accounts")
        assert call.kwargs["params"] == {"type": "ACH", "currency": "USD"}
        assert result["direct_debit_accounts"][0]["id"] == 3

    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"id": 4})])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.create_direct_debit_account",
            {
                "profile_id": 1,
                "details": {"accountNumber": "123", "routingNumber": "011"},
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.kwargs["json"]["type"] == "ACH"
        assert call.kwargs["json"]["details"]["routingNumber"] == "011"


class TestUsersAndAddresses:
    def test_me(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 99, "email": "a@b.c"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("wise.get_me", {}, _credentials())
        assert session.request.call_args.args[1].endswith("/v1/me")
        assert result["user"]["id"] == 99

    def test_user_and_contact_email(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": 99}),
                FakeResponse(200, json_body={"email": "old@x.y"}),
                FakeResponse(200, json_body={"email": "new@x.y"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("wise.get_user", {"user_id": 99}, _credentials())
        got = adapter.execute(
            "wise.get_user_contact_email", {"user_id": 99}, _credentials()
        )
        put = adapter.execute(
            "wise.set_user_contact_email",
            {"user_id": 99, "email": "new@x.y"},
            _credentials(),
        )
        calls = session.request.call_args_list
        assert calls[0].args[1].endswith("/v1/users/99")
        assert calls[1].args[1].endswith("/v1/users/99/contact-email")
        assert calls[2].args[0] == "PUT"
        assert calls[2].kwargs["json"] == {"email": "new@x.y"}
        assert got == {"email": "old@x.y"}
        assert put == {"email": "new@x.y"}

    def test_addresses(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"id": 5}]),
                FakeResponse(200, json_body={"id": 5}),
                FakeResponse(200, json_body={"id": 6}),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "wise.list_addresses", {"profile_id": 1}, _credentials()
        )
        adapter.execute("wise.get_address", {"address_id": 5}, _credentials())
        created = adapter.execute(
            "wise.create_address",
            {"profile_id": 1, "details": {"country": "GB", "city": "London"}},
            _credentials(),
        )
        calls = session.request.call_args_list
        assert calls[0].kwargs["params"] == {"profile": 1}
        assert calls[1].args[1].endswith("/v1/addresses/5")
        assert calls[2].args[0] == "POST"
        assert calls[2].kwargs["json"]["profile"] == 1
        assert listed["addresses"][0]["id"] == 5
        assert created["address"]["id"] == 6

    def test_address_requirements_get_and_post(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"type": "address"}]),
                FakeResponse(200, json_body=[{"type": "address", "fields": []}]),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("wise.get_address_requirements", {}, _credentials())
        adapter.execute(
            "wise.get_address_requirements",
            {"details": {"country": "US", "state": "AZ"}},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[0] == "GET"
        assert first.args[1].endswith("/v1/address-requirements")
        assert second.args[0] == "POST"
        assert second.kwargs["json"] == {"details": {"country": "US", "state": "AZ"}}


class TestProfileWebhooks:
    def test_list_get_delete(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"id": "s-1"}]),
                FakeResponse(200, json_body={"id": "s-1"}),
                FakeResponse(204),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "wise.list_profile_webhooks", {"profile_id": 1}, _credentials()
        )
        adapter.execute(
            "wise.get_profile_webhook",
            {"profile_id": 1, "subscription_id": "s-1"},
            _credentials(),
        )
        deleted = adapter.execute(
            "wise.delete_profile_webhook",
            {"profile_id": 1, "subscription_id": "s-1"},
            _credentials(),
        )
        calls = session.request.call_args_list
        assert calls[0].args[1].endswith("/v3/profiles/1/subscriptions")
        assert calls[1].args[1].endswith("/v3/profiles/1/subscriptions/s-1")
        assert calls[2].args[0] == "DELETE"
        assert listed["subscriptions"][0]["id"] == "s-1"
        assert deleted == {"deleted": True, "subscription_id": "s-1"}

    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"id": "s-2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.create_profile_webhook",
            {
                "profile_id": 1,
                "name": "hook",
                "trigger_on": "transfers#state-change",
                "url": "https://example.com/hook",
            },
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {
            "name": "hook",
            "trigger_on": "transfers#state-change",
            "delivery": {"version": "2.0.0", "url": "https://example.com/hook"},
        }

    def test_create_rejects_plain_http(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.create_profile_webhook",
                {
                    "profile_id": 1,
                    "name": "hook",
                    "trigger_on": "transfers#state-change",
                    "url": "http://example.com/hook",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestCards:
    def test_list_cards(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"cards": [{"token": "ct-1"}], "totalCount": 1}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.list_cards", {"profile_id": 1, "page_size": 5}, _credentials()
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v3/spend/profiles/1/cards")
        assert call.kwargs["params"] == {"pageSize": "10", "pageNumber": "1"}
        assert result == {"cards": [{"token": "ct-1"}], "total_count": 1}

    def test_get_and_status(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"token": "ct-1"}),
                FakeResponse(
                    200, json_body={"token": "ct-1", "status": {"value": "FROZEN"}}
                ),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.get_card", {"profile_id": 1, "card_token": "ct-1"}, _credentials()
        )
        result = adapter.execute(
            "wise.update_card_status",
            {"profile_id": 1, "card_token": "ct-1", "status": "FROZEN"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith("/v3/spend/profiles/1/cards/ct-1")
        assert second.args[0] == "PUT"
        assert second.args[1].endswith("/v3/spend/profiles/1/cards/ct-1/status")
        assert second.kwargs["json"] == {"status": "FROZEN"}
        assert result["card"]["status"]["value"] == "FROZEN"

    def test_reset_pin_count(self):
        session = fake_session([FakeResponse(200, json_body={"token": "ct-1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.reset_card_pin_count",
            {"profile_id": 1, "card_token": "ct-1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v3/spend/profiles/1/cards/ct-1/reset-pin-count")

    def test_permissions(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"permissions": [{"type": "ECOM", "isEnabled": True}]},
                ),
                FakeResponse(
                    200,
                    json_body={"permissions": [{"type": "ECOM", "isEnabled": False}]},
                ),
            ]
        )
        adapter = _adapter_with(session)
        got = adapter.execute(
            "wise.get_card_permissions",
            {"profile_id": 1, "card_token": "ct-1"},
            _credentials(),
        )
        updated = adapter.execute(
            "wise.update_card_permissions",
            {
                "profile_id": 1,
                "card_token": "ct-1",
                "permissions": [{"type": "ECOM", "is_enabled": False}],
            },
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith(
            "/v3/spend/profiles/1/cards/ct-1/spending-permissions"
        )
        assert second.args[0] == "PATCH"
        assert second.args[1].endswith(
            "/v4/spend/profiles/1/cards/ct-1/spending-permissions"
        )
        assert second.kwargs["json"] == {
            "permissions": [{"type": "ECOM", "isEnabled": False}]
        }
        assert got["permissions"][0]["isEnabled"] is True
        assert updated["permissions"][0]["isEnabled"] is False

    def test_permissions_must_be_list(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.update_card_permissions",
                {
                    "profile_id": 1,
                    "card_token": "ct-1",
                    "permissions": {"type": "ECOM"},
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_kiosk_production(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"status": "PENDING"}),
                FakeResponse(200, json_body={"status": "PRODUCING"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.get_card_production",
            {"profile_id": 1, "card_token": "ct-1"},
            _credentials(),
        )
        adapter.execute(
            "wise.produce_card",
            {"profile_id": 1, "card_token": "ct-1", "kiosk_id": "WIS00001"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith("/v3/spend/profiles/1/cards/ct-1/production")
        assert second.args[0] == "PUT"
        assert second.kwargs["json"] == {"kioskId": "WIS00001"}

    def test_payment_tokens(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"paymentTokens": [{"walletName": "APPLE_PAY"}]}
                ),
                FakeResponse(204),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "wise.list_card_payment_tokens",
            {"profile_id": 1, "card_token": "ct-1"},
            _credentials(),
        )
        adapter.execute(
            "wise.activate_card_payment_token",
            {
                "profile_id": 1,
                "card_token": "ct-1",
                "payment_token_reference": "DNITHE1",
                "activation": "APPROVE",
            },
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.kwargs["json"] == {"walletNames": ["APPLE_PAY", "GOOGLE_PAY"]}
        assert second.args[1].endswith(
            "/v3/spend/profiles/1/cards/ct-1/payment-tokens/DNITHE1/activation"
        )
        assert second.kwargs["json"] == {"activation": "APPROVE"}
        assert listed["payment_tokens"][0]["walletName"] == "APPLE_PAY"


class TestCardOrders:
    def test_create_order_idempotence(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 70, "status": "PLACED"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.create_card_order",
            {
                "profile_id": 1,
                "program": "VISA_DEBIT_BUSINESS_UK_1_CARDS_API",
                "card_holder_name": "Ada Lovelace",
                "lifetime_limit": 0,
                "idempotency_key": "co-1",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v3/spend/profiles/1/card-orders")
        assert call.kwargs["headers"]["X-idempotence-uuid"] == "co-1"
        assert call.kwargs["json"] == {
            "program": "VISA_DEBIT_BUSINESS_UK_1_CARDS_API",
            "cardHolderName": "Ada Lovelace",
            "lifetimeLimit": 0,
        }
        assert result["card_order"]["status"] == "PLACED"
        assert result["idempotency_key"] == "co-1"

    def test_list_get_programs_requirements_cancel(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"cardOrders": [{"id": 70}], "totalCount": 1}
                ),
                FakeResponse(200, json_body={"id": 70}),
                FakeResponse(200, json_body={"cardPrograms": [{"name": "P1"}]}),
                FakeResponse(200, json_body={"requirements": []}),
                FakeResponse(202),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "wise.list_card_orders", {"profile_id": 1}, _credentials()
        )
        adapter.execute(
            "wise.get_card_order",
            {"profile_id": 1, "card_order_id": 70},
            _credentials(),
        )
        programs = adapter.execute(
            "wise.list_card_programs", {"profile_id": 1}, _credentials()
        )
        adapter.execute(
            "wise.get_card_order_requirements",
            {"profile_id": 1, "card_order_id": 70},
            _credentials(),
        )
        adapter.execute(
            "wise.cancel_card_order",
            {"profile_id": 1, "card_order_id": 70},
            _credentials(),
        )
        calls = session.request.call_args_list
        assert calls[0].args[1].endswith("/v3/spend/profiles/1/card-orders")
        assert calls[1].args[1].endswith("/v3/spend/profiles/1/card-orders/70")
        assert (
            calls[2].args[1].endswith("/v3/spend/profiles/1/card-orders/availability")
        )
        assert (
            calls[3]
            .args[1]
            .endswith("/v3/spend/profiles/1/card-orders/70/requirements")
        )
        assert calls[4].args[0] == "PUT"
        assert calls[4].kwargs["json"] == {"status": "CANCELLED"}
        assert listed["card_orders"][0]["id"] == 70
        assert programs["programs"][0]["name"] == "P1"

    def test_validate_address(self):
        session = fake_session([FakeResponse(200, json_body={"isValid": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.validate_card_address",
            {"first_line": "1 Main St", "city": "London", "country": "GB"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v3/spend/address/validate")
        assert call.kwargs["json"] == {
            "firstLine": "1 Main St",
            "city": "London",
            "country": "GB",
        }
        assert result["validation"]["isValid"] is True


class TestCardTransactionsAndLimits:
    def test_list_transactions(self):
        session = fake_session(
            [FakeResponse(200, json_body={"transactions": [{"id": 1}, {"id": 2}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.list_card_transactions",
            {
                "profile_id": 1,
                "card_token": "ct-1",
                "from_creation_time": "2024-01-01T00:00:00Z",
                "to_creation_time": "2024-02-01T00:00:00Z",
                "last_id": 9,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v4/spend/profiles/1/cards/ct-1/transactions")
        assert call.kwargs["params"] == {
            "fromCreationTime": "2024-01-01T00:00:00Z",
            "toCreationTime": "2024-02-01T00:00:00Z",
            "pageSize": "20",
            "lastId": "9",
        }
        assert result["last_id"] == 2

    def test_get_transaction(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 5, "state": "COMPLETED"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.get_card_transaction",
            {"profile_id": 1, "transaction_id": 5},
            _credentials(),
        )
        assert session.request.call_args.args[1].endswith(
            "/v4/spend/profiles/1/cards/transactions/5"
        )
        assert result["transaction"]["state"] == "COMPLETED"

    def test_card_limits(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"daily": None}),
                FakeResponse(200, json_body={"daily": {"value": {"amount": 50}}}),
                FakeResponse(200, json_body={}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.get_card_spend_limits",
            {"profile_id": 1, "card_token": "ct-1"},
            _credentials(),
        )
        adapter.execute(
            "wise.update_card_spend_limits",
            {"profile_id": 1, "card_token": "ct-1", "currency": "GBP", "daily": 50},
            _credentials(),
        )
        adapter.execute(
            "wise.delete_card_spend_limit",
            {"profile_id": 1, "card_token": "ct-1", "granularity": "DAILY"},
            _credentials(),
        )
        calls = session.request.call_args_list
        assert calls[0].args[1].endswith("/v4/spend/profiles/1/cards/ct-1/spend-limits")
        assert calls[1].args[0] == "PATCH"
        assert calls[1].kwargs["json"] == {
            "daily": {"value": {"amount": 50.0, "currency": "GBP"}}
        }
        assert calls[2].args[0] == "DELETE"
        assert (
            calls[2]
            .args[1]
            .endswith("/v4/spend/profiles/1/cards/ct-1/spend-limits/DAILY")
        )

    def test_card_limits_require_window(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.update_card_spend_limits",
                {"profile_id": 1, "card_token": "ct-1", "currency": "GBP"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_profile_limits(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={}),
                FakeResponse(200, json_body={"type": "PURCHASE"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.get_profile_spend_limits", {"profile_id": 1}, _credentials()
        )
        adapter.execute(
            "wise.update_profile_spend_limits",
            {
                "profile_id": 1,
                "type": "PURCHASE",
                "currency": "EUR",
                "daily": 100,
                "monthly": 1000,
            },
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith("/v4/spend/profiles/1/spend-limits")
        assert second.args[0] == "PATCH"
        assert second.kwargs["json"] == {
            "type": "PURCHASE",
            "aggregateWindow": {
                "daily": {"value": {"amount": 100.0, "currency": "EUR"}},
                "monthly": {"value": {"amount": 1000.0, "currency": "EUR"}},
            },
        }

    @pytest.mark.parametrize("window", ["daily", "monthly"])
    def test_profile_limits_require_both_windows(self, window):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.update_profile_spend_limits",
                {"profile_id": 1, "type": "PURCHASE", "currency": "EUR", window: 10},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        schema = next(
            c["parameter_schema"]
            for c in CAPABILITIES
            if c["capability_id"] == "wise.update_profile_spend_limits"
        )
        assert {"daily", "monthly"} <= set(schema["required"])


class TestDisputesAnd3ds:
    def test_reasons_list_get(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"code": "FRAUD"}]),
                FakeResponse(
                    200, json_body={"disputes": [{"id": "d1"}], "totalCount": 1}
                ),
                FakeResponse(200, json_body={"id": "d1"}),
            ]
        )
        adapter = _adapter_with(session)
        reasons = adapter.execute(
            "wise.list_dispute_reasons", {"profile_id": 1}, _credentials()
        )
        listed = adapter.execute(
            "wise.list_disputes", {"profile_id": 1, "status": "ACTIVE"}, _credentials()
        )
        adapter.execute(
            "wise.get_dispute", {"profile_id": 1, "dispute_id": "d1"}, _credentials()
        )
        calls = session.request.call_args_list
        assert calls[0].args[1].endswith("/v3/spend/profiles/1/dispute-form/reasons")
        assert calls[1].kwargs["params"] == {
            "pageSize": "10",
            "pageNumber": "1",
            "status": "ACTIVE",
        }
        assert calls[2].args[1].endswith("/v3/spend/profiles/1/disputes/d1")
        assert reasons["reasons"][0]["code"] == "FRAUD"
        assert listed["total_count"] == 1

    def test_submit_and_withdraw(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": "d2"}),
                FakeResponse(200, json_body={"id": "d2", "status": "CLOSED"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.submit_dispute",
            {
                "profile_id": 1,
                "scheme": "VISA",
                "reason": "NO_RECOGNIZE",
                "transaction_id": "123",
                "form": {"description": "unknown"},
            },
            _credentials(),
        )
        result = adapter.execute(
            "wise.withdraw_dispute",
            {"profile_id": 1, "dispute_id": "d2"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith(
            "/v3/spend/profiles/1/dispute-form/flows/VISA/NO_RECOGNIZE"
        )
        assert first.kwargs["json"]["transaction"] == {"transactionId": "123"}
        assert second.args[0] == "PUT"
        assert second.kwargs["json"] == {"status": "CLOSED"}
        assert result["dispute"]["status"] == "CLOSED"

    def test_3ds_result(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.submit_3ds_challenge_result",
            {
                "profile_id": 1,
                "transaction_reference": "148579538",
                "challenge_status": "APPROVED",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v3/spend/profiles/1/3dsecure/challenge-result")
        assert call.kwargs["json"] == {
            "transactionReference": "148579538",
            "challengeStatus": "APPROVED",
        }
        assert result == {"challenge_status": "APPROVED"}


class TestProfileManagement:
    PERSON = {
        "first_name": "Ada",
        "last_name": "Lovelace",
        "date_of_birth": "1990-01-01",
        "address": {"country": "GB"},
        "contact_details": {"email": "ada@example.com"},
    }

    def test_create_personal(self):
        session = fake_session([FakeResponse(200, json_body={"id": 10})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.create_personal_profile",
            {**self.PERSON, "external_customer_id": "c-1", "idempotency_key": "p-1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v2/profiles/personal-profile")
        assert call.kwargs["headers"]["X-idempotence-uuid"] == "p-1"
        assert call.kwargs["json"] == {
            "firstName": "Ada",
            "lastName": "Lovelace",
            "dateOfBirth": "1990-01-01",
            "address": {"country": "GB"},
            "contactDetails": {"email": "ada@example.com"},
            "externalCustomerId": "c-1",
        }
        assert result["profile"]["id"] == 10

    def test_create_personal_missing_field(self):
        adapter = _adapter_with(fake_session([]))
        person = dict(self.PERSON)
        person.pop("date_of_birth")
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("wise.create_personal_profile", person, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update_personal(self):
        session = fake_session([FakeResponse(200, json_body={"id": 10})])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.update_personal_profile",
            {"profile_id": 10, "preferred_name": "Ada L"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/v2/profiles/10/personal-profile")
        assert call.kwargs["json"] == {"preferredName": "Ada L"}

    def test_create_and_update_business(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": 20}),
                FakeResponse(200, json_body={"id": 20}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.create_business_profile",
            {
                "business_name": "Acme",
                "company_type": "LIMITED",
                "address": {"country": "GB"},
                "actor_email": "boss@acme.test",
            },
            _credentials(),
        )
        adapter.execute(
            "wise.update_business_profile",
            {"profile_id": 20, "webpage": "https://acme.test"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith("/v3/profiles/business-profile")
        assert first.kwargs["json"]["actorEmail"] == "boss@acme.test"
        assert uuid.UUID(first.kwargs["headers"]["X-idempotence-uuid"]).version == 4
        assert second.args[1].endswith("/v2/profiles/20/business-profile")
        assert second.kwargs["json"] == {"webpage": "https://acme.test"}

    def test_business_representative(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"firstName": "A"}),
                FakeResponse(200, json_body={"firstName": "B"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.get_business_representative", {"profile_id": 20}, _credentials()
        )
        result = adapter.execute(
            "wise.update_business_representative",
            {"profile_id": 20, "update_context": "UPDATE_DETAILS", "first_name": "B"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith(
            "/v3/profiles/20/business-profile/business-representative"
        )
        assert second.kwargs["json"] == {
            "updateContext": "UPDATE_DETAILS",
            "firstName": "B",
        }
        assert result["business_representative"]["firstName"] == "B"

    @pytest.mark.parametrize("kind", ["directors", "ubos"])
    def test_people(self, kind):
        person = {"firstName": "A", "lastName": "B", "dateOfBirth": "1980-01-01"}
        session = fake_session(
            [
                FakeResponse(200, json_body=[person]),
                FakeResponse(200, json_body=[person]),
                FakeResponse(200, json_body=[person]),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            f"wise.list_{kind}", {"profile_id": 20}, _credentials()
        )
        adapter.execute(
            f"wise.add_{kind}", {"profile_id": 20, kind: [person]}, _credentials()
        )
        adapter.execute(
            f"wise.replace_{kind}", {"profile_id": 20, kind: [person]}, _credentials()
        )
        calls = session.request.call_args_list
        assert [c.args[0] for c in calls] == ["GET", "POST", "PUT"]
        assert all(c.args[1].endswith(f"/v1/profiles/20/{kind}") for c in calls)
        assert calls[1].kwargs["json"] == [person]
        assert listed[kind] == [person]

    def test_people_must_be_list(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.add_directors",
                {"profile_id": 20, "directors": {}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_window(self):
        session = fake_session(
            [FakeResponse(200, json_body={}), FakeResponse(200, json_body={})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.open_profile_update_window", {"profile_id": 10}, _credentials()
        )
        adapter.execute(
            "wise.close_profile_update_window", {"profile_id": 10}, _credentials()
        )
        first, second = session.request.call_args_list
        assert first.args[0] == "POST"
        assert second.args[0] == "DELETE"
        assert second.args[1].endswith("/v1/profiles/10/update-window")

    def test_verification_documents(self):
        session = fake_session(
            [FakeResponse(200, json_body={}), FakeResponse(200, json_body={})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.create_verification_document",
            {"profile_id": 10, "type": "PASSPORT", "unique_identifier": "X1"},
            _credentials(),
        )
        adapter.execute(
            "wise.update_verification_document",
            {
                "profile_id": 10,
                "type": "PASSPORT",
                "client_id": "cl-1",
                "sex": "FEMALE",
                "place_of_birth": "London",
            },
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.kwargs["json"] == {"type": "PASSPORT", "uniqueIdentifier": "X1"}
        assert second.args[0] == "PUT"
        assert second.kwargs["json"] == {
            "type": "PASSPORT",
            "sex": "FEMALE",
            "placeOfBirth": "London",
            "clientId": "cl-1",
        }


class TestVerificationAndKyc:
    def test_verification_status(self):
        session = fake_session([FakeResponse(200, json_body={"GBP": "verified"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.check_verification_status",
            {"profile_id": 10, "source_currencies": ["GBP", "EUR"]},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith(
            "/v3/profiles/10/verification-status/bank-transfer"
        )
        assert call.kwargs["params"] == {"source_currencies": "GBP,EUR"}
        assert result["verification_status"]["GBP"] == "verified"

    def test_required_evidences_and_submit(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"required_evidences": ["SOURCE_OF_INCOME"]}
                ),
                FakeResponse(
                    207, json_body=[{"evidence": "SOURCE_OF_INCOME", "status": 200}]
                ),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.list_required_evidences", {"profile_id": 10}, _credentials()
        )
        result = adapter.execute(
            "wise.submit_verification_evidences",
            {"profile_id": 10, "main_source_of_income": "SALARY"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith(
            "/v3/profiles/10/verification-status/required-evidences"
        )
        assert second.args[1].endswith(
            "/v5/profiles/10/additional-verification/upload-evidences"
        )
        assert second.kwargs["json"] == {"mainSourceOfIncome": "SALARY"}
        assert result["result"][0]["status"] == 200

    def test_submit_evidences_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.submit_verification_evidences", {"profile_id": 10}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_kyc_reviews(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"id": "kr-1"}]),
                FakeResponse(
                    200, json_body={"id": "kr-1", "status": "WAITING_CUSTOMER_INPUT"}
                ),
                FakeResponse(202, json_body={"id": "kr-2"}),
                FakeResponse(
                    200,
                    json_body={"id": "kr-2", "link": {"value": "https://wise.com/x"}},
                ),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "wise.list_kyc_reviews", {"profile_id": 10}, _credentials()
        )
        adapter.execute(
            "wise.get_kyc_review",
            {"profile_id": 10, "kyc_review_id": "kr-1"},
            _credentials(),
        )
        adapter.execute(
            "wise.create_kyc_review",
            {"profile_id": 10, "type": "QUOTE", "trigger_id": "q-1"},
            _credentials(),
        )
        updated = adapter.execute(
            "wise.update_kyc_review",
            {
                "profile_id": 10,
                "kyc_review_id": "kr-2",
                "redirect_url": "https://app.test/done",
            },
            _credentials(),
        )
        calls = session.request.call_args_list
        assert calls[0].args[1].endswith("/v1/profiles/10/kyc-reviews")
        assert calls[1].args[1].endswith("/v2/profiles/10/kyc-reviews/kr-1")
        assert calls[2].kwargs["json"] == {
            "type": "QUOTE",
            "triggerData": {"id": "q-1"},
        }
        assert calls[3].args[0] == "PATCH"
        assert calls[3].kwargs["json"] == {"redirectUrl": "https://app.test/done"}
        assert listed["kyc_reviews"][0]["id"] == "kr-1"
        assert updated["kyc_review"]["link"]["value"] == "https://wise.com/x"

    def test_kyc_redirect_must_be_https(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.update_kyc_review",
                {"profile_id": 10, "kyc_review_id": "kr-2", "redirect_url": "http://x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestSimulation:
    def test_rejects_live(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.simulate_verify_all_profiles",
                {"environment": "live"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_balance_topup(self):
        session = fake_session([FakeResponse(200, json_body={"state": "COMPLETED"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.simulate_balance_topup",
            {"profile_id": 1, "balance_id": 11, "currency": "EUR", "amount": 100},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == SANDBOX_BASE + "/v1/simulation/balance/topup"
        assert call.kwargs["json"] == {
            "profileId": 1,
            "balanceId": 11,
            "currency": "EUR",
            "amount": 100.0,
        }
        assert result["topup"]["state"] == "COMPLETED"

    def test_transfer_state_and_payout_failure(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": 9, "status": "processing"}),
                FakeResponse(200, json_body={"id": 9}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.simulate_transfer_state",
            {"transfer_id": 9, "status": "processing"},
            _credentials(),
        )
        adapter.execute(
            "wise.simulate_transfer_payout_failure",
            {"transfer_id": 9, "failure_reason_code": "ACCOUNT_CLOSED"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[0] == "GET"
        assert first.args[1].endswith("/v1/simulation/transfers/9/processing")
        assert second.args[1].endswith("/v1/simulation/transfers/9/payout-failure")
        assert second.kwargs["json"] == {"failure_reason_code": "ACCOUNT_CLOSED"}
        assert result["transfer"]["status"] == "processing"

    def test_incoming_payments(self):
        session = fake_session(
            [FakeResponse(201, json_body={}), FakeResponse(200, json_body={})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.simulate_incoming_bank_transfer",
            {
                "profile_id": 1,
                "currency": "USD",
                "amount": 5,
                "sender_name": "Jane",
                "beneficiary_address": {"city": "Austin", "country": "US"},
            },
            _credentials(),
        )
        adapter.execute(
            "wise.simulate_incoming_swift",
            {"profile_id": 1, "currency": "USD", "amount": 5, "sender_bic": "BIC1"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith(
            "/v1/simulation/profiles/1/bank-transactions/import"
        )
        assert first.kwargs["json"] == {
            "currency": "USD",
            "amount": 5.0,
            "senderName": "Jane",
            "beneficiaryAddress": {"city": "Austin", "country": "US"},
        }
        assert second.args[1].endswith("/v1/simulation/profiles/1/swift-in")
        assert second.kwargs["json"] == {
            "currencyCode": "USD",
            "amount": 5.0,
            "senderBic": "BIC1",
        }

    def test_verifications(self):
        session = fake_session(
            [FakeResponse(200, json_body={}), FakeResponse(200, json_body={})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.simulate_profile_verification", {"profile_id": 1}, _credentials()
        )
        adapter.execute("wise.simulate_verify_all_profiles", {}, _credentials())
        first, second = session.request.call_args_list
        assert first.args[1].endswith("/v1/simulation/profiles/1/verifications")
        assert second.args[1].endswith("/v1/simulation/verify-profile")

    def test_card_flow(self):
        ref = {"transactionId": 1}
        session = fake_session(
            [
                FakeResponse(200, json_body={}),
                FakeResponse(200, json_body={"reference": ref}),
                FakeResponse(200, json_body={}),
                FakeResponse(200, json_body={}),
                FakeResponse(200, json_body=[{"id": 1}]),
            ]
        )
        adapter = _adapter_with(session)
        card = {"profile_id": 1, "card_token": "ct-1"}
        adapter.execute(
            "wise.simulate_card_production",
            {**card, "status": "PRODUCED"},
            _credentials(),
        )
        auth = adapter.execute(
            "wise.simulate_card_authorisation",
            {**card, "amount": 10, "currency": "GBP", "transaction_type": "PURCHASE"},
            _credentials(),
        )
        settle = {**card, "amount": 10, "currency": "GBP", "ref": ref}
        adapter.execute("wise.simulate_card_clearing", settle, _credentials())
        adapter.execute("wise.simulate_card_reversal", settle, _credentials())
        listed = adapter.execute(
            "wise.list_simulated_card_transactions", card, _credentials()
        )
        calls = session.request.call_args_list
        base = "/simulation/spend/profiles/1/cards/ct-1"
        assert calls[0].args[1].endswith(f"/v1{base}/production")
        assert calls[1].args[1].endswith(f"/v2{base}/transactions/authorisation")
        assert calls[1].kwargs["json"] == {
            "amount": {"value": 10.0, "currency": "GBP"},
            "transactionType": "PURCHASE",
        }
        assert calls[2].args[1].endswith(f"/v1{base}/transactions/clearing")
        assert calls[2].kwargs["json"]["ref"] == ref
        assert calls[3].args[1].endswith(f"/v1{base}/transactions/reversal")
        assert calls[4].args[1].endswith(f"/v2{base}/transactions")
        assert auth["authorisation"]["reference"] == ref
        assert listed["transactions"] == [{"id": 1}]

    def test_kyc_simulation(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"key": "ID"}])]
            + [FakeResponse(202, json_body={})] * 3
        )
        adapter = _adapter_with(session)
        review = {"profile_id": 1, "kyc_review_id": "kr-1"}
        listed = adapter.execute(
            "wise.list_simulated_kyc_requirements", review, _credentials()
        )
        adapter.execute(
            "wise.simulate_kyc_requirement_add",
            {**review, "requirement": "ID", "requested_action": "APPROVE"},
            _credentials(),
        )
        adapter.execute(
            "wise.simulate_kyc_requirement_submit",
            {**review, "requirement": "ID"},
            _credentials(),
        )
        adapter.execute(
            "wise.simulate_kyc_review_verify",
            {**review, "requested_action": "APPROVE"},
            _credentials(),
        )
        calls = session.request.call_args_list
        base = "/v2/simulation/profiles/1/kyc-reviews/kr-1"
        assert calls[0].args[1].endswith(f"{base}/requirements")
        assert calls[1].kwargs["json"] == {
            "requirement": "ID",
            "requestedAction": "APPROVE",
        }
        assert calls[2].args[1].endswith(f"{base}/requirements/submit")
        assert calls[3].args[1].endswith(f"{base}/verify")
        assert listed["requirements"] == [{"key": "ID"}]


class TestAccountDetailsById:
    def test_get_account_details(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 7, "state": "ACTIVE", "country": "GB"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.get_account_details", {"account_details_id": 7}, _credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == SANDBOX_BASE + "/2026Q4/balances/account-details/7"
        assert result["account_details"]["country"] == "GB"

    def test_rejects_traversal(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.get_account_details", {"account_details_id": ".."}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestCardholderSpendLimits:
    def test_get(self):
        limits = [{"type": "PURCHASE", "aggregateWindow": {"daily": None}}]
        session = fake_session([FakeResponse(200, json_body={"spendLimits": limits})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.get_cardholder_spend_limits",
            {"profile_id": 1, "card_holder_profile_id": 5},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == (
            SANDBOX_BASE
            + "/2026Q4/spend/profiles/1/card-holder-profiles/5/spend-limits"
        )
        assert result["spend_limits"] == limits

    def test_update(self):
        session = fake_session([FakeResponse(200, json_body={"spendLimits": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.update_cardholder_spend_limits",
            {
                "profile_id": 1,
                "card_holder_profile_id": 5,
                "currency": "GBP",
                "daily": 100,
                "monthly": 1000,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.args[1].endswith("/card-holder-profiles/5/spend-limits")
        assert call.kwargs["json"] == {
            "type": "PURCHASE",
            "aggregateWindow": {
                "daily": {"value": {"amount": 100.0, "currency": "GBP"}},
                "monthly": {"value": {"amount": 1000.0, "currency": "GBP"}},
            },
        }

    def test_update_requires_window(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.update_cardholder_spend_limits",
                {"profile_id": 1, "card_holder_profile_id": 5, "currency": "GBP"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.delete_cardholder_spend_limits",
            {"profile_id": 1, "card_holder_profile_id": 5},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/card-holder-profiles/5/spend-limits")
        assert result == {"deleted": True, "card_holder_profile_id": 5}


class TestPaymentInstruments:
    def test_create(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "pi-1", "status": "PENDING"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.create_payment_instrument",
            {
                "profile_id": 1,
                "type": "BACS",
                "account_number": "12345678",
                "branch_code": "00-00-00",
                "account_owner_details": {"email": "a@example.com"},
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == SANDBOX_BASE + "/2026Q4/profiles/1/payment-instruments"
        assert call.kwargs["json"] == {
            "type": "BACS",
            "accountNumber": "12345678",
            "branchCode": "00-00-00",
            "accountOwnerDetails": {"email": "a@example.com"},
        }
        assert result["payment_instrument"]["status"] == "PENDING"

    def test_get_and_confirm(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": "pi-1", "status": "PENDING"}),
                FakeResponse(200, json_body={"id": "pi-1", "status": "CONNECTED"}),
            ]
        )
        adapter = _adapter_with(session)
        ids = {"profile_id": 1, "payment_instrument_id": "pi-1"}
        adapter.execute("wise.get_payment_instrument", ids, _credentials())
        result = adapter.execute("wise.confirm_payment_instrument", ids, _credentials())
        first, second = session.request.call_args_list
        assert first.args[0] == "GET"
        assert first.args[1].endswith("/2026Q4/profiles/1/payment-instruments/pi-1")
        assert second.args[0] == "POST"
        assert second.args[1].endswith("/payment-instruments/pi-1/manual-confirmation")
        assert result["payment_instrument"]["status"] == "CONNECTED"

    def test_payins(self):
        payin = {"id": "py-1", "status": "PROCESSING", "payinSessionId": "s-1"}
        session = fake_session(
            [
                FakeResponse(200, json_body=payin),
                FakeResponse(200, json_body={"payins": [payin]}),
            ]
        )
        adapter = _adapter_with(session)
        created = adapter.execute(
            "wise.create_payment_instrument_payin",
            {
                "profile_id": 1,
                "payment_instrument_id": "pi-1",
                "payin_session_id": "s-1",
                "reference": "PAY0001",
            },
            _credentials(),
        )
        listed = adapter.execute(
            "wise.list_payment_instrument_payins",
            {"profile_id": 1, "payment_instrument_id": "pi-1"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[0] == "POST"
        assert first.args[1].endswith("/payment-instruments/pi-1/payins")
        assert first.kwargs["json"] == {
            "payinSessionId": "s-1",
            "reference": "PAY0001",
        }
        assert second.args[0] == "GET"
        assert created["payin"]["id"] == "py-1"
        assert listed["payins"] == [payin]

    def test_payin_requires_session(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.create_payment_instrument_payin",
                {"profile_id": 1, "payment_instrument_id": "pi-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_simulations(self):
        session = fake_session(
            [FakeResponse(204), FakeResponse(200, json_body={"status": "SETTLED"})]
        )
        adapter = _adapter_with(session)
        ids = {"profile_id": 1, "payment_instrument_id": "pi-1"}
        adapter.execute(
            "wise.simulate_payment_instrument_status",
            {**ids, "scenario": "DISCONNECTED"},
            _credentials(),
        )
        result = adapter.execute(
            "wise.simulate_payin_status",
            {**ids, "payin_id": "py-1", "scenario": "SETTLED"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1] == (
            SANDBOX_BASE + "/2026Q4/simulation/profiles/1/payment-instruments/pi-1"
        )
        assert first.kwargs["json"] == {"scenario": "DISCONNECTED"}
        assert second.args[1].endswith("/payment-instruments/pi-1/payins/py-1")
        assert result["payin"]["status"] == "SETTLED"

    def test_simulation_rejects_live(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.simulate_payin_status",
                {
                    "profile_id": 1,
                    "payment_instrument_id": "pi-1",
                    "payin_id": "py-1",
                    "scenario": "FAILED",
                    "environment": "live",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_transfer_exposes_payin_session(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 9, "payinSessionId": "s-1"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.get_transfer", {"transfer_id": 9}, _credentials()
        )
        assert result["transfer"]["payin_session_id"] == "s-1"


class TestEmbeddedLinkRequests:
    def test_recipient_link(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "url": "https://wise-sandbox.com/embedded-flows?x=1",
                        "expiresAt": "2026-06-15T13:23:20Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.create_recipient_link_request",
            {
                "profile_id": 1,
                "redirect_url": "https://example.com/return",
                "target_currency": "USD",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == (
            SANDBOX_BASE + "/2026Q4/profiles/1/embedded-flows/link-requests/recipients"
        )
        assert call.kwargs["json"] == {
            "redirectUrl": "https://example.com/return",
            "targetCurrency": "USD",
        }
        assert result == {
            "url": "https://wise-sandbox.com/embedded-flows?x=1",
            "expires_at": "2026-06-15T13:23:20Z",
        }

    def test_payment_instrument_and_kyc_links(self):
        session = fake_session(
            [FakeResponse(201, json_body={"url": "u"}) for _ in range(2)]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.create_payment_instrument_link_request",
            {"profile_id": 1, "redirect_url": "https://e.x/r", "method": "SEPA"},
            _credentials(),
        )
        adapter.execute(
            "wise.create_kyc_review_link_request",
            {"profile_id": 1, "redirect_url": "https://e.x/r", "kyc_review_id": "k1"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith("/link-requests/payment-instrument")
        assert first.kwargs["json"] == {
            "redirectUrl": "https://e.x/r",
            "method": "SEPA",
        }
        assert second.args[1].endswith("/link-requests/kyc-reviews")
        assert second.kwargs["json"]["kycReviewId"] == "k1"

    @pytest.mark.parametrize(
        "capability, extra",
        [
            ("wise.create_recipient_link_request", {}),
            ("wise.create_payment_instrument_link_request", {"method": "SEPA"}),
            ("wise.create_kyc_review_link_request", {"kyc_review_id": "k1"}),
        ],
    )
    def test_redirect_url_must_be_https(self, capability, extra):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                capability,
                {"profile_id": 1, "redirect_url": "http://e.x/r", **extra},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_requires_redirect_url(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.create_recipient_link_request", {"profile_id": 1}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_link_request(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "lr-1", "type": "RECIPIENT"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.get_embedded_link_request",
            {"link_request_id": "lr-1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert (
            call.args[1] == SANDBOX_BASE + "/2026Q4/embedded-flows/link-requests/lr-1"
        )
        assert result["link_request"]["type"] == "RECIPIENT"


class TestSimulationCalver:
    def test_delivery_update_defaults_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"observation_id": "o1", "occurred_at": "t"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.simulate_transfer_delivery_update",
            {"transfer_id": 9, "delivery_update": "scheme_settled"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == (
            SANDBOX_BASE + "/2026Q4/simulation/transfers/9/delivery-update"
        )
        assert call.kwargs["json"] == {
            "delivery_update": "scheme_settled",
            "delivery_update_path": [
                "partner_accepted",
                "recipient_provider_accepted",
                "scheme_settled",
            ],
        }
        assert result["observation"]["observation_id"] == "o1"

    def test_delivery_update_explicit_path(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "wise.simulate_transfer_delivery_update",
            {
                "transfer_id": 9,
                "delivery_update": "funds_available",
                "delivery_update_path": ["funds_available"],
                "scheme": "sepa_instant_credit_transfer",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["delivery_update_path"] == ["funds_available"]
        assert body["scheme"] == "sepa_instant_credit_transfer"

    def test_delivery_update_rejects_unknown(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.simulate_transfer_delivery_update",
                {"transfer_id": 9, "delivery_update": "bogus"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_sanction_case_open(self):
        session = fake_session(
            [FakeResponse(201, json_body={"eventId": "e1", "caseId": 42})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "wise.simulate_sanction_case",
            {
                "transfer_id": 9,
                "profile_id": 1,
                "status": "OPEN",
                "sub_type": "RECIPIENT_SANCTION_HIT",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == SANDBOX_BASE + "/2026Q4/simulation/sanction-cases"
        assert call.kwargs["json"] == {
            "transferId": 9,
            "profileId": 1,
            "sanctionType": "SANCTION",
            "status": "OPEN",
            "simulationSanctionSubType": "RECIPIENT_SANCTION_HIT",
        }
        assert result["sanction_case"]["caseId"] == 42

    def test_sanction_case_close_requires_reason(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.simulate_sanction_case",
                {"transfer_id": 9, "profile_id": 1, "status": "CLOSE", "case_id": 42},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_sanction_case_rejects_live(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "wise.simulate_sanction_case",
                {
                    "transfer_id": 9,
                    "profile_id": 1,
                    "status": "OPEN",
                    "sub_type": "RECIPIENT_SANCTION_HIT",
                    "environment": "live",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestEmptyUpdateResponses:
    @pytest.mark.parametrize(
        "capability, params, method, suffix, key, expected",
        [
            (
                "wise.update_card_permissions",
                {
                    "profile_id": 1,
                    "card_token": "ct-1",
                    "permissions": [{"type": "ECOM", "is_enabled": True}],
                },
                "PATCH",
                "/v4/spend/profiles/1/cards/ct-1/spending-permissions",
                "permissions",
                [],
            ),
            (
                "wise.update_card_spend_limits",
                {"profile_id": 1, "card_token": "ct-1", "currency": "GBP", "daily": 5},
                "PATCH",
                "/v4/spend/profiles/1/cards/ct-1/spend-limits",
                "spend_limits",
                {},
            ),
            (
                "wise.update_profile_spend_limits",
                {
                    "profile_id": 1,
                    "type": "PURCHASE",
                    "currency": "EUR",
                    "daily": 1,
                    "monthly": 2,
                },
                "PATCH",
                "/v4/spend/profiles/1/spend-limits",
                "spend_limits",
                {},
            ),
            (
                "wise.update_personal_profile",
                {"profile_id": 10, "preferred_name": "Ada"},
                "PUT",
                "/v2/profiles/10/personal-profile",
                "profile",
                {},
            ),
            (
                "wise.update_business_representative",
                {"profile_id": 20, "update_context": "UPDATE_DETAILS"},
                "PUT",
                "/v3/profiles/20/business-profile/business-representative",
                "business_representative",
                {},
            ),
        ],
    )
    def test_empty_200(self, capability, params, method, suffix, key, expected):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        call = session.request.call_args
        assert call.args[0] == method
        assert call.args[1].endswith(suffix)
        assert result == {key: expected}


class TestEnumSchemas:
    @pytest.mark.parametrize(
        "capability, param, values",
        [
            ("wise.list_disputes", "status", {"ACTIVE", "CLOSED"}),
            (
                "wise.list_activities",
                "status",
                {
                    "REQUIRES_ATTENTION",
                    "IN_PROGRESS",
                    "UPCOMING",
                    "COMPLETED",
                    "CANCELLED",
                },
            ),
            ("wise.get_comparison", "filter", {"POPULAR"}),
            ("wise.submit_dispute", "scheme", {"MASTERCARD", "VISA"}),
        ],
    )
    def test_fixed_value_params(self, capability, param, values):
        schema = next(
            c["parameter_schema"]
            for c in CAPABILITIES
            if c["capability_id"] == capability
        )
        assert set(schema["properties"][param]["enum"]) == values

    def test_activity_resource_types(self):
        schema = next(
            c["parameter_schema"]
            for c in CAPABILITIES
            if c["capability_id"] == "wise.list_activities"
        )
        values = schema["properties"]["monetary_resource_type"]["enum"]
        assert len(values) == 23
        assert "TRANSFER" in values and "CARD_TRANSACTION" in values


class TestMoneyMoversNotRetried:
    @pytest.mark.parametrize(
        "capability, params, suffix",
        [
            (
                "wise.create_payment_instrument_payin",
                {
                    "profile_id": 1,
                    "payment_instrument_id": "pi-1",
                    "payin_session_id": "s-1",
                },
                "/2026Q4/profiles/1/payment-instruments/pi-1/payins",
            ),
            (
                "wise.create_batch_payment_initiation",
                {
                    "profile_id": 1,
                    "batch_group_id": "bg-1",
                    "direct_debit_account_id": 3,
                },
                "/v1/profiles/1/batch-groups/bg-1/payment-initiations",
            ),
            (
                "wise.fund_batch_group",
                {"profile_id": 1, "batch_group_id": "bg-1"},
                "/v3/profiles/1/batch-payments/bg-1/payments",
            ),
            (
                "wise.return_account_details_payment",
                {"profile_id": 1, "payment_id": 55, "reason": "CLOSED_ACCOUNT"},
                "/v1/profiles/1/account-details/payments/55/returns",
            ),
        ],
    )
    def test_upstream_5xx_is_not_retried(self, capability, params, suffix):
        session = fake_session(
            [FakeResponse(503, text="busy"), FakeResponse(200, json_body={})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith(suffix)

    def test_reads_still_retry(self):
        session = fake_session(
            [FakeResponse(503, text="busy"), FakeResponse(200, json_body=[])]
        )
        adapter = _adapter_with(session)
        adapter.execute("wise.list_profiles", {}, _credentials())
        assert session.request.call_count == 2


class TestVerify:
    def test_verify_fetches_me_once(self):
        session = fake_session([FakeResponse(200, json_body={"id": 99})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "wise.get_me"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[:2] == ("GET", f"{SANDBOX_BASE}/v1/me")

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"error": "invalid"})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_declared_and_not_destructive(self):
        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        assert "wise.get_me" in by_id
        assert not by_id["wise.get_me"].get("destructive")


@pytest.mark.parametrize(
    "capability, params, expected",
    [
        (
            "wise.fund_transfer",
            {"profile_id": "1", "transfer_id": "7/../../../2/transfers/9"},
            "/v3/profiles/1/transfers/7%2F..%2F..%2F..%2F2%2Ftransfers%2F9/payments",
        ),
        (
            "wise.list_balances",
            {"profile_id": "1/../2"},
            "/v4/profiles/1%2F..%2F2/balances",
        ),
    ],
)
def test_money_paths_escape_traversal(capability, params, expected):
    session = fake_session([FakeResponse(200, json_body={})])
    _adapter_with(session).execute(capability, params, _credentials())
    assert session.request.call_args.args[1].endswith(expected)


def test_cancel_transfer_rejects_dot_segment():
    adapter = _adapter_with(fake_session([]))
    with pytest.raises(ExecutionError) as exc:
        adapter.execute("wise.cancel_transfer", {"transfer_id": ".."}, _credentials())
    assert exc.value.code == BAD_REQUEST
