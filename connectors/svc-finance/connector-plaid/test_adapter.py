"""Tests for the Plaid adapter — mock the Plaid API, test adapter logic."""

import uuid

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import (
    IDEMPOTENCY_KEY_MAX,
    PAYMENT_IDEMPOTENCY_KEY_MAX,
    PlaidAdapter,
    _PlaidHTTPClient,
    _base_url_for,
)
from capabilities import CAPABILITIES, _SCOPE_OPTIONS


CREDS = {
    "access_token": "access-sandbox-test",
    "client_id": "test-client-id",
    "secret": "test-secret",
}


def _adapter_with(session) -> PlaidAdapter:
    adapter = PlaidAdapter(base_url="https://sandbox.plaid.com")
    bound = session
    adapter._http_factory = lambda credentials=None, session=None: _PlaidHTTPClient(
        base_url="https://sandbox.plaid.com",
        session=bound,
        backoff_base=0,
        backoff_max=0,
        max_retries=0,
    )
    return adapter


def _last_call_kwargs(session) -> dict:
    return session.request.call_args.kwargs


class TestGetAccounts:
    def test_returns_accounts(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "accounts": [
                            {
                                "account_id": "acct_1",
                                "name": "Checking",
                                "official_name": "My Checking Account",
                                "type": "depository",
                                "subtype": "checking",
                                "mask": "1234",
                            },
                        ],
                        "item": {"item_id": "item_1", "institution_id": "ins_1"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("plaid.get_accounts", {}, CREDS)

        assert len(result["accounts"]) == 1
        assert result["accounts"][0]["account_id"] == "acct_1"
        assert result["accounts"][0]["name"] == "Checking"
        assert result["accounts"][0]["type"] == "depository"
        assert result["item_id"] == "item_1"

    def test_filters_by_account_ids(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "accounts": [],
                        "item": {"item_id": "item_1", "institution_id": "ins_1"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        adapter.execute(
            "plaid.get_accounts",
            {"account_ids": ["acct_1"]},
            CREDS,
        )

        call_body = _last_call_kwargs(session)["json"]
        assert call_body["options"]["account_ids"] == ["acct_1"]


class TestVerify:
    def test_verify_runs_get_accounts_once(self):
        session = fake_session([FakeResponse(200, json_body={"accounts": []})])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "plaid.get_accounts"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == "https://sandbox.plaid.com/accounts/get"

    def test_verify_401_does_not_fall_back(self):
        session = fake_session([FakeResponse(401, json_body={})])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_item_login_required_is_invalid_token(self):
        session = fake_session(
            [FakeResponse(400, json_body={"error_code": "ITEM_LOGIN_REQUIRED"})]
        )
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_a_safe_capability(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "plaid.get_accounts"
        )
        assert not cap.get("destructive")


class TestGetBalances:
    def test_returns_balances(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "accounts": [
                            {
                                "account_id": "acct_1",
                                "name": "Checking",
                                "type": "depository",
                                "subtype": "checking",
                                "balances": {
                                    "available": 1000.50,
                                    "current": 1100.00,
                                    "limit": None,
                                    "iso_currency_code": "USD",
                                },
                            },
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("plaid.get_balances", {}, CREDS)

        assert len(result["accounts"]) == 1
        acct = result["accounts"][0]
        assert acct["balances"]["available"] == 1000.50
        assert acct["balances"]["current"] == 1100.00
        assert acct["balances"]["iso_currency_code"] == "USD"


class TestGetTransactions:
    def test_returns_transactions(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "transactions": [
                            {
                                "transaction_id": "txn_1",
                                "account_id": "acct_1",
                                "amount": -50.00,
                                "date": "2026-03-15",
                                "name": "Coffee Shop",
                                "merchant_name": "Starbucks",
                                "category": ["Food and Drink", "Coffee Shop"],
                                "pending": False,
                                "iso_currency_code": "USD",
                                "payment_channel": "in store",
                            },
                        ],
                        "total_transactions": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "plaid.get_transactions",
            {"start_date": "2026-03-01", "end_date": "2026-03-31"},
            CREDS,
        )

        assert len(result["transactions"]) == 1
        txn = result["transactions"][0]
        assert txn["transaction_id"] == "txn_1"
        assert txn["amount"] == -50.00
        assert txn["merchant_name"] == "Starbucks"
        assert result["total_transactions"] == 1

    def test_pagination_params(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "transactions": [],
                        "total_transactions": 0,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        adapter.execute(
            "plaid.get_transactions",
            {
                "start_date": "2026-03-01",
                "end_date": "2026-03-31",
                "count": 50,
                "offset": 100,
            },
            CREDS,
        )

        call_body = _last_call_kwargs(session)["json"]
        assert call_body["options"]["count"] == 50
        assert call_body["options"]["offset"] == 100


class TestErrorHandling:
    def test_invalid_access_token(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={
                        "error_code": "INVALID_ACCESS_TOKEN",
                        "error_message": "the access token is invalid",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("plaid.get_accounts", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_item_login_required(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={
                        "error_code": "ITEM_LOGIN_REQUIRED",
                        "error_message": "the login details have changed",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("plaid.get_accounts", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_generic_bad_request(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={
                        "error_code": "INVALID_REQUEST",
                        "error_message": "missing required field",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("plaid.get_accounts", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_invalid_api_keys_on_client_level_call(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={
                        "error_code": "INVALID_API_KEYS",
                        "error_message": "invalid client_id or secret provided",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("plaid.list_institutions", {"country_codes": ["US"]}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_product_not_ready_is_retryable(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={
                        "error_code": "PRODUCT_NOT_READY",
                        "error_message": "the requested product is not yet ready",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "plaid.asset_report_get", {"asset_report_token": "assets-1"}, CREDS
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_rate_limited(self):
        session = fake_session([FakeResponse(429, json_body={})])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("plaid.get_accounts", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_server_error(self):
        session = fake_session([FakeResponse(500, json_body={})])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("plaid.get_accounts", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_unknown_capability(self):
        adapter = PlaidAdapter(base_url="https://sandbox.plaid.com")
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("plaid.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEnvironmentRouting:
    def test_sandbox_environment_routes_to_sandbox_host(self):
        assert _base_url_for({"environment": "sandbox"}) == "https://sandbox.plaid.com"

    def test_development_environment_routes_to_development_host(self):
        assert (
            _base_url_for({"environment": "development"})
            == "https://development.plaid.com"
        )

    def test_production_environment_routes_to_production_host(self):
        assert (
            _base_url_for({"environment": "production"})
            == "https://production.plaid.com"
        )

    def test_missing_environment_defaults_to_production(self):
        assert _base_url_for({}) == "https://production.plaid.com"

    def test_uppercase_environment_normalised(self):
        assert _base_url_for({"environment": "Sandbox"}) == "https://sandbox.plaid.com"

    def test_unknown_environment_defaults_to_production(self):
        assert _base_url_for({"environment": "bogus"}) == "https://production.plaid.com"

    def test_adapter_uses_environment_from_credentials_at_request_time(self):
        """The actual fix: with no fixed base_url, every _do_request consults
        credentials['environment'] and picks the matching host."""
        adapter = PlaidAdapter()
        sandbox_creds = {**CREDS, "environment": "sandbox"}
        client = adapter._http_factory(sandbox_creds)
        assert client.base_url == "https://sandbox.plaid.com"

        prod_creds = {**CREDS, "environment": "production"}
        client = adapter._http_factory(prod_creds)
        assert client.base_url == "https://production.plaid.com"


class TestItem:
    def test_get_item(self):
        session = fake_session(
            [FakeResponse(200, json_body={"item": {"item_id": "i1"}, "status": {}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("plaid.get_item", {}, CREDS)
        assert result["item"]["item_id"] == "i1"

    def test_remove_item(self):
        session = fake_session(
            [FakeResponse(200, json_body={"removed": True, "request_id": "r1"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("plaid.remove_item", {}, CREDS)
        assert result["removed"] is True


class TestInstitutions:
    def test_get_by_id(self):
        session = fake_session(
            [FakeResponse(200, json_body={"institution": {"institution_id": "ins_1"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "plaid.get_institution_by_id",
            {"institution_id": "ins_1", "country_codes": ["US"]},
            CREDS,
        )
        assert result["institution"]["institution_id"] == "ins_1"

    def test_get_by_id_missing(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "plaid.get_institution_by_id", {"institution_id": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_search(self):
        session = fake_session(
            [FakeResponse(200, json_body={"institutions": [{"name": "Chase"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "plaid.search_institutions",
            {"query": "chase", "country_codes": ["US"]},
            CREDS,
        )
        assert result["institutions"][0]["name"] == "Chase"


class TestTransfer:
    def test_authorization_create(self):
        session = fake_session(
            [FakeResponse(200, json_body={"authorization": {"id": "a1"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "plaid.transfer_authorization_create",
            {"account_id": "acc1", "type": "credit", "amount": "10.00"},
            CREDS,
        )
        assert result["authorization"]["id"] == "a1"

    def test_create(self):
        session = fake_session(
            [FakeResponse(200, json_body={"transfer": {"id": "t1"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "plaid.transfer_create",
            {
                "account_id": "acc1",
                "authorization_id": "a1",
                "amount": "10.00",
            },
            CREDS,
        )
        assert result["transfer"]["id"] == "t1"

    def test_cancel(self):
        session = fake_session([FakeResponse(200, json_body={"request_id": "x"})])
        adapter = _adapter_with(session)
        adapter.execute("plaid.transfer_cancel", {"transfer_id": "t1"}, CREDS)

    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"transfers": [{"id": "t1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("plaid.transfer_list", {}, CREDS)
        assert result["transfers"][0]["id"] == "t1"


class TestPaymentInitiation:
    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"payment_id": "p1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "plaid.payment_initiation_create",
            {
                "recipient_id": "r1",
                "reference": "ref",
                "amount": {"value": 10.0, "currency": "GBP"},
            },
            CREDS,
        )
        assert result["payment_id"] == "p1"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"payment_id": "p1"})])
        adapter = _adapter_with(session)
        adapter.execute("plaid.payment_initiation_get", {"payment_id": "p1"}, CREDS)

    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"payments": [{"payment_id": "p1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("plaid.payment_initiation_list", {}, CREDS)
        assert result["payments"][0]["payment_id"] == "p1"


class TestSignal:
    def test_evaluate(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"scores": {"customer_initiated_return_risk": {}}}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "plaid.signal_evaluate",
            {
                "account_id": "acc1",
                "client_transaction_id": "tx1",
                "amount": 50.0,
            },
            CREDS,
        )
        assert "scores" in result


class TestSync:
    def test_sync_transactions(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "added": [],
                        "modified": [],
                        "removed": [],
                        "next_cursor": "c1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("plaid.sync_transactions", {"cursor": "c0"}, CREDS)
        assert result["next_cursor"] == "c1"


# ---- product coverage ------------------------------------------------------

ITEM = True
APP = False
USER = {"legal_name": "Ada Lovelace"}
PI_AMOUNT = {"currency": "GBP", "value": 10.0}

# (capability, params, path, item_scoped, body_subset, response, result_subset)
CASES = [
    (
        "plaid.list_institutions",
        {"country_codes": ["US"], "oauth": True},
        "/institutions/get",
        APP,
        {
            "country_codes": ["US"],
            "count": 100,
            "offset": 0,
            "options": {"oauth": True},
        },
        {"institutions": [{"institution_id": "ins_1"}], "total": 1},
        {"institutions": [{"institution_id": "ins_1"}], "total": 1},
    ),
    (
        "plaid.update_item_webhook",
        {"webhook": "https://example.com/hook"},
        "/item/webhook/update",
        ITEM,
        {"webhook": "https://example.com/hook"},
        {"item": {"webhook": "https://example.com/hook"}, "request_id": "r"},
        {"item": {"webhook": "https://example.com/hook"}},
    ),
    (
        "plaid.terminate_item_products",
        {"reason_code": "USER_OFFBOARDING"},
        "/item/products/terminate",
        ITEM,
        {"reason_code": "USER_OFFBOARDING"},
        {"request_id": "r1"},
        {"terminated": True, "request_id": "r1"},
    ),
    (
        "plaid.get_application",
        {"application_id": "app_1"},
        "/application/get",
        APP,
        {"application_id": "app_1"},
        {"application": {"name": "Acme"}},
        {"application": {"name": "Acme"}},
    ),
    (
        "plaid.list_item_applications",
        {},
        "/item/application/list",
        ITEM,
        {},
        {"applications": [{"application_id": "a1"}]},
        {"applications": [{"application_id": "a1"}], "disconnected_applications": []},
    ),
    (
        "plaid.list_item_activity",
        {"count": 10},
        "/item/activity/list",
        ITEM,
        {"count": 10},
        {"activities": [], "cursor": "c2"},
        {"activities": [], "cursor": "c2"},
    ),
    (
        "plaid.get_consent_events",
        {},
        "/consent/events/get",
        ITEM,
        {},
        {"consent_events": [{"event_type": "CONSENT_GRANTED"}]},
        {"consent_events": [{"event_type": "CONSENT_GRANTED"}]},
    ),
    (
        "plaid.get_webhook_verification_key",
        {"key_id": "kid1"},
        "/webhook_verification_key/get",
        APP,
        {"key_id": "kid1"},
        {"key": {"kid": "kid1", "alg": "ES256"}},
        {"key": {"kid": "kid1", "alg": "ES256"}},
    ),
    (
        "plaid.list_webhook_events",
        {"webhook_types": ["ITEM"]},
        "/beta/webhook_events/list",
        APP,
        {"webhook_types": ["ITEM"]},
        {"webhook_events": [], "has_more": False, "next_cursor": None},
        {"webhook_events": [], "has_more": False},
    ),
    (
        "plaid.get_link_token",
        {"link_token": "link-sandbox-1"},
        "/link/token/get",
        APP,
        {"link_token": "link-sandbox-1"},
        {"link_token": "link-sandbox-1", "link_sessions": [], "expiration": "x"},
        {"link_sessions": [], "expiration": "x"},
    ),
    (
        "plaid.sandbox_create_public_token",
        {"institution_id": "ins_109508", "initial_products": ["transactions"]},
        "/sandbox/public_token/create",
        APP,
        {"institution_id": "ins_109508", "initial_products": ["transactions"]},
        {"public_token": "public-sandbox-1"},
        {"public_token": "public-sandbox-1"},
    ),
    (
        "plaid.sandbox_reset_login",
        {},
        "/sandbox/item/reset_login",
        ITEM,
        {},
        {"reset_login": True},
        {"reset_login": True},
    ),
    (
        "plaid.sandbox_fire_webhook",
        {"webhook_code": "DEFAULT_UPDATE", "webhook_type": "TRANSACTIONS"},
        "/sandbox/item/fire_webhook",
        ITEM,
        {"webhook_code": "DEFAULT_UPDATE", "webhook_type": "TRANSACTIONS"},
        {"webhook_fired": True},
        {"webhook_fired": True},
    ),
    (
        "plaid.sandbox_set_verification_status",
        {"account_id": "acc1", "verification_status": "automatically_verified"},
        "/sandbox/item/set_verification_status",
        ITEM,
        {"account_id": "acc1", "verification_status": "automatically_verified"},
        {"request_id": "r"},
        {"updated": True},
    ),
    (
        "plaid.get_transactions_recurring",
        {"account_ids": ["acc1"]},
        "/transactions/recurring/get",
        ITEM,
        {"account_ids": ["acc1"]},
        {"inflow_streams": [{"stream_id": "s1"}], "outflow_streams": []},
        {"inflow_streams": [{"stream_id": "s1"}], "outflow_streams": []},
    ),
    (
        "plaid.refresh_transactions",
        {},
        "/transactions/refresh",
        ITEM,
        {},
        {"request_id": "r"},
        {"refreshing": True},
    ),
    (
        "plaid.enrich_transactions",
        {"account_type": "depository", "transactions": [{"id": "t1"}]},
        "/transactions/enrich",
        APP,
        {"account_type": "depository", "transactions": [{"id": "t1"}]},
        {"enriched_transactions": [{"id": "t1", "enrichments": {}}]},
        {"enriched_transactions": [{"id": "t1", "enrichments": {}}]},
    ),
    (
        "plaid.sandbox_create_transactions",
        {"transactions": [{"amount": 1}]},
        "/sandbox/transactions/create",
        ITEM,
        {"transactions": [{"amount": 1}]},
        {"request_id": "r"},
        {"created": True},
    ),
    (
        "plaid.get_auth",
        {"account_ids": ["acc1"]},
        "/auth/get",
        ITEM,
        {"options": {"account_ids": ["acc1"]}},
        {"accounts": [], "numbers": {"ach": [{"routing": "011401533"}]}, "item": {}},
        {"numbers": {"ach": [{"routing": "011401533"}]}},
    ),
    (
        "plaid.verify_auth_numbers",
        {"numbers": {"ach": {"account": "1", "routing": "2"}}},
        "/auth/verify",
        APP,
        {"numbers": {"ach": {"account": "1", "routing": "2"}}},
        {"verification_status": "pass"},
        {"verification_status": "pass"},
    ),
    (
        "plaid.get_identity",
        {},
        "/identity/get",
        ITEM,
        {},
        {"accounts": [{"owners": [{"names": ["Ada"]}]}], "item": {}},
        {"accounts": [{"owners": [{"names": ["Ada"]}]}]},
    ),
    (
        "plaid.match_identity",
        {"user": USER, "account_ids": ["acc1"]},
        "/identity/match",
        ITEM,
        {"user": USER, "options": {"account_ids": ["acc1"]}},
        {"accounts": [{"legal_name": {"score": 90}}]},
        {"accounts": [{"legal_name": {"score": 90}}]},
    ),
    (
        "plaid.refresh_identity",
        {},
        "/identity/refresh",
        ITEM,
        {},
        {"request_id": "r"},
        {"refreshing": True},
    ),
    (
        "plaid.get_identity_document_uploads",
        {},
        "/identity/documents/uploads/get",
        ITEM,
        {},
        {"accounts": [{"documents": []}]},
        {"accounts": [{"documents": []}]},
    ),
    (
        "plaid.list_identity_match_attempts",
        {"start_time": "2026-01-01T00:00:00Z", "end_time": "2026-01-02T00:00:00Z"},
        "/identity/match/list",
        APP,
        {"start_time": "2026-01-01T00:00:00Z", "end_time": "2026-01-02T00:00:00Z"},
        {"identity_match_attempts": [], "has_more": False},
        {"identity_match_attempts": [], "has_more": False},
    ),
    (
        "plaid.get_investment_holdings",
        {"account_ids": ["acc1"]},
        "/investments/holdings/get",
        ITEM,
        {"options": {"account_ids": ["acc1"]}},
        {"holdings": [{"security_id": "s1"}], "securities": [], "accounts": []},
        {"holdings": [{"security_id": "s1"}], "securities": []},
    ),
    (
        "plaid.get_investment_transactions",
        {"start_date": "2026-01-01", "end_date": "2026-02-01", "count": 50},
        "/investments/transactions/get",
        ITEM,
        {
            "start_date": "2026-01-01",
            "end_date": "2026-02-01",
            "options": {"count": 50},
        },
        {
            "investment_transactions": [{"id": "it1"}],
            "total_investment_transactions": 1,
        },
        {
            "investment_transactions": [{"id": "it1"}],
            "total_investment_transactions": 1,
        },
    ),
    (
        "plaid.refresh_investments",
        {},
        "/investments/refresh",
        ITEM,
        {},
        {"request_id": "r"},
        {"refreshing": True},
    ),
    (
        "plaid.get_investments_auth",
        {},
        "/investments/auth/get",
        ITEM,
        {},
        {"numbers": {"acats": []}, "owners": []},
        {"numbers": {"acats": []}, "owners": []},
    ),
    (
        "plaid.get_liabilities",
        {},
        "/liabilities/get",
        ITEM,
        {},
        {"liabilities": {"credit": [{"account_id": "c1"}]}, "accounts": []},
        {"liabilities": {"credit": [{"account_id": "c1"}]}},
    ),
    (
        "plaid.list_statements",
        {},
        "/statements/list",
        ITEM,
        {},
        {"accounts": [{"statements": [{"statement_id": "st1"}]}], "item_id": "i1"},
        {"accounts": [{"statements": [{"statement_id": "st1"}]}], "item_id": "i1"},
    ),
    (
        "plaid.refresh_statements",
        {"start_date": "2025-01-01", "end_date": "2025-12-31"},
        "/statements/refresh",
        ITEM,
        {"start_date": "2025-01-01", "end_date": "2025-12-31"},
        {"request_id": "r"},
        {"refreshing": True},
    ),
    (
        "plaid.signal_decision_report",
        {"client_transaction_id": "tx1", "initiated": False},
        "/signal/decision/report",
        APP,
        {"client_transaction_id": "tx1", "initiated": False},
        {"request_id": "r"},
        {"reported": True},
    ),
    (
        "plaid.signal_return_report",
        {"client_transaction_id": "tx1", "return_code": "R01"},
        "/signal/return/report",
        APP,
        {"client_transaction_id": "tx1", "return_code": "R01"},
        {"request_id": "r"},
        {"reported": True},
    ),
    (
        "plaid.signal_prepare",
        {},
        "/signal/prepare",
        ITEM,
        {},
        {"request_id": "r"},
        {"prepared": True},
    ),
    (
        "plaid.signal_schedule",
        {"account_id": "acc1", "client_transaction_id": "tx1", "amount": 10.5},
        "/signal/schedule",
        ITEM,
        {"account_id": "acc1", "client_transaction_id": "tx1", "amount": 10.5},
        {"optimal_date": "2026-11-02", "recommendations": []},
        {"optimal_date": "2026-11-02", "recommendations": []},
    ),
    (
        "plaid.transfer_get",
        {"transfer_id": "t1"},
        "/transfer/get",
        APP,
        {"transfer_id": "t1"},
        {"transfer": {"id": "t1"}},
        {"transfer": {"id": "t1"}},
    ),
    (
        "plaid.transfer_authorization_cancel",
        {"authorization_id": "a1"},
        "/transfer/authorization/cancel",
        APP,
        {"authorization_id": "a1"},
        {"request_id": "r"},
        {"cancelled": True},
    ),
    (
        "plaid.transfer_event_list",
        {"transfer_id": "t1", "event_types": ["posted"], "count": 25},
        "/transfer/event/list",
        APP,
        {"transfer_id": "t1", "event_types": ["posted"], "count": 25},
        {"transfer_events": [{"event_id": 1}], "has_more": False},
        {"transfer_events": [{"event_id": 1}], "has_more": False},
    ),
    (
        "plaid.transfer_event_sync",
        {"after_id": 0},
        "/transfer/event/sync",
        APP,
        {"after_id": 0},
        {"transfer_events": [{"event_id": 2}], "has_more": True},
        {"transfer_events": [{"event_id": 2}], "has_more": True},
    ),
    (
        "plaid.transfer_sweep_get",
        {"sweep_id": "sw1"},
        "/transfer/sweep/get",
        APP,
        {"sweep_id": "sw1"},
        {"sweep": {"id": "sw1"}},
        {"sweep": {"id": "sw1"}},
    ),
    (
        "plaid.transfer_sweep_list",
        {"status": "settled"},
        "/transfer/sweep/list",
        APP,
        {"status": "settled"},
        {"sweeps": [{"id": "sw1"}]},
        {"sweeps": [{"id": "sw1"}]},
    ),
    (
        "plaid.transfer_capabilities_get",
        {"account_id": "acc1"},
        "/transfer/capabilities/get",
        ITEM,
        {"account_id": "acc1"},
        {"institution_supported_networks": {"rtp": {"credit": True}}},
        {"institution_supported_networks": {"rtp": {"credit": True}}},
    ),
    (
        "plaid.transfer_configuration_get",
        {},
        "/transfer/configuration/get",
        APP,
        {},
        {"max_single_transfer_amount": "1000.00", "request_id": "r"},
        {"max_single_transfer_amount": "1000.00"},
    ),
    (
        "plaid.transfer_metrics_get",
        {},
        "/transfer/metrics/get",
        APP,
        {},
        {"daily_debit_transfer_volume": "5.00", "request_id": "r"},
        {"daily_debit_transfer_volume": "5.00"},
    ),
    (
        "plaid.transfer_ledger_get",
        {"ledger_id": "l1"},
        "/transfer/ledger/get",
        APP,
        {"ledger_id": "l1"},
        {"ledger_id": "l1", "balance": {"available": "10.00"}},
        {"ledger_id": "l1", "balance": {"available": "10.00"}},
    ),
    (
        "plaid.transfer_ledger_event_list",
        {"source_type": "SWEEP"},
        "/transfer/ledger/event/list",
        APP,
        {"source_type": "SWEEP"},
        {"ledger_events": [{"ledger_event_id": "e1"}], "has_more": False},
        {"ledger_events": [{"ledger_event_id": "e1"}], "has_more": False},
    ),
    (
        "plaid.transfer_ledger_deposit",
        {"amount": "10.00", "network": "ach", "idempotency_key": "k1"},
        "/transfer/ledger/deposit",
        APP,
        {"amount": "10.00", "network": "ach", "idempotency_key": "k1"},
        {"sweep": {"id": "sw1"}},
        {"sweep": {"id": "sw1"}},
    ),
    (
        "plaid.transfer_ledger_withdraw",
        {"amount": "10.00", "network": "rtp", "idempotency_key": "k1"},
        "/transfer/ledger/withdraw",
        APP,
        {"amount": "10.00", "network": "rtp", "idempotency_key": "k1"},
        {"sweep": {"id": "sw2"}},
        {"sweep": {"id": "sw2"}},
    ),
    (
        "plaid.transfer_ledger_distribute",
        {
            "from_ledger_id": "l1",
            "to_ledger_id": "l2",
            "amount": "5.00",
            "idempotency_key": "k1",
        },
        "/transfer/ledger/distribute",
        APP,
        {"from_ledger_id": "l1", "to_ledger_id": "l2", "idempotency_key": "k1"},
        {"request_id": "r"},
        {"distributed": True},
    ),
    (
        "plaid.transfer_recurring_create",
        {
            "account_id": "acc1",
            "type": "debit",
            "network": "ach",
            "ach_class": "ppd",
            "amount": "12.00",
            "description": "rent",
            "schedule": {"interval_unit": "month", "interval_count": 1},
            "user": USER,
            "idempotency_key": "k1",
        },
        "/transfer/recurring/create",
        ITEM,
        {
            "account_id": "acc1",
            "schedule": {"interval_unit": "month", "interval_count": 1},
        },
        {
            "recurring_transfer": {"recurring_transfer_id": "rt1"},
            "decision": "approved",
        },
        {
            "recurring_transfer": {"recurring_transfer_id": "rt1"},
            "decision": "approved",
        },
    ),
    (
        "plaid.transfer_recurring_get",
        {"recurring_transfer_id": "rt1"},
        "/transfer/recurring/get",
        APP,
        {"recurring_transfer_id": "rt1"},
        {"recurring_transfer": {"recurring_transfer_id": "rt1"}},
        {"recurring_transfer": {"recurring_transfer_id": "rt1"}},
    ),
    (
        "plaid.transfer_recurring_list",
        {"count": 10},
        "/transfer/recurring/list",
        APP,
        {"count": 10},
        {"recurring_transfers": [{"recurring_transfer_id": "rt1"}]},
        {"recurring_transfers": [{"recurring_transfer_id": "rt1"}]},
    ),
    (
        "plaid.transfer_recurring_cancel",
        {"recurring_transfer_id": "rt1"},
        "/transfer/recurring/cancel",
        APP,
        {"recurring_transfer_id": "rt1"},
        {"request_id": "r"},
        {"cancelled": True},
    ),
    (
        "plaid.transfer_refund_create",
        {"transfer_id": "t1", "amount": "1.00", "idempotency_key": "k1"},
        "/transfer/refund/create",
        APP,
        {"transfer_id": "t1", "amount": "1.00", "idempotency_key": "k1"},
        {"refund": {"id": "rf1"}},
        {"refund": {"id": "rf1"}},
    ),
    (
        "plaid.transfer_refund_get",
        {"refund_id": "rf1"},
        "/transfer/refund/get",
        APP,
        {"refund_id": "rf1"},
        {"refund": {"id": "rf1"}},
        {"refund": {"id": "rf1"}},
    ),
    (
        "plaid.transfer_refund_cancel",
        {"refund_id": "rf1"},
        "/transfer/refund/cancel",
        APP,
        {"refund_id": "rf1"},
        {"request_id": "r"},
        {"cancelled": True},
    ),
    (
        "plaid.transfer_intent_create",
        {"mode": "PAYMENT", "amount": "5.00", "description": "bill", "user": USER},
        "/transfer/intent/create",
        APP,
        {"mode": "PAYMENT", "amount": "5.00", "description": "bill", "user": USER},
        {"transfer_intent": {"id": "ti1"}},
        {"transfer_intent": {"id": "ti1"}},
    ),
    (
        "plaid.transfer_intent_get",
        {"transfer_intent_id": "ti1"},
        "/transfer/intent/get",
        APP,
        {"transfer_intent_id": "ti1"},
        {"transfer_intent": {"id": "ti1", "status": "SUCCEEDED"}},
        {"transfer_intent": {"id": "ti1", "status": "SUCCEEDED"}},
    ),
    (
        "plaid.transfer_repayment_list",
        {"count": 5},
        "/transfer/repayment/list",
        APP,
        {"count": 5},
        {"repayments": [{"repayment_id": "rp1"}]},
        {"repayments": [{"repayment_id": "rp1"}]},
    ),
    (
        "plaid.transfer_repayment_return_list",
        {"repayment_id": "rp1"},
        "/transfer/repayment/return/list",
        APP,
        {"repayment_id": "rp1"},
        {"repayment_returns": [{"transfer_id": "t1"}]},
        {"repayment_returns": [{"transfer_id": "t1"}]},
    ),
    (
        "plaid.sandbox_transfer_simulate",
        {"transfer_id": "t1", "event_type": "posted"},
        "/sandbox/transfer/simulate",
        APP,
        {"transfer_id": "t1", "event_type": "posted"},
        {"request_id": "r"},
        {"simulated": True},
    ),
    (
        "plaid.sandbox_transfer_sweep_simulate",
        {"test_clock_id": "tc1"},
        "/sandbox/transfer/sweep/simulate",
        APP,
        {"test_clock_id": "tc1"},
        {"sweep": {"id": "sw1"}},
        {"sweep": {"id": "sw1"}},
    ),
    (
        "plaid.sandbox_transfer_refund_simulate",
        {"refund_id": "rf1", "event_type": "refund.posted"},
        "/sandbox/transfer/refund/simulate",
        APP,
        {"refund_id": "rf1", "event_type": "refund.posted"},
        {"request_id": "r"},
        {"simulated": True},
    ),
    (
        "plaid.sandbox_transfer_fire_webhook",
        {"webhook": "https://example.com/hook"},
        "/sandbox/transfer/fire_webhook",
        APP,
        {"webhook": "https://example.com/hook"},
        {"request_id": "r"},
        {"fired": True},
    ),
    (
        "plaid.sandbox_transfer_ledger_simulate_available",
        {"ledger_id": "l1"},
        "/sandbox/transfer/ledger/simulate_available",
        APP,
        {"ledger_id": "l1"},
        {"request_id": "r"},
        {"simulated": True},
    ),
    (
        "plaid.sandbox_transfer_ledger_deposit_simulate",
        {"sweep_id": "sw1", "event_type": "sweep.posted"},
        "/sandbox/transfer/ledger/deposit/simulate",
        APP,
        {"sweep_id": "sw1", "event_type": "sweep.posted"},
        {"request_id": "r"},
        {"simulated": True},
    ),
    (
        "plaid.sandbox_transfer_ledger_withdraw_simulate",
        {"sweep_id": "sw1", "event_type": "sweep.failed"},
        "/sandbox/transfer/ledger/withdraw/simulate",
        APP,
        {"sweep_id": "sw1", "event_type": "sweep.failed"},
        {"request_id": "r"},
        {"simulated": True},
    ),
    (
        "plaid.sandbox_transfer_test_clock_create",
        {"virtual_time": "2026-01-01T00:00:00Z"},
        "/sandbox/transfer/test_clock/create",
        APP,
        {"virtual_time": "2026-01-01T00:00:00Z"},
        {"test_clock": {"test_clock_id": "tc1"}},
        {"test_clock": {"test_clock_id": "tc1"}},
    ),
    (
        "plaid.sandbox_transfer_test_clock_advance",
        {"test_clock_id": "tc1", "new_virtual_time": "2026-02-01T00:00:00Z"},
        "/sandbox/transfer/test_clock/advance",
        APP,
        {"test_clock_id": "tc1", "new_virtual_time": "2026-02-01T00:00:00Z"},
        {"request_id": "r"},
        {"advanced": True},
    ),
    (
        "plaid.sandbox_transfer_test_clock_get",
        {"test_clock_id": "tc1"},
        "/sandbox/transfer/test_clock/get",
        APP,
        {"test_clock_id": "tc1"},
        {"test_clock": {"test_clock_id": "tc1"}},
        {"test_clock": {"test_clock_id": "tc1"}},
    ),
    (
        "plaid.sandbox_transfer_test_clock_list",
        {"count": 5},
        "/sandbox/transfer/test_clock/list",
        APP,
        {"count": 5},
        {"test_clocks": [{"test_clock_id": "tc1"}]},
        {"test_clocks": [{"test_clock_id": "tc1"}]},
    ),
    (
        "plaid.payment_initiation_recipient_create",
        {"name": "Acme", "iban": "GB33BUKB20201555555555"},
        "/payment_initiation/recipient/create",
        APP,
        {"name": "Acme", "iban": "GB33BUKB20201555555555"},
        {"recipient_id": "rcp1", "request_id": "r"},
        {"recipient_id": "rcp1"},
    ),
    (
        "plaid.payment_initiation_recipient_get",
        {"recipient_id": "rcp1"},
        "/payment_initiation/recipient/get",
        APP,
        {"recipient_id": "rcp1"},
        {"recipient_id": "rcp1", "name": "Acme", "request_id": "r"},
        {"recipient_id": "rcp1", "name": "Acme"},
    ),
    (
        "plaid.payment_initiation_recipient_list",
        {"count": 10},
        "/payment_initiation/recipient/list",
        APP,
        {"count": 10},
        {"recipients": [{"recipient_id": "rcp1"}], "next_cursor": "n1"},
        {"recipients": [{"recipient_id": "rcp1"}], "next_cursor": "n1"},
    ),
    (
        "plaid.payment_initiation_reverse",
        {"payment_id": "p1", "reference": "refund01", "idempotency_key": "k1"},
        "/payment_initiation/payment/reverse",
        APP,
        {"payment_id": "p1", "reference": "refund01", "idempotency_key": "k1"},
        {"refund_id": "wr1", "status": "INITIATED"},
        {"refund_id": "wr1", "status": "INITIATED"},
    ),
    (
        "plaid.payment_initiation_consent_create",
        {
            "recipient_id": "rcp1",
            "reference": "sweep",
            "constraints": {"max_payment_amount": PI_AMOUNT},
            "type": "SWEEPING",
        },
        "/payment_initiation/consent/create",
        APP,
        {"recipient_id": "rcp1", "type": "SWEEPING"},
        {"consent_id": "c1", "status": "UNAUTHORISED"},
        {"consent_id": "c1", "status": "UNAUTHORISED"},
    ),
    (
        "plaid.payment_initiation_consent_get",
        {"consent_id": "c1"},
        "/payment_initiation/consent/get",
        APP,
        {"consent_id": "c1"},
        {"consent_id": "c1", "status": "AUTHORISED", "request_id": "r"},
        {"consent_id": "c1", "status": "AUTHORISED"},
    ),
    (
        "plaid.payment_initiation_consent_revoke",
        {"consent_id": "c1"},
        "/payment_initiation/consent/revoke",
        APP,
        {"consent_id": "c1"},
        {"request_id": "r"},
        {"revoked": True},
    ),
    (
        "plaid.payment_initiation_consent_execute",
        {"consent_id": "c1", "amount": PI_AMOUNT, "idempotency_key": "k1"},
        "/payment_initiation/consent/payment/execute",
        APP,
        {"consent_id": "c1", "amount": PI_AMOUNT, "idempotency_key": "k1"},
        {"payment_id": "p2", "status": "PAYMENT_STATUS_INITIATED"},
        {"payment_id": "p2", "status": "PAYMENT_STATUS_INITIATED"},
    ),
    (
        "plaid.sandbox_payment_simulate",
        {
            "payment_id": "p1",
            "status": "PAYMENT_STATUS_EXECUTED",
            "webhook": "https://example.com/hook",
        },
        "/sandbox/payment/simulate",
        APP,
        {"payment_id": "p1", "status": "PAYMENT_STATUS_EXECUTED"},
        {
            "old_status": "PAYMENT_STATUS_INITIATED",
            "new_status": "PAYMENT_STATUS_EXECUTED",
        },
        {"new_status": "PAYMENT_STATUS_EXECUTED"},
    ),
    (
        "plaid.wallet_create",
        {"iso_currency_code": "GBP"},
        "/wallet/create",
        APP,
        {"iso_currency_code": "GBP"},
        {"wallet_id": "w1", "status": "ACTIVE", "request_id": "r"},
        {"wallet_id": "w1", "status": "ACTIVE"},
    ),
    (
        "plaid.wallet_get",
        {"wallet_id": "w1"},
        "/wallet/get",
        APP,
        {"wallet_id": "w1"},
        {"wallet_id": "w1", "balance": {"current": 100}, "request_id": "r"},
        {"wallet_id": "w1", "balance": {"current": 100}},
    ),
    (
        "plaid.wallet_list",
        {"iso_currency_code": "EUR"},
        "/wallet/list",
        APP,
        {"iso_currency_code": "EUR"},
        {"wallets": [{"wallet_id": "w1"}], "next_cursor": None},
        {"wallets": [{"wallet_id": "w1"}]},
    ),
    (
        "plaid.wallet_transaction_execute",
        {
            "wallet_id": "w1",
            "counterparty": {"name": "Ada"},
            "amount": {"iso_currency_code": "GBP", "value": 5},
            "reference": "payout01",
            "idempotency_key": "k1",
        },
        "/wallet/transaction/execute",
        APP,
        {"wallet_id": "w1", "reference": "payout01", "idempotency_key": "k1"},
        {"transaction_id": "wt1", "status": "INITIATED"},
        {"transaction_id": "wt1", "status": "INITIATED"},
    ),
    (
        "plaid.wallet_transaction_get",
        {"transaction_id": "wt1"},
        "/wallet/transaction/get",
        APP,
        {"transaction_id": "wt1"},
        {"transaction_id": "wt1", "status": "EXECUTED", "request_id": "r"},
        {"transaction_id": "wt1", "status": "EXECUTED"},
    ),
    (
        "plaid.wallet_transaction_list",
        {"wallet_id": "w1", "start_time": "2026-01-01T00:00:00Z"},
        "/wallet/transaction/list",
        APP,
        {"wallet_id": "w1", "options": {"start_time": "2026-01-01T00:00:00Z"}},
        {"transactions": [{"transaction_id": "wt1"}], "next_cursor": "n"},
        {"transactions": [{"transaction_id": "wt1"}], "next_cursor": "n"},
    ),
]

HOOK = "https://example.com/hook"
U1 = {"user_id": "usr_1"}
SCREEN = {"id": "scr_1", "status": "cleared", "request_id": "r"}


def _screening_cases(kind: str, id_key: str, program_key: str) -> list:
    base = f"/watchlist_screening/{kind}"
    cap = f"plaid.watchlist_screening_{kind}"
    terms = {program_key: "prg_1", "legal_name": "Ada Lovelace"}
    return [
        (
            f"{cap}_create",
            {"search_terms": terms, "client_user_id": "cu1"},
            f"{base}/create",
            APP,
            {"search_terms": terms, "client_user_id": "cu1"},
            SCREEN,
            {"id": "scr_1", "status": "cleared"},
        ),
        (
            f"{cap}_get",
            {id_key: "scr_1"},
            f"{base}/get",
            APP,
            {id_key: "scr_1"},
            SCREEN,
            {"id": "scr_1"},
        ),
        (
            f"{cap}_update",
            {id_key: "scr_1", "status": "cleared", "reset_fields": ["assignee"]},
            f"{base}/update",
            APP,
            {id_key: "scr_1", "status": "cleared", "reset_fields": ["assignee"]},
            SCREEN,
            {"status": "cleared"},
        ),
        (
            f"{cap}_list",
            {program_key: "prg_1", "status": "pending_review", "cursor": "c1"},
            f"{base}/list",
            APP,
            {program_key: "prg_1", "status": "pending_review", "cursor": "c1"},
            {"watchlist_screenings": [{"id": "scr_1"}], "next_cursor": "c2"},
            {"next_cursor": "c2"},
        ),
        (
            f"{cap}_history_list",
            {id_key: "scr_1", "cursor": "c1"},
            f"{base}/history/list",
            APP,
            {id_key: "scr_1", "cursor": "c1"},
            {"next_cursor": None, "request_id": "r"},
            {"next_cursor": None},
        ),
        (
            f"{cap}_hit_list",
            {id_key: "scr_1"},
            f"{base}/hit/list",
            APP,
            {id_key: "scr_1"},
            {"next_cursor": "c2", "request_id": "r"},
            {"next_cursor": "c2"},
        ),
        (
            f"{cap}_review_create",
            {id_key: "scr_1", "confirmed_hits": ["h1"], "comment": "match"},
            f"{base}/review/create",
            APP,
            {
                id_key: "scr_1",
                "confirmed_hits": ["h1"],
                "dismissed_hits": [],
                "comment": "match",
            },
            {"id": "rev_1", "confirmed_hits": ["h1"], "request_id": "r"},
            {"id": "rev_1", "confirmed_hits": ["h1"]},
        ),
        (
            f"{cap}_review_list",
            {id_key: "scr_1"},
            f"{base}/review/list",
            APP,
            {id_key: "scr_1"},
            {"next_cursor": None, "request_id": "r"},
            {"next_cursor": None},
        ),
        (
            f"{cap}_program_get",
            {program_key: "prg_1"},
            f"{base}/program/get",
            APP,
            {program_key: "prg_1"},
            {"id": "prg_1", "name": "Default", "request_id": "r"},
            {"id": "prg_1", "name": "Default"},
        ),
        (
            f"{cap}_program_list",
            {"cursor": "c1"},
            f"{base}/program/list",
            APP,
            {"cursor": "c1"},
            {"next_cursor": None, "request_id": "r"},
            {"next_cursor": None},
        ),
    ]


CASES += [
    (
        "plaid.unlink_item_application",
        {"application_id": "app_1"},
        "/item/application/unlink",
        ITEM,
        {"application_id": "app_1"},
        {"request_id": "r1"},
        {"unlinked": True, "request_id": "r1"},
    ),
    (
        "plaid.update_item_application_scopes",
        {
            "application_id": "app_1",
            "scopes": {"new_accounts": False},
            "context": "PORTAL",
        },
        "/item/application/scopes/update",
        ITEM,
        {
            "application_id": "app_1",
            "scopes": {"new_accounts": False},
            "context": "PORTAL",
        },
        {"request_id": "r1"},
        {"updated": True},
    ),
    (
        "plaid.sandbox_seed_item_application",
        {"application_id": "app_1"},
        "/sandbox/item/application/seed",
        ITEM,
        {"application_id": "app_1"},
        {"item_id": "item_1"},
        {"item_id": "item_1"},
    ),
    (
        "plaid.exchange_link_correlation_id",
        {"link_correlation_id": "lc_1"},
        "/link/oauth/correlation_id/exchange",
        APP,
        {"link_correlation_id": "lc_1"},
        {"link_token": "link-sandbox-1", "request_id": "r"},
        {"link_token": "link-sandbox-1"},
    ),
    (
        "plaid.sandbox_select_oauth_accounts",
        {"oauth_state_id": "os_1", "accounts": ["a1"]},
        "/sandbox/oauth/select_accounts",
        APP,
        {"oauth_state_id": "os_1", "accounts": ["a1"]},
        {},
        {"saved": True},
    ),
    (
        "plaid.issues_search",
        {"item_id": "item_1"},
        "/issues/search",
        APP,
        {"item_id": "item_1"},
        {"issues": [{"issue_id": "is_1"}]},
        {"issues": [{"issue_id": "is_1"}]},
    ),
    (
        "plaid.issues_get",
        {"issue_id": "is_1"},
        "/issues/get",
        APP,
        {"issue_id": "is_1"},
        {"issue": {"issue_id": "is_1"}},
        {"issue": {"issue_id": "is_1"}},
    ),
    (
        "plaid.issues_subscribe",
        {"issue_id": "is_1", "webhook": HOOK},
        "/issues/subscribe",
        APP,
        {"issue_id": "is_1", "webhook": HOOK},
        {"request_id": "r1"},
        {"subscribed": True},
    ),
    (
        "plaid.institution_issues_get",
        {"issue_id": "KI-1"},
        "/beta/issues/v1/get",
        APP,
        {"issue_id": "KI-1"},
        {"issue_id": "KI-1", "status": "OPEN", "request_id": "r"},
        {"issue_id": "KI-1", "status": "OPEN"},
    ),
    (
        "plaid.institution_issues_list",
        {"institution_id": "ins_1"},
        "/beta/issues/v1/list",
        APP,
        {"institution_id": "ins_1"},
        {"issues": [{"issue_id": "KI-1"}]},
        {"issues": [{"issue_id": "KI-1"}]},
    ),
    (
        "plaid.institution_issues_match",
        {"identifier_type": "ITEM_ID", "identifier": "item_1"},
        "/beta/issues/v1/match",
        APP,
        {"identifier_type": "ITEM_ID", "identifier": "item_1"},
        {"item_id": "item_1", "issues": []},
        {"item_id": "item_1", "issues": []},
    ),
    (
        "plaid.institution_issues_subscribe",
        {"issue_id": "KI-1", "webhook": HOOK},
        "/beta/issues/v1/subscribe",
        APP,
        {"issue_id": "KI-1", "webhook": HOOK},
        {"request_id": "r1"},
        {"subscribed": True},
    ),
    (
        "plaid.institution_issues_unsubscribe",
        {"issue_id": "KI-1"},
        "/beta/issues/v1/unsubscribe",
        APP,
        {"issue_id": "KI-1"},
        {"request_id": "r1"},
        {"unsubscribed": True},
    ),
    (
        "plaid.get_network_status",
        {"phone_number": "+14155550123", "template_id": "tpl_1"},
        "/network/status/get",
        APP,
        {"user": {"phone_number": "+14155550123"}, "template_id": "tpl_1"},
        {"network_status": "RETURNING_USER", "layer": {"eligible": True}},
        {"network_status": "RETURNING_USER", "layer": {"eligible": True}},
    ),
    (
        "plaid.get_profile_network_status",
        {"phone_number": "+14155550123"},
        "/profile/network_status/get",
        APP,
        {"user": {"phone_number": "+14155550123"}},
        {"network_status": "UNKNOWN"},
        {"network_status": "UNKNOWN"},
    ),
    (
        "plaid.cashflow_report_get",
        {"days_requested": 90, "cursor": "", "account_ids": ["a1"]},
        "/cashflow_report/get",
        ITEM,
        {"days_requested": 90, "cursor": "", "options": {"account_ids": ["a1"]}},
        {"transactions": [{"transaction_id": "t1"}], "has_more": False},
        {"transactions": [{"transaction_id": "t1"}], "has_more": False},
    ),
    (
        "plaid.cashflow_report_transactions_get",
        {"count": 50, "cursor": "c1"},
        "/cashflow_report/transactions/get",
        ITEM,
        {"count": 50, "cursor": "c1"},
        {"next_cursor": "c2", "has_more": True, "request_id": "r"},
        {"next_cursor": "c2", "has_more": True},
    ),
    (
        "plaid.cashflow_report_insights_get",
        {},
        "/cashflow_report/insights/get",
        ITEM,
        {},
        {"account_insights": [], "request_id": "r"},
        {"account_insights": []},
    ),
    (
        "plaid.cashflow_report_refresh",
        {"days_requested": 30},
        "/cashflow_report/refresh",
        ITEM,
        {"days_requested": 30},
        {"request_id": "r1"},
        {"refreshing": True},
    ),
    (
        "plaid.transactions_rules_create",
        {
            "client_user_id": "cu1",
            "pfc_primary_category": "FOOD_AND_DRINK",
            "pfc_detailed_category": "FOOD_AND_DRINK_COFFEE",
            "rule_details": {
                "field": "MERCHANT_NAME",
                "type": "EXACT_MATCH",
                "query": "Blue Bottle",
            },
        },
        "/beta/transactions/rules/v1/create",
        APP,
        {"client_user_id": "cu1", "pfc_primary_category": "FOOD_AND_DRINK"},
        {"rule": {"id": "rule_1"}},
        {"rule": {"id": "rule_1"}},
    ),
    (
        "plaid.transactions_rules_list",
        {"client_user_id": "cu1"},
        "/beta/transactions/rules/v1/list",
        APP,
        {"client_user_id": "cu1"},
        {"rules": [{"id": "rule_1"}]},
        {"rules": [{"id": "rule_1"}]},
    ),
    (
        "plaid.transactions_rules_remove",
        {"client_user_id": "cu1", "rule_id": "rule_1"},
        "/beta/transactions/rules/v1/remove",
        APP,
        {"client_user_id": "cu1", "rule_id": "rule_1"},
        {"request_id": "r1"},
        {"removed": True},
    ),
    (
        "plaid.transactions_user_insights_get",
        {"client_user_id": "cu1"},
        "/beta/transactions/user_insights/v1/get",
        APP,
        {"client_user_id": "cu1"},
        {"category_insights": {"x": 1}, "request_id": "r"},
        {"category_insights": {"x": 1}},
    ),
    (
        "plaid.transfer_return_recover",
        {"transfer_id": "t1", "amount": "10.00", "idempotency_key": "k1"},
        "/transfer/return/recover",
        APP,
        {"transfer_id": "t1", "amount": "10.00", "idempotency_key": "k1"},
        {"request_id": "r1"},
        {"recorded": True},
    ),
    (
        "plaid.asset_report_create",
        {"days_requested": 60, "client_report_id": "loan_1", "webhook": HOOK},
        "/asset_report/create",
        APP,
        {
            "access_tokens": ["access-sandbox-test"],
            "days_requested": 60,
            "options": {"client_report_id": "loan_1", "webhook": HOOK},
        },
        {"asset_report_token": "assets-sandbox-1", "asset_report_id": "ar1"},
        {"asset_report_token": "assets-sandbox-1", "asset_report_id": "ar1"},
    ),
    (
        "plaid.asset_report_get",
        {"asset_report_token": "assets-sandbox-1", "days_to_include": 30},
        "/asset_report/get",
        APP,
        {"asset_report_token": "assets-sandbox-1", "options": {"days_to_include": 30}},
        {"report": {"asset_report_id": "ar1"}, "warnings": []},
        {"report": {"asset_report_id": "ar1"}, "warnings": []},
    ),
    (
        "plaid.asset_report_refresh",
        {"asset_report_token": "assets-sandbox-1", "webhook": HOOK},
        "/asset_report/refresh",
        APP,
        {"asset_report_token": "assets-sandbox-1", "options": {"webhook": HOOK}},
        {"asset_report_token": "assets-sandbox-2", "asset_report_id": "ar2"},
        {"asset_report_token": "assets-sandbox-2"},
    ),
    (
        "plaid.asset_report_filter",
        {"asset_report_token": "assets-sandbox-1", "account_ids_to_exclude": ["a1"]},
        "/asset_report/filter",
        APP,
        {"asset_report_token": "assets-sandbox-1", "account_ids_to_exclude": ["a1"]},
        {"asset_report_token": "assets-sandbox-3", "asset_report_id": "ar3"},
        {"asset_report_id": "ar3"},
    ),
    (
        "plaid.asset_report_remove",
        {"asset_report_token": "assets-sandbox-1"},
        "/asset_report/remove",
        APP,
        {"asset_report_token": "assets-sandbox-1"},
        {"removed": True},
        {"removed": True},
    ),
    (
        "plaid.asset_report_audit_copy_remove",
        {"audit_copy_token": "a-copy-1"},
        "/asset_report/audit_copy/remove",
        APP,
        {"audit_copy_token": "a-copy-1"},
        {"removed": True},
        {"removed": True},
    ),
    (
        "plaid.credit_audit_copy_token_remove",
        {"audit_copy_token": "a-copy-1"},
        "/credit/audit_copy_token/remove",
        APP,
        {"audit_copy_token": "a-copy-1"},
        {"removed": True},
        {"removed": True},
    ),
    (
        "plaid.user_create",
        {"client_user_id": "cu1", "with_upgraded_user": True},
        "/user/create",
        APP,
        {"client_user_id": "cu1", "with_upgraded_user": True},
        {"user_id": "usr_1", "user_token": "user-sandbox-1", "request_id": "r"},
        {"user_id": "usr_1", "user_token": "user-sandbox-1"},
    ),
    (
        "plaid.user_get",
        U1,
        "/user/get",
        APP,
        U1,
        {"user_id": "usr_1", "client_user_id": "cu1", "request_id": "r"},
        {"user_id": "usr_1", "client_user_id": "cu1"},
    ),
    (
        "plaid.user_update",
        {**U1, "identity": {"date_of_birth": "1990-01-01"}},
        "/user/update",
        APP,
        {**U1, "identity": {"date_of_birth": "1990-01-01"}},
        {"request_id": "r1"},
        {"updated": True},
    ),
    (
        "plaid.user_remove",
        {"user_token": "user-sandbox-1"},
        "/user/remove",
        APP,
        {"user_token": "user-sandbox-1"},
        {"request_id": "r1"},
        {"removed": True},
    ),
    (
        "plaid.user_identity_remove",
        U1,
        "/user/identity/remove",
        APP,
        U1,
        {"request_id": "r1"},
        {"removed": True},
    ),
    (
        "plaid.user_products_terminate",
        {**U1, "reason_code": "USER_OFFBOARDING"},
        "/user/products/terminate",
        APP,
        {**U1, "reason_code": "USER_OFFBOARDING"},
        {"request_id": "r1"},
        {"terminated": True},
    ),
    (
        "plaid.user_items_get",
        U1,
        "/user/items/get",
        APP,
        U1,
        {"items": [{"item_id": "item_1"}]},
        {"items": [{"item_id": "item_1"}]},
    ),
    (
        "plaid.user_items_associate",
        {**U1, "item_ids": ["item_1"]},
        "/user/items/associate",
        APP,
        {**U1, "item_ids": ["item_1"]},
        {"request_id": "r1"},
        {"associated": True},
    ),
    (
        "plaid.user_items_remove",
        {**U1, "item_ids": ["item_1"]},
        "/user/items/remove",
        APP,
        {**U1, "item_ids": ["item_1"]},
        {"request_id": "r1"},
        {"removed": True},
    ),
    (
        "plaid.user_third_party_token_remove",
        {"third_party_user_token": "3p-1"},
        "/user/third_party_token/remove",
        APP,
        {"third_party_user_token": "3p-1"},
        {"removed": True},
        {"removed": True},
    ),
    (
        "plaid.user_transactions_refresh",
        U1,
        "/user/transactions/refresh",
        APP,
        U1,
        {"user_id": "usr_1", "results": [{"item_id": "item_1"}]},
        {"user_id": "usr_1", "results": [{"item_id": "item_1"}]},
    ),
    (
        "plaid.user_financial_data_refresh",
        U1,
        "/user/financial_data/refresh",
        APP,
        U1,
        {"user_id": "usr_1", "results": []},
        {"results": []},
    ),
    (
        "plaid.credit_sessions_get",
        U1,
        "/credit/sessions/get",
        APP,
        U1,
        {"sessions": [{"link_session_id": "ls1"}]},
        {"sessions": [{"link_session_id": "ls1"}]},
    ),
    (
        "plaid.sandbox_user_reset_login",
        {**U1, "item_ids": ["item_1"]},
        "/sandbox/user/reset_login",
        APP,
        {**U1, "item_ids": ["item_1"]},
        {"request_id": "r1"},
        {"reset_login": True},
    ),
    (
        "plaid.sandbox_user_fire_webhook",
        {
            **U1,
            "webhook_type": "CHECK_REPORT",
            "webhook_code": "CHECK_REPORT_READY",
            "webhook": HOOK,
        },
        "/sandbox/user/fire_webhook",
        APP,
        {**U1, "webhook_code": "CHECK_REPORT_READY", "webhook": HOOK},
        {"webhook_fired": True},
        {"webhook_fired": True},
    ),
    (
        "plaid.credit_bank_income_get",
        {**U1, "count": 2},
        "/credit/bank_income/get",
        APP,
        {**U1, "options": {"count": 2}},
        {"bank_income": [{"bank_income_id": "bi1"}]},
        {"bank_income": [{"bank_income_id": "bi1"}]},
    ),
    (
        "plaid.credit_payroll_income_get",
        {**U1, "item_ids": ["item_1"]},
        "/credit/payroll_income/get",
        APP,
        {**U1, "options": {"item_ids": ["item_1"]}},
        {"items": [{"item_id": "item_1"}], "error": None},
        {"items": [{"item_id": "item_1"}]},
    ),
    (
        "plaid.credit_payroll_income_risk_signals_get",
        U1,
        "/credit/payroll_income/risk_signals/get",
        APP,
        U1,
        {"items": [], "error": None},
        {"items": []},
    ),
    (
        "plaid.credit_payroll_income_refresh",
        {**U1, "webhook": HOOK},
        "/credit/payroll_income/refresh",
        APP,
        {**U1, "options": {"webhook": HOOK}},
        {"verification_refresh_status": "USER_PRESENCE_REQUIRED"},
        {"verification_refresh_status": "USER_PRESENCE_REQUIRED"},
    ),
    (
        "plaid.credit_payroll_income_parsing_config_update",
        {**U1, "item_id": "item_1", "parsing_config": ["ocr"]},
        "/credit/payroll_income/parsing_config/update",
        APP,
        {**U1, "item_id": "item_1", "parsing_config": ["ocr"]},
        {"request_id": "r1"},
        {"updated": True},
    ),
    (
        "plaid.credit_bank_statements_uploads_get",
        {**U1, "item_ids": ["item_1"]},
        "/credit/bank_statements/uploads/get",
        APP,
        {**U1, "options": {"item_ids": ["item_1"]}},
        {"items": [{"item_id": "item_1"}]},
        {"items": [{"item_id": "item_1"}]},
    ),
    (
        "plaid.credit_employment_get",
        U1,
        "/credit/employment/get",
        APP,
        U1,
        {"items": [{"item_id": "item_1"}]},
        {"items": [{"item_id": "item_1"}]},
    ),
    (
        "plaid.credit_bank_employment_get",
        {"user_token": "user-sandbox-1"},
        "/beta/credit/v1/bank_employment/get",
        APP,
        {"user_token": "user-sandbox-1"},
        {"bank_employment_reports": [{"bank_employment_report_id": "be1"}]},
        {"bank_employment_reports": [{"bank_employment_report_id": "be1"}]},
    ),
    (
        "plaid.sandbox_income_fire_webhook",
        {
            "item_id": "item_1",
            "webhook": HOOK,
            "webhook_code": "INCOME_VERIFICATION",
            "verification_status": "VERIFICATION_STATUS_PROCESSING_COMPLETE",
        },
        "/sandbox/income/fire_webhook",
        APP,
        {"item_id": "item_1", "webhook_code": "INCOME_VERIFICATION"},
        {"request_id": "r1"},
        {"fired": True},
    ),
    (
        "plaid.identity_verification_create",
        {
            "template_id": "idvtmp_1",
            "client_user_id": "cu1",
            "gave_consent": False,
            "is_shareable": True,
        },
        "/identity_verification/create",
        APP,
        {
            "template_id": "idvtmp_1",
            "client_user_id": "cu1",
            "gave_consent": False,
            "is_shareable": True,
        },
        {"id": "idv_1", "status": "active", "request_id": "r"},
        {"id": "idv_1", "status": "active"},
    ),
    (
        "plaid.identity_verification_get",
        {"identity_verification_id": "idv_1"},
        "/identity_verification/get",
        APP,
        {"identity_verification_id": "idv_1"},
        {"id": "idv_1", "status": "success", "request_id": "r"},
        {"status": "success"},
    ),
    (
        "plaid.identity_verification_list",
        {"template_id": "idvtmp_1", "user_id": "usr_1"},
        "/identity_verification/list",
        APP,
        {"template_id": "idvtmp_1", "user_id": "usr_1"},
        {"identity_verifications": [{"id": "idv_1"}], "next_cursor": None},
        {"identity_verifications": [{"id": "idv_1"}]},
    ),
    (
        "plaid.identity_verification_retry",
        {"client_user_id": "cu1", "template_id": "idvtmp_1", "strategy": "reset"},
        "/identity_verification/retry",
        APP,
        {"client_user_id": "cu1", "template_id": "idvtmp_1", "strategy": "reset"},
        {"id": "idv_2", "previous_attempt_id": "idv_1", "request_id": "r"},
        {"id": "idv_2", "previous_attempt_id": "idv_1"},
    ),
    (
        "plaid.identity_verification_autofill_create",
        {"identity_verification_id": "idv_1"},
        "/identity_verification/autofill/create",
        APP,
        {"identity_verification_id": "idv_1"},
        {"status": "success", "user": {"name": {"given_name": "Ada"}}},
        {"status": "success"},
    ),
    (
        "plaid.business_verification_create",
        {"client_user_id": "biz_1", "business": {"name": "Acme"}},
        "/business_verification/create",
        APP,
        {"client_user_id": "biz_1", "business": {"name": "Acme"}},
        {"id": "bv_1", "status": "pending", "request_id": "r"},
        {"id": "bv_1", "status": "pending"},
    ),
    (
        "plaid.business_verification_get",
        {"business_verification_id": "bv_1"},
        "/business_verification/get",
        APP,
        {"business_verification_id": "bv_1"},
        {"id": "bv_1", "status": "success", "request_id": "r"},
        {"status": "success"},
    ),
    *_screening_cases("individual", "watchlist_screening_id", "watchlist_program_id"),
    *_screening_cases(
        "entity", "entity_watchlist_screening_id", "entity_watchlist_program_id"
    ),
    (
        "plaid.dashboard_user_get",
        {"dashboard_user_id": "du_1"},
        "/dashboard_user/get",
        APP,
        {"dashboard_user_id": "du_1"},
        {"id": "du_1", "email_address": "ops@example.com", "request_id": "r"},
        {"id": "du_1", "email_address": "ops@example.com"},
    ),
    (
        "plaid.dashboard_user_list",
        {"cursor": "c1"},
        "/dashboard_user/list",
        APP,
        {"cursor": "c1"},
        {"dashboard_users": [{"id": "du_1"}], "next_cursor": None},
        {"dashboard_users": [{"id": "du_1"}]},
    ),
    (
        "plaid.protect_compute",
        {"model": "ti-link-session-3", "client_user_id": "cu1"},
        "/protect/compute",
        APP,
        {"model": "ti-link-session-3", "user": {"client_user_id": "cu1"}},
        {"score": 12, "model": "ti-link-session-3", "request_id": "r"},
        {"score": 12},
    ),
    (
        "plaid.protect_user_insights_get",
        U1,
        "/protect/user/insights/get",
        APP,
        U1,
        {"user_id": "usr_1", "reports": []},
        {"user_id": "usr_1", "reports": []},
    ),
    (
        "plaid.protect_report_create",
        {
            "report_type": "ACH_RETURN",
            "report_confidence": "CONFIRMED",
            "report_source": "BANK_FEEDBACK",
            "ach_return_code": "R01",
        },
        "/protect/report/create",
        APP,
        {"report_type": "ACH_RETURN", "ach_return_code": "R01"},
        {"report_id": "rep_1"},
        {"report_id": "rep_1"},
    ),
    (
        "plaid.protect_cash_advance_decision_create",
        {**U1, "decision": "DECLINED", "decision_time": "2026-01-31T00:00:00Z"},
        "/protect/cash_advance/decision/create",
        APP,
        {"user": U1, "decision": "DECLINED"},
        {"request_id": "r1"},
        {"recorded": True},
    ),
    (
        "plaid.protect_cash_advance_repayment_create",
        {
            **U1,
            "client_advance_id": "adv_1",
            "status": "UNPAID",
            "repayment": {"amount_due": 50},
        },
        "/protect/cash_advance/repayment/create",
        APP,
        {"user": U1, "client_advance_id": "adv_1", "status": "UNPAID"},
        {"request_id": "r1"},
        {"recorded": True},
    ),
    (
        "plaid.ewa_report_get",
        {},
        "/beta/ewa_report/v1/get",
        ITEM,
        {},
        {"ewa_report_id": "ewa_1", "ewa_scores": [], "request_id": "r"},
        {"ewa_report_id": "ewa_1"},
    ),
    (
        "plaid.cash_advance_income_insights_get",
        U1,
        "/beta/cash_advance/income_insights/v1/get",
        APP,
        U1,
        {"next_payment_date": "2026-02-01", "income_streams": []},
        {"next_payment_date": "2026-02-01"},
    ),
]


@pytest.mark.parametrize(
    "capability,params,path,item_scoped,body_subset,response,result_subset",
    CASES,
    ids=[case[0] for case in CASES],
)
def test_capability_request_and_shaping(
    capability, params, path, item_scoped, body_subset, response, result_subset
):
    session = fake_session([FakeResponse(200, json_body=response)])
    adapter = _adapter_with(session)

    result = adapter.execute(capability, params, CREDS)

    call = session.request.call_args
    assert call.args == ("POST", f"https://sandbox.plaid.com{path}")
    body = call.kwargs["json"]
    assert body["client_id"] == "test-client-id"
    assert body["secret"] == "test-secret"
    assert ("access_token" in body) is item_scoped
    for key, value in body_subset.items():
        assert body[key] == value, key
    for key, value in result_subset.items():
        assert result[key] == value, key


def test_every_capability_is_covered_and_scoped():
    tested = {case[0] for case in CASES}
    original = {
        "plaid.get_accounts",
        "plaid.get_balances",
        "plaid.get_transactions",
        "plaid.sync_transactions",
        "plaid.get_item",
        "plaid.remove_item",
        "plaid.get_institution_by_id",
        "plaid.search_institutions",
        "plaid.transfer_authorization_create",
        "plaid.transfer_create",
        "plaid.transfer_cancel",
        "plaid.transfer_list",
        "plaid.payment_initiation_create",
        "plaid.payment_initiation_get",
        "plaid.payment_initiation_list",
        "plaid.signal_evaluate",
    }
    ids = {c["capability_id"] for c in CAPABILITIES}
    assert ids == original | tested | {"plaid.create_link_token"}
    scoped = {cap for opt in _SCOPE_OPTIONS for cap in opt["capabilities"]}
    assert scoped == ids
    for cap in CAPABILITIES:
        owners = [
            o["scope"]
            for o in _SCOPE_OPTIONS
            if cap["capability_id"] in o["capabilities"]
        ]
        assert owners == cap["required_scopes"], cap["capability_id"]


def test_default_scopes_are_read_only():
    destructive = {c["capability_id"] for c in CAPABILITIES if c.get("destructive")}
    for opt in _SCOPE_OPTIONS:
        if opt["default"]:
            writes = destructive & set(opt["capabilities"])
            assert writes <= {"plaid.remove_item"}, opt["scope"]
    defaults = {
        cap for opt in _SCOPE_OPTIONS if opt["default"] for cap in opt["capabilities"]
    }
    assert "plaid.list_webhook_events" not in defaults


def test_enum_sources_exist():
    ids = {c["capability_id"] for c in CAPABILITIES}

    def walk(node):
        if isinstance(node, dict):
            if "x-enum-from" in node:
                assert node["x-enum-from"] in ids
            for value in node.values():
                walk(value)

    for cap in CAPABILITIES:
        walk(cap["parameter_schema"])


class TestLinkToken:
    def _create(self, **overrides):
        session = fake_session(
            [FakeResponse(200, json_body={"link_token": "link-1", "expiration": "e"})]
        )
        adapter = _adapter_with(session)
        params = {
            "client_name": "Acme",
            "client_user_id": "user-1",
            "country_codes": ["US"],
            "products": ["transactions"],
            **overrides,
        }
        result = adapter.execute("plaid.create_link_token", params, CREDS)
        return result, session.request.call_args

    def test_new_link_omits_access_token(self):
        result, call = self._create()
        assert call.args[1].endswith("/link/token/create")
        body = call.kwargs["json"]
        assert "access_token" not in body
        assert body["user"] == {"client_user_id": "user-1"}
        assert body["language"] == "en"
        assert body["products"] == ["transactions"]
        assert result == {
            "link_token": "link-1",
            "expiration": "e",
            "hosted_link_url": None,
        }

    def test_update_mode_sends_item_access_token(self):
        _, call = self._create(update_mode=True, language="fr")
        body = call.kwargs["json"]
        assert body["access_token"] == "access-sandbox-test"
        assert body["language"] == "fr"
        assert "update_mode" not in body

    def test_forwards_product_configuration(self):
        _, call = self._create(
            products=["payment_initiation", "income_verification"],
            user_id="usr_1",
            payment_initiation={"payment_id": "payment-1"},
            identity_verification={"template_id": "idvtmp_1"},
            income_verification={"income_source_types": ["bank"]},
            employment={"employment_source_types": ["bank"]},
        )
        body = call.kwargs["json"]
        assert body["user_id"] == "usr_1"
        assert body["payment_initiation"] == {"payment_id": "payment-1"}
        assert body["identity_verification"] == {"template_id": "idvtmp_1"}
        assert body["income_verification"] == {"income_source_types": ["bank"]}
        assert body["employment"] == {"employment_source_types": ["bank"]}
        assert body["products"] == ["payment_initiation", "income_verification"]

    def test_requires_client_user_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "plaid.create_link_token",
                {"client_name": "Acme", "country_codes": ["US"]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


MONEY_MOVERS = [
    (
        "plaid.transfer_ledger_deposit",
        {"amount": "10.00", "network": "ach"},
        IDEMPOTENCY_KEY_MAX,
    ),
    (
        "plaid.transfer_ledger_withdraw",
        {"amount": "10.00", "network": "ach"},
        IDEMPOTENCY_KEY_MAX,
    ),
    (
        "plaid.transfer_ledger_distribute",
        {"from_ledger_id": "l1", "to_ledger_id": "l2", "amount": "1.00"},
        IDEMPOTENCY_KEY_MAX,
    ),
    (
        "plaid.transfer_recurring_create",
        {
            "account_id": "acc1",
            "type": "debit",
            "network": "ach",
            "amount": "1.00",
            "description": "d",
            "schedule": {"interval_unit": "week"},
            "user": USER,
        },
        IDEMPOTENCY_KEY_MAX,
    ),
    (
        "plaid.transfer_refund_create",
        {"transfer_id": "t1", "amount": "1.00"},
        IDEMPOTENCY_KEY_MAX,
    ),
    (
        "plaid.payment_initiation_reverse",
        {"payment_id": "p1", "reference": "refund01"},
        PAYMENT_IDEMPOTENCY_KEY_MAX,
    ),
    (
        "plaid.payment_initiation_consent_execute",
        {"consent_id": "c1", "amount": PI_AMOUNT},
        PAYMENT_IDEMPOTENCY_KEY_MAX,
    ),
    (
        "plaid.wallet_transaction_execute",
        {
            "wallet_id": "w1",
            "counterparty": {"name": "Ada"},
            "amount": {"iso_currency_code": "GBP", "value": 1},
            "reference": "payout01",
        },
        PAYMENT_IDEMPOTENCY_KEY_MAX,
    ),
    (
        "plaid.transfer_return_recover",
        {"transfer_id": "t1", "amount": "10.00"},
        IDEMPOTENCY_KEY_MAX,
    ),
]


class TestMoneyMoverIdempotencyKeys:
    @pytest.mark.parametrize("capability,params,_max", MONEY_MOVERS)
    def test_generated_when_omitted(self, capability, params, _max):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(capability, params, CREDS)
        key = _last_call_kwargs(session)["json"]["idempotency_key"]
        assert uuid.UUID(key).version == 4

    @pytest.mark.parametrize("capability,params,max_len", MONEY_MOVERS)
    def test_rejects_invalid_key(self, capability, params, max_len):
        for bad in ("", "x" * (max_len + 1), 123):
            adapter = _adapter_with(fake_session([]))
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(capability, {**params, "idempotency_key": bad}, CREDS)
            assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("capability,params,max_len", MONEY_MOVERS)
    def test_schema_requires_key_and_marks_destructive(
        self, capability, params, max_len
    ):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability)
        assert "idempotency_key" in cap["parameter_schema"]["required"]
        assert (
            cap["parameter_schema"]["properties"]["idempotency_key"]["maxLength"]
            == max_len
        )
        assert cap["destructive"] is True


class TestValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("plaid.list_institutions", {}),
            ("plaid.update_item_webhook", {}),
            ("plaid.terminate_item_products", {}),
            ("plaid.get_investment_transactions", {"start_date": "2026-01-01"}),
            ("plaid.match_identity", {}),
            ("plaid.transfer_get", {}),
            ("plaid.transfer_event_sync", {}),
            ("plaid.payment_initiation_recipient_create", {"name": "Acme"}),
            ("plaid.wallet_transaction_list", {}),
            ("plaid.signal_decision_report", {"client_transaction_id": "tx1"}),
        ],
    )
    def test_missing_required_params(self, capability, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_item_login_required_on_new_item_read(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={
                        "error_code": "ITEM_LOGIN_REQUIRED",
                        "error_message": "login required",
                    },
                )
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("plaid.get_liabilities", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN


class TestUserBasedProducts:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("plaid.user_remove", {}),
            ("plaid.user_items_get", {}),
            ("plaid.credit_sessions_get", {}),
            ("plaid.credit_employment_get", {}),
            ("plaid.identity_verification_list", {"template_id": "idvtmp_1"}),
            ("plaid.protect_compute", {"model": "ti-link-session-3"}),
            ("plaid.protect_user_insights_get", {}),
            ("plaid.issues_search", {}),
            (
                "plaid.identity_verification_create",
                {"template_id": "idvtmp_1", "client_user_id": "cu1"},
            ),
            ("plaid.get_network_status", {}),
            ("plaid.watchlist_screening_entity_list", {}),
        ],
    )
    def test_requires_a_user_or_lookup_key(self, capability, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_credit_sessions_scrubs_public_tokens(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "sessions": [
                            {
                                "link_session_id": "ls1",
                                "results": {
                                    "item_add_results": [
                                        {
                                            "public_token": "public-sandbox-1",
                                            "item_id": "item_1",
                                        }
                                    ]
                                },
                            }
                        ]
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "plaid.credit_sessions_get", {"user_id": "usr_1"}, CREDS
        )
        added = result["sessions"][0]["results"]["item_add_results"][0]
        assert added == {"item_id": "item_1"}

    def test_get_link_token_scrubs_public_tokens(self):
        link_session = {
            "link_session_id": "ls1",
            "on_success": {"public_token": "public-sandbox-1", "metadata": {}},
            "results": {
                "item_add_results": [
                    {"public_token": "public-sandbox-2", "accounts": []}
                ]
            },
        }
        session = fake_session(
            [FakeResponse(200, json_body={"link_sessions": [link_session]})]
        )
        result = _adapter_with(session).execute(
            "plaid.get_link_token", {"link_token": "link-sandbox-1"}, CREDS
        )
        scrubbed = result["link_sessions"][0]
        assert scrubbed["on_success"] == {"metadata": {}}
        assert scrubbed["results"]["item_add_results"] == [{"accounts": []}]

    def test_user_token_works_in_place_of_user_id(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        _adapter_with(session).execute(
            "plaid.user_items_get", {"user_token": "user-sandbox-1"}, CREDS
        )
        body = _last_call_kwargs(session)["json"]
        assert body["user_token"] == "user-sandbox-1"
        assert "user_id" not in body


class TestAssets:
    def test_create_requires_item_access_token(self):
        session = fake_session([])
        creds = {k: v for k, v in CREDS.items() if k != "access_token"}
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "plaid.asset_report_create", {"days_requested": 30}, creds
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_create_sends_token_only_in_access_tokens(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "plaid.asset_report_create", {"days_requested": 30}, CREDS
        )
        body = _last_call_kwargs(session)["json"]
        assert body["access_tokens"] == ["access-sandbox-test"]
        assert "access_token" not in body
        assert "options" not in body
