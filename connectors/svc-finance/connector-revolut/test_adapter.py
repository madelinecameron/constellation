"""Tests for the Revolut adapter — mock the Revolut API, test adapter logic."""

import uuid

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import RevolutAdapter, _RevolutHTTPClient
from capabilities import CAPABILITIES


CREDS = {"access_token": "test-sandbox-token"}
BASE = "https://sandbox-b2b.revolut.com/api/1.0"


def _adapter_with(session) -> RevolutAdapter:
    adapter = RevolutAdapter(base_url=BASE)
    bound = session
    adapter._http_factory = lambda session=None: _RevolutHTTPClient(
        base_url=BASE,
        session=bound,
        backoff_base=0,
        backoff_max=0,
        max_retries=0,
    )
    return adapter


def _last_call_kwargs(session) -> dict:
    return session.request.call_args.kwargs


class TestVerify:
    def test_verify_probes_accounts_once(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "revolut.list_accounts"
        assert session.request.call_count == 1
        assert session.request.call_args.args[:2] == ("GET", f"{BASE}/accounts")

    def test_verify_401_no_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"message": "expired"})])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_read_only(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "revolut.list_accounts"
        )
        assert not cap.get("destructive")


class TestListAccounts:
    def test_returns_accounts(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "acct-uuid-1",
                            "name": "Main GBP",
                            "currency": "GBP",
                            "balance": 10500.75,
                            "state": "active",
                            "public": False,
                            "created_at": "2026-01-15T10:00:00Z",
                            "updated_at": "2026-03-28T14:30:00Z",
                        },
                        {
                            "id": "acct-uuid-2",
                            "name": "EUR Account",
                            "currency": "EUR",
                            "balance": 5200.00,
                            "state": "active",
                            "public": False,
                            "created_at": "2026-01-15T10:00:00Z",
                            "updated_at": "2026-03-28T14:30:00Z",
                        },
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("revolut.list_accounts", {}, CREDS)

        assert len(result["accounts"]) == 2
        assert result["accounts"][0]["id"] == "acct-uuid-1"
        assert result["accounts"][0]["currency"] == "GBP"
        assert result["accounts"][0]["balance"] == 10500.75
        assert result["accounts"][1]["currency"] == "EUR"

    def test_empty_accounts(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)

        result = adapter.execute("revolut.list_accounts", {}, CREDS)
        assert result["accounts"] == []


class TestGetAccount:
    def test_returns_account(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "acct-uuid-1",
                        "name": "Main GBP",
                        "currency": "GBP",
                        "balance": 10500.75,
                        "state": "active",
                        "public": False,
                        "created_at": "2026-01-15T10:00:00Z",
                        "updated_at": "2026-03-28T14:30:00Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "revolut.get_account", {"account_id": "acct-uuid-1"}, CREDS
        )

        assert result["id"] == "acct-uuid-1"
        assert result["currency"] == "GBP"
        assert result["balance"] == 10500.75

    def test_missing_account_id(self):
        adapter = RevolutAdapter(base_url=BASE)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("revolut.get_account", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListCounterparties:
    def test_returns_counterparties(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "cp-uuid-1",
                            "name": "ACME Corp",
                            "phone": "+447700900000",
                            "email": "payments@acme.com",
                            "state": "created",
                            "created_at": "2026-02-01T09:00:00Z",
                            "updated_at": "2026-02-01T09:00:00Z",
                        },
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("revolut.list_counterparties", {}, CREDS)

        assert len(result["counterparties"]) == 1
        assert result["counterparties"][0]["name"] == "ACME Corp"


class TestCreateCounterparty:
    def test_creates_counterparty(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "cp-uuid-new",
                        "name": "New Partner",
                        "state": "created",
                        "created_at": "2026-03-29T04:00:00Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "revolut.create_counterparty",
            {
                "name": "New Partner",
                "revtag": "newpartner",
                "profile_type": "business",
            },
            CREDS,
        )

        assert result["id"] == "cp-uuid-new"
        assert result["state"] == "created"

        body = _last_call_kwargs(session)["json"]
        assert body == {
            "name": "New Partner",
            "revtag": "newpartner",
            "profile_type": "business",
        }

    def test_creates_bank_counterparty(self):
        session = fake_session([FakeResponse(200, json_body={"id": "cp-1"})])
        adapter = _adapter_with(session)
        address = {
            "street_line1": "1 Main St",
            "city": "New York",
            "country": "US",
            "postcode": "10001",
        }

        adapter.execute(
            "revolut.create_counterparty",
            {
                "individual_name": {"first_name": "Jane", "last_name": "Doe"},
                "bank_country": "US",
                "currency": "USD",
                "account_no": "123456789",
                "routing_number": "021000021",
                "route": "fedwire",
                "address": address,
                "email": "ignored@example.com",
            },
            CREDS,
        )

        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{BASE}/counterparty")
        assert kwargs["json"] == {
            "individual_name": {"first_name": "Jane", "last_name": "Doe"},
            "bank_country": "US",
            "currency": "USD",
            "account_no": "123456789",
            "routing_number": "021000021",
            "route": "fedwire",
            "address": address,
        }

    def test_rejects_two_names(self):
        session = fake_session([FakeResponse(200, json_body={})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "revolut.create_counterparty",
                {"name": "A", "company_name": "B"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestCreatePayment:
    def test_creates_payment(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "pay-uuid-1",
                        "state": "pending",
                        "created_at": "2026-03-29T04:00:00Z",
                        "completed_at": None,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "revolut.create_payment",
            {
                "account_id": "acct-uuid-1",
                "counterparty_id": "cp-uuid-1",
                "amount": 100.50,
                "currency": "GBP",
                "request_id": "req-001",
                "reference": "Invoice 1234",
            },
            CREDS,
        )

        assert result["id"] == "pay-uuid-1"
        assert result["state"] == "pending"

        body = _last_call_kwargs(session)["json"]
        assert body["amount"] == 100.50
        assert body["currency"] == "GBP"
        assert body["request_id"] == "req-001"

    def test_idempotency_key_header(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "pay-uuid-1",
                        "state": "pending",
                        "created_at": "2026-03-29T04:00:00Z",
                        "completed_at": None,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        adapter.execute(
            "revolut.create_payment",
            {
                "account_id": "acct-1",
                "counterparty_id": "cp-1",
                "amount": 50.0,
                "currency": "EUR",
                "request_id": "idemp-key-123",
            },
            CREDS,
        )

        headers = _last_call_kwargs(session)["headers"]
        assert headers["Idempotency-Key"] == "idemp-key-123"


class TestCreateTransfer:
    def test_creates_transfer(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "transfer-uuid-1",
                        "state": "completed",
                        "created_at": "2026-03-29T04:00:00Z",
                        "completed_at": "2026-03-29T04:00:01Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "revolut.create_transfer",
            {
                "source_account_id": "acct-uuid-1",
                "target_account_id": "acct-uuid-2",
                "amount": 500.00,
                "currency": "GBP",
            },
            CREDS,
        )

        assert result["id"] == "transfer-uuid-1"
        assert result["state"] == "completed"


class TestGetExchangeRate:
    def test_gets_rate(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "from": {"currency": "GBP"},
                        "to": {"currency": "EUR"},
                        "rate": 1.1650,
                        "fee": {"amount": 0.00},
                        "rate_date": "2026-03-29T04:00:00Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "revolut.get_exchange_rate",
            {"from_currency": "GBP", "to_currency": "EUR"},
            CREDS,
        )

        assert result["from_currency"] == "GBP"
        assert result["to_currency"] == "EUR"
        assert result["rate"] == 1.1650

    def test_rate_with_amount(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "from": {"currency": "USD"},
                        "to": {"currency": "GBP"},
                        "rate": 0.79,
                        "fee": {"amount": 2.50},
                        "rate_date": "2026-03-29T04:00:00Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        adapter.execute(
            "revolut.get_exchange_rate",
            {"from_currency": "USD", "to_currency": "GBP", "amount": 1000},
            CREDS,
        )

        params = _last_call_kwargs(session)["params"]
        assert params["amount"] == 1000


class TestExchangeCurrency:
    def test_executes_exchange(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "exchange-uuid-1",
                        "state": "completed",
                        "created_at": "2026-03-29T04:00:00Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "revolut.exchange_currency",
            {
                "from_account_id": "acct-uuid-1",
                "from_currency": "GBP",
                "amount": 1000.00,
                "to_account_id": "acct-uuid-2",
                "to_currency": "EUR",
            },
            CREDS,
        )

        assert result["id"] == "exchange-uuid-1"
        assert result["state"] == "completed"


class TestListTransactions:
    def test_returns_transactions(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "txn-uuid-1",
                            "type": "transfer",
                            "state": "completed",
                            "reference": "Monthly salary",
                            "legs": [
                                {
                                    "leg_id": "leg-uuid-1",
                                    "account_id": "acct-uuid-1",
                                    "amount": -500.00,
                                    "currency": "GBP",
                                    "description": "To EUR Account",
                                    "balance": 10000.75,
                                },
                            ],
                            "created_at": "2026-03-28T12:00:00Z",
                            "completed_at": "2026-03-28T12:00:01Z",
                            "request_id": "req-txn-1",
                        },
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "revolut.list_transactions",
            {"from_date": "2026-03-01T00:00:00Z", "to_date": "2026-03-31T23:59:59Z"},
            CREDS,
        )

        assert len(result["transactions"]) == 1
        txn = result["transactions"][0]
        assert txn["id"] == "txn-uuid-1"
        assert txn["type"] == "transfer"
        assert len(txn["legs"]) == 1
        assert txn["legs"][0]["amount"] == -500.00

    def test_date_filter_params(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)

        adapter.execute(
            "revolut.list_transactions",
            {
                "from_date": "2026-03-01T00:00:00Z",
                "to_date": "2026-03-31T23:59:59Z",
                "type": "transfer",
            },
            CREDS,
        )

        params = _last_call_kwargs(session)["params"]
        assert params["from"] == "2026-03-01T00:00:00Z"
        assert params["to"] == "2026-03-31T23:59:59Z"
        assert params["type"] == "transfer"


class TestGetTransaction:
    def test_returns_transaction(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "txn-uuid-1",
                        "type": "payment",
                        "state": "completed",
                        "reference": "Invoice 5678",
                        "legs": [
                            {
                                "leg_id": "leg-uuid-1",
                                "account_id": "acct-uuid-1",
                                "amount": -250.00,
                                "currency": "GBP",
                                "description": "Payment to ACME",
                                "balance": 9750.75,
                            },
                        ],
                        "created_at": "2026-03-29T03:00:00Z",
                        "completed_at": "2026-03-29T03:00:01Z",
                        "request_id": "req-pay-1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "revolut.get_transaction",
            {"transaction_id": "txn-uuid-1"},
            CREDS,
        )

        assert result["id"] == "txn-uuid-1"
        assert result["type"] == "payment"
        assert result["legs"][0]["amount"] == -250.00

    def test_missing_transaction_id(self):
        adapter = RevolutAdapter(base_url=BASE)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("revolut.get_transaction", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestErrorHandling:
    def test_unauthorized(self):
        session = fake_session([FakeResponse(401, json_body={})])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("revolut.list_accounts", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_forbidden(self):
        session = fake_session([FakeResponse(403, json_body={})])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("revolut.list_accounts", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_not_found(self):
        session = fake_session([FakeResponse(404, json_body={})])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("revolut.get_account", {"account_id": "nonexistent"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_rate_limited(self):
        session = fake_session([FakeResponse(429, json_body={})])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("revolut.list_accounts", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_bad_request(self):
        session = fake_session(
            [FakeResponse(400, json_body={"message": "invalid currency"})]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("revolut.list_accounts", {}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert "invalid currency" in exc.value.message

    def test_server_error(self):
        session = fake_session([FakeResponse(500, json_body={})])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("revolut.list_accounts", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_unknown_capability(self):
        adapter = RevolutAdapter(base_url=BASE)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("revolut.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


V2 = "https://sandbox-b2b.revolut.com/api/2.0"
UUID_A = "11111111-1111-4111-8111-111111111111"
UUID_B = "22222222-2222-4222-8222-222222222222"


def _call(session):
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


def _run(capability, params, status=200, body=None):
    session = fake_session([FakeResponse(status, json_body=body)])
    result = _adapter_with(session).execute(capability, params, CREDS)
    return result, session


def _check(case):
    capability, params, body, method, url, query, payload, expected = case
    result, session = _run(capability, params, 204 if body is None else 200, body)
    got_method, got_url, kwargs = _call(session)
    assert got_method == method
    assert got_url == url
    assert kwargs.get("params") == query
    if payload is not None:
        assert kwargs["json"] == payload
    for key, value in expected.items():
        assert result[key] == value


# --- Accounts and counterparties ---

COUNTERPARTY_CASES = [
    (
        "revolut.get_account_bank_details",
        {"account_id": UUID_A},
        [{"iban": "GB00REVO0000", "schemes": ["faster_payments"]}],
        "GET",
        f"{BASE}/accounts/{UUID_A}/bank-details",
        None,
        None,
        {
            "account_id": UUID_A,
            "bank_details": [{"iban": "GB00REVO0000", "schemes": ["faster_payments"]}],
        },
    ),
    (
        "revolut.get_counterparty",
        {"counterparty_id": UUID_A},
        {"id": UUID_A, "name": "ACME", "accounts": [{"id": UUID_B}]},
        "GET",
        f"{BASE}/counterparty/{UUID_A}",
        None,
        None,
        {"id": UUID_A, "accounts": [{"id": UUID_B}]},
    ),
    (
        "revolut.delete_counterparty",
        {"counterparty_id": UUID_A},
        None,
        "DELETE",
        f"{BASE}/counterparty/{UUID_A}",
        None,
        None,
        {"counterparty_id": UUID_A, "deleted": True},
    ),
    (
        "revolut.list_counterparty_countries",
        {},
        {"countries": [{"country": "GB", "currencies": ["GBP"]}]},
        "GET",
        f"{BASE}/counterparties/countries",
        None,
        None,
        {"countries": [{"country": "GB", "currencies": ["GBP"]}]},
    ),
    (
        "revolut.get_counterparty_fields",
        {
            "country": "US",
            "currency": "USD",
            "recipient_type": "business",
            "route": "ach",
        },
        {"fields": [{"name": "routing_number", "required": True}]},
        "GET",
        f"{BASE}/counterparties/fields",
        {
            "country": "US",
            "currency": "USD",
            "recipient_type": "business",
            "route": "ach",
        },
        None,
        {"fields": [{"name": "routing_number", "required": True}]},
    ),
    (
        "revolut.update_counterparty_payment_method",
        {
            "counterparty_id": UUID_A,
            "payment_method_id": UUID_B,
            "address": {
                "street_line1": "1 St",
                "city": "London",
                "country": "GB",
                "postcode": "E1",
            },
        },
        None,
        "PATCH",
        f"{BASE}/counterparties/{UUID_A}/payment-methods/{UUID_B}",
        None,
        {
            "address": {
                "street_line1": "1 St",
                "city": "London",
                "country": "GB",
                "postcode": "E1",
            }
        },
        {"counterparty_id": UUID_A, "payment_method_id": UUID_B, "updated": True},
    ),
    (
        "revolut.validate_account_name",
        {"account_no": "12345678", "sort_code": "040004", "company_name": "ACME"},
        {"result_code": "matched", "id": UUID_A},
        "POST",
        f"{BASE}/account-name-validation",
        None,
        {"account_no": "12345678", "sort_code": "040004", "company_name": "ACME"},
        {"result_code": "matched", "id": UUID_A},
    ),
]


class TestCounterpartyManagement:
    @pytest.mark.parametrize("case", COUNTERPARTY_CASES, ids=lambda c: c[0])
    def test_request_and_response(self, case):
        _check(case)

    def test_validate_account_name_needs_a_name(self):
        adapter = RevolutAdapter(base_url=BASE)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "revolut.validate_account_name",
                {"account_no": "1", "sort_code": "2"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_counterparty_fields_needs_corridor(self):
        adapter = RevolutAdapter(base_url=BASE)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("revolut.get_counterparty_fields", {"country": "US"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,param",
        [
            ("revolut.get_counterparty", "counterparty_id"),
            ("revolut.get_account", "account_id"),
            ("revolut.get_transaction", "transaction_id"),
        ],
    )
    @pytest.mark.parametrize(
        "bad", ["../accounts", "a/b", "x/bank-details", "x?y=1", "a" * 65, 42]
    )
    def test_path_ids_are_validated(self, capability, param, bad):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, {param: bad}, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    @pytest.mark.parametrize(
        "capability",
        [
            "revolut.create_payment",
            "revolut.create_transfer",
            "revolut.exchange_currency",
            "revolut.get_exchange_rate",
        ],
    )
    def test_legacy_handlers_reject_missing_params(self, capability):
        session = fake_session([FakeResponse(200, json_body={})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(capability, {}, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


# --- Transfers ---

TRANSFER_CASES = [
    (
        "revolut.get_transfer_quote",
        {
            "account_id": UUID_A,
            "counterparty_id": UUID_B,
            "receiver_account_id": UUID_A,
            "amount": 100,
            "currency": "EUR",
            "charge_bearer": "shared",
        },
        {"fee": {"amount": 0.5, "currency": "EUR"}, "estimated_exchange_rate": "1.17"},
        "POST",
        f"{BASE}/pay/indicative-quote",
        None,
        {
            "account_id": UUID_A,
            "receiver": {"counterparty_id": UUID_B, "account_id": UUID_A},
            "amount": 100,
            "currency": "EUR",
            "charge_bearer": "shared",
        },
        {"estimated_exchange_rate": "1.17"},
    ),
    (
        "revolut.get_transfer_fields",
        {"account_id": UUID_A, "counterparty_id": UUID_B, "receiver_card_id": UUID_A},
        {"fields": [{"name": "transfer_reason_code", "required": True}]},
        "POST",
        f"{BASE}/pay/fields",
        None,
        {
            "account_id": UUID_A,
            "receiver": {"counterparty_id": UUID_B, "card_id": UUID_A},
        },
        {"fields": [{"name": "transfer_reason_code", "required": True}]},
    ),
    (
        "revolut.list_transfer_reasons",
        {},
        [{"country": "IN", "currency": "INR", "code": "goods", "description": "Goods"}],
        "GET",
        f"{BASE}/transfer-reasons",
        None,
        None,
        {
            "transfer_reasons": [
                {
                    "country": "IN",
                    "currency": "INR",
                    "code": "goods",
                    "description": "Goods",
                }
            ]
        },
    ),
    (
        "revolut.list_exchange_reasons",
        {},
        [{"code": "inventory", "name": "Inventory"}],
        "GET",
        f"{BASE}/exchange-reasons",
        None,
        None,
        {"exchange_reasons": [{"code": "inventory", "name": "Inventory"}]},
    ),
]


class TestTransferHelpers:
    @pytest.mark.parametrize("case", TRANSFER_CASES, ids=lambda c: c[0])
    def test_request_and_response(self, case):
        _check(case)


# --- Cards ---

CARD_CASES = [
    (
        "revolut.list_cards",
        {"limit": 10, "created_before": "2026-01-01T00:00:00Z"},
        [{"id": UUID_A, "last_digits": "1234", "state": "active"}],
        "GET",
        f"{BASE}/cards",
        {"limit": 10, "created_before": "2026-01-01T00:00:00Z"},
        None,
        {"cards": [{"id": UUID_A, "last_digits": "1234", "state": "active"}]},
    ),
    (
        "revolut.get_card",
        {"card_id": UUID_A},
        {"id": UUID_A, "state": "frozen"},
        "GET",
        f"{BASE}/cards/{UUID_A}",
        None,
        None,
        {"id": UUID_A, "state": "frozen"},
    ),
    (
        "revolut.create_card",
        {
            "request_id": "card-1",
            "holder_id": UUID_B,
            "label": "Travel",
            "spending_limits": {"month": {"amount": 500, "currency": "GBP"}},
            "categories": ["airlines"],
        },
        {"id": UUID_A, "state": "active", "virtual": True},
        "POST",
        f"{BASE}/cards",
        None,
        {
            "request_id": "card-1",
            "virtual": True,
            "holder_id": UUID_B,
            "label": "Travel",
            "spending_limits": {"month": {"amount": 500, "currency": "GBP"}},
            "categories": ["airlines"],
        },
        {"id": UUID_A, "virtual": True},
    ),
    (
        "revolut.update_card",
        {"card_id": UUID_A, "label": "Ops", "countries": ["GB"]},
        {"id": UUID_A, "label": "Ops"},
        "PATCH",
        f"{BASE}/cards/{UUID_A}",
        None,
        {"label": "Ops", "countries": ["GB"]},
        {"label": "Ops"},
    ),
    (
        "revolut.terminate_card",
        {"card_id": UUID_A},
        None,
        "DELETE",
        f"{BASE}/cards/{UUID_A}",
        None,
        None,
        {"card_id": UUID_A, "terminated": True},
    ),
    *[
        (
            f"revolut.{action}_card",
            {"card_id": UUID_A},
            None,
            "POST",
            f"{BASE}/cards/{UUID_A}/{action}",
            None,
            None,
            {"card_id": UUID_A, "action": action, "done": True},
        )
        for action in ("freeze", "unfreeze", "lock", "unlock")
    ],
    (
        "revolut.update_card_contacts",
        {"card_id": UUID_A, "contact_ids": [UUID_B]},
        [UUID_B],
        "PUT",
        f"{BASE}/cards/{UUID_A}/contacts",
        None,
        [UUID_B],
        {"card_id": UUID_A, "contact_ids": [UUID_B]},
    ),
    (
        "revolut.update_card_references",
        {"card_id": UUID_A, "references": [{"name": "project", "value": "apollo"}]},
        [{"name": "project", "value": "apollo"}],
        "PUT",
        f"{BASE}/cards/{UUID_A}/references",
        None,
        [{"name": "project", "value": "apollo"}],
        {"references": [{"name": "project", "value": "apollo"}]},
    ),
    (
        "revolut.list_card_invitations",
        {"state": ["created", "expired"], "limit": 5},
        [{"id": UUID_A, "state": "created"}],
        "GET",
        f"{BASE}/card-invitations",
        {"state": "created,expired", "limit": 5},
        None,
        {"card_invitations": [{"id": UUID_A, "state": "created"}]},
    ),
    (
        "revolut.get_card_invitation",
        {"card_invitation_id": UUID_A},
        {"id": UUID_A, "state": "redeemed", "card_id": UUID_B},
        "GET",
        f"{BASE}/card-invitations/{UUID_A}",
        None,
        None,
        {"card_id": UUID_B},
    ),
    (
        "revolut.create_card_invitation",
        {"request_id": "inv-1", "holder_id": UUID_B, "expiry_period": "P30D"},
        {"id": UUID_A, "state": "created"},
        "POST",
        f"{BASE}/card-invitations",
        None,
        {
            "request_id": "inv-1",
            "holder_id": UUID_B,
            "virtual": True,
            "expiry_period": "P30D",
        },
        {"id": UUID_A},
    ),
    (
        "revolut.update_card_invitation",
        {"card_invitation_id": UUID_A, "label": "New"},
        {"id": UUID_A, "label": "New"},
        "PATCH",
        f"{BASE}/card-invitations/{UUID_A}",
        None,
        {"label": "New"},
        {"label": "New"},
    ),
    (
        "revolut.cancel_card_invitation",
        {"card_invitation_id": UUID_A},
        None,
        "POST",
        f"{BASE}/card-invitations/{UUID_A}/cancel",
        None,
        None,
        {"card_invitation_id": UUID_A, "cancelled": True},
    ),
]


class TestCards:
    @pytest.mark.parametrize("case", CARD_CASES, ids=lambda c: c[0])
    def test_request_and_response(self, case):
        _check(case)

    def test_create_card_generates_request_id(self):
        _, session = _run(
            "revolut.create_card", {"holder_id": UUID_B}, body={"id": UUID_A}
        )
        kwargs = _call(session)[2]
        assert uuid.UUID(kwargs["json"]["request_id"]).version == 4
        assert kwargs["headers"]["Idempotency-Key"] == kwargs["json"]["request_id"]

    @pytest.mark.parametrize(
        "params",
        [{"label": "x"}, {"holder_id": UUID_A, "contact_ids": [UUID_B]}],
        ids=["neither", "both"],
    )
    def test_create_card_needs_holder_or_contacts(self, params):
        session = fake_session([FakeResponse(200, json_body={})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("revolut.create_card", params, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_update_card_needs_a_setting(self):
        adapter = RevolutAdapter(base_url=BASE)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("revolut.update_card", {"card_id": UUID_A}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_card_invitation_needs_holder(self):
        adapter = RevolutAdapter(base_url=BASE)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("revolut.create_card_invitation", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Expenses, payment drafts and payout links ---

DRAFT_PAYMENT = {
    "account_id": UUID_A,
    "counterparty_id": UUID_B,
    "amount": 25.0,
    "currency": "GBP",
    "reference": "Invoice 7",
}
DRAFT_PAYMENT_BODY = {
    "account_id": UUID_A,
    "receiver": {"counterparty_id": UUID_B},
    "amount": 25.0,
    "currency": "GBP",
    "reference": "Invoice 7",
}

SPEND_CASES = [
    (
        "revolut.list_expenses",
        {
            "from_date": "2026-01-01T00:00:00Z",
            "to_date": "2026-02-01T00:00:00Z",
            "state": "approved",
            "count": 50,
        },
        [{"id": UUID_A, "state": "approved"}],
        "GET",
        f"{BASE}/expenses",
        {
            "count": 50,
            "state": "approved",
            "from": "2026-01-01T00:00:00Z",
            "to": "2026-02-01T00:00:00Z",
        },
        None,
        {"expenses": [{"id": UUID_A, "state": "approved"}]},
    ),
    (
        "revolut.get_expense",
        {"expense_id": UUID_A},
        {"id": UUID_A, "receipt_ids": [UUID_B]},
        "GET",
        f"{BASE}/expenses/{UUID_A}",
        None,
        None,
        {"receipt_ids": [UUID_B]},
    ),
    (
        "revolut.list_payment_drafts",
        {"source": "api"},
        {"payment_orders": [{"id": "123", "payments_count": 2}]},
        "GET",
        f"{BASE}/payment-drafts",
        {"source": "api"},
        None,
        {"payment_drafts": [{"id": "123", "payments_count": 2}]},
    ),
    (
        "revolut.get_payment_draft",
        {"payment_draft_id": "123"},
        {"title": "Payroll", "payments": [{"id": UUID_A, "state": "CREATED"}]},
        "GET",
        f"{BASE}/payment-drafts/123",
        None,
        None,
        {"id": "123", "title": "Payroll"},
    ),
    (
        "revolut.create_payment_draft",
        {"title": "Payroll", "schedule_for": "2026-11-01", "payments": [DRAFT_PAYMENT]},
        {"id": "123"},
        "POST",
        f"{BASE}/payment-drafts",
        None,
        {
            "payments": [DRAFT_PAYMENT_BODY],
            "title": "Payroll",
            "schedule_for": "2026-11-01",
        },
        {"id": "123"},
    ),
    (
        "revolut.update_payment_draft",
        {"payment_draft_id": "123", "title": "Payroll Nov"},
        None,
        "PATCH",
        f"{BASE}/payment-drafts/123",
        None,
        {"title": "Payroll Nov"},
        {"payment_draft_id": "123", "updated": True},
    ),
    (
        "revolut.delete_payment_draft",
        {"payment_draft_id": "123"},
        None,
        "DELETE",
        f"{BASE}/payment-drafts/123",
        None,
        None,
        {"payment_draft_id": "123", "deleted": True},
    ),
    (
        "revolut.add_payment_draft_payment",
        {"payment_draft_id": "123", **DRAFT_PAYMENT, "charge_bearer": "debtor"},
        {"id": UUID_A},
        "POST",
        f"{BASE}/payment-drafts/123/payments",
        None,
        {**DRAFT_PAYMENT_BODY, "charge_bearer": "debtor"},
        {"payment_draft_id": "123", "payment_id": UUID_A},
    ),
    (
        "revolut.update_payment_draft_payment",
        {
            "payment_draft_id": "123",
            "payment_id": UUID_A,
            "amount": 30.0,
            "counterparty_id": UUID_B,
        },
        None,
        "PATCH",
        f"{BASE}/payment-drafts/123/payments/{UUID_A}",
        None,
        {"amount": 30.0, "receiver": {"counterparty_id": UUID_B}},
        {"payment_id": UUID_A, "updated": True},
    ),
    (
        "revolut.delete_payment_draft_payment",
        {"payment_draft_id": "123", "payment_id": UUID_A},
        None,
        "DELETE",
        f"{BASE}/payment-drafts/123/payments/{UUID_A}",
        None,
        None,
        {"payment_id": UUID_A, "deleted": True},
    ),
    (
        "revolut.list_payout_links",
        {"state": ["active", "expired"], "limit": 20},
        [{"id": UUID_A, "state": "active", "url": "https://revolut.me/p/x"}],
        "GET",
        f"{BASE}/payout-links",
        {"state": ["active", "expired"], "limit": 20},
        None,
        {
            "payout_links": [
                {"id": UUID_A, "state": "active", "url": "https://revolut.me/p/x"}
            ]
        },
    ),
    (
        "revolut.get_payout_link",
        {"payout_link_id": UUID_A},
        {"id": UUID_A, "state": "processed", "transaction_id": UUID_B},
        "GET",
        f"{BASE}/payout-links/{UUID_A}",
        None,
        None,
        {"transaction_id": UUID_B},
    ),
    (
        "revolut.create_payout_link",
        {
            "request_id": "link-1",
            "counterparty_name": "Jane Doe",
            "account_id": UUID_A,
            "amount": 50,
            "currency": "GBP",
            "reference": "Refund",
            "payout_methods": ["revolut", "bank_account"],
            "expiry_period": "P3D",
        },
        {"id": UUID_A, "state": "active", "url": "https://revolut.me/p/x"},
        "POST",
        f"{BASE}/payout-links",
        None,
        {
            "request_id": "link-1",
            "counterparty_name": "Jane Doe",
            "account_id": UUID_A,
            "amount": 50,
            "currency": "GBP",
            "reference": "Refund",
            "payout_methods": ["revolut", "bank_account"],
            "expiry_period": "P3D",
        },
        {"url": "https://revolut.me/p/x"},
    ),
    (
        "revolut.cancel_payout_link",
        {"payout_link_id": UUID_A},
        None,
        "POST",
        f"{BASE}/payout-links/{UUID_A}/cancel",
        None,
        None,
        {"payout_link_id": UUID_A, "cancelled": True},
    ),
]


class TestSpend:
    @pytest.mark.parametrize("case", SPEND_CASES, ids=lambda c: c[0])
    def test_request_and_response(self, case):
        _check(case)

    def test_create_payment_draft_rejects_empty_payments(self):
        adapter = RevolutAdapter(base_url=BASE)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("revolut.create_payment_draft", {"payments": []}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_payment_draft_rejects_incomplete_payment(self):
        adapter = RevolutAdapter(base_url=BASE)
        payment = {k: v for k, v in DRAFT_PAYMENT.items() if k != "reference"}
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "revolut.create_payment_draft", {"payments": [payment]}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_payout_link_generates_request_id(self):
        params = {
            "counterparty_name": "Jane",
            "account_id": UUID_A,
            "amount": 5,
            "currency": "GBP",
            "reference": "x",
        }
        _, session = _run("revolut.create_payout_link", params, body={"id": UUID_A})
        kwargs = _call(session)[2]
        assert uuid.UUID(kwargs["json"]["request_id"]).version == 4
        assert kwargs["headers"]["Idempotency-Key"] == kwargs["json"]["request_id"]

    def test_payout_link_rejects_long_request_id(self):
        adapter = RevolutAdapter(base_url=BASE)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "revolut.create_payout_link",
                {"request_id": "x" * 41, "counterparty_name": "J"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_payout_link_request_id_is_required(self):
        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "revolut.create_payout_link"
        )
        assert "request_id" in cap["parameter_schema"]["required"]


# --- Team ---

TEAM_CASES = [
    (
        "revolut.list_team_members",
        {"limit": 200},
        [{"id": UUID_A, "email": "a@example.com", "role_id": "OWNER"}],
        "GET",
        f"{BASE}/team-members",
        {"limit": 200},
        None,
        {
            "team_members": [
                {"id": UUID_A, "email": "a@example.com", "role_id": "OWNER"}
            ]
        },
    ),
    (
        "revolut.get_team_member",
        {"team_member_id": UUID_A},
        {"id": UUID_A, "state": "active"},
        "GET",
        f"{BASE}/team-members/{UUID_A}",
        None,
        None,
        {"state": "active"},
    ),
    (
        "revolut.invite_team_member",
        {"email": "new@example.com", "role_id": "MEMBER"},
        {"id": UUID_A, "email": "new@example.com"},
        "POST",
        f"{BASE}/team-members",
        None,
        {"email": "new@example.com", "role_id": "MEMBER"},
        {"id": UUID_A},
    ),
    (
        "revolut.delete_team_member",
        {"team_member_id": UUID_A},
        None,
        "DELETE",
        f"{BASE}/team-members/{UUID_A}",
        None,
        None,
        {"team_member_id": UUID_A, "deleted": True},
    ),
    (
        "revolut.assign_team_member_department",
        {"team_member_id": UUID_A, "department_id": UUID_B},
        None,
        "PUT",
        f"{BASE}/team-members/{UUID_A}/department",
        None,
        {"department_id": UUID_B},
        {"team_member_id": UUID_A, "department_id": UUID_B},
    ),
    (
        "revolut.remove_team_member_department",
        {"team_member_id": UUID_A},
        None,
        "DELETE",
        f"{BASE}/team-members/{UUID_A}/department",
        None,
        None,
        {"department_removed": True},
    ),
    (
        "revolut.assign_team_member_manager",
        {"team_member_id": UUID_A, "manager_id": UUID_B},
        None,
        "PUT",
        f"{BASE}/team-members/{UUID_A}/manager",
        None,
        {"manager_id": UUID_B},
        {"manager_id": UUID_B},
    ),
    (
        "revolut.remove_team_member_manager",
        {"team_member_id": UUID_A},
        None,
        "DELETE",
        f"{BASE}/team-members/{UUID_A}/manager",
        None,
        None,
        {"manager_removed": True},
    ),
    (
        "revolut.update_team_member_role",
        {"team_member_id": UUID_A, "role_id": "ADMIN"},
        None,
        "PUT",
        f"{BASE}/team-members/{UUID_A}/role",
        None,
        {"role_id": "ADMIN"},
        {"role_id": "ADMIN"},
    ),
    (
        "revolut.suspend_team_member",
        {"team_member_id": UUID_A},
        None,
        "POST",
        f"{BASE}/team-members/{UUID_A}/suspend",
        None,
        None,
        {"suspended": True},
    ),
    (
        "revolut.unsuspend_team_member",
        {"team_member_id": UUID_A},
        None,
        "POST",
        f"{BASE}/team-members/{UUID_A}/unsuspend",
        None,
        None,
        {"suspended": False},
    ),
    (
        "revolut.list_roles",
        {},
        [{"id": "OWNER", "name": "Owner"}],
        "GET",
        f"{BASE}/roles",
        None,
        None,
        {"roles": [{"id": "OWNER", "name": "Owner"}]},
    ),
    (
        "revolut.list_departments",
        {"limit": 10, "page_token": "tok"},
        {"departments": [{"id": UUID_A}], "next_page_token": "tok2"},
        "GET",
        f"{BASE}/departments",
        {"limit": 10, "page_token": "tok"},
        None,
        {"departments": [{"id": UUID_A}], "next_page_token": "tok2"},
    ),
    (
        "revolut.get_department",
        {"department_id": UUID_A},
        {"id": UUID_A, "name": "Ops"},
        "GET",
        f"{BASE}/departments/{UUID_A}",
        None,
        None,
        {"name": "Ops"},
    ),
    (
        "revolut.create_department",
        {"name": "Ops"},
        {"id": UUID_A},
        "POST",
        f"{BASE}/departments",
        None,
        {"name": "Ops"},
        {"id": UUID_A},
    ),
    (
        "revolut.update_department",
        {"department_id": UUID_A, "name": "Finance"},
        None,
        "PATCH",
        f"{BASE}/departments/{UUID_A}",
        None,
        {"name": "Finance"},
        {"updated": True},
    ),
    (
        "revolut.delete_department",
        {"department_id": UUID_A},
        None,
        "DELETE",
        f"{BASE}/departments/{UUID_A}",
        None,
        None,
        {"deleted": True},
    ),
]


class TestTeam:
    @pytest.mark.parametrize("case", TEAM_CASES, ids=lambda c: c[0])
    def test_request_and_response(self, case):
        _check(case)

    def test_invite_needs_role(self):
        adapter = RevolutAdapter(base_url=BASE)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "revolut.invite_team_member", {"email": "a@example.com"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# --- Accounting ---

ACCOUNTING_CASES = [
    (
        "revolut.list_accounting_categories",
        {"limit": 50},
        {
            "accounting_categories": [{"id": UUID_A, "code": "4000"}],
            "next_page_token": "n",
        },
        "GET",
        f"{BASE}/accounting-categories",
        {"limit": 50},
        None,
        {
            "accounting_categories": [{"id": UUID_A, "code": "4000"}],
            "next_page_token": "n",
        },
    ),
    (
        "revolut.get_accounting_category",
        {"accounting_category_id": UUID_A},
        {"id": UUID_A, "name": "Travel"},
        "GET",
        f"{BASE}/accounting-categories/{UUID_A}",
        None,
        None,
        {"name": "Travel"},
    ),
    (
        "revolut.create_accounting_category",
        {"name": "Travel", "code": "4000", "default_tax_rate_id": UUID_B},
        {"id": UUID_A},
        "POST",
        f"{BASE}/accounting-categories",
        None,
        {"name": "Travel", "code": "4000", "default_tax_rate_id": UUID_B},
        {"id": UUID_A},
    ),
    (
        "revolut.update_accounting_category",
        {"accounting_category_id": UUID_A, "code": "4001"},
        None,
        "PATCH",
        f"{BASE}/accounting-categories/{UUID_A}",
        None,
        {"code": "4001"},
        {"accounting_category_id": UUID_A, "updated": True},
    ),
    (
        "revolut.delete_accounting_category",
        {"accounting_category_id": UUID_A},
        None,
        "DELETE",
        f"{BASE}/accounting-categories/{UUID_A}",
        None,
        None,
        {"deleted": True},
    ),
    (
        "revolut.list_label_groups",
        {},
        {"label_groups": [{"id": UUID_A, "name": "Project"}]},
        "GET",
        f"{BASE}/label-groups",
        None,
        None,
        {"label_groups": [{"id": UUID_A, "name": "Project"}], "next_page_token": None},
    ),
    (
        "revolut.get_label_group",
        {"group_id": UUID_A},
        {"id": UUID_A, "name": "Project"},
        "GET",
        f"{BASE}/label-groups/{UUID_A}",
        None,
        None,
        {"name": "Project"},
    ),
    (
        "revolut.create_label_group",
        {"name": "Project", "labels": ["Apollo", "Gemini"]},
        {"id": UUID_A},
        "POST",
        f"{BASE}/label-groups",
        None,
        {"name": "Project", "labels": [{"name": "Apollo"}, {"name": "Gemini"}]},
        {"id": UUID_A},
    ),
    (
        "revolut.update_label_group",
        {"group_id": UUID_A, "name": "Projects"},
        None,
        "PATCH",
        f"{BASE}/label-groups/{UUID_A}",
        None,
        {"name": "Projects"},
        {"updated": True},
    ),
    (
        "revolut.delete_label_group",
        {"group_id": UUID_A},
        None,
        "DELETE",
        f"{BASE}/label-groups/{UUID_A}",
        None,
        None,
        {"deleted": True},
    ),
    (
        "revolut.list_labels",
        {"group_id": UUID_A, "page_token": "p"},
        {"labels": [{"id": UUID_B, "name": "Apollo"}]},
        "GET",
        f"{BASE}/label-groups/{UUID_A}/labels",
        {"page_token": "p"},
        None,
        {"group_id": UUID_A, "labels": [{"id": UUID_B, "name": "Apollo"}]},
    ),
    (
        "revolut.create_label",
        {"group_id": UUID_A, "name": "Apollo"},
        {"id": UUID_B},
        "POST",
        f"{BASE}/label-groups/{UUID_A}/labels",
        None,
        {"name": "Apollo"},
        {"id": UUID_B},
    ),
    (
        "revolut.update_label",
        {"group_id": UUID_A, "label_id": UUID_B, "name": "Artemis"},
        None,
        "PATCH",
        f"{BASE}/label-groups/{UUID_A}/labels/{UUID_B}",
        None,
        {"name": "Artemis"},
        {"label_id": UUID_B, "updated": True},
    ),
    (
        "revolut.delete_label",
        {"group_id": UUID_A, "label_id": UUID_B},
        None,
        "DELETE",
        f"{BASE}/label-groups/{UUID_A}/labels/{UUID_B}",
        None,
        None,
        {"label_id": UUID_B, "deleted": True},
    ),
    (
        "revolut.list_tax_rates",
        {"limit": 5},
        {"tax_rates": [{"id": UUID_A, "percentage": 20}]},
        "GET",
        f"{BASE}/tax-rates",
        {"limit": 5},
        None,
        {"tax_rates": [{"id": UUID_A, "percentage": 20}]},
    ),
    (
        "revolut.get_tax_rate",
        {"tax_rate_id": UUID_A},
        {"id": UUID_A, "name": "VAT"},
        "GET",
        f"{BASE}/tax-rates/{UUID_A}",
        None,
        None,
        {"name": "VAT"},
    ),
    (
        "revolut.create_tax_rate",
        {"name": "VAT", "percentage": 20},
        {"id": UUID_A},
        "POST",
        f"{BASE}/tax-rates",
        None,
        {"name": "VAT", "percentage": 20},
        {"id": UUID_A},
    ),
    (
        "revolut.update_tax_rate",
        {"tax_rate_id": UUID_A, "name": "VAT std"},
        None,
        "PATCH",
        f"{BASE}/tax-rates/{UUID_A}",
        None,
        {"name": "VAT std"},
        {"updated": True},
    ),
    (
        "revolut.delete_tax_rate",
        {"tax_rate_id": UUID_A},
        None,
        "DELETE",
        f"{BASE}/tax-rates/{UUID_A}",
        None,
        None,
        {"deleted": True},
    ),
]


class TestAccounting:
    @pytest.mark.parametrize("case", ACCOUNTING_CASES, ids=lambda c: c[0])
    def test_request_and_response(self, case):
        _check(case)

    def test_create_tax_rate_needs_percentage(self):
        session = fake_session([FakeResponse(200, json_body={})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "revolut.create_tax_rate", {"name": "VAT"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_create_tax_rate_allows_zero(self):
        _, session = _run(
            "revolut.create_tax_rate",
            {"name": "Zero", "percentage": 0},
            body={"id": UUID_A},
        )
        assert _call(session)[2]["json"] == {"name": "Zero", "percentage": 0}

    @pytest.mark.parametrize("labels", [None, [], "x"])
    def test_create_label_group_needs_labels(self, labels):
        session = fake_session([FakeResponse(200, json_body={})])
        params = {"name": "Projects"}
        if labels is not None:
            params["labels"] = labels
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("revolut.create_label_group", params, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_update_accounting_category_needs_a_field(self):
        adapter = RevolutAdapter(base_url=BASE)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "revolut.update_accounting_category",
                {"accounting_category_id": UUID_A},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Webhooks ---

WEBHOOK = {
    "id": UUID_A,
    "url": "https://hooks.example.com/revolut",
    "events": ["TransactionCreated"],
    "signing_secret": "wsk_secret",
}
WEBHOOK_VIEW = {k: v for k, v in WEBHOOK.items() if k != "signing_secret"}

WEBHOOK_CASES = [
    (
        "revolut.list_webhooks",
        {},
        [WEBHOOK],
        "GET",
        f"{V2}/webhooks",
        None,
        None,
        {"webhooks": [WEBHOOK_VIEW]},
    ),
    (
        "revolut.get_webhook",
        {"webhook_id": UUID_A},
        WEBHOOK,
        "GET",
        f"{V2}/webhooks/{UUID_A}",
        None,
        None,
        WEBHOOK_VIEW,
    ),
    (
        "revolut.create_webhook",
        {"url": "https://hooks.example.com/revolut", "events": ["TransactionCreated"]},
        WEBHOOK,
        "POST",
        f"{V2}/webhooks",
        None,
        {"url": "https://hooks.example.com/revolut", "events": ["TransactionCreated"]},
        WEBHOOK_VIEW,
    ),
    (
        "revolut.update_webhook",
        {"webhook_id": UUID_A, "events": ["PayoutLinkCreated"]},
        {**WEBHOOK_VIEW, "events": ["PayoutLinkCreated"]},
        "PATCH",
        f"{V2}/webhooks/{UUID_A}",
        None,
        {"events": ["PayoutLinkCreated"]},
        {"events": ["PayoutLinkCreated"]},
    ),
    (
        "revolut.delete_webhook",
        {"webhook_id": UUID_A},
        None,
        "DELETE",
        f"{V2}/webhooks/{UUID_A}",
        None,
        None,
        {"webhook_id": UUID_A, "deleted": True},
    ),
    (
        "revolut.rotate_webhook_signing_secret",
        {"webhook_id": UUID_A, "expiration_period": "P1D"},
        WEBHOOK,
        "POST",
        f"{V2}/webhooks/{UUID_A}/rotate-signing-secret",
        None,
        {"expiration_period": "P1D"},
        {"id": UUID_A, "secret_rotated": True},
    ),
    (
        "revolut.list_webhook_failed_events",
        {"webhook_id": UUID_A, "limit": 10},
        [{"id": UUID_B, "webhook_id": UUID_A, "payload": {}}],
        "GET",
        f"{V2}/webhooks/{UUID_A}/failed-events",
        {"limit": 10},
        None,
        {"failed_events": [{"id": UUID_B, "webhook_id": UUID_A, "payload": {}}]},
    ),
]


class TestWebhooks:
    @pytest.mark.parametrize("case", WEBHOOK_CASES, ids=lambda c: c[0])
    def test_request_and_response(self, case):
        _check(case)

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("revolut.get_webhook", {"webhook_id": UUID_A}),
            ("revolut.create_webhook", {"url": "https://hooks.example.com/r"}),
            ("revolut.rotate_webhook_signing_secret", {"webhook_id": UUID_A}),
        ],
    )
    def test_signing_secret_is_scrubbed(self, capability, params):
        result, _ = _run(capability, params, body=WEBHOOK)
        assert "signing_secret" not in result
        assert "wsk_secret" not in str(result)

    @pytest.mark.parametrize("url", ["http://hooks.example.com", "ftp://x", ""])
    def test_create_webhook_requires_https(self, url):
        adapter = RevolutAdapter(base_url=BASE)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("revolut.create_webhook", {"url": url}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_v2_base_stays_on_configured_host(self):
        adapter = RevolutAdapter()
        assert adapter._v2_base == "https://b2b.revolut.com/api/2.0"


# --- Existing capability fixes ---


class TestExistingCapabilityFixes:
    def test_list_counterparties_filters(self):
        _, session = _run(
            "revolut.list_counterparties",
            {"name": "ACME", "iban": "GB00", "bic": "REVOGB21", "limit": 50},
            body=[],
        )
        assert _call(session)[2]["params"] == {
            "limit": 50,
            "name": "ACME",
            "iban": "GB00",
            "bic": "REVOGB21",
        }

    def test_payment_sends_receiver_object(self):
        _, session = _run(
            "revolut.create_payment",
            {
                "account_id": UUID_A,
                "counterparty_id": UUID_B,
                "receiver_account_id": UUID_A,
                "amount": 10.0,
                "currency": "GBP",
                "request_id": "pay-1",
                "transfer_reason_code": "goods",
            },
            body={"id": "txn-1", "state": "pending"},
        )
        body = _call(session)[2]["json"]
        assert body["receiver"] == {"counterparty_id": UUID_B, "account_id": UUID_A}
        assert "counterparty_id" not in body
        assert body["transfer_reason_code"] == "goods"

    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "revolut.create_payment",
                {
                    "account_id": UUID_A,
                    "counterparty_id": UUID_B,
                    "amount": 1,
                    "currency": "GBP",
                },
            ),
            (
                "revolut.create_transfer",
                {
                    "source_account_id": UUID_A,
                    "target_account_id": UUID_B,
                    "amount": 1,
                    "currency": "GBP",
                },
            ),
            (
                "revolut.exchange_currency",
                {
                    "from_account_id": UUID_A,
                    "from_currency": "GBP",
                    "amount": 1,
                    "to_account_id": UUID_B,
                    "to_currency": "EUR",
                },
            ),
        ],
    )
    def test_money_movers_generate_request_id(self, capability, params):
        _, session = _run(capability, params, body={"id": "txn-1"})
        kwargs = _call(session)[2]
        assert uuid.UUID(kwargs["json"]["request_id"]).version == 4
        assert kwargs["headers"]["Idempotency-Key"] == kwargs["json"]["request_id"]

    def test_payment_rejects_long_request_id(self):
        adapter = RevolutAdapter(base_url=BASE)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "revolut.create_payment",
                {
                    "account_id": UUID_A,
                    "counterparty_id": UUID_B,
                    "amount": 1,
                    "currency": "GBP",
                    "request_id": "x" * 41,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_payment_rejects_schedule_for(self):
        session = fake_session([FakeResponse(200, json_body={})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "revolut.create_payment",
                {
                    "account_id": UUID_A,
                    "counterparty_id": UUID_B,
                    "amount": 1,
                    "currency": "GBP",
                    "schedule_for": "2026-12-01",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert "create_payment_draft" in exc.value.message
        session.request.assert_not_called()

    def test_payment_passes_fiscal_code(self):
        _, session = _run(
            "revolut.create_payment",
            {
                "account_id": UUID_A,
                "counterparty_id": UUID_B,
                "amount": 1,
                "currency": "RON",
                "fiscal_code": "RO123",
            },
            body={"id": "txn-1"},
        )
        assert _call(session)[2]["json"]["fiscal_code"] == "RO123"

    @pytest.mark.parametrize(
        "capability",
        [
            "revolut.create_payment",
            "revolut.create_transfer",
            "revolut.exchange_currency",
            "revolut.create_payout_link",
        ],
    )
    def test_money_mover_schemas_require_request_id(self, capability):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability)
        schema = cap["parameter_schema"]
        assert "request_id" in schema["required"]
        assert schema["properties"]["request_id"]["maxLength"] == 40

    def test_exchange_reason_code_passed(self):
        _, session = _run(
            "revolut.exchange_currency",
            {
                "from_account_id": UUID_A,
                "from_currency": "GBP",
                "amount": 10.0,
                "to_account_id": UUID_B,
                "to_currency": "EUR",
                "request_id": "fx-1",
                "exchange_reason_code": "inventory",
            },
            body={"id": "fx", "state": "completed"},
        )
        assert _call(session)[2]["json"]["exchange_reason_code"] == "inventory"

    def test_list_transactions_new_filters(self):
        _, session = _run(
            "revolut.list_transactions",
            {
                "account_id": UUID_A,
                "request_id": "pay-1",
                "state": ["completed", "failed"],
            },
            body=[],
        )
        assert _call(session)[2]["params"] == {
            "account": UUID_A,
            "request_id": "pay-1",
            "state": ["completed", "failed"],
        }

    def test_list_transactions_filters_counterparty_locally(self):
        result, session = _run(
            "revolut.list_transactions",
            {"counterparty_id": UUID_B, "count": 50},
            body=[
                {
                    "id": "t1",
                    "legs": [{"leg_id": "l1", "counterparty": {"id": UUID_B}}],
                },
                {
                    "id": "t2",
                    "legs": [{"leg_id": "l2", "counterparty": {"id": UUID_A}}],
                },
                {"id": "t3", "legs": [{"leg_id": "l3"}]},
            ],
        )
        assert _call(session)[2]["params"] == {"count": 50}
        assert [t["id"] for t in result["transactions"]] == ["t1"]

    def test_get_transaction_omits_default_id_type(self):
        _, session = _run(
            "revolut.get_transaction", {"transaction_id": "txn-1"}, body={"id": "txn-1"}
        )
        assert _call(session)[2]["params"] is None

    def test_get_transaction_by_request_id(self):
        _, session = _run(
            "revolut.get_transaction",
            {"transaction_id": "pay-1", "id_type": "request_id"},
            body={"id": "txn-1"},
        )
        assert _call(session)[2]["params"] == {"id_type": "request_id"}


# --- Capability declarations ---


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler(self):
        for cap in CAPABILITIES:
            session = fake_session([FakeResponse(200, json_body={})])
            try:
                _adapter_with(session).execute(cap["capability_id"], {}, CREDS)
            except ExecutionError as e:
                assert "unknown capability" not in e.message

    def test_every_capability_is_under_a_scope_option(self):
        for cap in CAPABILITIES:
            listed = [
                o
                for o in cap["scope_options"]
                if cap["capability_id"] in o["capabilities"]
            ]
            assert listed, cap["capability_id"]
            assert set(cap["required_scopes"]) <= {
                o["scope"] for o in cap["scope_options"]
            }

    def test_only_reads_have_the_read_effect(self):
        readers = ("revolut.list_", "revolut.get_", "revolut.validate_account_name")
        for cap in CAPABILITIES:
            is_read = cap["capability_id"].startswith(readers)
            assert (cap["effect"] == "read") is is_read, cap["capability_id"]

    def test_param_descriptions_are_short(self):
        def walk(node):
            if isinstance(node, dict):
                desc = node.get("description")
                if isinstance(desc, str):
                    assert len(desc) <= 100, desc
                    assert "—" not in desc and "–" not in desc, desc
                for value in node.values():
                    walk(value)

        for cap in CAPABILITIES[10:]:
            walk(cap["parameter_schema"])
