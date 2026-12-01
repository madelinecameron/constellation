"""Tests for the Alpaca adapter."""

import uuid

import pytest
from constellation_connector import (
    BAD_REQUEST,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import LIVE_BASE, PAPER_BASE, AlpacaAdapter


def _adapter_with(session) -> AlpacaAdapter:
    adapter = AlpacaAdapter()
    bound = session
    adapter._http_factory = lambda base_url, session=None, **kw: HTTPClient(
        base_url=base_url, session=bound, backoff_base=0, backoff_max=0, **kw
    )
    return adapter


def _credentials(**overrides) -> dict:
    base = {"api_key": "K", "secret_key": "S"}
    base.update(overrides)
    return base


# ---- environment / auth ----------------------------------------------------


class TestEnvironment:
    def test_default_paper(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute("alpaca.get_account", {}, _credentials())
        url = session.request.call_args.args[1]
        assert url.startswith(PAPER_BASE)
        headers = session.request.call_args.kwargs["headers"]
        assert headers["APCA-API-KEY-ID"] == "K"
        assert headers["APCA-API-SECRET-KEY"] == "S"

    def test_live_environment(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "alpaca.get_account",
            {"environment": "live"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url.startswith(LIVE_BASE)

    def test_missing_credentials(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("alpaca.get_account", {}, {})
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_verify_gets_account_once(self):
        session = fake_session([FakeResponse(200, json_body={"id": "acc-1"})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "alpaca.get_account"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args == ("GET", f"{PAPER_BASE}/v2/account")

    def test_verify_uses_stored_environment(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).verify(_credentials(environment="live"))
        assert session.request.call_args.args[1] == f"{LIVE_BASE}/v2/account"

    def test_verify_401_has_no_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"message": "denied"})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_read_only(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "alpaca.get_account"
        )
        assert not cap.get("destructive")


# ---- account / positions ----------------------------------------------------


class TestAccount:
    def test_returns_account(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "acc-1",
                        "account_number": "PA1234",
                        "status": "ACTIVE",
                        "currency": "USD",
                        "cash": "10000",
                        "portfolio_value": "12345.67",
                        "buying_power": "20000",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("alpaca.get_account", {}, _credentials())
        assert result["account_number"] == "PA1234"
        assert result["portfolio_value"] == "12345.67"


class TestPositions:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "symbol": "AAPL",
                            "asset_id": "uuid",
                            "qty": "10",
                            "side": "long",
                            "avg_entry_price": "150.00",
                            "market_value": "1700",
                            "unrealized_pl": "200",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("alpaca.list_positions", {}, _credentials())
        assert result["positions"][0]["symbol"] == "AAPL"

    def test_get_by_symbol(self):
        session = fake_session(
            [FakeResponse(200, json_body={"symbol": "AAPL", "qty": "10"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "alpaca.get_position", {"symbol": "AAPL"}, _credentials()
        )
        assert result["position"]["symbol"] == "AAPL"
        url = session.request.call_args.args[1]
        assert url.endswith("/v2/positions/AAPL")


# ---- orders -----------------------------------------------------------------


class TestListOrders:
    def test_default_query(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("alpaca.list_orders", {}, _credentials())
        params = session.request.call_args.kwargs["params"]
        assert params["status"] == "open"
        assert params["direction"] == "desc"

    def test_symbols_csv(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "alpaca.list_orders",
            {"symbols": ["AAPL", "MSFT"], "status": "all"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["symbols"] == "AAPL,MSFT"
        assert params["status"] == "all"


class TestPlaceOrder:
    def test_market_buy(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "order-1",
                        "symbol": "AAPL",
                        "side": "buy",
                        "qty": "1",
                        "type": "market",
                        "status": "accepted",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "alpaca.place_order",
            {"symbol": "aapl", "side": "buy", "qty": 1},
            _credentials(),
        )
        assert result["order"]["id"] == "order-1"
        body = session.request.call_args.kwargs["json"]
        assert body["symbol"] == "AAPL"  # uppercased
        assert body["qty"] == "1"
        assert body["side"] == "buy"
        assert body["type"] == "market"
        assert body["time_in_force"] == "day"

    def test_limit_with_extended(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "x", "symbol": "X", "side": "sell"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "alpaca.place_order",
            {
                "symbol": "AAPL",
                "side": "sell",
                "type": "limit",
                "qty": 5,
                "limit_price": 160.50,
                "time_in_force": "gtc",
                "extended_hours": True,
                "client_order_id": "abc",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["type"] == "limit"
        assert body["limit_price"] == "160.5"
        assert body["time_in_force"] == "gtc"
        assert body["extended_hours"] is True
        assert body["client_order_id"] == "abc"

    def test_notional_instead_of_qty(self):
        session = fake_session([FakeResponse(200, json_body={"id": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "alpaca.place_order",
            {"symbol": "AAPL", "side": "buy", "notional": 100},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["notional"] == "100"
        assert "qty" not in body

    def test_qty_or_notional_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "alpaca.place_order",
                {"symbol": "AAPL", "side": "buy"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_bad_side(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "alpaca.place_order",
                {"symbol": "AAPL", "side": "long", "qty": 1},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestCancelOrders:
    def test_cancel_one(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "alpaca.cancel_order", {"order_id": "abc"}, _credentials()
        )
        assert result == {"cancelled": True, "order_id": "abc"}

    def test_cancel_all(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"id": "o1", "status": 200},
                        {"id": "o2", "status": 422},
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("alpaca.cancel_all_orders", {}, _credentials())
        assert len(result["results"]) == 2


# ---- clock / calendar -------------------------------------------------------


class TestClockAndCalendar:
    def test_clock(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "timestamp": "2026-04-23T12:00:00Z",
                        "is_open": True,
                        "next_open": "2026-04-24T13:30:00Z",
                        "next_close": "2026-04-23T20:00:00Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("alpaca.get_clock", {}, _credentials())
        assert result["is_open"] is True

    def test_calendar(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"date": "2026-04-23", "open": "09:30", "close": "16:00"}
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "alpaca.get_calendar",
            {"start": "2026-04-23", "end": "2026-04-23"},
            _credentials(),
        )
        assert result["days"][0]["date"] == "2026-04-23"


# ---- shared helpers for expanded coverage ----------------------------------


def _call(capability, params, *responses):
    session = fake_session(list(responses) or [FakeResponse(200, json_body={})])
    result = _adapter_with(session).execute(capability, params, _credentials())
    return session, result


def _req(session):
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


# ---- capability declarations -----------------------------------------------


class TestDeclarations:
    def test_every_capability_has_handler_and_scope(self):
        from capabilities import CAPABILITIES

        adapter = AlpacaAdapter()
        scoped = {
            c for opt in CAPABILITIES[0]["scope_options"] for c in opt["capabilities"]
        }
        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))
        for cap_id in ids:
            assert cap_id in scoped, cap_id
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cap_id, {}, {})
            assert "unknown capability" not in exc.value.message

    def test_param_descriptions_are_short_ui_copy(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"]["properties"].items():
                desc = prop.get("description", "")
                assert len(desc) <= 100, (cap["capability_id"], name)
                assert "—" not in desc and "–" not in desc

    def test_new_destructive_capabilities_need_a_param(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            if not cap.get("destructive"):
                continue
            if cap["capability_id"] == "alpaca.cancel_all_orders":
                continue
            props = cap["parameter_schema"]["properties"]
            required = cap["parameter_schema"].get("required") or []
            assert required or "watchlist_id" in props, cap["capability_id"]


# ---- account configuration / activity / history ----------------------------


class TestAccountExtras:
    def test_get_configurations(self):
        session, result = _call(
            "alpaca.get_account_configurations",
            {},
            FakeResponse(200, json_body={"no_shorting": False}),
        )
        method, url, _ = _req(session)
        assert method == "GET"
        assert url == f"{PAPER_BASE}/v2/account/configurations"
        assert result == {"configurations": {"no_shorting": False}}

    def test_update_configurations(self):
        session, result = _call(
            "alpaca.update_account_configurations",
            {"no_shorting": True, "max_margin_multiplier": "1", "confirm": True},
            FakeResponse(200, json_body={"no_shorting": True}),
        )
        method, url, kw = _req(session)
        assert method == "PATCH"
        assert url.endswith("/v2/account/configurations")
        assert kw["json"] == {"no_shorting": True, "max_margin_multiplier": "1"}
        assert result["configurations"]["no_shorting"] is True

    def test_update_configurations_requires_confirm(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "alpaca.update_account_configurations",
                {"no_shorting": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_configurations_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "alpaca.update_account_configurations",
                {"confirm": True},
                _credentials(),
            )

    def test_activities_all_types(self):
        session, result = _call(
            "alpaca.get_account_activities",
            {"activity_types": ["FILL", "DIV"], "page_size": 2, "direction": "asc"},
            FakeResponse(200, json_body=[{"id": "a1"}, {"id": "a2"}]),
        )
        _, url, kw = _req(session)
        assert url.endswith("/v2/account/activities")
        assert kw["params"] == {
            "activity_types": "FILL,DIV",
            "page_size": "2",
            "direction": "asc",
        }
        assert result["next_page_token"] == "a2"
        assert len(result["activities"]) == 2

    def test_activities_single_type_last_page(self):
        session, result = _call(
            "alpaca.get_account_activities",
            {"activity_type": "FILL"},
            FakeResponse(200, json_body=[{"id": "a1"}]),
        )
        _, url, _ = _req(session)
        assert url.endswith("/v2/account/activities/FILL")
        assert result["next_page_token"] is None

    def test_activities_single_type_drops_type_filter(self):
        session, _ = _call(
            "alpaca.get_account_activities",
            {"activity_type": "SPLIT", "activity_types": ["DIV"], "date": "2026-01-02"},
            FakeResponse(200, json_body=[]),
        )
        _, url, kw = _req(session)
        assert url.endswith("/v2/account/activities/SPLIT")
        assert kw["params"] == {"date": "2026-01-02"}

    def test_activities_single_type_rejects_category(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "alpaca.get_account_activities",
                {"activity_type": "FILL", "category": "trade_activity"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_activity_type_enum_matches_alpaca(self):
        from capabilities import CAPABILITIES

        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "alpaca.get_account_activities"
        )
        enum = cap["parameter_schema"]["properties"]["activity_type"]["enum"]
        assert {"CGD", "REO", "SPIN", "SPLIT", "FOPT", "OCT"} <= set(enum)
        assert not {"SC", "SSO", "SSP"} & set(enum)

    def test_portfolio_history(self):
        session, result = _call(
            "alpaca.get_portfolio_history",
            {"period": "1M", "timeframe": "1D", "extended_hours": True},
            FakeResponse(
                200,
                json_body={"timestamp": [1], "equity": [100.0], "base_value": 90},
            ),
        )
        _, url, kw = _req(session)
        assert url.endswith("/v2/account/portfolio/history")
        assert kw["params"] == {
            "period": "1M",
            "timeframe": "1D",
            "extended_hours": "true",
        }
        assert result["equity"] == [100.0]
        assert result["base_value"] == 90


# ---- order lookup / replace / list filters ---------------------------------


class TestOrderExtras:
    def test_get_by_client_order_id(self):
        session, result = _call(
            "alpaca.get_order_by_client_order_id",
            {"client_order_id": "my-1"},
            FakeResponse(200, json_body={"id": "o1", "client_order_id": "my-1"}),
        )
        _, url, kw = _req(session)
        assert url.endswith("/v2/orders:by_client_order_id")
        assert kw["params"] == {"client_order_id": "my-1"}
        assert result["order"]["id"] == "o1"

    def test_get_order_nested_and_escaped(self):
        session, _ = _call(
            "alpaca.get_order",
            {"order_id": "../x", "nested": True},
            FakeResponse(200, json_body={"id": "o1"}),
        )
        _, url, kw = _req(session)
        assert url == f"{PAPER_BASE}/v2/orders/..%2Fx"
        assert kw["params"] == {"nested": "true"}

    def test_list_orders_new_filters(self):
        session, _ = _call(
            "alpaca.list_orders",
            {"side": "buy", "asset_class": ["us_option", "crypto"]},
            FakeResponse(200, json_body=[]),
        )
        params = _req(session)[2]["params"]
        assert params["side"] == "buy"
        assert params["asset_class"] == "us_option,crypto"

    def test_replace_order(self):
        session, result = _call(
            "alpaca.replace_order",
            {"order_id": "o1", "qty": 3, "limit_price": 10.5, "client_order_id": "r1"},
            FakeResponse(200, json_body={"id": "o2", "replaces": "o1"}),
        )
        method, url, kw = _req(session)
        assert method == "PATCH"
        assert url.endswith("/v2/orders/o1")
        assert kw["json"] == {
            "qty": "3",
            "limit_price": "10.5",
            "client_order_id": "r1",
        }
        assert result["order"]["id"] == "o2"

    def test_replace_order_generates_client_order_id(self):
        session, _ = _call(
            "alpaca.replace_order",
            {"order_id": "o1", "time_in_force": "gtc"},
            FakeResponse(200, json_body={"id": "o2"}),
        )
        token = _req(session)[2]["json"]["client_order_id"]
        assert uuid.UUID(token).version == 4

    def test_place_order_option_intent(self):
        session, _ = _call(
            "alpaca.place_order",
            {
                "symbol": "AAPL250620C00100000",
                "side": "buy",
                "qty": 1,
                "type": "limit",
                "limit_price": 2.5,
                "position_intent": "buy_to_open",
                "advanced_instructions": {"algorithm": "DMA", "destination": "NYSE"},
            },
            FakeResponse(200, json_body={"id": "o1"}),
        )
        body = _req(session)[2]["json"]
        assert body["position_intent"] == "buy_to_open"
        assert body["advanced_instructions"] == {
            "algorithm": "DMA",
            "destination": "NYSE",
        }

    def test_multi_leg_order(self):
        legs = [
            {
                "symbol": "AAPL250620C00100000",
                "ratio_qty": 1,
                "side": "buy",
                "position_intent": "buy_to_open",
            },
            {
                "symbol": "AAPL250620C00110000",
                "ratio_qty": 1,
                "side": "sell",
                "position_intent": "sell_to_open",
            },
        ]
        session, result = _call(
            "alpaca.place_multi_leg_order",
            {"legs": legs, "qty": 2, "limit_price": -0.4, "client_order_id": "m1"},
            FakeResponse(200, json_body={"id": "o1", "order_class": "mleg"}),
        )
        method, url, kw = _req(session)
        assert method == "POST"
        assert url == f"{PAPER_BASE}/v2/orders"
        assert kw["json"] == {
            "order_class": "mleg",
            "qty": "2",
            "type": "limit",
            "time_in_force": "day",
            "limit_price": "-0.4",
            "client_order_id": "m1",
            "legs": [
                {
                    "symbol": "AAPL250620C00100000",
                    "ratio_qty": "1",
                    "side": "buy",
                    "position_intent": "buy_to_open",
                },
                {
                    "symbol": "AAPL250620C00110000",
                    "ratio_qty": "1",
                    "side": "sell",
                    "position_intent": "sell_to_open",
                },
            ],
        }
        assert "symbol" not in kw["json"]
        assert result["order"]["order_class"] == "mleg"

    def test_multi_leg_order_generates_client_order_id(self):
        session, _ = _call(
            "alpaca.place_multi_leg_order",
            {
                "legs": [
                    {"symbol": "A", "ratio_qty": 1},
                    {"symbol": "B", "ratio_qty": 1},
                ],
                "qty": 1,
                "type": "market",
            },
            FakeResponse(200, json_body={"id": "o1"}),
        )
        token = _req(session)[2]["json"]["client_order_id"]
        assert uuid.UUID(token).version == 4

    @pytest.mark.parametrize(
        "params",
        [
            {"legs": [{"symbol": "A", "ratio_qty": 1}], "qty": 1, "type": "market"},
            {
                "legs": [{"symbol": "A", "ratio_qty": 1}, {"symbol": "B"}],
                "qty": 1,
                "type": "market",
            },
            {
                "legs": [
                    {"symbol": "A", "ratio_qty": 1, "position_intent": "open"},
                    {"symbol": "B", "ratio_qty": 1},
                ],
                "qty": 1,
                "type": "market",
            },
            {
                "legs": [
                    {"symbol": "A", "ratio_qty": 1},
                    {"symbol": "B", "ratio_qty": 1},
                ],
                "qty": 1,
            },
        ],
    )
    def test_multi_leg_order_rejects_bad_input(self, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("alpaca.place_multi_leg_order", params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_replace_order_needs_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("alpaca.replace_order", {"order_id": "o1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_replace_order_rejects_long_client_order_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "alpaca.replace_order",
                {"order_id": "o1", "qty": 1, "client_order_id": "x" * 129},
                _credentials(),
            )


# ---- position close / options exercise -------------------------------------


class TestPositionActions:
    def test_close_position_percentage(self):
        session, result = _call(
            "alpaca.close_position",
            {"symbol": "AAPL", "percentage": 50},
            FakeResponse(200, json_body={"id": "o1", "side": "sell"}),
        )
        method, url, kw = _req(session)
        assert method == "DELETE"
        assert url.endswith("/v2/positions/AAPL")
        assert kw["params"] == {"percentage": "50"}
        assert result["order"]["side"] == "sell"

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("alpaca.close_position", {"symbol": "AAPL", "percentage": 50}),
            ("alpaca.close_all_positions", {"confirm": True}),
            (
                "alpaca.exercise_option",
                {"symbol_or_contract_id": "AAPL250620C00100000"},
            ),
        ],
    )
    def test_unretried_on_upstream_error(self, capability, params):
        session = fake_session([FakeResponse(504), FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True
        assert session.request.call_count == 1

    def test_close_position_qty_and_percentage_conflict(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "alpaca.close_position",
                {"symbol": "AAPL", "qty": 1, "percentage": 50},
                _credentials(),
            )

    def test_close_all_positions(self):
        session, result = _call(
            "alpaca.close_all_positions",
            {"cancel_orders": True, "confirm": True},
            FakeResponse(
                207,
                json_body=[
                    {"symbol": "AAPL", "status": 200, "body": {"id": "o1"}},
                    {"symbol": "TSLA", "status": 403, "body": {"code": 40310000}},
                ],
            ),
        )
        method, url, kw = _req(session)
        assert method == "DELETE"
        assert url.endswith("/v2/positions")
        assert kw["params"] == {"cancel_orders": "true"}
        assert result["results"][0]["order"]["id"] == "o1"
        assert result["results"][1]["error"] == {"code": 40310000}

    def test_close_all_positions_requires_confirm(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("alpaca.close_all_positions", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_exercise(self):
        session, result = _call(
            "alpaca.exercise_option",
            {"symbol_or_contract_id": "AAPL250620C00100000"},
            FakeResponse(200, text=""),
        )
        method, url, _ = _req(session)
        assert method == "POST"
        assert url.endswith("/v2/positions/AAPL250620C00100000/exercise")
        assert result["exercised"] is True

    def test_do_not_exercise(self):
        session, result = _call(
            "alpaca.do_not_exercise_option",
            {"symbol_or_contract_id": "AAPL250620C00100000"},
            FakeResponse(200, text=""),
        )
        assert _req(session)[1].endswith("/AAPL250620C00100000/do-not-exercise")
        assert result["do_not_exercise"] is True


# ---- assets / option contracts ---------------------------------------------


class TestAssets:
    def test_list_assets(self):
        session, result = _call(
            "alpaca.list_assets",
            {"status": "active", "attributes": ["has_options"]},
            FakeResponse(200, json_body=[{"id": "a1", "symbol": "AAPL", "x": 1}]),
        )
        _, url, kw = _req(session)
        assert url.endswith("/v2/assets")
        assert kw["params"] == {"status": "active", "attributes": "has_options"}
        assert result["assets"][0]["symbol"] == "AAPL"
        assert "x" not in result["assets"][0]

    def test_get_asset_escapes_slash(self):
        session, result = _call(
            "alpaca.get_asset",
            {"symbol_or_asset_id": "BTC/USD"},
            FakeResponse(200, json_body={"symbol": "BTC/USD"}),
        )
        assert _req(session)[1].endswith("/v2/assets/BTC%2FUSD")
        assert result["asset"]["symbol"] == "BTC/USD"

    def test_list_option_contracts(self):
        session, result = _call(
            "alpaca.list_option_contracts",
            {"underlying_symbols": ["AAPL"], "type": "call", "strike_price_gte": 100},
            FakeResponse(
                200,
                json_body={"option_contracts": [{"id": "c1"}], "next_page_token": "n"},
            ),
        )
        _, url, kw = _req(session)
        assert url.endswith("/v2/options/contracts")
        assert kw["params"] == {
            "underlying_symbols": "AAPL",
            "type": "call",
            "strike_price_gte": "100",
        }
        assert result == {"option_contracts": [{"id": "c1"}], "next_page_token": "n"}

    def test_get_option_contract(self):
        session, result = _call(
            "alpaca.get_option_contract",
            {"symbol_or_id": "AAPL250620C00100000"},
            FakeResponse(200, json_body={"id": "c1"}),
        )
        assert _req(session)[1].endswith("/v2/options/contracts/AAPL250620C00100000")
        assert result["option_contract"]["id"] == "c1"


# ---- watchlists ------------------------------------------------------------

WATCHLIST = {
    "id": "w1",
    "name": "Tech",
    "account_id": "acc",
    "assets": [{"id": "a1", "symbol": "AAPL", "class": "us_equity", "cusip": "x"}],
}


class TestWatchlists:
    def test_list(self):
        session, result = _call(
            "alpaca.list_watchlists",
            {},
            FakeResponse(200, json_body=[{"id": "w1", "name": "Tech"}]),
        )
        assert _req(session)[1].endswith("/v2/watchlists")
        assert result["watchlists"][0]["name"] == "Tech"
        assert "assets" not in result["watchlists"][0]

    def test_get_by_id(self):
        session, result = _call(
            "alpaca.get_watchlist",
            {"watchlist_id": "w1"},
            FakeResponse(200, json_body=WATCHLIST),
        )
        assert _req(session)[1].endswith("/v2/watchlists/w1")
        assert result["watchlist"]["assets"][0]["symbol"] == "AAPL"
        assert "cusip" not in result["watchlist"]["assets"][0]

    def test_get_by_name(self):
        session, _ = _call(
            "alpaca.get_watchlist",
            {"watchlist_name": "Tech"},
            FakeResponse(200, json_body=WATCHLIST),
        )
        _, url, kw = _req(session)
        assert url.endswith("/v2/watchlists:by_name")
        assert kw["params"] == {"name": "Tech"}

    def test_target_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("alpaca.delete_watchlist", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create(self):
        session, result = _call(
            "alpaca.create_watchlist",
            {"name": "Tech", "symbols": ["AAPL"]},
            FakeResponse(200, json_body=WATCHLIST),
        )
        method, url, kw = _req(session)
        assert method == "POST"
        assert url.endswith("/v2/watchlists")
        assert kw["json"] == {"name": "Tech", "symbols": ["AAPL"]}
        assert result["watchlist"]["id"] == "w1"

    def test_update(self):
        session, _ = _call(
            "alpaca.update_watchlist",
            {"watchlist_id": "w1", "name": "Big Tech", "symbols": []},
            FakeResponse(200, json_body=WATCHLIST),
        )
        method, url, kw = _req(session)
        assert method == "PUT"
        assert url.endswith("/v2/watchlists/w1")
        assert kw["json"] == {"name": "Big Tech", "symbols": []}

    def test_add_symbol_by_name(self):
        session, _ = _call(
            "alpaca.add_watchlist_symbol",
            {"watchlist_name": "Tech", "symbol": "MSFT"},
            FakeResponse(200, json_body=WATCHLIST),
        )
        method, url, kw = _req(session)
        assert method == "POST"
        assert url.endswith("/v2/watchlists:by_name")
        assert kw["params"] == {"name": "Tech"}
        assert kw["json"] == {"symbol": "MSFT"}

    def test_remove_symbol(self):
        session, result = _call(
            "alpaca.remove_watchlist_symbol",
            {"watchlist_id": "w1", "symbol": "AAPL"},
            FakeResponse(200, json_body=WATCHLIST),
        )
        method, url, _ = _req(session)
        assert method == "DELETE"
        assert url.endswith("/v2/watchlists/w1/AAPL")
        assert result["watchlist"]["id"] == "w1"

    def test_delete(self):
        session, result = _call(
            "alpaca.delete_watchlist",
            {"watchlist_id": "w1"},
            FakeResponse(204, text=""),
        )
        method, url, _ = _req(session)
        assert method == "DELETE"
        assert url.endswith("/v2/watchlists/w1")
        assert result["deleted"] is True


# ---- multi-market clock / calendar -----------------------------------------


class TestMarketClockCalendar:
    def test_market_clock(self):
        session, result = _call(
            "alpaca.get_market_clock",
            {"markets": ["NYSE", "LSE"]},
            FakeResponse(200, json_body={"clocks": [{"market": {"acronym": "NYSE"}}]}),
        )
        _, url, kw = _req(session)
        assert url == f"{PAPER_BASE}/v3/clock"
        assert kw["params"] == {"markets": "NYSE,LSE"}
        assert len(result["clocks"]) == 1

    def test_market_calendar(self):
        session, result = _call(
            "alpaca.get_market_calendar",
            {"market": "NYSE", "start": "2026-01-02"},
            FakeResponse(
                200,
                json_body={"market": {"mic": "XNYS"}, "calendar": [{"date": "x"}]},
            ),
        )
        _, url, kw = _req(session)
        assert url.endswith("/v3/calendar/NYSE")
        assert kw["params"] == {"start": "2026-01-02"}
        assert result["market"]["mic"] == "XNYS"

    def test_legacy_calendar_date_type(self):
        session, _ = _call(
            "alpaca.get_calendar",
            {"date_type": "SETTLEMENT"},
            FakeResponse(200, json_body=[]),
        )
        assert _req(session)[2]["params"] == {"date_type": "SETTLEMENT"}


# ---- crypto funding ---------------------------------------------------------


class TestCryptoFunding:
    def test_list_wallets_sends_no_asset(self):
        session, result = _call(
            "alpaca.list_crypto_wallets",
            {"asset": "USDC"},
            FakeResponse(200, json_body=[{"address": "addr", "asset_id": "a1"}]),
        )
        method, url, kw = _req(session)
        assert method == "GET"
        assert url.endswith("/v2/wallets")
        assert not kw.get("params")
        assert result == {"wallets": [{"address": "addr", "asset_id": "a1"}]}

    def test_get_or_create_wallet(self):
        session, result = _call(
            "alpaca.get_or_create_crypto_wallet",
            {"asset": "USDC", "chain": "SOL"},
            FakeResponse(200, json_body={"address": "addr", "chain": "SOL"}),
        )
        _, url, kw = _req(session)
        assert url.endswith("/v2/wallets")
        assert kw["params"] == {"asset": "USDC", "chain": "SOL"}
        assert result == {"wallet": {"address": "addr", "chain": "SOL"}}

    def test_get_or_create_wallet_requires_asset(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("alpaca.get_or_create_crypto_wallet", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_wallet_creation_not_in_default_scope(self):
        from capabilities import CAPABILITIES

        for opt in CAPABILITIES[0]["scope_options"]:
            if "alpaca.get_or_create_crypto_wallet" in opt["capabilities"]:
                assert opt["default"] is False

    def test_list_transfers(self):
        session, result = _call(
            "alpaca.list_crypto_transfers",
            {},
            FakeResponse(200, json_body=[{"id": "t1"}]),
        )
        assert _req(session)[1].endswith("/v2/wallets/transfers")
        assert result["transfers"][0]["id"] == "t1"

    def test_get_transfer(self):
        session, result = _call(
            "alpaca.get_crypto_transfer",
            {"transfer_id": "t1"},
            FakeResponse(200, json_body={"id": "t1", "status": "COMPLETE"}),
        )
        assert _req(session)[1].endswith("/v2/wallets/transfers/t1")
        assert result["transfer"]["status"] == "COMPLETE"

    def test_list_whitelists(self):
        session, result = _call(
            "alpaca.list_whitelisted_addresses",
            {},
            FakeResponse(200, json_body=[{"id": "w1", "address": "0x1"}]),
        )
        assert _req(session)[1].endswith("/v2/wallets/whitelists")
        assert result["addresses"][0]["address"] == "0x1"

    def test_create_whitelist(self):
        session, result = _call(
            "alpaca.create_whitelisted_address",
            {
                "address": "0x1",
                "asset": "ETH",
                "travel_rule_info": {"beneficiary_is_self_hosted": True},
            },
            FakeResponse(200, json_body={"id": "w1", "status": "PENDING"}),
        )
        method, url, kw = _req(session)
        assert method == "POST"
        assert url.endswith("/v2/wallets/whitelists")
        assert kw["json"] == {
            "address": "0x1",
            "asset": "ETH",
            "travel_rule_info": {"beneficiary_is_self_hosted": True},
        }
        assert result["address"]["status"] == "PENDING"

    def test_delete_whitelist(self):
        session, result = _call(
            "alpaca.delete_whitelisted_address",
            {"whitelisted_address_id": "w1"},
            FakeResponse(200, text=""),
        )
        method, url, _ = _req(session)
        assert method == "DELETE"
        assert url.endswith("/v2/wallets/whitelists/w1")
        assert result["deleted"] is True

    def test_update_travel_rule(self):
        session, _ = _call(
            "alpaca.update_whitelisted_address_travel_rule",
            {
                "whitelisted_address_id": "w1",
                "travel_rule_info": {"beneficiary_vasp_id": "did:x"},
            },
            FakeResponse(200, json_body={"id": "w1"}),
        )
        method, url, kw = _req(session)
        assert method == "PATCH"
        assert url.endswith("/v2/wallets/whitelists/w1/travel-rule-info")
        assert kw["json"] == {"travel_rule_info": {"beneficiary_vasp_id": "did:x"}}

    def test_fee_estimate(self):
        session, result = _call(
            "alpaca.estimate_crypto_transfer_fee",
            {"asset": "ETH", "from_address": "a", "to_address": "b", "amount": "1"},
            FakeResponse(200, json_body={"fee": "0.01", "network_fee": "0.002"}),
        )
        _, url, kw = _req(session)
        assert url.endswith("/v2/wallets/fees/estimate")
        assert kw["params"]["to_address"] == "b"
        assert result == {"fee": "0.01", "network_fee": "0.002"}

    def test_fee_estimate_requires_all_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "alpaca.estimate_crypto_transfer_fee", {"asset": "ETH"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_search_vasps_maps_param_names(self):
        session, result = _call(
            "alpaca.search_vasps",
            {"q": "coinbase", "email_domain": "coinbase.com", "per_page": 5},
            FakeResponse(200, json_body={"vasps": [{"did": "did:1"}], "total": 1}),
        )
        _, url, kw = _req(session)
        assert url.endswith("/v2/wallets/travel-rule/vasps")
        assert kw["params"] == {
            "q": "coinbase",
            "per_page": "5",
            "emailDomain": "coinbase.com",
        }
        assert result["vasps"][0]["did"] == "did:1"
        assert result["total"] == 1


# ---- short-sale locates -----------------------------------------------------


class TestLocates:
    def test_list(self):
        session, result = _call(
            "alpaca.list_locates",
            {"status": "active", "symbol": "GME", "environment": "live"},
            FakeResponse(
                200, json_body={"locates": [{"id": "l1"}], "next_page_token": None}
            ),
        )
        _, url, kw = _req(session)
        assert url == f"{LIVE_BASE}/v1/locates"
        assert kw["params"] == {"status": "active", "symbol": "GME"}
        assert result["locates"][0]["id"] == "l1"

    def test_create_sends_idempotency_key(self):
        session, result = _call(
            "alpaca.create_locate",
            {"symbol": "gme", "qty": 200, "limit_price": 0.05, "idempotency_key": "k1"},
            FakeResponse(201, json_body={"id": "l1", "status": "active"}),
        )
        method, url, kw = _req(session)
        assert method == "POST"
        assert url.endswith("/v1/locates")
        assert kw["headers"]["Idempotency-Key"] == "k1"
        assert kw["json"] == {"symbol": "GME", "qty": 200, "limit_price": "0.05"}
        assert result == {
            "locate": {"id": "l1", "status": "active"},
            "idempotency_key": "k1",
        }

    def test_create_generates_idempotency_key(self):
        session, result = _call(
            "alpaca.create_locate",
            {"symbol": "GME", "qty": 100},
            FakeResponse(201, json_body={"id": "l1"}),
        )
        key = _req(session)[2]["headers"]["Idempotency-Key"]
        assert uuid.UUID(key).version == 4
        assert result["idempotency_key"] == key

    @pytest.mark.parametrize(
        "params",
        [
            {"symbol": "GME", "qty": "abc"},
            {"symbol": "GME", "qty": 150.7},
            {"symbol": "GME", "qty": 99},
            {"symbol": "GME", "qty": True},
            {"symbol": "GME", "qty": 100, "all_or_none": "false"},
        ],
    )
    def test_create_rejects_bad_input(self, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("alpaca.create_locate", params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_accepts_digit_string_qty(self):
        session, _ = _call(
            "alpaca.create_locate",
            {"symbol": "GME", "qty": "200", "all_or_none": False},
            FakeResponse(201, json_body={"id": "l1"}),
        )
        assert _req(session)[2]["json"] == {
            "symbol": "GME",
            "qty": 200,
            "all_or_none": False,
        }

    def test_get(self):
        session, result = _call(
            "alpaca.get_locate",
            {"locate_id": "l1"},
            FakeResponse(200, json_body={"id": "l1"}),
        )
        assert _req(session)[1].endswith("/v1/locates/l1")
        assert result["locate"]["id"] == "l1"

    def test_quotes(self):
        session, result = _call(
            "alpaca.get_locate_quotes",
            {"symbols": ["GME", "AMC"]},
            FakeResponse(200, json_body={"quotes": [{"symbol": "GME"}], "errors": []}),
        )
        _, url, kw = _req(session)
        assert url.endswith("/v1/locates/quotes")
        assert kw["params"] == {"symbols": "GME,AMC"}
        assert result["quotes"][0]["symbol"] == "GME"


# ---- market data ------------------------------------------------------------

DATA_BASE = "https://data.alpaca.markets"


class TestMarketData:
    def test_stock_bars(self):
        session, result = _call(
            "alpaca.get_stock_bars",
            {
                "symbols": ["AAPL", "MSFT"],
                "timeframe": "1Day",
                "limit": 2,
                "feed": "iex",
                "environment": "live",
            },
            FakeResponse(
                200,
                json_body={
                    "bars": {"AAPL": [{"c": 1}]},
                    "next_page_token": "n",
                    "currency": "USD",
                },
            ),
        )
        method, url, kw = _req(session)
        assert method == "GET"
        assert url == f"{DATA_BASE}/v2/stocks/bars"
        assert kw["params"] == {
            "symbols": "AAPL,MSFT",
            "timeframe": "1Day",
            "limit": "2",
            "feed": "iex",
        }
        assert kw["headers"]["APCA-API-KEY-ID"] == "K"
        assert result == {
            "bars": {"AAPL": [{"c": 1}]},
            "next_page_token": "n",
            "currency": "USD",
        }

    def test_required_params_checked(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "alpaca.get_stock_bars", {"symbols": ["AAPL"]}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_latest_stock_quote(self):
        session, result = _call(
            "alpaca.get_latest_stock_quote",
            {"symbols": ["AAPL"]},
            FakeResponse(200, json_body={"quotes": {"AAPL": {"bp": 1}}}),
        )
        assert _req(session)[1] == f"{DATA_BASE}/v2/stocks/quotes/latest"
        assert result["quotes"]["AAPL"]["bp"] == 1

    def test_stock_snapshots_wrapped(self):
        session, result = _call(
            "alpaca.get_stock_snapshots",
            {"symbols": ["AAPL"]},
            FakeResponse(200, json_body={"AAPL": {"latestTrade": {"p": 1}}}),
        )
        assert _req(session)[1].endswith("/v2/stocks/snapshots")
        assert result == {"snapshots": {"AAPL": {"latestTrade": {"p": 1}}}}

    def test_stock_condition_codes_path(self):
        session, result = _call(
            "alpaca.get_stock_condition_codes",
            {"ticktype": "trade", "tape": "A"},
            FakeResponse(200, json_body={"@": "Regular Sale"}),
        )
        _, url, kw = _req(session)
        assert url == f"{DATA_BASE}/v2/stocks/meta/conditions/trade"
        assert kw["params"] == {"tape": "A"}
        assert result == {"conditions": {"@": "Regular Sale"}}

    def test_stock_exchange_codes(self):
        session, result = _call(
            "alpaca.get_stock_exchange_codes",
            {},
            FakeResponse(200, json_body={"V": "IEX"}),
        )
        assert _req(session)[1].endswith("/v2/stocks/meta/exchanges")
        assert result == {"exchanges": {"V": "IEX"}}

    def test_option_chain(self):
        session, result = _call(
            "alpaca.get_option_chain",
            {"underlying_symbol": "AAPL", "type": "put", "feed": "indicative"},
            FakeResponse(
                200, json_body={"snapshots": {"X": {}}, "next_page_token": None}
            ),
        )
        _, url, kw = _req(session)
        assert url == f"{DATA_BASE}/v1beta1/options/snapshots/AAPL"
        assert kw["params"] == {"feed": "indicative", "type": "put"}
        assert result["snapshots"] == {"X": {}}

    def test_option_bars(self):
        session, _ = _call(
            "alpaca.get_option_bars",
            {"symbols": ["AAPL250620C00100000"], "timeframe": "1Hour"},
            FakeResponse(200, json_body={"bars": {}}),
        )
        assert _req(session)[1].endswith("/v1beta1/options/bars")

    def test_crypto_bars_default_loc(self):
        session, result = _call(
            "alpaca.get_crypto_bars",
            {"symbols": ["BTC/USD"], "timeframe": "1Min"},
            FakeResponse(200, json_body={"bars": {"BTC/USD": []}}),
        )
        _, url, kw = _req(session)
        assert url == f"{DATA_BASE}/v1beta3/crypto/us/bars"
        assert kw["params"] == {"symbols": "BTC/USD", "timeframe": "1Min"}
        assert result["bars"] == {"BTC/USD": []}

    def test_crypto_orderbook_custom_loc(self):
        session, result = _call(
            "alpaca.get_latest_crypto_orderbook",
            {"symbols": ["BTC/USD"], "loc": "eu-1"},
            FakeResponse(200, json_body={"orderbooks": {"BTC/USD": {"a": []}}}),
        )
        assert _req(session)[1].endswith("/v1beta3/crypto/eu-1/latest/orderbooks")
        assert "BTC/USD" in result["orderbooks"]

    def test_crypto_loc_cannot_escape_path(self):
        session, _ = _call(
            "alpaca.get_crypto_snapshots",
            {"symbols": ["BTC/USD"], "loc": "../../v2/account"},
            FakeResponse(200, json_body={"snapshots": {}}),
        )
        url = _req(session)[1]
        assert url.startswith(DATA_BASE)
        assert "/v1beta3/crypto/..%2F..%2Fv2%2Faccount/snapshots" in url

    def test_fixed_income_quotes(self):
        session, result = _call(
            "alpaca.get_latest_fixed_income_quotes",
            {"isins": ["US912797KJ59"], "trade_size": 100},
            FakeResponse(200, json_body={"quotes": {"US912797KJ59": {}}}),
        )
        _, url, kw = _req(session)
        assert url.endswith("/v1beta1/fixed_income/latest/quotes")
        assert kw["params"] == {"isins": "US912797KJ59", "trade_size": "100"}
        assert "US912797KJ59" in result["quotes"]

    def test_most_actives(self):
        session, result = _call(
            "alpaca.get_most_active_stocks",
            {"by": "trades", "top": 5},
            FakeResponse(
                200, json_body={"most_actives": [{"symbol": "X"}], "last_updated": "t"}
            ),
        )
        _, url, kw = _req(session)
        assert url.endswith("/v1beta1/screener/stocks/most-actives")
        assert kw["params"] == {"by": "trades", "top": "5"}
        assert result["most_actives"][0]["symbol"] == "X"

    def test_movers(self):
        session, result = _call(
            "alpaca.get_top_movers",
            {"market_type": "crypto"},
            FakeResponse(
                200, json_body={"gainers": [], "losers": [], "market_type": "crypto"}
            ),
        )
        assert _req(session)[1].endswith("/v1beta1/screener/crypto/movers")
        assert result["market_type"] == "crypto"

    def test_news(self):
        session, result = _call(
            "alpaca.get_news",
            {"symbols": ["AAPL"], "include_content": False, "limit": 5},
            FakeResponse(200, json_body={"news": [{"id": 1}], "next_page_token": "n"}),
        )
        _, url, kw = _req(session)
        assert url == f"{DATA_BASE}/v1beta1/news"
        assert kw["params"] == {
            "symbols": "AAPL",
            "include_content": "false",
            "limit": "5",
        }
        assert result == {"news": [{"id": 1}], "next_page_token": "n"}

    def test_corporate_actions(self):
        session, result = _call(
            "alpaca.list_corporate_actions",
            {"symbols": ["AAPL"], "types": ["cash_dividend", "forward_split"]},
            FakeResponse(
                200,
                json_body={"corporate_actions": {"cash_dividends": []}},
            ),
        )
        _, url, kw = _req(session)
        assert url == f"{DATA_BASE}/v1/corporate-actions"
        assert kw["params"] == {
            "symbols": "AAPL",
            "types": "cash_dividend,forward_split",
        }
        assert result["corporate_actions"] == {"cash_dividends": []}
        assert result["next_page_token"] is None

    def test_auction_feed_is_sip_only(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "alpaca.get_stock_auctions"
        )
        assert cap["parameter_schema"]["properties"]["feed"]["enum"] == ["sip"]

    def test_market_data_scope_matches_data_handlers(self):
        from adapter import _MARKET_DATA
        from capabilities import CAPABILITIES

        scope = next(
            o
            for o in CAPABILITIES[0]["scope_options"]
            if o["scope"] == "alpaca_market_data"
        )
        assert set(scope["capabilities"]) == set(_MARKET_DATA)

    def test_upstream_403_maps_to_invalid_token(self):
        session = fake_session([FakeResponse(403, text="subscription required")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "alpaca.get_stock_trades",
                {"symbols": ["AAPL"], "feed": "sip"},
                _credentials(),
            )
        assert exc.value.code == "INVALID_TOKEN"
