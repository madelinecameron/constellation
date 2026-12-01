"""Tests for the Privacy.com adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, PrivacyAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> PrivacyAdapter:
    adapter = PrivacyAdapter()
    bound = session
    adapter._http_factory = lambda session=None, **kw: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0, **kw
    )
    return adapter


def _credentials(**overrides) -> dict:
    base = {"access_token": "KEY"}
    base.update(overrides)
    return base


class TestAuth:
    def test_header_format(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute("privacy.list_cards", {}, _credentials())
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "api-key KEY"

    def test_missing_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("privacy.list_cards", {}, {})
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_verify_success_issues_one_request(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "privacy.list_cards"
        assert session.request.call_count == 1
        method, url = session.request.call_args.args[:2]
        assert method == "GET"
        assert url == f"{API_BASE}/v1/cards"
        assert session.request.call_args.kwargs["params"]["page_size"] == "1"

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"message": "bad"})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_read_only_capability(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "privacy.list_cards"
        )
        assert not cap.get("destructive")


class TestCards:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "token": "card-1",
                                "type": "MERCHANT_LOCKED",
                                "state": "OPEN",
                                "memo": "Netflix",
                                "last_four": "4242",
                                "spend_limit": 1500,
                                "spend_limit_duration": "MONTHLY",
                            }
                        ],
                        "page": 1,
                        "total_entries": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("privacy.list_cards", {}, _credentials())
        assert result["cards"][0]["memo"] == "Netflix"

    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "token": "newcard",
                        "type": "SINGLE_USE",
                        "state": "OPEN",
                        "spend_limit": 5000,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "privacy.create_card",
            {
                "type": "SINGLE_USE",
                "memo": "Test",
                "spend_limit": 5000,
            },
            _credentials(),
        )
        assert result["card"]["token"] == "newcard"
        body = session.request.call_args.kwargs["json"]
        assert body["type"] == "SINGLE_USE"
        assert body["spend_limit"] == 5000

    def test_create_bad_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "privacy.create_card",
                {"type": "RECURRING"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = fake_session(
            [FakeResponse(200, json_body={"token": "x", "state": "PAUSED"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "privacy.update_card",
            {"token": "x", "state": "PAUSED"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"state": "PAUSED"}

    def test_update_no_changes(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "privacy.update_card",
                {"token": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestNewReadCapabilities:
    def test_get_transaction(self):
        session = fake_session(
            [FakeResponse(200, json_body={"token": "t1", "card_token": "c1"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "privacy.get_transaction",
            {"transaction_token": "t1"},
            _credentials(),
        )
        assert result["transaction"]["token"] == "t1"

    def test_list_funding_sources(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"token": "fs1"}], "page": 1})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("privacy.list_funding_sources", {}, _credentials())
        assert result["funding_sources"][0]["token"] == "fs1"

    def test_list_events(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"token": "e1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "privacy.list_events",
            {"event_types": ["card.created"]},
            _credentials(),
        )
        assert result["events"][0]["token"] == "e1"

    def test_get_event(self):
        session = fake_session(
            [FakeResponse(200, json_body={"token": "e1", "event_type": "card.created"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "privacy.get_event", {"event_token": "e1"}, _credentials()
        )
        assert result["event"]["token"] == "e1"


class TestCapabilitySchemas:
    @pytest.mark.parametrize(
        "capability_id", ["privacy.create_card", "privacy.update_card"]
    )
    def test_spend_limit_marked_presence_sensitive(self, capability_id):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability_id)
        spend_limit = cap["parameter_schema"]["properties"]["spend_limit"]
        assert spend_limit["x-constellation-presence-sensitive"] is True

    def test_update_matches_create_limits(self):
        caps = {c["capability_id"]: c["parameter_schema"] for c in CAPABILITIES}
        create = caps["privacy.create_card"]["properties"]
        update = caps["privacy.update_card"]["properties"]
        assert (
            update["spend_limit_duration"]["enum"]
            == (create["spend_limit_duration"]["enum"])
        )
        assert update["spend_limit"]["minimum"] == 0


class TestTransactions:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "token": "t1",
                                "card_token": "card-1",
                                "amount": 1500,
                                "currency": "USD",
                                "merchant": {"descriptor": "NETFLIX"},
                                "result": "APPROVED",
                                "status": "SETTLED",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "privacy.list_transactions", {"card_token": "card-1"}, _credentials()
        )
        assert result["transactions"][0]["card_token"] == "card-1"
        params = session.request.call_args.kwargs["params"]
        assert params["card_token"] == "card-1"


class TestCardCoverage:
    def test_get_card_strips_pan_and_cvv(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "token": "c1",
                        "pan": "4111111289144142",
                        "cvv": "776",
                        "funding": {"token": "fs1", "type": "DEPOSITORY_CHECKING"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("privacy.get_card", {"token": "c1"}, _credentials())
        assert session.request.call_args.args[0] == "GET"
        assert session.request.call_args.args[1] == f"{API_BASE}/v1/cards/c1"
        assert "pan" not in result["card"]
        assert "cvv" not in result["card"]
        assert result["card"]["funding"]["token"] == "fs1"

    def test_rejects_path_traversal_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "privacy.get_card", {"token": "../v1/transactions"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_account_token(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute("privacy.list_cards", {"account_token": "a1"}, _credentials())
        assert session.request.call_args.kwargs["params"]["account_token"] == "a1"

    def test_list_state_filtered_locally(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {"token": "c1", "state": "OPEN"},
                            {"token": "c2", "state": "CLOSED"},
                        ],
                        "page": 1,
                        "total_entries": 2,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "privacy.list_cards", {"state": "OPEN", "page_size": 500}, _credentials()
        )
        params = session.request.call_args.kwargs["params"]
        assert "state" not in params
        assert params["page_size"] == "100"
        assert [c["token"] for c in result["cards"]] == ["c1"]

    def test_create_with_funding_and_expiry(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "token": "c2",
                        "type": "DIGITAL_WALLET",
                        "exp_month": "06",
                        "exp_year": "2030",
                        "pan": "4111111289144142",
                        "cvv": "776",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "privacy.create_card",
            {
                "type": "DIGITAL_WALLET",
                "funding_token": "fs1",
                "exp_month": "06",
                "exp_year": "2030",
            },
            _credentials(),
        )
        assert session.request.call_args.args[0] == "POST"
        assert session.request.call_args.args[1] == f"{API_BASE}/v1/cards"
        assert session.request.call_args.kwargs["json"] == {
            "type": "DIGITAL_WALLET",
            "funding_token": "fs1",
            "exp_month": "06",
            "exp_year": "2030",
        }
        assert result["card"]["type"] == "DIGITAL_WALLET"
        assert result["card"]["exp_month"] == "06"
        assert result["card"]["exp_year"] == "2030"
        assert "pan" not in result["card"]
        assert "cvv" not in result["card"]

    def test_update_funding_token(self):
        session = fake_session([FakeResponse(200, json_body={"token": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "privacy.update_card",
            {"token": "x", "funding_token": "fs2"},
            _credentials(),
        )
        assert session.request.call_args.args[0] == "PATCH"
        assert session.request.call_args.kwargs["json"] == {"funding_token": "fs2"}


class TestShareCard:
    def test_share(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "token": "c1",
                        "pan": "4111111289144142",
                        "cvv": "776",
                        "state": "OPEN",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "privacy.share_card",
            {"token": "c1", "recipient_email": "a@example.com", "theme": "PRIVACY"},
            _credentials(),
        )
        assert session.request.call_args.args[0] == "POST"
        assert session.request.call_args.args[1] == f"{API_BASE}/v1/cards/c1/share"
        assert session.request.call_args.kwargs["json"] == {
            "recipient_email": "a@example.com",
            "theme": "PRIVACY",
        }
        assert result["card"]["token"] == "c1"
        assert "pan" not in result["card"]
        assert "cvv" not in result["card"]
        assert result["shared_with"] == "a@example.com"

    def test_share_not_retried_on_5xx(self):
        session = fake_session(
            [FakeResponse(503, json_body={}), FakeResponse(200, json_body={})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "privacy.share_card",
                {"token": "c1", "recipient_email": "a@example.com"},
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is False
        assert "may already have been sent" in exc.value.message
        assert session.request.call_count == 1

    def test_share_requires_email(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("privacy.share_card", {"token": "c1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_share_bad_theme(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "privacy.share_card",
                {"token": "c1", "recipient_email": "a@example.com", "theme": "NEON"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestTransactionCoverage:
    def test_result_filter(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "token": "t1",
                                "card": {"token": "card-9"},
                                "authorization_code": "123456",
                                "events": [{"type": "RETURN"}],
                            }
                        ],
                        "page": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "privacy.list_transactions",
            {"result": "DECLINED", "begin": "2026-01-01T00:00:00Z"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["result"] == "DECLINED"
        assert params["begin"] == "2026-01-01T00:00:00Z"
        assert params["page_size"] == "50"
        txn = result["transactions"][0]
        assert txn["card_token"] == "card-9"
        assert txn["authorization_code"] == "123456"
        assert txn["events"] == [{"type": "RETURN"}]


class TestFundingAndStatus:
    def test_funding_account_token(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "privacy.list_funding_sources", {"account_token": "a1"}, _credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/v1/funding_sources"
        assert session.request.call_args.kwargs["params"]["account_token"] == "a1"

    def test_get_status(self):
        session = fake_session([FakeResponse(200, json_body={"message": "ok"})])
        adapter = _adapter_with(session)
        result = adapter.execute("privacy.get_status", {}, _credentials())
        assert session.request.call_args.args[0] == "GET"
        assert session.request.call_args.args[1] == f"{API_BASE}/v1/status"
        assert result == {"message": "ok"}


class TestScopeCoverage:
    def test_every_capability_has_a_scope_option(self):
        scoped = {
            cap_id
            for opt in CAPABILITIES[0]["scope_options"]
            for cap_id in opt["capabilities"]
        }
        assert scoped == {c["capability_id"] for c in CAPABILITIES}

    def test_writes_are_not_read(self):
        changing = {c["capability_id"] for c in CAPABILITIES if c["effect"] != "read"}
        assert changing == {
            "privacy.create_card",
            "privacy.update_card",
            "privacy.share_card",
        }
