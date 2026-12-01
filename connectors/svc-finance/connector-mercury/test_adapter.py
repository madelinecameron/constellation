"""Tests for the Mercury adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    NOT_FOUND,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, MercuryAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> MercuryAdapter:
    adapter = MercuryAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "TOK"}


class TestAccounts:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "accounts": [
                            {
                                "id": "a1",
                                "name": "Operating",
                                "kind": "checking",
                                "currency": "USD",
                                "availableBalance": 10000,
                                "currentBalance": 10000,
                                "accountNumber": "1234",
                                "routingNumber": "0000",
                                "status": "ACTIVE",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("mercury.list_accounts", {}, _credentials())
        assert result["accounts"][0]["available_balance"] == 10000
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"

    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "a1", "currency": "USD", "availableBalance": 5},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mercury.get_account", {"account_id": "a1"}, _credentials()
        )
        assert result["account"]["id"] == "a1"


class TestTransactions:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "total": 1,
                        "transactions": [
                            {
                                "id": "t1",
                                "amount": -250,
                                "kind": "wire",
                                "status": "sent",
                                "postedAt": "2026-04-22T11:00:00Z",
                                "counterpartyName": "Vendor",
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mercury.list_transactions",
            {"account_id": "a1", "start": "2026-04-01"},
            _credentials(),
        )
        assert result["transactions"][0]["counterparty_name"] == "Vendor"
        params = session.request.call_args.kwargs["params"]
        assert params["start"] == "2026-04-01"

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "t1", "amount": -25, "kind": "card"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mercury.get_transaction",
            {"account_id": "a1", "transaction_id": "t1"},
            _credentials(),
        )
        assert result["transaction"]["amount"] == -25


class TestAuth:
    def test_missing(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mercury.list_accounts", {}, {})
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_success_single_request(self):
        session = fake_session([FakeResponse(200, json_body={"accounts": []})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "mercury.list_accounts"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args == ("GET", f"{API_BASE}/api/v1/accounts")
        assert call.kwargs["params"] == {"limit": "1"}

    def test_401_no_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"errors": {}})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == "INVALID_TOKEN"
        assert session.request.call_count == 1

    def test_probe_is_declared_and_safe(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "mercury.list_accounts"
        )
        assert not cap.get("destructive")


class TestStatementsCardsRecipients:
    def test_list_statements(self):
        session = fake_session(
            [FakeResponse(200, json_body={"statements": [{"id": "s1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mercury.list_statements",
            {"account_id": "a1", "start": "2026-01-01"},
            _credentials(),
        )
        assert result["statements"][0]["id"] == "s1"

    def test_get_statement_requires_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "mercury.get_statement", {"account_id": "a1"}, _credentials()
            )

    def test_list_cards(self):
        session = fake_session([FakeResponse(200, json_body={"cards": [{"id": "c1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mercury.list_cards", {"account_id": "a1"}, _credentials()
        )
        assert result["cards"][0]["id"] == "c1"

    def test_list_recipients(self):
        session = fake_session(
            [FakeResponse(200, json_body={"recipients": [{"id": "r1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("mercury.list_recipients", {}, _credentials())
        assert result["recipients"][0]["id"] == "r1"

    def test_get_recipient(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "r1", "name": "Acme"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mercury.get_recipient", {"recipient_id": "r1"}, _credentials()
        )
        assert result["recipient"]["id"] == "r1"


class TestTreasury:
    def test_list_accounts(self):
        session = fake_session(
            [FakeResponse(200, json_body={"accounts": [{"id": "t1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("mercury.list_treasury_accounts", {}, _credentials())
        assert result["treasury_accounts"][0]["id"] == "t1"

    def test_list_transactions(self):
        session = fake_session(
            [FakeResponse(200, json_body={"transactions": [{"id": "tx1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mercury.list_treasury_transactions",
            {"treasury_id": "t1", "start": "2026-01-01"},
            _credentials(),
        )
        assert result["transactions"][0]["id"] == "tx1"
        assert session.request.call_args.kwargs["params"] == {"limit": "100"}

    def test_list_statements(self):
        session = fake_session(
            [FakeResponse(200, json_body={"statements": [{"id": "s1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mercury.list_treasury_statements",
            {"treasury_id": "t1"},
            _credentials(),
        )
        assert result["statements"][0]["id"] == "s1"


def _last_call(session) -> tuple[str, str, dict]:
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


def _run(capability: str, params: dict, *responses: FakeResponse):
    session = fake_session(list(responses))
    result = _adapter_with(session).execute(capability, params, _credentials())
    return result, session


class TestExistingCoverageFixes:
    def test_list_accounts_pagination(self):
        result, session = _run(
            "mercury.list_accounts",
            {"limit": 5000, "order": "desc", "start_after": "a0"},
            FakeResponse(
                200,
                json_body={"accounts": [{"id": "a1"}], "page": {"nextPage": "a1"}},
            ),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}/api/v1/accounts")
        assert kwargs["params"] == {
            "limit": "1000",
            "order": "desc",
            "start_after": "a0",
        }
        assert result["page"] == {"nextPage": "a1"}

    def test_list_transactions_filters(self):
        _, session = _run(
            "mercury.list_transactions",
            {"account_id": "a1", "category_id": "cat1", "request_id": "rq1"},
            FakeResponse(200, json_body={"transactions": [], "total": 0}),
        )
        params = _last_call(session)[2]["params"]
        assert params["categoryId"] == "cat1"
        assert params["requestId"] == "rq1"

    def test_treasury_paths(self):
        _, session = _run(
            "mercury.list_treasury_accounts",
            {},
            FakeResponse(200, json_body={"accounts": []}),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/treasury"

        result, session = _run(
            "mercury.list_treasury_transactions",
            {"treasury_id": "t1", "cursor": 40, "order": "asc"},
            FakeResponse(200, json_body={"transactions": [], "cursor": 80}),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/api/v1/treasury/t1/transactions"
        assert kwargs["params"] == {"limit": "100", "order": "asc", "cursor": "40"}
        assert result["cursor"] == 80

        _, session = _run(
            "mercury.list_treasury_statements",
            {"treasury_id": "t1", "document_type": "1099"},
            FakeResponse(200, json_body={"statements": []}),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/api/v1/treasury/t1/statements"
        assert kwargs["params"] == {"documentType": "1099"}

    def test_get_statement_pages_until_found(self):
        result, session = _run(
            "mercury.get_statement",
            {"account_id": "a1", "statement_id": "s2"},
            FakeResponse(
                200,
                json_body={"statements": [{"id": "s1"}], "page": {"nextPage": "s1"}},
            ),
            FakeResponse(200, json_body={"statements": [{"id": "s2"}], "page": {}}),
        )
        assert result["statement"]["id"] == "s2"
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/api/v1/account/a1/statements"
        assert kwargs["params"]["start_after"] == "s1"

    def test_get_statement_not_found(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "mercury.get_statement",
                {"account_id": "a1", "statement_id": "missing"},
                FakeResponse(200, json_body={"statements": [], "page": {}}),
            )
        assert exc.value.code == NOT_FOUND

    def test_path_segment_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            _run("mercury.get_account", {"account_id": "../organization"})
        assert exc.value.code == BAD_REQUEST

    def test_request_send_money_wire_options(self):
        _, session = _run(
            "mercury.request_send_money",
            {
                "account_id": "a1",
                "recipient_id": "r1",
                "amount": 10,
                "payment_method": "domestic_wire",
                "purpose_category": "vendor",
                "purpose_info": "Acme",
            },
            FakeResponse(200, json_body={"requestId": "rq1"}),
        )
        body = _last_call(session)[2]["json"]
        assert body["paymentMethod"] == "domesticWire"
        assert body["purpose"] == {
            "simple": {"category": "vendor", "additionalInfo": "Acme"}
        }


class TestMoneyMovement:
    def test_send_money(self):
        result, session = _run(
            "mercury.send_money",
            {
                "account_id": "a1",
                "recipient_id": "r1",
                "amount": 12.5,
                "payment_method": "real_time_payment",
                "idempotency_key": "k1",
                "external_memo": "inv 7",
            },
            FakeResponse(
                200,
                json_body={
                    "id": "t1",
                    "amount": -12.5,
                    "accountId": "a1",
                    "counterpartyNickname": "Acme",
                },
            ),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/account/a1/transactions")
        assert kwargs["json"] == {
            "recipientId": "r1",
            "amount": 12.5,
            "paymentMethod": "realTimePayment",
            "idempotencyKey": "k1",
            "externalMemo": "inv 7",
        }
        assert result["transaction"]["account_id"] == "a1"
        assert result["transaction"]["counterparty_nickname"] == "Acme"
        assert result["duplicate"] is False

    def test_send_money_replay_returns_original(self):
        result, session = _run(
            "mercury.send_money",
            {
                "account_id": "a1",
                "recipient_id": "r1",
                "amount": 12.5,
                "payment_method": "ach",
                "idempotency_key": "k1",
            },
            FakeResponse(409, json_body={"id": "t1", "status": "sent"}),
        )
        assert session.request.call_count == 1
        assert result["transaction"]["id"] == "t1"
        assert result["transaction"]["status"] == "sent"
        assert result["duplicate"] is True

    def test_send_money_requires_idempotency_key(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "mercury.send_money",
                {
                    "account_id": "a1",
                    "recipient_id": "r1",
                    "amount": 1,
                    "payment_method": "ach",
                },
            )
        assert exc.value.code == BAD_REQUEST

    def test_send_money_rejects_unknown_method(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "mercury.send_money",
                {
                    "account_id": "a1",
                    "recipient_id": "r1",
                    "amount": 1,
                    "payment_method": "carrier_pigeon",
                    "idempotency_key": "k1",
                },
            )
        assert exc.value.code == BAD_REQUEST

    def test_internal_transfer(self):
        result, session = _run(
            "mercury.create_internal_transfer",
            {
                "source_account_id": "a1",
                "destination_account_id": "a2",
                "amount": 100,
                "idempotency_key": "k2",
                "note": "sweep",
            },
            FakeResponse(
                200,
                json_body={
                    "creditTransaction": {"id": "c1", "amount": 100},
                    "debitTransaction": {"id": "d1", "amount": -100},
                },
            ),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/transfer")
        assert kwargs["json"] == {
            "sourceAccountId": "a1",
            "destinationAccountId": "a2",
            "amount": 100.0,
            "idempotencyKey": "k2",
            "note": "sweep",
        }
        assert result["debit_transaction"]["id"] == "d1"
        assert result["credit_transaction"]["amount"] == 100

    def test_request_transfer(self):
        result, session = _run(
            "mercury.request_transfer",
            {
                "source_account_id": "a1",
                "destination_account_id": "a2",
                "amount": 5,
                "idempotency_key": "k3",
            },
            FakeResponse(
                200, json_body={"requestId": "rq1", "status": "pendingApproval"}
            ),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/request-transfer")
        assert kwargs["json"]["idempotencyKey"] == "k3"
        assert result["request"]["requestId"] == "rq1"

    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "mercury.send_money",
                {
                    "account_id": "a1",
                    "recipient_id": "r1",
                    "amount": "abc",
                    "payment_method": "ach",
                    "idempotency_key": "k1",
                },
            ),
            (
                "mercury.request_send_money",
                {
                    "account_id": "a1",
                    "recipient_id": "r1",
                    "amount": True,
                    "payment_method": "ach",
                },
            ),
            (
                "mercury.create_internal_transfer",
                {
                    "source_account_id": "a1",
                    "destination_account_id": "a2",
                    "amount": [1],
                    "idempotency_key": "k1",
                },
            ),
            ("mercury.list_transactions", {"account_id": "a1", "limit": "x"}),
            ("mercury.list_transactions", {"account_id": "a1", "offset": "1.5"}),
            (
                "mercury.list_treasury_transactions",
                {"treasury_id": "t1", "cursor": "c"},
            ),
            ("mercury.list_accounts", {"limit": "ten"}),
        ],
    )
    def test_bad_numbers_are_bad_requests(self, capability, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert "must be a number" in str(exc.value)
        assert session.request.call_count == 0

    def test_list_send_money_requests(self):
        result, session = _run(
            "mercury.list_send_money_requests",
            {
                "account_id": "a1",
                "status": "pendingApproval",
                "limit": 10,
                "order": "desc",
            },
            FakeResponse(
                200, json_body={"requests": [{"requestId": "rq1"}], "page": {}}
            ),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}/api/v1/request-send-money")
        assert kwargs["params"] == {
            "limit": "10",
            "accountId": "a1",
            "status": "pendingApproval",
        }
        assert result["requests"][0]["requestId"] == "rq1"

    def test_get_send_money_request(self):
        result, session = _run(
            "mercury.get_send_money_request",
            {"request_id": "rq1"},
            FakeResponse(200, json_body={"requestId": "rq1"}),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/request-send-money/rq1"
        assert result["request"]["requestId"] == "rq1"

    def test_list_transfer_requests(self):
        result, session = _run(
            "mercury.list_transfer_requests",
            {"source_account_id": "a1", "start_at": "rq0"},
            FakeResponse(200, json_body={"requests": [{"requestId": "rq2"}]}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}/api/v1/request-transfer")
        assert kwargs["params"] == {"start_at": "rq0", "sourceAccountId": "a1"}
        assert result["requests"][0]["requestId"] == "rq2"

    def test_get_transfer_request(self):
        result, session = _run(
            "mercury.get_transfer_request",
            {"request_id": "rq2"},
            FakeResponse(200, json_body={"requestId": "rq2"}),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/request-transfer/rq2"
        assert result["request"]["requestId"] == "rq2"


class TestTransactionsAndCategories:
    def test_list_all_transactions(self):
        result, session = _run(
            "mercury.list_all_transactions",
            {
                "posted_start": "2026-01-01",
                "status": ["sent", "pending"],
                "account_ids": ["a1", "a2"],
                "limit": 50,
            },
            FakeResponse(
                200,
                json_body={
                    "transactions": [{"id": "t1", "accountId": "a1", "cardId": "c1"}],
                    "page": {"nextPage": "t1"},
                },
            ),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}/api/v1/transactions")
        assert kwargs["params"] == {
            "limit": "50",
            "postedStart": "2026-01-01",
            "status": ["sent", "pending"],
            "accountId": ["a1", "a2"],
        }
        assert result["transactions"][0]["card_id"] == "c1"
        assert result["page"]["nextPage"] == "t1"

    def test_get_transaction_by_id(self):
        result, session = _run(
            "mercury.get_transaction_by_id",
            {"transaction_id": "t1"},
            FakeResponse(200, json_body={"id": "t1", "bankDescription": "ACME"}),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/transaction/t1"
        assert result["transaction"]["bank_description"] == "ACME"

    def test_update_transaction(self):
        result, session = _run(
            "mercury.update_transaction",
            {"transaction_id": "t1", "note": "", "clear_category": True},
            FakeResponse(200, json_body={"id": "t1", "note": None}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PATCH", f"{API_BASE}/api/v1/transaction/t1")
        assert kwargs["json"] == {"note": None, "categoryId": None}
        assert result["transaction"]["id"] == "t1"

    def test_update_transaction_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("mercury.update_transaction", {"transaction_id": "t1"})
        assert exc.value.code == BAD_REQUEST

    def test_list_categories(self):
        result, session = _run(
            "mercury.list_categories",
            {"order": "desc"},
            FakeResponse(200, json_body={"categories": [{"id": "cat1"}], "page": {}}),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/api/v1/categories"
        assert kwargs["params"] == {"order": "desc"}
        assert result["categories"][0]["id"] == "cat1"

    def test_create_category_defaults_visibility(self):
        result, session = _run(
            "mercury.create_category",
            {"name": "Travel", "visible_for_other": False},
            FakeResponse(201, json_body={"id": "cat1", "name": "Travel"}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/categories")
        assert kwargs["json"] == {
            "name": "Travel",
            "visibleForCardSpend": True,
            "visibleForReimbursements": True,
            "visibleForOther": False,
        }
        assert result["category"]["id"] == "cat1"

    def test_update_category(self):
        _, session = _run(
            "mercury.update_category",
            {"category_id": "cat1", "name": "Trips"},
            FakeResponse(200, json_body={"id": "cat1", "name": "Trips"}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/categories/cat1")
        assert kwargs["json"] == {"name": "Trips"}

    def test_delete_category(self):
        result, session = _run(
            "mercury.delete_category",
            {"category_id": "cat1"},
            FakeResponse(200, json_body={}),
        )
        method, url, _ = _last_call(session)
        assert (method, url) == ("DELETE", f"{API_BASE}/api/v1/categories/cat1")
        assert result == {"deleted": True, "category_id": "cat1"}

    def test_list_merchants(self):
        result, session = _run(
            "mercury.list_merchants",
            {"search": "aws"},
            FakeResponse(200, json_body={"data": [{"id": "m1", "name": "AWS"}]}),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/api/v1/merchants"
        assert kwargs["params"] == {"search": "aws"}
        assert result["merchants"][0]["name"] == "AWS"


class TestRecipientManagement:
    def test_create_recipient_converts_nested_fields(self):
        result, session = _run(
            "mercury.create_recipient",
            {
                "name": "Acme LLC",
                "emails": ["ap@acme.test"],
                "electronic_routing_info": {
                    "account_number": "111",
                    "routing_number": "222",
                    "electronic_account_type": "businessChecking",
                    "address": {
                        "address1": "1 Main St",
                        "city": "Austin",
                        "region": "TX",
                        "postal_code": "78701",
                        "country": "US",
                    },
                },
            },
            FakeResponse(200, json_body={"id": "r9", "name": "Acme LLC"}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/recipients")
        assert kwargs["json"] == {
            "name": "Acme LLC",
            "emails": ["ap@acme.test"],
            "electronicRoutingInfo": {
                "accountNumber": "111",
                "routingNumber": "222",
                "electronicAccountType": "businessChecking",
                "address": {
                    "address1": "1 Main St",
                    "city": "Austin",
                    "region": "TX",
                    "postalCode": "78701",
                    "country": "US",
                },
            },
        }
        assert result["recipient"]["id"] == "r9"

    def test_update_recipient(self):
        _, session = _run(
            "mercury.update_recipient",
            {"recipient_id": "r9", "nickname": "Acme"},
            FakeResponse(200, json_body={"id": "r9"}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/recipient/r9")
        assert kwargs["json"] == {"nickname": "Acme"}

    def test_update_recipient_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("mercury.update_recipient", {"recipient_id": "r9"})
        assert exc.value.code == BAD_REQUEST

    def test_delete_recipient(self):
        result, session = _run(
            "mercury.delete_recipient",
            {"recipient_id": "r9"},
            FakeResponse(200, json_body={}),
        )
        assert _last_call(session)[:2] == (
            "DELETE",
            f"{API_BASE}/api/v1/recipient/r9",
        )
        assert result["deleted"] is True

    def test_list_recipient_attachments(self):
        result, session = _run(
            "mercury.list_recipient_attachments",
            {"limit": 2},
            FakeResponse(
                200, json_body={"attachments": [{"id": "f1"}], "page": {}, "total": 1}
            ),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/api/v1/recipients/attachments"
        assert kwargs["params"] == {"limit": "2"}
        assert result["total"] == 1

    def test_list_and_get_invites(self):
        result, session = _run(
            "mercury.list_recipient_invites",
            {"status": "created"},
            FakeResponse(200, json_body={"invites": [{"id": "inv1"}], "page": {}}),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/api/v1/recipients/invites"
        assert kwargs["params"] == {"status": "created"}
        assert result["invites"][0]["id"] == "inv1"

        result, session = _run(
            "mercury.get_recipient_invite",
            {"invite_id": "inv1"},
            FakeResponse(200, json_body={"id": "inv1"}),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/recipients/invites/inv1"
        assert result["invite"]["id"] == "inv1"

    def test_create_invite(self):
        result, session = _run(
            "mercury.create_recipient_invite",
            {
                "contact_email": "pay@vendor.test",
                "payment_methods": ["ach", "international_wire"],
                "name": "Vendor",
            },
            FakeResponse(201, json_body={"id": "inv2", "onboardingUrl": "https://x"}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/recipients/invites")
        assert kwargs["json"] == {
            "contactEmail": "pay@vendor.test",
            "paymentMethods": ["ach", "internationalWire"],
            "requireTaxDocument": False,
            "sendEmail": False,
            "name": "Vendor",
        }
        assert result["invite"]["id"] == "inv2"

    def test_create_invite_needs_name_or_recipient(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "mercury.create_recipient_invite",
                {"contact_email": "a@b.test", "payment_methods": ["ach"]},
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_invite(self):
        result, session = _run(
            "mercury.delete_recipient_invite",
            {"invite_id": "inv2"},
            FakeResponse(200, json_body={}),
        )
        assert _last_call(session)[:2] == (
            "DELETE",
            f"{API_BASE}/api/v1/recipients/invites/inv2",
        )
        assert result["invite_id"] == "inv2"


class TestOrganization:
    def test_get_organization(self):
        result, session = _run(
            "mercury.get_organization",
            {},
            FakeResponse(200, json_body={"organization": {"id": "o1", "ein": "12"}}),
        )
        assert _last_call(session)[:2] == ("GET", f"{API_BASE}/api/v1/organization")
        assert result["organization"]["id"] == "o1"

    def test_users(self):
        result, session = _run(
            "mercury.list_users",
            {"limit": 3},
            FakeResponse(200, json_body={"users": [{"userId": "u1"}], "page": {}}),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/api/v1/users"
        assert kwargs["params"] == {"limit": "3"}
        assert result["users"][0]["userId"] == "u1"

        result, session = _run(
            "mercury.get_user",
            {"user_id": "u1"},
            FakeResponse(200, json_body={"userId": "u1"}),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/users/u1"
        assert result["user"]["userId"] == "u1"

    def test_credit(self):
        result, session = _run(
            "mercury.list_credit_accounts",
            {},
            FakeResponse(200, json_body={"accounts": [{"id": "cr1"}]}),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/credit"
        assert result["credit_accounts"][0]["id"] == "cr1"

        result, session = _run(
            "mercury.list_credit_statements",
            {"credit_account_id": "cr1", "limit": 500, "start": "2026-01-01"},
            FakeResponse(200, json_body={"statements": [{"id": "cs1"}], "page": {}}),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/api/v1/credit/cr1/statements"
        assert kwargs["params"] == {"limit": "100", "start": "2026-01-01"}
        assert result["statements"][0]["id"] == "cs1"

    def test_safes(self):
        result, session = _run(
            "mercury.list_safes",
            {},
            FakeResponse(200, json_body=[{"id": "sf1"}]),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/safes"
        assert result["safes"][0]["id"] == "sf1"

        result, session = _run(
            "mercury.get_safe",
            {"safe_id": "sf1"},
            FakeResponse(200, json_body={"id": "sf1", "documentUrl": "https://d"}),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/safes/sf1"
        assert result["safe"]["documentUrl"] == "https://d"

    def test_events(self):
        result, session = _run(
            "mercury.list_events",
            {"resource_type": "transaction", "resource_id": "t1"},
            FakeResponse(200, json_body={"events": [{"id": "e1"}], "page": {}}),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/api/v1/events"
        assert kwargs["params"] == {"resourceType": "transaction", "resourceId": "t1"}
        assert result["events"][0]["id"] == "e1"

        result, session = _run(
            "mercury.get_event",
            {"event_id": "e1"},
            FakeResponse(200, json_body={"id": "e1", "operationType": "update"}),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/events/e1"
        assert result["event"]["operationType"] == "update"


class TestCardIssuing:
    def test_list_all_cards(self):
        result, session = _run(
            "mercury.list_all_cards",
            {"status": ["active"], "kind": ["credit"], "is_agent_card": False},
            FakeResponse(200, json_body={"cards": [{"id": "c1"}], "page": {}}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("GET", f"{API_BASE}/api/v1/cards")
        assert kwargs["params"] == {
            "status": ["active"],
            "kind": ["credit"],
            "isAgentCard": "false",
        }
        assert result["cards"][0]["id"] == "c1"

    def test_get_card(self):
        result, session = _run(
            "mercury.get_card",
            {"card_id": "c1"},
            FakeResponse(200, json_body={"id": "c1", "lastFour": "4242"}),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/cards/c1"
        assert result["card"]["lastFour"] == "4242"

    def test_create_card(self):
        result, session = _run(
            "mercury.create_card",
            {
                "user_id": "u1",
                "kind": "debit",
                "account_id": "a1",
                "spend_limit": {"amount_cents": 50000, "interval": "monthly"},
            },
            FakeResponse(200, json_body={"id": "c2", "status": "active"}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/cards")
        assert kwargs["json"] == {
            "userId": "u1",
            "kind": "debit",
            "type": "virtual",
            "accountId": "a1",
            "spendLimit": {"amountCents": 50000, "interval": "monthly"},
        }
        assert result["card"]["id"] == "c2"

    def test_update_card(self):
        _, session = _run(
            "mercury.update_card",
            {"card_id": "c2", "nickname": ""},
            FakeResponse(200, json_body={"id": "c2"}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/cards/c2")
        assert kwargs["json"] == {"nickname": None}

    def test_update_card_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("mercury.update_card", {"card_id": "c2"})
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("action", ["freeze", "unfreeze", "cancel"])
    def test_card_actions(self, action):
        result, session = _run(
            f"mercury.{action}_card",
            {"card_id": "c2"},
            FakeResponse(200, json_body={"id": "c2", "status": action}),
        )
        assert _last_call(session)[:2] == (
            "POST",
            f"{API_BASE}/api/v1/cards/c2/{action}",
        )
        assert result["card"]["status"] == action


class TestWebhooks:
    def test_create_scrubs_secret(self):
        result, session = _run(
            "mercury.create_webhook",
            {"url": "https://hooks.test/m", "event_types": ["transaction.created"]},
            FakeResponse(
                200,
                json_body={"id": "w1", "url": "https://hooks.test/m", "secret": "s3"},
            ),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/webhooks")
        assert kwargs["json"] == {
            "url": "https://hooks.test/m",
            "eventTypes": ["transaction.created"],
        }
        assert result["webhook"] == {"id": "w1", "url": "https://hooks.test/m"}

    def test_list_and_get_scrub_secret(self):
        result, session = _run(
            "mercury.list_webhooks",
            {"status": ["active"]},
            FakeResponse(
                200,
                json_body={"webhooks": [{"id": "w1", "secretKey": "s3"}], "page": {}},
            ),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/api/v1/webhooks"
        assert kwargs["params"] == {"status": ["active"]}
        assert result["webhooks"] == [{"id": "w1"}]

        result, session = _run(
            "mercury.get_webhook",
            {"webhook_id": "w1"},
            FakeResponse(200, json_body={"id": "w1", "secret": "s3"}),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/webhooks/w1"
        assert "secret" not in result["webhook"]

    def test_update(self):
        _, session = _run(
            "mercury.update_webhook",
            {"webhook_id": "w1", "status": "paused", "subscribe_all_events": True},
            FakeResponse(200, json_body={"id": "w1", "status": "paused"}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/webhooks/w1")
        assert kwargs["json"] == {"status": "paused", "eventTypes": None}

    def test_update_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("mercury.update_webhook", {"webhook_id": "w1"})
        assert exc.value.code == BAD_REQUEST

    def test_verify(self):
        result, session = _run(
            "mercury.verify_webhook",
            {"webhook_id": "w1", "event_type": "transaction.updated"},
            FakeResponse(200),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/webhooks/w1/verify")
        assert kwargs["json"] == {"eventType": "transaction.updated"}
        assert result["verified"] is True

    def test_delete(self):
        result, session = _run(
            "mercury.delete_webhook",
            {"webhook_id": "w1"},
            FakeResponse(200),
        )
        assert _last_call(session)[:2] == ("DELETE", f"{API_BASE}/api/v1/webhooks/w1")
        assert result["deleted"] is True


INVOICE = {
    "invoice_date": "2026-10-01",
    "due_date": "2026-10-31",
    "line_items": [{"name": "Consulting", "unit_price": 150.0, "quantity": 10}],
}


class TestAccountsReceivable:
    def test_customers_crud(self):
        result, session = _run(
            "mercury.list_customers",
            {"limit": 10},
            FakeResponse(200, json_body={"customers": [{"id": "cu1"}], "page": {}}),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/api/v1/ar/customers"
        assert kwargs["params"] == {"limit": "10"}
        assert result["customers"][0]["id"] == "cu1"

        result, session = _run(
            "mercury.get_customer",
            {"customer_id": "cu1"},
            FakeResponse(200, json_body={"id": "cu1"}),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/ar/customers/cu1"
        assert result["customer"]["id"] == "cu1"

        _, session = _run(
            "mercury.create_customer",
            {
                "name": "Globex",
                "email": "ap@globex.test",
                "address": {
                    "name": "Globex",
                    "address1": "2 Elm",
                    "city": "Reno",
                    "region": "NV",
                    "postal_code": "89501",
                    "country": "US",
                },
            },
            FakeResponse(200, json_body={"id": "cu2"}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/ar/customers")
        assert kwargs["json"]["address"]["postalCode"] == "89501"

        _, session = _run(
            "mercury.update_customer",
            {"customer_id": "cu2", "name": "Globex Inc", "email": "ap@globex.test"},
            FakeResponse(200, json_body={"id": "cu2"}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/ar/customers/cu2")
        assert kwargs["json"] == {
            "name": "Globex Inc",
            "email": "ap@globex.test",
            "resendOpenInvoices": False,
        }

        result, session = _run(
            "mercury.delete_customer",
            {"customer_id": "cu2"},
            FakeResponse(200),
        )
        assert _last_call(session)[:2] == (
            "DELETE",
            f"{API_BASE}/api/v1/ar/customers/cu2",
        )
        assert result["deleted"] is True

    def test_create_invoice(self):
        result, session = _run(
            "mercury.create_invoice",
            dict(
                INVOICE,
                customer_id="cu1",
                destination_account_id="a1",
                send_email_option="DontSend",
            ),
            FakeResponse(200, json_body={"id": "in1", "status": "Unpaid"}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/ar/invoices")
        assert kwargs["json"] == {
            "invoiceDate": "2026-10-01",
            "dueDate": "2026-10-31",
            "lineItems": [{"name": "Consulting", "unitPrice": 150.0, "quantity": 10}],
            "ccEmails": [],
            "creditCardEnabled": False,
            "achDebitEnabled": False,
            "useRealAccountNumber": False,
            "customerId": "cu1",
            "destinationAccountId": "a1",
            "sendEmailOption": "DontSend",
        }
        assert result["invoice"]["id"] == "in1"

    def test_create_invoice_rejects_empty_line_items(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "mercury.create_invoice",
                dict(
                    INVOICE,
                    line_items=[],
                    customer_id="cu1",
                    destination_account_id="a1",
                ),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_invoice(self):
        _, session = _run(
            "mercury.update_invoice",
            dict(
                INVOICE,
                invoice_id="in1",
                invoice_number="INV-7",
                cc_emails=["ap@example.com"],
                credit_card_enabled=True,
                ach_debit_enabled=False,
                use_real_account_number=False,
            ),
            FakeResponse(200, json_body={"id": "in1"}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/ar/invoices/in1")
        assert kwargs["json"]["invoiceNumber"] == "INV-7"
        assert kwargs["json"]["creditCardEnabled"] is True
        assert kwargs["json"]["ccEmails"] == ["ap@example.com"]

    def test_update_invoice_requires_cc_emails(self):
        params = dict(
            INVOICE,
            invoice_id="in1",
            invoice_number="INV-7",
            credit_card_enabled=True,
            ach_debit_enabled=False,
            use_real_account_number=False,
        )
        with pytest.raises(ExecutionError) as exc:
            _run("mercury.update_invoice", params)
        assert exc.value.code == BAD_REQUEST
        assert "cc_emails" in str(exc.value)

        _, session = _run(
            "mercury.update_invoice",
            dict(params, cc_emails=[]),
            FakeResponse(200, json_body={"id": "in1"}),
        )
        assert _last_call(session)[2]["json"]["ccEmails"] == []

    def test_update_invoice_requires_payment_flags(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "mercury.update_invoice",
                dict(INVOICE, invoice_id="in1", invoice_number="INV-7"),
            )
        assert exc.value.code == BAD_REQUEST

    def test_invoice_reads_and_cancel(self):
        result, session = _run(
            "mercury.list_invoices",
            {"order": "desc"},
            FakeResponse(200, json_body={"invoices": [{"id": "in1"}], "page": {}}),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/ar/invoices"
        assert result["invoices"][0]["id"] == "in1"

        result, session = _run(
            "mercury.get_invoice",
            {"invoice_id": "in1"},
            FakeResponse(200, json_body={"id": "in1"}),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/ar/invoices/in1"

        result, session = _run(
            "mercury.cancel_invoice",
            {"invoice_id": "in1"},
            FakeResponse(200),
        )
        assert _last_call(session)[:2] == (
            "POST",
            f"{API_BASE}/api/v1/ar/invoices/in1/cancel",
        )
        assert result["cancelled"] is True

        result, session = _run(
            "mercury.list_invoice_attachments",
            {"invoice_id": "in1"},
            FakeResponse(200, json_body={"attachments": [{"id": "f1"}]}),
        )
        assert (
            _last_call(session)[1] == f"{API_BASE}/api/v1/ar/invoices/in1/attachments"
        )
        assert result["attachments"][0]["id"] == "f1"

        result, session = _run(
            "mercury.get_invoice_attachment",
            {"attachment_id": "f1"},
            FakeResponse(200, json_body={"id": "f1", "url": "https://s3/f1"}),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/ar/attachments/f1"
        assert result["attachment"]["url"] == "https://s3/f1"


class TestBudgets:
    def test_reads(self):
        result, session = _run(
            "mercury.list_budgets",
            {"start_at": "b0"},
            FakeResponse(200, json_body={"budgets": [{"id": "b1"}], "page": {}}),
        )
        _, url, kwargs = _last_call(session)
        assert url == f"{API_BASE}/api/v1/spend/budgets"
        assert kwargs["params"] == {"start_at": "b0"}
        assert result["budgets"][0]["id"] == "b1"

        result, session = _run(
            "mercury.get_budget",
            {"budget_id": "b1"},
            FakeResponse(200, json_body={"id": "b1", "status": "draft"}),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/spend/budgets/b1"
        assert result["budget"]["status"] == "draft"

        result, session = _run(
            "mercury.list_budget_expenditures",
            {"budget_id": "b1", "limit": 5},
            FakeResponse(200, json_body={"expenditures": [{"id": "x1"}]}),
        )
        assert (
            _last_call(session)[1] == f"{API_BASE}/api/v1/spend/budgets/b1/expenditures"
        )
        assert result["expenditures"][0]["id"] == "x1"

        result, session = _run(
            "mercury.list_budget_members",
            {"budget_id": "b1"},
            FakeResponse(200, json_body={"members": [{"userId": "u1"}]}),
        )
        assert _last_call(session)[1] == f"{API_BASE}/api/v1/spend/budgets/b1/members"
        assert result["members"][0]["userId"] == "u1"

    def test_create_sends_idempotency_header(self):
        result, session = _run(
            "mercury.create_budget",
            {
                "frequency": "monthly",
                "name": "Travel",
                "amount_per_user_per_period": 500,
                "idempotency_key": "bk1",
            },
            FakeResponse(200, json_body={"id": "b2"}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/spend/budgets")
        assert kwargs["json"] == {
            "frequency": "monthly",
            "name": "Travel",
            "amountPerUserPerPeriod": 500,
        }
        assert kwargs["headers"]["Idempotency-Key"] == "bk1"
        assert result["budget"]["id"] == "b2"

    def test_update(self):
        _, session = _run(
            "mercury.update_budget",
            {"budget_id": "b2", "end_date": "2026-12-31"},
            FakeResponse(200, json_body={"id": "b2"}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/spend/budgets/b2")
        assert kwargs["json"] == {"endDate": "2026-12-31"}
        assert "Idempotency-Key" not in kwargs["headers"]

    def test_update_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("mercury.update_budget", {"budget_id": "b2"})
        assert exc.value.code == BAD_REQUEST

    def test_archive(self):
        result, session = _run(
            "mercury.archive_budget",
            {"budget_id": "b2"},
            FakeResponse(200),
        )
        assert _last_call(session)[:2] == (
            "POST",
            f"{API_BASE}/api/v1/spend/budgets/b2/archive",
        )
        assert result["archived"] is True

    def test_assign_transaction(self):
        result, session = _run(
            "mercury.assign_transaction_to_budget",
            {"budget_id": "b2", "transaction_id": "t1", "allow_overspend": False},
            FakeResponse(200, json_body={"id": "x2"}),
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == (
            "POST",
            f"{API_BASE}/api/v1/spend/budgets/b2/assign-transaction",
        )
        assert kwargs["json"] == {"transactionId": "t1", "allowOverspend": False}
        assert result["assignment"]["id"] == "x2"


class TestCapabilityDeclarations:
    def test_ignored_treasury_filters_are_marked(self):
        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        for cap, names in (
            ("mercury.list_treasury_transactions", ("offset", "start", "end")),
            ("mercury.list_treasury_statements", ("start", "end")),
        ):
            props = by_id[cap]["parameter_schema"]["properties"]
            for name in names:
                assert props[name]["deprecated"] is True
                assert props[name]["description"].startswith("Ignored")

    def _walk(self, node):
        if isinstance(node, dict):
            yield node
            for value in node.values():
                yield from self._walk(value)
        elif isinstance(node, list):
            for item in node:
                yield from self._walk(item)

    def test_every_capability_has_a_handler_and_scope(self):
        from capabilities import _SCOPE_OPTIONS

        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))
        scoped = {cap for opt in _SCOPE_OPTIONS for cap in opt["capabilities"]}
        assert set(ids) == scoped
        adapter = _adapter_with(fake_session([]))
        for cap in ids:
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cap, {}, {})
            assert "unknown capability" not in str(exc.value)

    def test_enum_from_targets_exist(self):
        ids = {c["capability_id"] for c in CAPABILITIES}
        for cap in CAPABILITIES:
            for node in self._walk(cap["parameter_schema"]):
                target = node.get("x-enum-from")
                if target:
                    assert target in ids, (cap["capability_id"], target)

    def test_descriptions_are_short_ui_copy(self):
        for cap in CAPABILITIES:
            for node in self._walk(cap["parameter_schema"]):
                desc = node.get("description")
                if isinstance(desc, str):
                    assert len(desc) <= 100, (cap["capability_id"], desc)
                    assert "—" not in desc and "–" not in desc

    def test_capability_descriptions_and_labels_are_short_ui_copy(self):
        from capabilities import _SCOPE_OPTIONS

        copy = [c["description"] for c in CAPABILITIES]
        copy += [opt["label"] for opt in _SCOPE_OPTIONS]
        for text in copy:
            assert text and len(text) <= 100, text
            assert "—" not in text and "–" not in text, text

    def test_write_scopes_are_not_read(self):
        from capabilities import SCOPE_MERCURY_READ, _SCOPE_OPTIONS

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        for opt in _SCOPE_OPTIONS:
            for cap in opt["capabilities"]:
                expected = opt["scope"] != SCOPE_MERCURY_READ
                assert (by_id[cap]["effect"] != "read") is expected, cap


class TestRequestSendMoney:
    def test_send(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "pay_1", "status": "pending"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mercury.request_send_money",
            {
                "account_id": "a1",
                "recipient_id": "r1",
                "amount": 250.50,
                "payment_method": "ach",
                "note": "vendor",
            },
            _credentials(),
        )
        assert result["payment"]["id"] == "pay_1"
        body = session.request.call_args.kwargs["json"]
        assert body["recipientId"] == "r1"
        assert body["amount"] == 250.50
        assert body["paymentMethod"] == "ach"

    def test_missing_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "mercury.request_send_money",
                {"account_id": "a1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
