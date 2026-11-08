"""Tests for the Binance Spot adapter."""

import hashlib
import hmac
import uuid
from urllib.parse import parse_qs, urlparse

import pytest
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
)
from clawband_connector.testing import FakeResponse, fake_session

from adapter import LIVE_BASE, TESTNET_BASE, US_BASE, BinanceAdapter
from capabilities import CAPABILITIES


def _adapter_with(session, *, now_ms: int = 1_700_000_000_000) -> BinanceAdapter:
    adapter = BinanceAdapter()
    bound = session
    adapter._http_factory = lambda base, session=None: HTTPClient(
        base_url=base, session=bound, backoff_base=0, backoff_max=0
    )
    adapter._now_ms = lambda: now_ms
    return adapter


def _credentials(**overrides) -> dict:
    base = {"api_key": "K", "secret_key": "S"}
    base.update(overrides)
    return base


def _captured_query(session) -> dict:
    """Decompose the URL the test session received into a query dict."""
    url = session.request.call_args.args[1]
    qs = urlparse(url).query
    return {k: v[0] for k, v in parse_qs(qs).items()}


# ---- environment + signing -------------------------------------------------


class TestEnvironment:
    def test_live_default(self):
        session = fake_session([FakeResponse(200, json_body={"balances": []})])
        adapter = _adapter_with(session)
        adapter.execute("binance.get_account", {}, _credentials())
        assert session.request.call_args.args[1].startswith(LIVE_BASE)

    def test_us(self):
        session = fake_session([FakeResponse(200, json_body={"balances": []})])
        adapter = _adapter_with(session)
        adapter.execute("binance.get_account", {"environment": "us"}, _credentials())
        assert session.request.call_args.args[1].startswith(US_BASE)

    def test_testnet(self):
        session = fake_session([FakeResponse(200, json_body={"balances": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "binance.get_account", {"environment": "testnet"}, _credentials()
        )
        assert session.request.call_args.args[1].startswith(TESTNET_BASE)

    def test_signature_appended(self):
        session = fake_session([FakeResponse(200, json_body={"balances": []})])
        adapter = _adapter_with(session, now_ms=1_700_000_000_000)
        adapter.execute("binance.get_account", {}, _credentials())
        q = _captured_query(session)
        assert q["timestamp"] == "1700000000000"
        assert q["recvWindow"] == "5000"
        assert "signature" in q
        # Recompute signature locally and verify.
        from urllib.parse import urlencode

        ordered = sorted({k: v for k, v in q.items() if k != "signature"}.items())
        msg = urlencode(ordered)
        expected = hmac.new(b"S", msg.encode(), hashlib.sha256).hexdigest()
        assert q["signature"] == expected
        # API key header.
        headers = session.request.call_args.kwargs["headers"]
        assert headers["X-MBX-APIKEY"] == "K"

    def test_missing_credentials(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("binance.get_account", {}, {})
        assert exc.value.code == BAD_REQUEST


# ---- account / balances ----------------------------------------------------


class TestVerify:
    def test_verify_probes_account_once(self):
        session = fake_session([FakeResponse(200, json_body={"balances": []})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "binance.get_account"
        assert session.request.call_count == 1
        method, url = session.request.call_args.args[:2]
        assert method == "GET"
        assert url.startswith(f"{LIVE_BASE}/api/v3/account?")

    def test_verify_401_no_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"code": -2015, "msg": "Invalid API-key"})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_read_only(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "binance.get_account"
        )
        assert not cap.get("destructive")


class TestAccount:
    def test_filters_zero_balances(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "makerCommission": 10,
                        "balances": [
                            {"asset": "BTC", "free": "0.5", "locked": "0"},
                            {"asset": "ETH", "free": "0", "locked": "0"},
                            {"asset": "USDT", "free": "100", "locked": "0"},
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("binance.get_account", {}, _credentials())
        assets = [b["asset"] for b in result["balances"]]
        assert "BTC" in assets and "USDT" in assets
        assert "ETH" not in assets


# ---- orders ----------------------------------------------------------------


class TestOrders:
    def test_list_open(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "symbol": "BTCUSDT",
                            "orderId": 1,
                            "clientOrderId": "c1",
                            "price": "60000",
                            "origQty": "0.001",
                            "executedQty": "0",
                            "status": "NEW",
                            "type": "LIMIT",
                            "side": "BUY",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "binance.list_open_orders",
            {"symbol": "BTCUSDT"},
            _credentials(),
        )
        assert result["orders"][0]["symbol"] == "BTCUSDT"
        q = _captured_query(session)
        assert q["symbol"] == "BTCUSDT"

    def test_create_limit(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "symbol": "BTCUSDT",
                        "orderId": 999,
                        "clientOrderId": "c1",
                        "status": "NEW",
                        "side": "BUY",
                        "type": "LIMIT",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "binance.create_order",
            {
                "symbol": "BTCUSDT",
                "side": "BUY",
                "type": "LIMIT",
                "time_in_force": "GTC",
                "quantity": 0.001,
                "price": 60000,
                "new_client_order_id": "c1",
            },
            _credentials(),
        )
        assert result["order"]["order_id"] == 999
        q = _captured_query(session)
        assert q["symbol"] == "BTCUSDT"
        assert q["side"] == "BUY"
        assert q["type"] == "LIMIT"
        assert q["timeInForce"] == "GTC"
        assert q["quantity"] == "0.001"
        assert q["price"] == "60000"
        assert q["newClientOrderId"] == "c1"

    def test_create_bad_side(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "binance.create_order",
                {"symbol": "BTCUSDT", "side": "long", "type": "MARKET", "quantity": 1},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_cancel_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "binance.cancel_order", {"symbol": "BTCUSDT"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_cancel(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"symbol": "BTCUSDT", "orderId": 1, "status": "CANCELED"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "binance.cancel_order",
            {"symbol": "BTCUSDT", "order_id": 1},
            _credentials(),
        )
        assert result["order"]["status"] == "CANCELED"


# ---- public endpoints ------------------------------------------------------


class TestPublic:
    def test_exchange_info(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "timezone": "UTC",
                        "serverTime": 1_700_000_000_000,
                        "symbols": [{"symbol": "BTCUSDT"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("binance.exchange_info", {}, _credentials())
        assert result["symbols"][0]["symbol"] == "BTCUSDT"

    def test_klines_projection(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        [
                            1700000000000,
                            "60000",
                            "60100",
                            "59900",
                            "60050",
                            "1.234",
                            1700000059999,
                            "74050",
                            10,
                            "0.5",
                            "30000",
                            "0",
                        ]
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "binance.get_klines",
            {"symbol": "BTCUSDT", "interval": "1m"},
            _credentials(),
        )
        assert result["klines"][0]["close"] == "60050"
        assert result["klines"][0]["trades"] == 10


def _sent_query(session) -> dict:
    """Query params from the URL (signed calls) and the params kwarg (public)."""
    query = _captured_query(session)
    query.update(session.request.call_args.kwargs.get("params") or {})
    return query


# ---- declared routes -------------------------------------------------------

# (capability, method, path, params, expected query subset, result key, shape, signed)
CASES = [
    ("binance.ping", "GET", "/api/v3/ping", {}, {}, "result", "raw", False),
    ("binance.get_server_time", "GET", "/api/v3/time", {}, {}, "result", "raw", False),
    (
        "binance.get_execution_rules",
        "GET",
        "/api/v3/executionRules",
        {},
        {},
        "execution_rules",
        "raw",
        False,
    ),
    (
        "binance.get_depth",
        "GET",
        "/api/v3/depth",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "depth",
        "raw",
        False,
    ),
    (
        "binance.get_recent_trades",
        "GET",
        "/api/v3/trades",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "trades",
        "raw",
        False,
    ),
    (
        "binance.get_historical_trades",
        "GET",
        "/api/v3/historicalTrades",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "trades",
        "raw",
        False,
    ),
    (
        "binance.get_historical_block_trades",
        "GET",
        "/api/v3/historicalBlockTrades",
        {"symbol": "BTCUSDT", "from_id": 7},
        {"symbol": "BTCUSDT", "fromId": "7"},
        "trades",
        "raw",
        False,
    ),
    (
        "binance.get_agg_trades",
        "GET",
        "/api/v3/aggTrades",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "trades",
        "raw",
        False,
    ),
    (
        "binance.get_ui_klines",
        "GET",
        "/api/v3/uiKlines",
        {"symbol": "BTCUSDT", "interval": "1h"},
        {"symbol": "BTCUSDT", "interval": "1h"},
        "klines",
        "klines",
        False,
    ),
    (
        "binance.get_avg_price",
        "GET",
        "/api/v3/avgPrice",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "avg_price",
        "raw",
        False,
    ),
    (
        "binance.get_trading_day_ticker",
        "GET",
        "/api/v3/ticker/tradingDay",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "ticker",
        "raw",
        False,
    ),
    (
        "binance.get_ticker_price",
        "GET",
        "/api/v3/ticker/price",
        {},
        {},
        "ticker",
        "raw",
        False,
    ),
    (
        "binance.get_book_ticker",
        "GET",
        "/api/v3/ticker/bookTicker",
        {},
        {},
        "ticker",
        "raw",
        False,
    ),
    (
        "binance.get_rolling_window_ticker",
        "GET",
        "/api/v3/ticker",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "ticker",
        "raw",
        False,
    ),
    (
        "binance.get_reference_price",
        "GET",
        "/api/v3/referencePrice",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "reference_price",
        "raw",
        False,
    ),
    (
        "binance.get_reference_price_calculation",
        "GET",
        "/api/v3/referencePrice/calculation",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "calculation",
        "raw",
        False,
    ),
    (
        "binance.get_order_list",
        "GET",
        "/api/v3/orderList",
        {"order_list_id": 5},
        {"orderListId": "5"},
        "order_list",
        "raw",
        True,
    ),
    (
        "binance.list_all_order_lists",
        "GET",
        "/api/v3/allOrderList",
        {},
        {},
        "order_lists",
        "raw",
        True,
    ),
    (
        "binance.list_open_order_lists",
        "GET",
        "/api/v3/openOrderList",
        {},
        {},
        "order_lists",
        "raw",
        True,
    ),
    (
        "binance.get_order_rate_limit",
        "GET",
        "/api/v3/rateLimit/order",
        {},
        {},
        "rate_limits",
        "raw",
        True,
    ),
    (
        "binance.list_prevented_matches",
        "GET",
        "/api/v3/myPreventedMatches",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "prevented_matches",
        "raw",
        True,
    ),
    (
        "binance.list_allocations",
        "GET",
        "/api/v3/myAllocations",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "allocations",
        "raw",
        True,
    ),
    (
        "binance.get_commission_rates",
        "GET",
        "/api/v3/account/commission",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "commission",
        "raw",
        True,
    ),
    (
        "binance.list_order_amendments",
        "GET",
        "/api/v3/order/amendments",
        {"symbol": "BTCUSDT", "order_id": 42},
        {"symbol": "BTCUSDT", "orderId": "42"},
        "amendments",
        "raw",
        True,
    ),
    (
        "binance.get_symbol_filters",
        "GET",
        "/api/v3/myFilters",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "filters",
        "raw",
        True,
    ),
    (
        "binance.test_create_order",
        "POST",
        "/api/v3/order/test",
        {"symbol": "BTCUSDT", "side": "BUY", "type": "MARKET"},
        {"symbol": "BTCUSDT", "side": "BUY", "type": "MARKET"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.cancel_open_orders",
        "DELETE",
        "/api/v3/openOrders",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "orders",
        "raw",
        True,
    ),
    (
        "binance.cancel_replace_order",
        "POST",
        "/api/v3/order/cancelReplace",
        {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "type": "LIMIT",
            "cancel_replace_mode": "STOP_ON_FAILURE",
            "cancel_order_id": 9,
        },
        {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "type": "LIMIT",
            "cancelReplaceMode": "STOP_ON_FAILURE",
            "cancelOrderId": "9",
        },
        "result",
        "raw",
        True,
    ),
    (
        "binance.amend_order",
        "PUT",
        "/api/v3/order/amend/keepPriority",
        {"symbol": "BTCUSDT", "new_qty": "0.005", "order_id": 42},
        {"symbol": "BTCUSDT", "newQty": "0.005", "orderId": "42"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.create_oco_order_list",
        "POST",
        "/api/v3/orderList/oco",
        {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "quantity": "0.01",
            "above_type": "LIMIT_MAKER",
            "below_type": "STOP_LOSS",
        },
        {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "quantity": "0.01",
            "aboveType": "LIMIT_MAKER",
            "belowType": "STOP_LOSS",
        },
        "order_list",
        "raw",
        True,
    ),
    (
        "binance.create_oto_order_list",
        "POST",
        "/api/v3/orderList/oto",
        {
            "symbol": "BTCUSDT",
            "working_type": "LIMIT",
            "working_side": "BUY",
            "working_price": "60000",
            "working_quantity": "0.01",
            "pending_type": "LIMIT",
            "pending_side": "SELL",
            "pending_quantity": "0.01",
        },
        {
            "symbol": "BTCUSDT",
            "workingType": "LIMIT",
            "workingSide": "BUY",
            "workingPrice": "60000",
            "workingQuantity": "0.01",
            "pendingType": "LIMIT",
            "pendingSide": "SELL",
            "pendingQuantity": "0.01",
        },
        "order_list",
        "raw",
        True,
    ),
    (
        "binance.create_otoco_order_list",
        "POST",
        "/api/v3/orderList/otoco",
        {
            "symbol": "BTCUSDT",
            "working_type": "LIMIT",
            "working_side": "BUY",
            "working_price": "60000",
            "working_quantity": "0.01",
            "pending_side": "SELL",
            "pending_quantity": "0.01",
            "pending_above_type": "LIMIT_MAKER",
        },
        {
            "symbol": "BTCUSDT",
            "workingType": "LIMIT",
            "workingSide": "BUY",
            "workingPrice": "60000",
            "workingQuantity": "0.01",
            "pendingSide": "SELL",
            "pendingQuantity": "0.01",
            "pendingAboveType": "LIMIT_MAKER",
        },
        "order_list",
        "raw",
        True,
    ),
    (
        "binance.create_opo_order_list",
        "POST",
        "/api/v3/orderList/opo",
        {
            "symbol": "BTCUSDT",
            "working_type": "LIMIT",
            "working_side": "BUY",
            "working_price": "60000",
            "working_quantity": "0.01",
            "pending_type": "LIMIT",
            "pending_side": "SELL",
        },
        {
            "symbol": "BTCUSDT",
            "workingType": "LIMIT",
            "workingSide": "BUY",
            "workingPrice": "60000",
            "workingQuantity": "0.01",
            "pendingType": "LIMIT",
            "pendingSide": "SELL",
        },
        "order_list",
        "raw",
        True,
    ),
    (
        "binance.create_opoco_order_list",
        "POST",
        "/api/v3/orderList/opoco",
        {
            "symbol": "BTCUSDT",
            "working_type": "LIMIT",
            "working_side": "BUY",
            "working_price": "60000",
            "working_quantity": "0.01",
            "pending_side": "SELL",
            "pending_above_type": "LIMIT_MAKER",
        },
        {
            "symbol": "BTCUSDT",
            "workingType": "LIMIT",
            "workingSide": "BUY",
            "workingPrice": "60000",
            "workingQuantity": "0.01",
            "pendingSide": "SELL",
            "pendingAboveType": "LIMIT_MAKER",
        },
        "order_list",
        "raw",
        True,
    ),
    (
        "binance.cancel_order_list",
        "DELETE",
        "/api/v3/orderList",
        {"symbol": "BTCUSDT", "order_list_id": 5},
        {"symbol": "BTCUSDT", "orderListId": "5"},
        "order_list",
        "raw",
        True,
    ),
    (
        "binance.create_sor_order",
        "POST",
        "/api/v3/sor/order",
        {"symbol": "BTCUSDT", "side": "BUY", "type": "LIMIT", "quantity": "0.01"},
        {"symbol": "BTCUSDT", "side": "BUY", "type": "LIMIT", "quantity": "0.01"},
        "order",
        "raw",
        True,
    ),
    (
        "binance.test_create_sor_order",
        "POST",
        "/api/v3/sor/order/test",
        {"symbol": "BTCUSDT", "side": "BUY", "type": "LIMIT", "quantity": "0.01"},
        {"symbol": "BTCUSDT", "side": "BUY", "type": "LIMIT", "quantity": "0.01"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.get_system_status",
        "GET",
        "/sapi/v1/system/status",
        {},
        {},
        "status",
        "raw",
        False,
    ),
    (
        "binance.get_delist_schedule",
        "GET",
        "/sapi/v1/spot/delist-schedule",
        {},
        {},
        "schedule",
        "raw",
        False,
    ),
    (
        "binance.list_open_symbols",
        "GET",
        "/sapi/v1/spot/open-symbol-list",
        {},
        {},
        "listings",
        "raw",
        False,
    ),
    (
        "binance.list_asset_tags",
        "GET",
        "/sapi/v1/spot/asset/tags",
        {},
        {},
        "tags",
        "raw",
        False,
    ),
    (
        "binance.get_account_status",
        "GET",
        "/sapi/v1/account/status",
        {},
        {},
        "status",
        "raw",
        True,
    ),
    (
        "binance.get_api_trading_status",
        "GET",
        "/sapi/v1/account/apiTradingStatus",
        {},
        {},
        "status",
        "raw",
        True,
    ),
    (
        "binance.get_account_info",
        "GET",
        "/sapi/v1/account/info",
        {},
        {},
        "account",
        "raw",
        True,
    ),
    (
        "binance.get_api_key_permissions",
        "GET",
        "/sapi/v1/account/apiRestrictions",
        {},
        {},
        "permissions",
        "raw",
        True,
    ),
    (
        "binance.get_account_snapshot",
        "GET",
        "/sapi/v1/accountSnapshot",
        {"type": "SPOT"},
        {"type": "SPOT"},
        "snapshot",
        "raw",
        True,
    ),
    (
        "binance.list_coins",
        "GET",
        "/sapi/v1/capital/config/getall",
        {},
        {},
        "coins",
        "raw",
        True,
    ),
    (
        "binance.get_deposit_address",
        "GET",
        "/sapi/v1/capital/deposit/address",
        {"coin": "BTC"},
        {"coin": "BTC"},
        "address",
        "raw",
        True,
    ),
    (
        "binance.list_deposit_addresses",
        "GET",
        "/sapi/v1/capital/deposit/address/list",
        {"coin": "BTC"},
        {"coin": "BTC"},
        "addresses",
        "raw",
        True,
    ),
    (
        "binance.get_deposit_history",
        "GET",
        "/sapi/v1/capital/deposit/hisrec",
        {},
        {},
        "deposits",
        "raw",
        True,
    ),
    (
        "binance.list_withdraw_addresses",
        "GET",
        "/sapi/v1/capital/withdraw/address/list",
        {},
        {},
        "addresses",
        "raw",
        True,
    ),
    (
        "binance.get_withdraw_quota",
        "GET",
        "/sapi/v1/capital/withdraw/quota",
        {},
        {},
        "quota",
        "raw",
        True,
    ),
    (
        "binance.get_withdraw_history",
        "GET",
        "/sapi/v1/capital/withdraw/history",
        {},
        {},
        "withdrawals",
        "raw",
        True,
    ),
    (
        "binance.get_asset_detail",
        "GET",
        "/sapi/v1/asset/assetDetail",
        {},
        {},
        "assets",
        "raw",
        True,
    ),
    (
        "binance.get_trade_fee",
        "GET",
        "/sapi/v1/asset/tradeFee",
        {},
        {},
        "fees",
        "raw",
        True,
    ),
    (
        "binance.list_asset_dividends",
        "GET",
        "/sapi/v1/asset/assetDividend",
        {},
        {},
        "dividends",
        "raw",
        True,
    ),
    (
        "binance.list_dust_log",
        "GET",
        "/sapi/v1/asset/dribblet",
        {},
        {},
        "dust_log",
        "raw",
        True,
    ),
    (
        "binance.list_dust_assets",
        "POST",
        "/sapi/v1/asset/dust-btc",
        {},
        {},
        "dust",
        "raw",
        True,
    ),
    (
        "binance.list_dust_convertible_assets",
        "POST",
        "/sapi/v1/asset/dust-convert/query-convertible-assets",
        {"target_asset": "BNB"},
        {"targetAsset": "BNB"},
        "dust",
        "raw",
        True,
    ),
    (
        "binance.get_funding_assets",
        "POST",
        "/sapi/v1/asset/get-funding-asset",
        {},
        {},
        "balances",
        "raw",
        True,
    ),
    (
        "binance.get_user_asset",
        "POST",
        "/sapi/v3/asset/getUserAsset",
        {},
        {},
        "balances",
        "raw",
        True,
    ),
    (
        "binance.get_wallet_balance",
        "GET",
        "/sapi/v1/asset/wallet/balance",
        {},
        {},
        "wallets",
        "raw",
        True,
    ),
    (
        "binance.list_universal_transfers",
        "GET",
        "/sapi/v1/asset/transfer",
        {"type": "MAIN_FUNDING"},
        {"type": "MAIN_FUNDING"},
        "transfers",
        "rows",
        True,
    ),
    (
        "binance.list_custody_transfers",
        "GET",
        "/sapi/v1/asset/custody/transfer-history",
        {
            "email": "sub@example.com",
            "start_time": 1700000000000,
            "end_time": 1700086400000,
        },
        {
            "email": "sub@example.com",
            "startTime": "1700000000000",
            "endTime": "1700086400000",
        },
        "transfers",
        "rows",
        True,
    ),
    (
        "binance.list_cloud_mining_transfers",
        "GET",
        "/sapi/v1/asset/ledger-transfer/cloud-mining/queryByPage",
        {"start_time": 1700000000000, "end_time": 1700086400000},
        {"startTime": "1700000000000", "endTime": "1700086400000"},
        "transfers",
        "rows",
        True,
    ),
    (
        "binance.withdraw",
        "POST",
        "/sapi/v1/capital/withdraw/apply",
        {"coin": "BTC", "address": "bc1qexample", "amount": "0.5"},
        {"coin": "BTC", "address": "bc1qexample", "amount": "0.5"},
        "withdrawal",
        "raw",
        True,
    ),
    (
        "binance.enable_fast_withdraw",
        "POST",
        "/sapi/v1/account/enableFastWithdrawSwitch",
        {},
        {},
        "result",
        "raw",
        True,
    ),
    (
        "binance.disable_fast_withdraw",
        "POST",
        "/sapi/v1/account/disableFastWithdrawSwitch",
        {},
        {},
        "result",
        "raw",
        True,
    ),
    (
        "binance.universal_transfer",
        "POST",
        "/sapi/v1/asset/transfer",
        {"type": "MAIN_FUNDING", "asset": "BTC", "amount": "0.5"},
        {"type": "MAIN_FUNDING", "asset": "BTC", "amount": "0.5"},
        "transfer",
        "raw",
        True,
    ),
    (
        "binance.dust_transfer",
        "POST",
        "/sapi/v1/asset/dust",
        {"asset": ["BTC", "ETH"]},
        {"asset": "BTC,ETH"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.dust_convert",
        "POST",
        "/sapi/v1/asset/dust-convert/convert",
        {"asset": ["BTC", "ETH"]},
        {"asset": "BTC,ETH"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.toggle_bnb_burn",
        "POST",
        "/sapi/v1/bnbBurn",
        {"spot_bnb_burn": True},
        {"spotBNBBurn": "true"},
        "settings",
        "raw",
        True,
    ),
    (
        "binance.apply_deposit_credit",
        "POST",
        "/sapi/v1/capital/deposit/credit-apply",
        {"deposit_id": 99},
        {"depositId": "99"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.list_convert_pairs",
        "GET",
        "/sapi/v1/convert/exchangeInfo",
        {"from_asset": "BTC"},
        {"fromAsset": "BTC"},
        "pairs",
        "raw",
        False,
    ),
    (
        "binance.get_convert_asset_precision",
        "GET",
        "/sapi/v1/convert/assetInfo",
        {},
        {},
        "assets",
        "raw",
        True,
    ),
    (
        "binance.get_convert_order_status",
        "GET",
        "/sapi/v1/convert/orderStatus",
        {"order_id": 42},
        {"orderId": "42"},
        "order",
        "raw",
        True,
    ),
    (
        "binance.list_convert_trades",
        "GET",
        "/sapi/v1/convert/tradeFlow",
        {"start_time": 1700000000000, "end_time": 1700086400000},
        {"startTime": "1700000000000", "endTime": "1700086400000"},
        "trades",
        "raw",
        True,
    ),
    (
        "binance.list_convert_limit_orders",
        "GET",
        "/sapi/v1/convert/limit/queryOpenOrders",
        {},
        {},
        "orders",
        "raw",
        True,
    ),
    (
        "binance.get_convert_quote",
        "POST",
        "/sapi/v1/convert/getQuote",
        {"from_asset": "BTC", "to_asset": "USDT", "from_amount": "0.1"},
        {"fromAsset": "BTC", "toAsset": "USDT", "fromAmount": "0.1"},
        "quote",
        "raw",
        True,
    ),
    (
        "binance.accept_convert_quote",
        "POST",
        "/sapi/v1/convert/acceptQuote",
        {"quote_id": "q1"},
        {"quoteId": "q1"},
        "order",
        "raw",
        True,
    ),
    (
        "binance.place_convert_limit_order",
        "POST",
        "/sapi/v1/convert/limit/placeOrder",
        {
            "base_asset": "BTC",
            "quote_asset": "USDT",
            "limit_price": "60000",
            "side": "BUY",
            "expired_type": "1_D",
            "base_amount": "0.1",
        },
        {
            "baseAsset": "BTC",
            "quoteAsset": "USDT",
            "limitPrice": "60000",
            "side": "BUY",
            "expiredType": "1_D",
            "baseAmount": "0.1",
        },
        "order",
        "raw",
        True,
    ),
    (
        "binance.cancel_convert_limit_order",
        "POST",
        "/sapi/v1/convert/limit/cancelOrder",
        {"order_id": 42},
        {"orderId": "42"},
        "order",
        "raw",
        True,
    ),
    (
        "binance.get_earn_account",
        "GET",
        "/sapi/v1/simple-earn/account",
        {},
        {},
        "account",
        "raw",
        True,
    ),
    (
        "binance.list_earn_flexible_products",
        "GET",
        "/sapi/v1/simple-earn/flexible/list",
        {},
        {},
        "products",
        "rows",
        True,
    ),
    (
        "binance.list_earn_locked_products",
        "GET",
        "/sapi/v1/simple-earn/locked/list",
        {},
        {},
        "products",
        "rows",
        True,
    ),
    (
        "binance.list_earn_flexible_positions",
        "GET",
        "/sapi/v1/simple-earn/flexible/position",
        {},
        {},
        "positions",
        "rows",
        True,
    ),
    (
        "binance.list_earn_locked_positions",
        "GET",
        "/sapi/v1/simple-earn/locked/position",
        {},
        {},
        "positions",
        "rows",
        True,
    ),
    (
        "binance.get_earn_flexible_quota",
        "GET",
        "/sapi/v1/simple-earn/flexible/personalLeftQuota",
        {"product_id": "BTC001"},
        {"productId": "BTC001"},
        "quota",
        "raw",
        True,
    ),
    (
        "binance.get_earn_locked_quota",
        "GET",
        "/sapi/v1/simple-earn/locked/personalLeftQuota",
        {"project_id": "BTC*30"},
        {"projectId": "BTC*30"},
        "quota",
        "raw",
        True,
    ),
    (
        "binance.preview_earn_flexible_subscription",
        "GET",
        "/sapi/v1/simple-earn/flexible/subscriptionPreview",
        {"product_id": "BTC001", "amount": "0.5"},
        {"productId": "BTC001", "amount": "0.5"},
        "preview",
        "raw",
        True,
    ),
    (
        "binance.preview_earn_locked_subscription",
        "GET",
        "/sapi/v1/simple-earn/locked/subscriptionPreview",
        {"project_id": "BTC*30", "amount": "0.5"},
        {"projectId": "BTC*30", "amount": "0.5"},
        "preview",
        "raw",
        True,
    ),
    (
        "binance.list_earn_flexible_subscriptions",
        "GET",
        "/sapi/v1/simple-earn/flexible/history/subscriptionRecord",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_earn_locked_subscriptions",
        "GET",
        "/sapi/v1/simple-earn/locked/history/subscriptionRecord",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_earn_flexible_redemptions",
        "GET",
        "/sapi/v1/simple-earn/flexible/history/redemptionRecord",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_earn_locked_redemptions",
        "GET",
        "/sapi/v1/simple-earn/locked/history/redemptionRecord",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_earn_flexible_rewards",
        "GET",
        "/sapi/v1/simple-earn/flexible/history/rewardsRecord",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_earn_locked_rewards",
        "GET",
        "/sapi/v1/simple-earn/locked/history/rewardsRecord",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_earn_flexible_rate_history",
        "GET",
        "/sapi/v1/simple-earn/flexible/history/rateHistory",
        {"product_id": "BTC001"},
        {"productId": "BTC001"},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_earn_collateral_records",
        "GET",
        "/sapi/v1/simple-earn/flexible/history/collateralRecord",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_earn_arena_activities",
        "GET",
        "/sapi/v1/earn/arena/activities",
        {},
        {},
        "activities",
        "raw",
        True,
    ),
    (
        "binance.subscribe_earn_flexible",
        "POST",
        "/sapi/v1/simple-earn/flexible/subscribe",
        {"product_id": "BTC001", "amount": "0.5"},
        {"productId": "BTC001", "amount": "0.5"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.subscribe_earn_locked",
        "POST",
        "/sapi/v1/simple-earn/locked/subscribe",
        {"project_id": "BTC*30", "amount": "0.5"},
        {"projectId": "BTC*30", "amount": "0.5"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.redeem_earn_flexible",
        "POST",
        "/sapi/v1/simple-earn/flexible/redeem",
        {"product_id": "BTC001", "redeem_all": True},
        {"productId": "BTC001", "redeemAll": "true"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.redeem_earn_locked",
        "POST",
        "/sapi/v1/simple-earn/locked/redeem",
        {"position_id": "123"},
        {"positionId": "123"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.set_earn_flexible_auto_subscribe",
        "POST",
        "/sapi/v1/simple-earn/flexible/setAutoSubscribe",
        {"product_id": "BTC001", "auto_subscribe": True},
        {"productId": "BTC001", "autoSubscribe": "true"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.set_earn_locked_auto_subscribe",
        "POST",
        "/sapi/v1/simple-earn/locked/setAutoSubscribe",
        {"position_id": "123", "auto_subscribe": True},
        {"positionId": "123", "autoSubscribe": "true"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.set_earn_locked_redeem_option",
        "POST",
        "/sapi/v1/simple-earn/locked/setRedeemOption",
        {"position_id": "123", "redeem_to": "SPOT"},
        {"positionId": "123", "redeemTo": "SPOT"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.get_bfusd_account",
        "GET",
        "/sapi/v1/bfusd/account",
        {},
        {},
        "account",
        "raw",
        True,
    ),
    (
        "binance.get_bfusd_quota",
        "GET",
        "/sapi/v1/bfusd/quota",
        {},
        {},
        "quota",
        "raw",
        True,
    ),
    (
        "binance.list_bfusd_subscriptions",
        "GET",
        "/sapi/v1/bfusd/history/subscriptionHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_bfusd_redemptions",
        "GET",
        "/sapi/v1/bfusd/history/redemptionHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_bfusd_rewards",
        "GET",
        "/sapi/v1/bfusd/history/rewardsHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_bfusd_rate_history",
        "GET",
        "/sapi/v1/bfusd/history/rateHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.subscribe_bfusd",
        "POST",
        "/sapi/v1/bfusd/subscribe",
        {"asset": "USDT", "amount": "0.5"},
        {"asset": "USDT", "amount": "0.5"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.redeem_bfusd",
        "POST",
        "/sapi/v1/bfusd/redeem",
        {"amount": "0.5", "type": "FAST"},
        {"amount": "0.5", "type": "FAST"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.get_rwusd_account",
        "GET",
        "/sapi/v1/rwusd/account",
        {},
        {},
        "account",
        "raw",
        True,
    ),
    (
        "binance.get_rwusd_quota",
        "GET",
        "/sapi/v1/rwusd/quota",
        {},
        {},
        "quota",
        "raw",
        True,
    ),
    (
        "binance.list_rwusd_subscriptions",
        "GET",
        "/sapi/v1/rwusd/history/subscriptionHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_rwusd_redemptions",
        "GET",
        "/sapi/v1/rwusd/history/redemptionHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_rwusd_rewards",
        "GET",
        "/sapi/v1/rwusd/history/rewardsHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_rwusd_rate_history",
        "GET",
        "/sapi/v1/rwusd/history/rateHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.subscribe_rwusd",
        "POST",
        "/sapi/v1/rwusd/subscribe",
        {"asset": "USDT", "amount": "0.5"},
        {"asset": "USDT", "amount": "0.5"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.redeem_rwusd",
        "POST",
        "/sapi/v1/rwusd/redeem",
        {"amount": "0.5", "type": "FAST"},
        {"amount": "0.5", "type": "FAST"},
        "result",
        "raw",
        True,
    ),
]

# Margin
CASES += [
    (
        "binance.get_margin_account",
        "GET",
        "/sapi/v1/margin/account",
        {},
        {},
        "account",
        "raw",
        True,
    ),
    (
        "binance.get_margin_summary",
        "GET",
        "/sapi/v1/margin/tradeCoeff",
        {},
        {},
        "summary",
        "raw",
        True,
    ),
    (
        "binance.list_margin_capital_flow",
        "GET",
        "/sapi/v1/margin/capital-flow",
        {},
        {},
        "flows",
        "raw",
        True,
    ),
    (
        "binance.list_cross_margin_fee_data",
        "GET",
        "/sapi/v1/margin/crossMarginData",
        {},
        {},
        "fees",
        "raw",
        True,
    ),
    (
        "binance.get_isolated_margin_account_limit",
        "GET",
        "/sapi/v1/margin/isolated/accountLimit",
        {},
        {},
        "limit",
        "raw",
        True,
    ),
    (
        "binance.get_isolated_margin_account",
        "GET",
        "/sapi/v1/margin/isolated/account",
        {},
        {},
        "account",
        "raw",
        True,
    ),
    (
        "binance.list_isolated_margin_fee_data",
        "GET",
        "/sapi/v1/margin/isolatedMarginData",
        {},
        {},
        "fees",
        "raw",
        True,
    ),
    (
        "binance.get_bnb_burn_status",
        "GET",
        "/sapi/v1/bnbBurn",
        {},
        {},
        "settings",
        "raw",
        True,
    ),
    (
        "binance.set_margin_max_leverage",
        "POST",
        "/sapi/v1/margin/max-leverage",
        {"max_leverage": 3},
        {"maxLeverage": "3"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.enable_isolated_margin_account",
        "POST",
        "/sapi/v1/margin/isolated/account",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.disable_isolated_margin_account",
        "DELETE",
        "/sapi/v1/margin/isolated/account",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.list_margin_next_hourly_rates",
        "GET",
        "/sapi/v1/margin/next-hourly-interest-rate",
        {"assets": "assets1", "is_isolated": "TRUE"},
        {"assets": "assets1", "isIsolated": "TRUE"},
        "rates",
        "raw",
        True,
    ),
    (
        "binance.list_margin_interest_history",
        "GET",
        "/sapi/v1/margin/interestHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.margin_borrow_repay",
        "POST",
        "/sapi/v1/margin/borrow-repay",
        {"asset": "USDT", "is_isolated": "TRUE", "amount": "1.5", "type": "BORROW"},
        {"asset": "USDT", "isIsolated": "TRUE", "amount": "1.5", "type": "BORROW"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.list_margin_borrow_repay",
        "GET",
        "/sapi/v1/margin/borrow-repay",
        {"type": "BORROW"},
        {"type": "BORROW"},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_margin_interest_rate_history",
        "GET",
        "/sapi/v1/margin/interestRateHistory",
        {"asset": "USDT"},
        {"asset": "USDT"},
        "rates",
        "raw",
        True,
    ),
    (
        "binance.get_margin_max_borrowable",
        "GET",
        "/sapi/v1/margin/maxBorrowable",
        {"asset": "USDT"},
        {"asset": "USDT"},
        "borrowable",
        "raw",
        True,
    ),
    (
        "binance.get_cross_margin_collateral_ratio",
        "GET",
        "/sapi/v1/margin/crossMarginCollateralRatio",
        {},
        {},
        "ratios",
        "raw",
        False,
    ),
    (
        "binance.list_cross_margin_pairs",
        "GET",
        "/sapi/v1/margin/allPairs",
        {},
        {},
        "pairs",
        "raw",
        False,
    ),
    (
        "binance.list_isolated_margin_pairs",
        "GET",
        "/sapi/v1/margin/isolated/allPairs",
        {},
        {},
        "pairs",
        "raw",
        True,
    ),
    (
        "binance.list_margin_assets",
        "GET",
        "/sapi/v1/margin/allAssets",
        {},
        {},
        "assets",
        "raw",
        False,
    ),
    (
        "binance.get_margin_delist_schedule",
        "GET",
        "/sapi/v1/margin/delist-schedule",
        {},
        {},
        "schedule",
        "raw",
        False,
    ),
    (
        "binance.list_margin_limit_price_pairs",
        "GET",
        "/sapi/v1/margin/limit-price-pairs",
        {},
        {},
        "pairs",
        "raw",
        False,
    ),
    (
        "binance.get_margin_list_schedule",
        "GET",
        "/sapi/v1/margin/list-schedule",
        {},
        {},
        "schedule",
        "raw",
        False,
    ),
    (
        "binance.list_margin_liquidation_ratios",
        "GET",
        "/sapi/v1/margin/risk-based-liquidation-ratio",
        {},
        {},
        "ratios",
        "raw",
        False,
    ),
    (
        "binance.list_margin_restricted_assets",
        "GET",
        "/sapi/v1/margin/restricted-asset",
        {},
        {},
        "assets",
        "raw",
        False,
    ),
    (
        "binance.list_isolated_margin_tiers",
        "GET",
        "/sapi/v1/margin/isolatedMarginTier",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "tiers",
        "raw",
        True,
    ),
    (
        "binance.list_margin_leverage_brackets",
        "GET",
        "/sapi/v1/margin/leverageBracket",
        {},
        {},
        "brackets",
        "raw",
        False,
    ),
    (
        "binance.get_margin_available_inventory",
        "GET",
        "/sapi/v1/margin/available-inventory",
        {"type": "MARGIN"},
        {"type": "MARGIN"},
        "inventory",
        "raw",
        True,
    ),
    (
        "binance.get_margin_price_index",
        "GET",
        "/sapi/v1/margin/priceIndex",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "price_index",
        "raw",
        False,
    ),
    (
        "binance.list_margin_force_liquidations",
        "GET",
        "/sapi/v1/margin/forceLiquidationRec",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_margin_small_liability_assets",
        "GET",
        "/sapi/v1/margin/exchange-small-liability",
        {},
        {},
        "assets",
        "raw",
        True,
    ),
    (
        "binance.list_margin_small_liability_exchanges",
        "GET",
        "/sapi/v1/margin/exchange-small-liability-history",
        {"current": 7, "size": 7},
        {"current": "7", "size": "7"},
        "records",
        "rows",
        True,
    ),
    (
        "binance.get_margin_order_rate_limit",
        "GET",
        "/sapi/v1/margin/rateLimit/order",
        {},
        {},
        "rate_limits",
        "raw",
        True,
    ),
    (
        "binance.get_margin_liquidation_loan",
        "GET",
        "/sapi/v1/margin/liquidation-loan",
        {},
        {},
        "loan",
        "raw",
        True,
    ),
    (
        "binance.list_margin_liquidation_loan_repayments",
        "GET",
        "/sapi/v1/margin/liquidation-loan/repay-history",
        {},
        {},
        "records",
        "raw",
        True,
    ),
    (
        "binance.list_margin_order_lists",
        "GET",
        "/sapi/v1/margin/allOrderList",
        {},
        {},
        "order_lists",
        "raw",
        True,
    ),
    (
        "binance.list_margin_orders",
        "GET",
        "/sapi/v1/margin/allOrders",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "orders",
        "raw",
        True,
    ),
    (
        "binance.get_margin_order_list",
        "GET",
        "/sapi/v1/margin/orderList",
        {"order_list_id": 7},
        {"orderListId": "7"},
        "order_list",
        "raw",
        True,
    ),
    (
        "binance.list_margin_open_order_lists",
        "GET",
        "/sapi/v1/margin/openOrderList",
        {},
        {},
        "order_lists",
        "raw",
        True,
    ),
    (
        "binance.list_margin_open_orders",
        "GET",
        "/sapi/v1/margin/openOrders",
        {},
        {},
        "orders",
        "raw",
        True,
    ),
    (
        "binance.list_margin_open_oto_order_lists",
        "GET",
        "/sapi/v1/margin/oto/openOrderList",
        {},
        {},
        "order_lists",
        "raw",
        True,
    ),
    (
        "binance.get_margin_order",
        "GET",
        "/sapi/v1/margin/order",
        {"symbol": "BTCUSDT", "order_id": 7},
        {"symbol": "BTCUSDT", "orderId": "7"},
        "order",
        "raw",
        True,
    ),
    (
        "binance.list_margin_trades",
        "GET",
        "/sapi/v1/margin/myTrades",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "trades",
        "raw",
        True,
    ),
    (
        "binance.list_margin_prevented_matches",
        "GET",
        "/sapi/v1/margin/myPreventedMatches",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "prevented_matches",
        "raw",
        True,
    ),
    (
        "binance.list_margin_transfers",
        "GET",
        "/sapi/v1/margin/transfer",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.get_margin_max_transferable",
        "GET",
        "/sapi/v1/margin/maxTransferable",
        {"asset": "USDT"},
        {"asset": "USDT"},
        "transferable",
        "raw",
        True,
    ),
    (
        "binance.create_margin_order",
        "POST",
        "/sapi/v1/margin/order",
        {"symbol": "BTCUSDT", "side": "BUY", "type": "LIMIT"},
        {"symbol": "BTCUSDT", "side": "BUY", "type": "LIMIT"},
        "order",
        "raw",
        True,
    ),
    (
        "binance.cancel_margin_order",
        "DELETE",
        "/sapi/v1/margin/order",
        {"symbol": "BTCUSDT", "order_id": 7},
        {"symbol": "BTCUSDT", "orderId": "7"},
        "order",
        "raw",
        True,
    ),
    (
        "binance.cancel_margin_open_orders",
        "DELETE",
        "/sapi/v1/margin/openOrders",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "orders",
        "raw",
        True,
    ),
    (
        "binance.create_margin_oco_order_list",
        "POST",
        "/sapi/v1/margin/order/oco",
        {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "quantity": "1.5",
            "price": "1.5",
            "stop_price": "1.5",
        },
        {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "quantity": "1.5",
            "price": "1.5",
            "stopPrice": "1.5",
        },
        "order_list",
        "raw",
        True,
    ),
    (
        "binance.cancel_margin_order_list",
        "DELETE",
        "/sapi/v1/margin/orderList",
        {"symbol": "BTCUSDT", "order_list_id": 7},
        {"symbol": "BTCUSDT", "orderListId": "7"},
        "order_list",
        "raw",
        True,
    ),
    (
        "binance.create_margin_oto_order_list",
        "POST",
        "/sapi/v1/margin/order/oto",
        {
            "symbol": "BTCUSDT",
            "working_type": "LIMIT",
            "working_side": "BUY",
            "working_price": "1.5",
            "working_quantity": "1.5",
            "working_iceberg_qty": "1.5",
            "pending_type": "LIMIT",
            "pending_side": "BUY",
            "pending_quantity": "1.5",
        },
        {
            "symbol": "BTCUSDT",
            "workingType": "LIMIT",
            "workingSide": "BUY",
            "workingPrice": "1.5",
            "workingQuantity": "1.5",
            "workingIcebergQty": "1.5",
            "pendingType": "LIMIT",
            "pendingSide": "BUY",
            "pendingQuantity": "1.5",
        },
        "order_list",
        "raw",
        True,
    ),
    (
        "binance.create_margin_otoco_order_list",
        "POST",
        "/sapi/v1/margin/order/otoco",
        {
            "symbol": "BTCUSDT",
            "working_type": "LIMIT",
            "working_side": "BUY",
            "working_price": "1.5",
            "working_quantity": "1.5",
            "pending_side": "BUY",
            "pending_quantity": "1.5",
            "pending_above_type": "LIMIT_MAKER",
        },
        {
            "symbol": "BTCUSDT",
            "workingType": "LIMIT",
            "workingSide": "BUY",
            "workingPrice": "1.5",
            "workingQuantity": "1.5",
            "pendingSide": "BUY",
            "pendingQuantity": "1.5",
            "pendingAboveType": "LIMIT_MAKER",
        },
        "order_list",
        "raw",
        True,
    ),
    (
        "binance.liquidate_margin_account",
        "POST",
        "/sapi/v1/margin/manual-liquidation",
        {"type": "MARGIN"},
        {"type": "MARGIN"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.repay_margin_liquidation_loan",
        "POST",
        "/sapi/v1/margin/liquidation-loan/repay",
        {"asset": "USDT", "amount": "1.5"},
        {"asset": "USDT", "amount": "1.5"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.exchange_margin_small_liability",
        "POST",
        "/sapi/v1/margin/exchange-small-liability",
        {"asset_names": ["BTC", "ETH"]},
        {"assetNames": "BTC,ETH"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.get_margin_special_key",
        "GET",
        "/sapi/v1/margin/apiKey",
        {"api_key": "apikey1"},
        {"apiKey": "apikey1"},
        "special_key",
        "raw",
        True,
    ),
    (
        "binance.list_margin_special_keys",
        "GET",
        "/sapi/v1/margin/api-key-list",
        {},
        {},
        "special_keys",
        "raw",
        True,
    ),
    (
        "binance.create_margin_special_key",
        "POST",
        "/sapi/v1/margin/apiKey",
        {"api_name": "apiname1", "public_key": "publickey1"},
        {"apiName": "apiname1"},
        "special_key",
        "raw",
        True,
    ),
    (
        "binance.delete_margin_special_key",
        "DELETE",
        "/sapi/v1/margin/apiKey",
        {},
        {},
        "result",
        "raw",
        True,
    ),
    (
        "binance.update_margin_special_key_ip",
        "PUT",
        "/sapi/v1/margin/apiKey/ip",
        {"api_key": "apikey1", "ip": "ip1"},
        {"apiKey": "apikey1", "ip": "ip1"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.exit_margin_special_key_mode",
        "POST",
        "/sapi/v1/margin/exit-special-key-mode",
        {},
        {},
        "result",
        "raw",
        True,
    ),
]

# Sub accounts
CASES += [
    (
        "binance.list_sub_accounts",
        "GET",
        "/sapi/v1/sub-account/list",
        {},
        {},
        "sub_accounts",
        "raw",
        True,
    ),
    (
        "binance.get_sub_account_status",
        "GET",
        "/sapi/v1/sub-account/status",
        {},
        {},
        "status",
        "raw",
        True,
    ),
    (
        "binance.get_sub_account_transaction_stats",
        "GET",
        "/sapi/v1/sub-account/transaction-statistics",
        {},
        {},
        "statistics",
        "raw",
        True,
    ),
    (
        "binance.get_sub_account_futures_positions",
        "GET",
        "/sapi/v2/sub-account/futures/positionRisk",
        {"email": "sub@example.com", "futures_type": 1},
        {"email": "sub@example.com", "futuresType": "1"},
        "positions",
        "raw",
        True,
    ),
    (
        "binance.create_virtual_sub_account",
        "POST",
        "/sapi/v1/sub-account/virtualSubAccount",
        {"sub_account_string": "subaccountstring1"},
        {"subAccountString": "subaccountstring1"},
        "sub_account",
        "raw",
        True,
    ),
    (
        "binance.enable_sub_account_futures",
        "POST",
        "/sapi/v1/sub-account/futures/enable",
        {"email": "sub@example.com"},
        {"email": "sub@example.com"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.enable_sub_account_options",
        "POST",
        "/sapi/v1/sub-account/eoptions/enable",
        {"email": "sub@example.com"},
        {"email": "sub@example.com"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.list_sub_account_api_keys",
        "GET",
        "/sapi/v1/sub-account/subAccountApi",
        {"email": "sub@example.com"},
        {"email": "sub@example.com"},
        "api_keys",
        "raw",
        True,
    ),
    (
        "binance.get_sub_account_api_ip_restriction",
        "GET",
        "/sapi/v1/sub-account/subAccountApi/ipRestriction",
        {"email": "sub@example.com", "sub_account_api_key": "subaccountapikey1"},
        {"email": "sub@example.com", "subAccountApiKey": "subaccountapikey1"},
        "restriction",
        "raw",
        True,
    ),
    (
        "binance.create_sub_account_api_key",
        "POST",
        "/sapi/v2/sub-account/subAccountApi",
        {
            "email": "sub@example.com",
            "api_name": "apiname1",
            "status": 1,
            "public_key": "publickey1",
        },
        {"email": "sub@example.com", "apiName": "apiname1", "status": "1"},
        "api_key",
        "raw",
        True,
    ),
    (
        "binance.update_sub_account_api_permissions",
        "POST",
        "/sapi/v1/sub-account/subAccountApiPermission",
        {"email": "sub@example.com", "sub_account_api_key": "subaccountapikey1"},
        {"email": "sub@example.com", "subAccountApiKey": "subaccountapikey1"},
        "api_key",
        "raw",
        True,
    ),
    (
        "binance.add_sub_account_api_ip_restriction",
        "POST",
        "/sapi/v2/sub-account/subAccountApi/ipRestriction",
        {
            "email": "sub@example.com",
            "sub_account_api_key": "subaccountapikey1",
            "status": 1,
        },
        {
            "email": "sub@example.com",
            "subAccountApiKey": "subaccountapikey1",
            "status": "1",
        },
        "restriction",
        "raw",
        True,
    ),
    (
        "binance.delete_sub_account_api_ips",
        "DELETE",
        "/sapi/v1/sub-account/subAccountApi/ipRestriction/ipList",
        {
            "email": "sub@example.com",
            "sub_account_api_key": "subaccountapikey1",
            "ip_address": "ipaddress1",
        },
        {
            "email": "sub@example.com",
            "subAccountApiKey": "subaccountapikey1",
            "ipAddress": "ipaddress1",
        },
        "restriction",
        "raw",
        True,
    ),
    (
        "binance.delete_sub_account_api_key",
        "DELETE",
        "/sapi/v1/sub-account/subAccountApi",
        {"email": "sub@example.com", "sub_account_api_key": "subaccountapikey1"},
        {"email": "sub@example.com", "subAccountApiKey": "subaccountapikey1"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.get_sub_account_assets",
        "GET",
        "/sapi/v4/sub-account/assets",
        {"email": "sub@example.com"},
        {"email": "sub@example.com"},
        "balances",
        "raw",
        True,
    ),
    (
        "binance.get_sub_account_spot_summary",
        "GET",
        "/sapi/v1/sub-account/spotSummary",
        {},
        {},
        "summary",
        "raw",
        True,
    ),
    (
        "binance.get_sub_account_futures_account",
        "GET",
        "/sapi/v2/sub-account/futures/account",
        {"email": "sub@example.com", "futures_type": 1},
        {"email": "sub@example.com", "futuresType": "1"},
        "account",
        "raw",
        True,
    ),
    (
        "binance.get_sub_account_futures_summary",
        "GET",
        "/sapi/v2/sub-account/futures/accountSummary",
        {"futures_type": 1},
        {"futuresType": "1"},
        "summary",
        "raw",
        True,
    ),
    (
        "binance.get_sub_account_margin_account",
        "GET",
        "/sapi/v1/sub-account/margin/account",
        {"email": "sub@example.com"},
        {"email": "sub@example.com"},
        "account",
        "raw",
        True,
    ),
    (
        "binance.get_sub_account_margin_summary",
        "GET",
        "/sapi/v1/sub-account/margin/accountSummary",
        {},
        {},
        "summary",
        "raw",
        True,
    ),
    (
        "binance.get_sub_account_deposit_address",
        "GET",
        "/sapi/v1/capital/deposit/subAddress",
        {"email": "sub@example.com", "coin": "USDT"},
        {"email": "sub@example.com", "coin": "USDT"},
        "address",
        "raw",
        True,
    ),
    (
        "binance.list_sub_account_deposits",
        "GET",
        "/sapi/v1/capital/deposit/subHisrec",
        {"email": "sub@example.com"},
        {"email": "sub@example.com"},
        "deposits",
        "raw",
        True,
    ),
    (
        "binance.list_sub_account_position_moves",
        "GET",
        "/sapi/v1/sub-account/futures/move-position",
        {"symbol": "BTCUSDT", "page": 7, "rows": 7},
        {"symbol": "BTCUSDT", "page": "7", "rows": "7"},
        "moves",
        "raw",
        True,
    ),
    (
        "binance.list_sub_account_futures_transfers",
        "GET",
        "/sapi/v1/sub-account/futures/internalTransfer",
        {"email": "sub@example.com", "futures_type": 1},
        {"email": "sub@example.com", "futuresType": "1"},
        "transfers",
        "raw",
        True,
    ),
    (
        "binance.list_sub_account_spot_transfers",
        "GET",
        "/sapi/v1/sub-account/sub/transfer/history",
        {},
        {},
        "transfers",
        "raw",
        True,
    ),
    (
        "binance.list_sub_account_universal_transfers",
        "GET",
        "/sapi/v1/sub-account/universalTransfer",
        {},
        {},
        "transfers",
        "raw",
        True,
    ),
    (
        "binance.list_sub_account_transfer_history",
        "GET",
        "/sapi/v1/sub-account/transfer/subUserHistory",
        {},
        {},
        "transfers",
        "raw",
        True,
    ),
    (
        "binance.transfer_sub_account_futures",
        "POST",
        "/sapi/v1/sub-account/futures/transfer",
        {"email": "sub@example.com", "asset": "USDT", "amount": "1.5", "type": 1},
        {"email": "sub@example.com", "asset": "USDT", "amount": "1.5", "type": "1"},
        "transfer",
        "raw",
        True,
    ),
    (
        "binance.transfer_sub_account_margin",
        "POST",
        "/sapi/v1/sub-account/margin/transfer",
        {"email": "sub@example.com", "asset": "USDT", "amount": "1.5", "type": 1},
        {"email": "sub@example.com", "asset": "USDT", "amount": "1.5", "type": "1"},
        "transfer",
        "raw",
        True,
    ),
    (
        "binance.transfer_sub_account_futures_internal",
        "POST",
        "/sapi/v1/sub-account/futures/internalTransfer",
        {
            "from_email": "sub@example.com",
            "to_email": "sub2@example.com",
            "futures_type": 1,
            "asset": "USDT",
            "amount": "1.5",
        },
        {
            "fromEmail": "sub@example.com",
            "toEmail": "sub2@example.com",
            "futuresType": "1",
            "asset": "USDT",
            "amount": "1.5",
        },
        "transfer",
        "raw",
        True,
    ),
    (
        "binance.move_sub_account_position",
        "POST",
        "/sapi/v1/sub-account/futures/move-position",
        {
            "from_user_email": "fromuseremail1",
            "to_user_email": "touseremail1",
            "product_type": "UM",
            "order_args": [
                {"symbol": "BTCUSDT", "quantity": "0.1", "position_side": "BOTH"}
            ],
        },
        {
            "fromUserEmail": "fromuseremail1",
            "toUserEmail": "touseremail1",
            "productType": "UM",
        },
        "result",
        "raw",
        True,
    ),
    (
        "binance.transfer_sub_to_master",
        "POST",
        "/sapi/v1/sub-account/transfer/subToMaster",
        {"asset": "USDT", "amount": "1.5"},
        {"asset": "USDT", "amount": "1.5"},
        "transfer",
        "raw",
        True,
    ),
    (
        "binance.transfer_sub_to_sub",
        "POST",
        "/sapi/v1/sub-account/transfer/subToSub",
        {"to_email": "sub2@example.com", "asset": "USDT", "amount": "1.5"},
        {"toEmail": "sub2@example.com", "asset": "USDT", "amount": "1.5"},
        "transfer",
        "raw",
        True,
    ),
    (
        "binance.sub_account_universal_transfer",
        "POST",
        "/sapi/v1/sub-account/universalTransfer",
        {
            "from_account_type": "SPOT",
            "to_account_type": "SPOT",
            "asset": "USDT",
            "amount": "1.5",
        },
        {
            "fromAccountType": "SPOT",
            "toAccountType": "SPOT",
            "asset": "USDT",
            "amount": "1.5",
        },
        "transfer",
        "raw",
        True,
    ),
    (
        "binance.list_managed_sub_accounts",
        "GET",
        "/sapi/v1/managed-subaccount/info",
        {},
        {},
        "sub_accounts",
        "raw",
        True,
    ),
    (
        "binance.get_managed_sub_account_assets",
        "GET",
        "/sapi/v1/managed-subaccount/asset",
        {"email": "sub@example.com"},
        {"email": "sub@example.com"},
        "balances",
        "raw",
        True,
    ),
    (
        "binance.get_managed_sub_account_futures_assets",
        "GET",
        "/sapi/v1/managed-subaccount/fetch-future-asset",
        {"email": "sub@example.com"},
        {"email": "sub@example.com"},
        "balances",
        "raw",
        True,
    ),
    (
        "binance.get_managed_sub_account_margin_assets",
        "GET",
        "/sapi/v1/managed-subaccount/marginAsset",
        {"email": "sub@example.com"},
        {"email": "sub@example.com"},
        "balances",
        "raw",
        True,
    ),
    (
        "binance.get_managed_sub_account_snapshot",
        "GET",
        "/sapi/v1/managed-subaccount/accountSnapshot",
        {"email": "sub@example.com", "type": "SPOT"},
        {"email": "sub@example.com", "type": "SPOT"},
        "snapshot",
        "raw",
        True,
    ),
    (
        "binance.get_managed_sub_account_deposit_address",
        "GET",
        "/sapi/v1/managed-subaccount/deposit/address",
        {"email": "sub@example.com", "coin": "USDT"},
        {"email": "sub@example.com", "coin": "USDT"},
        "address",
        "raw",
        True,
    ),
    (
        "binance.list_managed_sub_account_investor_transfers",
        "GET",
        "/sapi/v1/managed-subaccount/queryTransLogForInvestor",
        {
            "email": "sub@example.com",
            "start_time": 7,
            "end_time": 7,
            "page": 7,
            "limit": 7,
        },
        {
            "email": "sub@example.com",
            "startTime": "7",
            "endTime": "7",
            "page": "7",
            "limit": "7",
        },
        "transfers",
        "raw",
        True,
    ),
    (
        "binance.list_managed_sub_account_team_transfers",
        "GET",
        "/sapi/v1/managed-subaccount/queryTransLogForTradeParent",
        {
            "email": "sub@example.com",
            "start_time": 7,
            "end_time": 7,
            "page": 7,
            "limit": 7,
        },
        {
            "email": "sub@example.com",
            "startTime": "7",
            "endTime": "7",
            "page": "7",
            "limit": "7",
        },
        "transfers",
        "raw",
        True,
    ),
    (
        "binance.list_managed_sub_account_transfers",
        "GET",
        "/sapi/v1/managed-subaccount/query-trans-log",
        {"start_time": 7, "end_time": 7, "page": 7, "limit": 7},
        {"startTime": "7", "endTime": "7", "page": "7", "limit": "7"},
        "transfers",
        "raw",
        True,
    ),
    (
        "binance.deposit_managed_sub_account",
        "POST",
        "/sapi/v1/managed-subaccount/deposit",
        {"to_email": "sub2@example.com", "asset": "USDT", "amount": "1.5"},
        {"toEmail": "sub2@example.com", "asset": "USDT", "amount": "1.5"},
        "transfer",
        "raw",
        True,
    ),
    (
        "binance.withdraw_managed_sub_account",
        "POST",
        "/sapi/v1/managed-subaccount/withdraw",
        {"from_email": "sub@example.com", "asset": "USDT", "amount": "1.5"},
        {"fromEmail": "sub@example.com", "asset": "USDT", "amount": "1.5"},
        "transfer",
        "raw",
        True,
    ),
]

# Algo orders
CASES += [
    (
        "binance.list_spot_algo_open_orders",
        "GET",
        "/sapi/v1/algo/spot/openOrders",
        {},
        {},
        "orders",
        "raw",
        True,
    ),
    (
        "binance.list_spot_algo_orders",
        "GET",
        "/sapi/v1/algo/spot/historicalOrders",
        {},
        {},
        "orders",
        "raw",
        True,
    ),
    (
        "binance.list_spot_algo_sub_orders",
        "GET",
        "/sapi/v1/algo/spot/subOrders",
        {"algo_id": 7},
        {"algoId": "7"},
        "sub_orders",
        "raw",
        True,
    ),
    (
        "binance.create_spot_twap_order",
        "POST",
        "/sapi/v1/algo/spot/newOrderTwap",
        {"symbol": "BTCUSDT", "side": "BUY", "quantity": "1.5", "duration": 7},
        {"symbol": "BTCUSDT", "side": "BUY", "quantity": "1.5", "duration": "7"},
        "order",
        "raw",
        True,
    ),
    (
        "binance.create_spot_vp_order",
        "POST",
        "/sapi/v1/algo/spot/newOrderVp",
        {"symbol": "BTCUSDT", "side": "BUY", "quantity": "1.5", "urgency": "LOW"},
        {"symbol": "BTCUSDT", "side": "BUY", "quantity": "1.5", "urgency": "LOW"},
        "order",
        "raw",
        True,
    ),
    (
        "binance.cancel_spot_algo_order",
        "DELETE",
        "/sapi/v1/algo/spot/order",
        {"algo_id": 7},
        {"algoId": "7"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.list_futures_algo_open_orders",
        "GET",
        "/sapi/v1/algo/futures/openOrders",
        {},
        {},
        "orders",
        "raw",
        True,
    ),
    (
        "binance.list_futures_algo_orders",
        "GET",
        "/sapi/v1/algo/futures/historicalOrders",
        {},
        {},
        "orders",
        "raw",
        True,
    ),
    (
        "binance.list_futures_algo_sub_orders",
        "GET",
        "/sapi/v1/algo/futures/subOrders",
        {"algo_id": 7},
        {"algoId": "7"},
        "sub_orders",
        "raw",
        True,
    ),
    (
        "binance.create_futures_twap_order",
        "POST",
        "/sapi/v1/algo/futures/newOrderTwap",
        {"symbol": "BTCUSDT", "side": "BUY", "quantity": "1.5", "duration": 7},
        {"symbol": "BTCUSDT", "side": "BUY", "quantity": "1.5", "duration": "7"},
        "order",
        "raw",
        True,
    ),
    (
        "binance.create_futures_vp_order",
        "POST",
        "/sapi/v1/algo/futures/newOrderVp",
        {"symbol": "BTCUSDT", "side": "BUY", "quantity": "1.5", "urgency": "LOW"},
        {"symbol": "BTCUSDT", "side": "BUY", "quantity": "1.5", "urgency": "LOW"},
        "order",
        "raw",
        True,
    ),
    (
        "binance.cancel_futures_algo_order",
        "DELETE",
        "/sapi/v1/algo/futures/order",
        {"algo_id": 7},
        {"algoId": "7"},
        "result",
        "raw",
        True,
    ),
]

# Staking
CASES += [
    (
        "binance.get_eth_staking_account",
        "GET",
        "/sapi/v2/eth-staking/account",
        {},
        {},
        "account",
        "raw",
        True,
    ),
    (
        "binance.get_eth_staking_quota",
        "GET",
        "/sapi/v1/eth-staking/eth/quota",
        {},
        {},
        "quota",
        "raw",
        True,
    ),
    (
        "binance.list_eth_stakings",
        "GET",
        "/sapi/v1/eth-staking/eth/history/stakingHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_eth_redemptions",
        "GET",
        "/sapi/v1/eth-staking/eth/history/redemptionHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_wbeth_rate_history",
        "GET",
        "/sapi/v1/eth-staking/eth/history/rateHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_wbeth_rewards",
        "GET",
        "/sapi/v1/eth-staking/eth/history/wbethRewardsHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_wbeth_wraps",
        "GET",
        "/sapi/v1/eth-staking/wbeth/history/wrapHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_wbeth_unwraps",
        "GET",
        "/sapi/v1/eth-staking/wbeth/history/unwrapHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.stake_eth",
        "POST",
        "/sapi/v2/eth-staking/eth/stake",
        {"amount": "1.5"},
        {"amount": "1.5"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.redeem_eth",
        "POST",
        "/sapi/v1/eth-staking/eth/redeem",
        {"amount": "1.5"},
        {"amount": "1.5"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.wrap_beth",
        "POST",
        "/sapi/v1/eth-staking/wbeth/wrap",
        {"amount": "1.5"},
        {"amount": "1.5"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.get_sol_staking_account",
        "GET",
        "/sapi/v1/sol-staking/account",
        {},
        {},
        "account",
        "raw",
        True,
    ),
    (
        "binance.get_sol_staking_quota",
        "GET",
        "/sapi/v1/sol-staking/sol/quota",
        {},
        {},
        "quota",
        "raw",
        True,
    ),
    (
        "binance.list_sol_stakings",
        "GET",
        "/sapi/v1/sol-staking/sol/history/stakingHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_sol_redemptions",
        "GET",
        "/sapi/v1/sol-staking/sol/history/redemptionHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_bnsol_rate_history",
        "GET",
        "/sapi/v1/sol-staking/sol/history/rateHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_bnsol_rewards",
        "GET",
        "/sapi/v1/sol-staking/sol/history/bnsolRewardsHistory",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_sol_boost_rewards",
        "GET",
        "/sapi/v1/sol-staking/sol/history/boostRewardsHistory",
        {"type": "CLAIM"},
        {"type": "CLAIM"},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_sol_unclaimed_rewards",
        "GET",
        "/sapi/v1/sol-staking/sol/history/unclaimedRewards",
        {},
        {},
        "rewards",
        "raw",
        True,
    ),
    (
        "binance.stake_sol",
        "POST",
        "/sapi/v1/sol-staking/sol/stake",
        {"amount": "1.5"},
        {"amount": "1.5"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.redeem_sol",
        "POST",
        "/sapi/v1/sol-staking/sol/redeem",
        {"amount": "1.5"},
        {"amount": "1.5"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.claim_sol_boost_rewards",
        "POST",
        "/sapi/v1/sol-staking/sol/claim",
        {},
        {},
        "result",
        "raw",
        True,
    ),
    (
        "binance.get_onchain_yields_account",
        "GET",
        "/sapi/v1/onchain-yields/account",
        {},
        {},
        "account",
        "raw",
        True,
    ),
    (
        "binance.list_onchain_yields_products",
        "GET",
        "/sapi/v1/onchain-yields/locked/list",
        {},
        {},
        "products",
        "rows",
        True,
    ),
    (
        "binance.list_onchain_yields_positions",
        "GET",
        "/sapi/v1/onchain-yields/locked/position",
        {},
        {},
        "positions",
        "rows",
        True,
    ),
    (
        "binance.get_onchain_yields_quota",
        "GET",
        "/sapi/v1/onchain-yields/locked/personalLeftQuota",
        {"project_id": "projectid1"},
        {"projectId": "projectid1"},
        "quota",
        "raw",
        True,
    ),
    (
        "binance.preview_onchain_yields_subscription",
        "GET",
        "/sapi/v1/onchain-yields/locked/subscriptionPreview",
        {"project_id": "projectid1", "amount": "1.5"},
        {"projectId": "projectid1", "amount": "1.5"},
        "preview",
        "raw",
        True,
    ),
    (
        "binance.list_onchain_yields_subscriptions",
        "GET",
        "/sapi/v1/onchain-yields/locked/history/subscriptionRecord",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_onchain_yields_redemptions",
        "GET",
        "/sapi/v1/onchain-yields/locked/history/redemptionRecord",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_onchain_yields_rewards",
        "GET",
        "/sapi/v1/onchain-yields/locked/history/rewardsRecord",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.subscribe_onchain_yields",
        "POST",
        "/sapi/v1/onchain-yields/locked/subscribe",
        {"project_id": "projectid1", "amount": "1.5"},
        {"projectId": "projectid1", "amount": "1.5"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.redeem_onchain_yields",
        "POST",
        "/sapi/v1/onchain-yields/locked/redeem",
        {"position_id": "positionid1"},
        {"positionId": "positionid1"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.set_onchain_yields_auto_subscribe",
        "POST",
        "/sapi/v1/onchain-yields/locked/setAutoSubscribe",
        {"position_id": "positionid1", "auto_subscribe": True},
        {"positionId": "positionid1", "autoSubscribe": "true"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.set_onchain_yields_redeem_option",
        "POST",
        "/sapi/v1/onchain-yields/locked/setRedeemOption",
        {"position_id": "positionid1", "redeem_to": "SPOT"},
        {"positionId": "positionid1", "redeemTo": "SPOT"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.list_soft_staking_products",
        "GET",
        "/sapi/v1/soft-staking/list",
        {},
        {},
        "products",
        "rows",
        True,
    ),
    (
        "binance.list_soft_staking_rewards",
        "GET",
        "/sapi/v1/soft-staking/history/rewardsRecord",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.set_soft_staking",
        "GET",
        "/sapi/v1/soft-staking/set",
        {"soft_staking": True},
        {"softStaking": "true"},
        "result",
        "raw",
        True,
    ),
]

# Flexible crypto loans
CASES += [
    (
        "binance.list_flexible_loan_assets",
        "GET",
        "/sapi/v2/loan/flexible/loanable/data",
        {},
        {},
        "assets",
        "raw",
        True,
    ),
    (
        "binance.list_flexible_loan_collateral_assets",
        "GET",
        "/sapi/v2/loan/flexible/collateral/data",
        {},
        {},
        "assets",
        "raw",
        True,
    ),
    (
        "binance.list_flexible_loan_orders",
        "GET",
        "/sapi/v2/loan/flexible/ongoing/orders",
        {},
        {},
        "orders",
        "rows",
        True,
    ),
    (
        "binance.list_flexible_loan_borrows",
        "GET",
        "/sapi/v2/loan/flexible/borrow/history",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_flexible_loan_repayments",
        "GET",
        "/sapi/v2/loan/flexible/repay/history",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_flexible_loan_ltv_adjustments",
        "GET",
        "/sapi/v2/loan/flexible/ltv/adjustment/history",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_flexible_loan_liquidations",
        "GET",
        "/sapi/v2/loan/flexible/liquidation/history",
        {},
        {},
        "records",
        "rows",
        True,
    ),
    (
        "binance.list_flexible_loan_interest_rates",
        "GET",
        "/sapi/v2/loan/interestRateHistory",
        {"coin": "USDT"},
        {"coin": "USDT"},
        "records",
        "rows",
        True,
    ),
    (
        "binance.get_flexible_loan_repay_rate",
        "GET",
        "/sapi/v2/loan/flexible/repay/rate",
        {"loan_coin": "loancoin1", "collateral_coin": "collateralcoin1"},
        {"loanCoin": "loancoin1", "collateralCoin": "collateralcoin1"},
        "rate",
        "raw",
        True,
    ),
    (
        "binance.borrow_flexible_loan",
        "POST",
        "/sapi/v2/loan/flexible/borrow",
        {
            "loan_coin": "loancoin1",
            "collateral_coin": "collateralcoin1",
            "loan_amount": "1.5",
        },
        {
            "loanCoin": "loancoin1",
            "collateralCoin": "collateralcoin1",
            "loanAmount": "1.5",
        },
        "loan",
        "raw",
        True,
    ),
    (
        "binance.repay_flexible_loan",
        "POST",
        "/sapi/v2/loan/flexible/repay",
        {
            "loan_coin": "loancoin1",
            "collateral_coin": "collateralcoin1",
            "repay_amount": "1.5",
        },
        {
            "loanCoin": "loancoin1",
            "collateralCoin": "collateralcoin1",
            "repayAmount": "1.5",
        },
        "repayment",
        "raw",
        True,
    ),
    (
        "binance.adjust_flexible_loan_ltv",
        "POST",
        "/sapi/v2/loan/flexible/adjust/ltv",
        {
            "loan_coin": "loancoin1",
            "collateral_coin": "collateralcoin1",
            "adjustment_amount": "1.5",
            "direction": "ADDITIONAL",
        },
        {
            "loanCoin": "loancoin1",
            "collateralCoin": "collateralcoin1",
            "adjustmentAmount": "1.5",
            "direction": "ADDITIONAL",
        },
        "adjustment",
        "raw",
        True,
    ),
]

# Dual Investment
CASES += [
    (
        "binance.list_dual_investment_products",
        "GET",
        "/sapi/v1/dci/product/list",
        {
            "option_type": "CALL",
            "exercised_coin": "exercisedcoin1",
            "invest_coin": "investcoin1",
        },
        {
            "optionType": "CALL",
            "exercisedCoin": "exercisedcoin1",
            "investCoin": "investcoin1",
        },
        "products",
        "raw",
        True,
    ),
    (
        "binance.get_dual_investment_accounts",
        "GET",
        "/sapi/v1/dci/product/accounts",
        {},
        {},
        "accounts",
        "raw",
        True,
    ),
    (
        "binance.list_dual_investment_positions",
        "GET",
        "/sapi/v1/dci/product/positions",
        {},
        {},
        "positions",
        "raw",
        True,
    ),
    (
        "binance.subscribe_dual_investment",
        "POST",
        "/sapi/v1/dci/product/subscribe",
        {"id": "id1", "order_id": "orderid1", "deposit_amount": "1.5"},
        {"id": "id1", "orderId": "orderid1", "depositAmount": "1.5"},
        "position",
        "raw",
        True,
    ),
]

# Mining
CASES += [
    (
        "binance.list_mining_algorithms",
        "GET",
        "/sapi/v1/mining/pub/algoList",
        {},
        {},
        "algorithms",
        "data",
        False,
    ),
    (
        "binance.list_mining_coins",
        "GET",
        "/sapi/v1/mining/pub/coinList",
        {},
        {},
        "coins",
        "data",
        False,
    ),
    (
        "binance.list_mining_accounts",
        "GET",
        "/sapi/v1/mining/statistics/user/list",
        {"algo": "algo1", "user_name": "username1"},
        {"algo": "algo1", "userName": "username1"},
        "accounts",
        "data",
        True,
    ),
    (
        "binance.get_mining_statistics",
        "GET",
        "/sapi/v1/mining/statistics/user/status",
        {"algo": "algo1", "user_name": "username1"},
        {"algo": "algo1", "userName": "username1"},
        "statistics",
        "data",
        True,
    ),
    (
        "binance.list_mining_workers",
        "GET",
        "/sapi/v1/mining/worker/list",
        {"algo": "algo1", "user_name": "username1"},
        {"algo": "algo1", "userName": "username1"},
        "workers",
        "data",
        True,
    ),
    (
        "binance.get_mining_worker",
        "GET",
        "/sapi/v1/mining/worker/detail",
        {"algo": "algo1", "user_name": "username1", "worker_name": "workername1"},
        {"algo": "algo1", "userName": "username1", "workerName": "workername1"},
        "worker",
        "data",
        True,
    ),
    (
        "binance.list_mining_earnings",
        "GET",
        "/sapi/v1/mining/payment/list",
        {"algo": "algo1", "user_name": "username1"},
        {"algo": "algo1", "userName": "username1"},
        "earnings",
        "data",
        True,
    ),
    (
        "binance.list_mining_bonuses",
        "GET",
        "/sapi/v1/mining/payment/other",
        {"algo": "algo1", "user_name": "username1"},
        {"algo": "algo1", "userName": "username1"},
        "bonuses",
        "data",
        True,
    ),
    (
        "binance.list_mining_account_earnings",
        "GET",
        "/sapi/v1/mining/payment/uid",
        {"algo": "algo1"},
        {"algo": "algo1"},
        "earnings",
        "data",
        True,
    ),
    (
        "binance.list_hashrate_resales",
        "GET",
        "/sapi/v1/mining/hash-transfer/config/details/list",
        {},
        {},
        "resales",
        "data",
        True,
    ),
    (
        "binance.get_hashrate_resale_details",
        "GET",
        "/sapi/v1/mining/hash-transfer/profit/details",
        {"config_id": 7},
        {"configId": "7"},
        "details",
        "data",
        True,
    ),
    (
        "binance.create_hashrate_resale",
        "POST",
        "/sapi/v1/mining/hash-transfer/config",
        {
            "user_name": "username1",
            "algo": "algo1",
            "end_date": 7,
            "start_date": 7,
            "to_pool_user": "topooluser1",
            "hash_rate": 7,
        },
        {
            "userName": "username1",
            "algo": "algo1",
            "endDate": "7",
            "startDate": "7",
            "toPoolUser": "topooluser1",
            "hashRate": "7",
        },
        "config_id",
        "data",
        True,
    ),
    (
        "binance.cancel_hashrate_resale",
        "POST",
        "/sapi/v1/mining/hash-transfer/config/cancel",
        {"config_id": 7, "user_name": "username1"},
        {"configId": "7", "userName": "username1"},
        "result",
        "data",
        True,
    ),
]

# US equities
CASES += [
    (
        "binance.get_equity_exchange_info",
        "GET",
        "/sapi/v1/equity/market/exchangeInfo",
        {},
        {},
        "exchange_info",
        "raw",
        False,
    ),
    (
        "binance.get_equity_quote",
        "GET",
        "/sapi/v1/equity/market/quote",
        {"symbol": "BTCUSDT"},
        {"symbol": "BTCUSDT"},
        "quote",
        "raw",
        False,
    ),
    (
        "binance.list_tokenized_assets",
        "GET",
        "/sapi/v1/equity/market/tokenized-assets",
        {},
        {},
        "assets",
        "raw",
        False,
    ),
    (
        "binance.list_equity_open_orders",
        "GET",
        "/sapi/v1/equity/order/open-orders",
        {},
        {},
        "orders",
        "raw",
        True,
    ),
    (
        "binance.get_equity_order",
        "GET",
        "/sapi/v1/equity/order/detail",
        {"order_id": "orderid1"},
        {"orderId": "orderid1"},
        "order",
        "raw",
        True,
    ),
    (
        "binance.list_equity_orders",
        "GET",
        "/sapi/v1/equity/order/history",
        {"start_time": 7, "end_time": 7},
        {"startTime": "7", "endTime": "7"},
        "orders",
        "raw",
        True,
    ),
    (
        "binance.list_equity_trades",
        "GET",
        "/sapi/v1/equity/trade/history",
        {"start_time": 7, "end_time": 7},
        {"startTime": "7", "endTime": "7"},
        "trades",
        "raw",
        True,
    ),
    (
        "binance.list_tokenized_conversions",
        "GET",
        "/sapi/v1/equity/tokenized/history",
        {},
        {},
        "records",
        "raw",
        True,
    ),
    (
        "binance.get_tokenized_conversion_status",
        "GET",
        "/sapi/v1/equity/tokenized/convert-status",
        {"issuer_request_id": "issuerrequestid1", "convert_type": "MINT"},
        {"issuerRequestId": "issuerrequestid1", "convertType": "MINT"},
        "status",
        "raw",
        True,
    ),
    (
        "binance.sign_equity_disclaimer",
        "POST",
        "/sapi/v1/equity/account/disclaimer",
        {},
        {},
        "result",
        "raw",
        True,
    ),
    (
        "binance.create_equity_order",
        "POST",
        "/sapi/v1/equity/order/place",
        {"symbol": "BTCUSDT", "side": "BUY", "order_type": "MARKET"},
        {"symbol": "BTCUSDT", "side": "BUY", "orderType": "MARKET"},
        "order",
        "raw",
        True,
    ),
    (
        "binance.cancel_equity_order",
        "POST",
        "/sapi/v1/equity/order/cancel",
        {"order_id": "orderid1"},
        {"orderId": "orderid1"},
        "order",
        "raw",
        True,
    ),
    (
        "binance.cancel_all_equity_orders",
        "POST",
        "/sapi/v1/equity/order/cancel-all",
        {},
        {},
        "orders",
        "raw",
        True,
    ),
    (
        "binance.mint_tokenized_stock",
        "POST",
        "/sapi/v1/equity/tokenized/mint",
        {"underlying_asset": "underlyingasset1", "underlying_asset_amount": "1.5"},
        {"underlyingAsset": "underlyingasset1", "underlyingAssetAmount": "1.5"},
        "conversion",
        "raw",
        True,
    ),
    (
        "binance.redeem_tokenized_stock",
        "POST",
        "/sapi/v1/equity/tokenized/redeem",
        {"tokenized_asset": "tokenizedasset1", "tokenized_asset_amount": "1.5"},
        {"tokenizedAsset": "tokenizedasset1", "tokenizedAssetAmount": "1.5"},
        "conversion",
        "raw",
        True,
    ),
]

# Fiat, C2C, Pay, rebates and gift cards
CASES += [
    (
        "binance.list_c2c_trades",
        "GET",
        "/sapi/v1/c2c/orderMatch/listUserOrderHistory",
        {},
        {},
        "trades",
        "data",
        True,
    ),
    (
        "binance.list_pay_transactions",
        "GET",
        "/sapi/v1/pay/transactions",
        {},
        {},
        "transactions",
        "data",
        True,
    ),
    (
        "binance.list_spot_rebates",
        "GET",
        "/sapi/v1/rebate/taxQuery",
        {},
        {},
        "rebates",
        "data",
        True,
    ),
    (
        "binance.list_fiat_orders",
        "GET",
        "/sapi/v1/fiat/orders",
        {"transaction_type": "0"},
        {"transactionType": "0"},
        "orders",
        "data",
        True,
    ),
    (
        "binance.list_fiat_payments",
        "GET",
        "/sapi/v1/fiat/payments",
        {"transaction_type": "0"},
        {"transactionType": "0"},
        "payments",
        "data",
        True,
    ),
    (
        "binance.get_fiat_order",
        "GET",
        "/sapi/v1/fiat/get-order-detail",
        {"order_no": "orderno1"},
        {"orderNo": "orderno1"},
        "order",
        "data",
        True,
    ),
    (
        "binance.create_fiat_deposit",
        "POST",
        "/sapi/v1/fiat/deposit",
        {"currency": "currency1", "api_payment_method": "pix", "amount": "1.5"},
        {"currency": "currency1", "apiPaymentMethod": "pix", "amount": "1.5"},
        "deposit",
        "data",
        True,
    ),
    (
        "binance.create_fiat_withdrawal",
        "POST",
        "/sapi/v2/fiat/withdraw",
        {
            "currency": "currency1",
            "api_payment_method": "bank_transfer",
            "amount": "1.5",
            "account_info": {"account_number": "123", "bank_code_for_pix": "001"},
        },
        {
            "currency": "currency1",
            "apiPaymentMethod": "bank_transfer",
            "amount": "1.5",
            "accountInfo": '{"accountNumber":"123","bankCodeForPix":"001"}',
        },
        "withdrawal",
        "data",
        True,
    ),
    (
        "binance.get_gift_card_rsa_key",
        "GET",
        "/sapi/v1/giftcard/cryptography/rsa-public-key",
        {},
        {},
        "public_key",
        "data",
        True,
    ),
    (
        "binance.get_gift_card_token_limit",
        "GET",
        "/sapi/v1/giftcard/buyCode/token-limit",
        {"base_token": "basetoken1"},
        {"baseToken": "basetoken1"},
        "limits",
        "data",
        True,
    ),
    (
        "binance.verify_gift_card",
        "GET",
        "/sapi/v1/giftcard/verify",
        {"reference_no": "referenceno1"},
        {"referenceNo": "referenceno1"},
        "gift_card",
        "data",
        True,
    ),
    (
        "binance.create_gift_card",
        "POST",
        "/sapi/v1/giftcard/createCode",
        {"token": "token1", "amount": "1.5"},
        {"token": "token1", "amount": "1.5"},
        "gift_card",
        "data",
        True,
    ),
    (
        "binance.create_dual_token_gift_card",
        "POST",
        "/sapi/v1/giftcard/buyCode",
        {
            "base_token": "basetoken1",
            "face_token": "facetoken1",
            "base_token_amount": "1.5",
        },
        {
            "baseToken": "basetoken1",
            "faceToken": "facetoken1",
            "baseTokenAmount": "1.5",
        },
        "gift_card",
        "data",
        True,
    ),
    (
        "binance.redeem_gift_card",
        "POST",
        "/sapi/v1/giftcard/redeemCode",
        {"code": "code1"},
        {"code": "code1"},
        "redemption",
        "data",
        True,
    ),
]

# Travel rule
CASES += [
    (
        "binance.get_travel_rule_questionnaire_requirements",
        "GET",
        "/sapi/v1/localentity/questionnaire-requirements",
        {},
        {},
        "requirements",
        "raw",
        True,
    ),
    (
        "binance.list_travel_rule_countries",
        "GET",
        "/sapi/v1/localentity/country/list",
        {},
        {},
        "countries",
        "raw",
        True,
    ),
    (
        "binance.list_travel_rule_regions",
        "GET",
        "/sapi/v1/localentity/region/list",
        {"country_code": "countrycode1"},
        {"countryCode": "countrycode1"},
        "regions",
        "raw",
        True,
    ),
    (
        "binance.list_travel_rule_vasps",
        "GET",
        "/sapi/v1/localentity/vasp",
        {},
        {},
        "vasps",
        "raw",
        True,
    ),
    (
        "binance.list_address_verifications",
        "GET",
        "/sapi/v1/addressVerify/list",
        {},
        {},
        "addresses",
        "raw",
        True,
    ),
    (
        "binance.list_travel_rule_deposit_records",
        "GET",
        "/sapi/v1/localentity/deposit/history",
        {},
        {},
        "deposits",
        "raw",
        True,
    ),
    (
        "binance.list_travel_rule_deposits",
        "GET",
        "/sapi/v2/localentity/deposit/history",
        {},
        {},
        "deposits",
        "raw",
        True,
    ),
    (
        "binance.list_travel_rule_withdrawals",
        "GET",
        "/sapi/v2/localentity/withdraw/history",
        {},
        {},
        "withdrawals",
        "raw",
        True,
    ),
    (
        "binance.submit_travel_rule_deposit_info",
        "PUT",
        "/sapi/v2/localentity/deposit/provide-info",
        {"deposit_id": 7, "questionnaire": "questionnaire1"},
        {"depositId": "7", "questionnaire": "questionnaire1"},
        "result",
        "raw",
        True,
    ),
    (
        "binance.withdraw_travel_rule",
        "POST",
        "/sapi/v1/localentity/withdraw/apply",
        {
            "coin": "USDT",
            "address": "address1",
            "amount": "1.5",
            "questionnaire": "questionnaire1",
        },
        {
            "coin": "USDT",
            "address": "address1",
            "amount": "1.5",
            "questionnaire": "questionnaire1",
        },
        "withdrawal",
        "raw",
        True,
    ),
]

_KLINE = [1700000000000, "1", "2", "0.5", "1.5", "10", 1700003599999, "15", 3]


def _body_for(shape: str):
    if shape == "rows":
        return {"rows": [{"id": 1}], "total": 1}
    if shape == "klines":
        return [_KLINE]
    if shape == "data":
        return {"code": "000000", "message": "success", "data": [{"id": 1}], "total": 1}
    return {"echo": True}


class TestRoutes:
    @pytest.mark.parametrize(
        "cap,method,path,params,expected,key,shape,signed",
        CASES,
        ids=[c[0] for c in CASES],
    )
    def test_route(self, cap, method, path, params, expected, key, shape, signed):
        session = fake_session([FakeResponse(200, json_body=_body_for(shape))])
        adapter = _adapter_with(session)
        result = adapter.execute(cap, dict(params), _credentials())

        call = session.request.call_args
        assert call.args[0] == method
        url = urlparse(call.args[1])
        assert f"{url.scheme}://{url.netloc}" == LIVE_BASE
        assert url.path == path
        q = _sent_query(session)
        for k, v in expected.items():
            assert q[k] == v, k
        assert ("signature" in q) is signed

        if shape in ("rows", "data"):
            assert result == {key: [{"id": 1}], "total": 1}
        elif shape == "klines":
            assert result[key][0]["close"] == "1.5"
            assert result[key][0]["trades"] == 3
        else:
            assert result == {key: {"echo": True}}

    def test_every_route_has_a_case(self):
        from adapter import _ROUTES

        assert {c[0] for c in CASES} == set(_ROUTES)

    def test_schema_matches_route_params(self):
        from adapter import _ROUTES

        caps = {c["capability_id"]: c for c in CAPABILITIES}
        for cap_id, route in _ROUTES.items():
            schema = caps[cap_id]["parameter_schema"]
            props = set(schema["properties"]) - {"environment"}
            assert props == set(route.params), cap_id
            assert set(schema.get("required", [])) == set(route.required) | set(
                route.tokens
            ), cap_id

    def test_every_capability_is_scoped(self):
        scoped = {
            cap_id
            for option in CAPABILITIES[0]["scope_options"]
            for cap_id in option["capabilities"]
        }
        assert {c["capability_id"] for c in CAPABILITIES} <= scoped

    def test_writes_are_destructive(self):
        reads = {
            "binance.test_create_order",
            "binance.test_create_sor_order",
        }
        caps = {c["capability_id"]: c for c in CAPABILITIES}
        for option in CAPABILITIES[0]["scope_options"]:
            if option["scope"] == "binance_read":
                for cap_id in option["capabilities"]:
                    assert not caps[cap_id].get("destructive"), cap_id
            else:
                for cap_id in option["capabilities"]:
                    if cap_id not in reads:
                        assert caps[cap_id].get("destructive"), cap_id

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("binance.nope", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestRouteValidation:
    @pytest.mark.parametrize("env", ["us", "testnet"])
    def test_sapi_route_rejects_non_live_credentials(self, env):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "binance.withdraw",
                {"coin": "BTC", "address": "bc1q", "amount": "1"},
                _credentials(environment=env),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_sapi_route_rejects_non_live_param(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "binance.get_account_info", {"environment": "us"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_api_route_follows_environment(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "binance.get_server_time", {}, _credentials(environment="us")
        )
        assert session.request.call_args.args[1].startswith(US_BASE)

    def test_missing_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("binance.get_depth", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_one_of_enforced(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("binance.get_order_list", {}, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert "order_list_id" in exc.value.message

    def test_ticker_needs_symbol_or_symbols(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("binance.get_rolling_window_ticker", {}, _credentials())

    def test_signed_route_needs_credentials(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("binance.get_order_rate_limit", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_public_route_sends_api_key_header(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter_with(session).execute(
            "binance.get_historical_trades", {"symbol": "BTCUSDT"}, _credentials()
        )
        assert session.request.call_args.kwargs["headers"]["X-MBX-APIKEY"] == "K"

    def test_float_encoded_without_exponent(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "binance.test_create_order",
            {"symbol": "BTCUSDT", "side": "BUY", "type": "MARKET", "quantity": 0.00001},
            _credentials(),
        )
        assert _sent_query(session)["quantity"] == "0.00001"

    def test_symbols_sent_as_compact_json(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter_with(session).execute(
            "binance.get_ticker_price", {"symbols": ["BTCUSDT", "ETHUSDT"]}, {}
        )
        assert _sent_query(session)["symbols"] == '["BTCUSDT","ETHUSDT"]'

    def test_amend_uses_put(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "binance.amend_order",
            {"symbol": "BTCUSDT", "orig_client_order_id": "c1", "new_qty": "0.1"},
            _credentials(),
        )
        assert session.request.call_args.args[0] == "PUT"
        q = _sent_query(session)
        assert q["origClientOrderId"] == "c1"
        assert q["newQty"] == "0.1"

    def test_upstream_error_maps(self):
        session = fake_session(
            [
                FakeResponse(
                    400, json_body={"code": -2013, "msg": "Order does not exist."}
                )
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "binance.cancel_order_list",
                {"symbol": "BTCUSDT", "order_list_id": 1},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestCreateOrderExtras:
    def test_forwards_stp_strategy_and_peg(self):
        session = fake_session([FakeResponse(200, json_body={"orderId": 5})])
        result = _adapter_with(session).execute(
            "binance.create_order",
            {
                "symbol": "BTCUSDT",
                "side": "BUY",
                "type": "LIMIT",
                "time_in_force": "GTC",
                "quantity": "1",
                "self_trade_prevention_mode": "EXPIRE_TAKER",
                "strategy_id": 7,
                "strategy_type": 1000001,
                "peg_price_type": "PRIMARY_PEG",
                "peg_offset_value": 2,
                "peg_offset_type": "PRICE_LEVEL",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert urlparse(call.args[1]).path == "/api/v3/order"
        q = _captured_query(session)
        assert q["selfTradePreventionMode"] == "EXPIRE_TAKER"
        assert (q["strategyId"], q["strategyType"]) == ("7", "1000001")
        assert q["pegPriceType"] == "PRIMARY_PEG"
        assert (q["pegOffsetValue"], q["pegOffsetType"]) == ("2", "PRICE_LEVEL")
        assert result["order"]["order_id"] == 5

    def test_schema_lists_forwarded_params(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "binance.create_order"
        )
        props = cap["parameter_schema"]["properties"]
        for name in (
            "self_trade_prevention_mode",
            "strategy_id",
            "strategy_type",
            "peg_price_type",
            "peg_offset_value",
            "peg_offset_type",
        ):
            assert props[name]["description"], name


class TestCancelOrderExtras:
    def test_forwards_cancel_restrictions(self):
        session = fake_session([FakeResponse(200, json_body={"orderId": 1})])
        _adapter_with(session).execute(
            "binance.cancel_order",
            {
                "symbol": "BTCUSDT",
                "order_id": 1,
                "cancel_restrictions": "ONLY_NEW",
                "new_client_order_id": "cx1",
            },
            _credentials(),
        )
        q = _sent_query(session)
        assert q["cancelRestrictions"] == "ONLY_NEW"
        assert q["newClientOrderId"] == "cx1"


TOKEN_CASES = [
    (
        "binance.withdraw",
        {"coin": "BTC", "address": "bc1q", "amount": "1"},
        "withdraw_order_id",
        "withdrawOrderId",
    ),
    (
        "binance.create_oco_order_list",
        {
            "symbol": "BTCUSDT",
            "side": "SELL",
            "quantity": "1",
            "above_type": "LIMIT_MAKER",
            "below_type": "STOP_LOSS",
        },
        "list_client_order_id",
        "listClientOrderId",
    ),
    (
        "binance.create_sor_order",
        {"symbol": "BTCUSDT", "side": "BUY", "type": "MARKET", "quantity": "1"},
        "new_client_order_id",
        "newClientOrderId",
    ),
    (
        "binance.cancel_replace_order",
        {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "type": "MARKET",
            "quantity": "1",
            "cancel_replace_mode": "STOP_ON_FAILURE",
            "cancel_order_id": 1,
        },
        "new_client_order_id",
        "newClientOrderId",
    ),
    (
        "binance.dust_convert",
        {"asset": ["ADA"], "target_asset": "BNB"},
        "client_id",
        "clientId",
    ),
]

TOKEN_CASES += [
    (
        "binance.create_margin_order",
        {"symbol": "BTCUSDT", "side": "BUY", "type": "LIMIT"},
        "new_client_order_id",
        "newClientOrderId",
    ),
    (
        "binance.create_margin_oco_order_list",
        {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "quantity": "1.5",
            "price": "1.5",
            "stop_price": "1.5",
        },
        "list_client_order_id",
        "listClientOrderId",
    ),
    (
        "binance.create_margin_oto_order_list",
        {
            "symbol": "BTCUSDT",
            "working_type": "LIMIT",
            "working_side": "BUY",
            "working_price": "1.5",
            "working_quantity": "1.5",
            "working_iceberg_qty": "1.5",
            "pending_type": "LIMIT",
            "pending_side": "BUY",
            "pending_quantity": "1.5",
        },
        "list_client_order_id",
        "listClientOrderId",
    ),
    (
        "binance.create_margin_otoco_order_list",
        {
            "symbol": "BTCUSDT",
            "working_type": "LIMIT",
            "working_side": "BUY",
            "working_price": "1.5",
            "working_quantity": "1.5",
            "pending_side": "BUY",
            "pending_quantity": "1.5",
            "pending_above_type": "LIMIT_MAKER",
        },
        "list_client_order_id",
        "listClientOrderId",
    ),
]

TOKEN_CASES += [
    (
        "binance.sub_account_universal_transfer",
        {
            "from_account_type": "SPOT",
            "to_account_type": "SPOT",
            "asset": "USDT",
            "amount": "1.5",
        },
        "client_tran_id",
        "clientTranId",
    ),
]

TOKEN_CASES += [
    (
        "binance.create_spot_twap_order",
        {"symbol": "BTCUSDT", "side": "BUY", "quantity": "1.5", "duration": 7},
        "client_algo_id",
        "clientAlgoId",
    ),
    (
        "binance.create_spot_vp_order",
        {"symbol": "BTCUSDT", "side": "BUY", "quantity": "1.5", "urgency": "LOW"},
        "client_algo_id",
        "clientAlgoId",
    ),
    (
        "binance.create_futures_twap_order",
        {"symbol": "BTCUSDT", "side": "BUY", "quantity": "1.5", "duration": 7},
        "client_algo_id",
        "clientAlgoId",
    ),
    (
        "binance.create_futures_vp_order",
        {"symbol": "BTCUSDT", "side": "BUY", "quantity": "1.5", "urgency": "LOW"},
        "client_algo_id",
        "clientAlgoId",
    ),
]

TOKEN_CASES += [
    (
        "binance.create_equity_order",
        {"symbol": "BTCUSDT", "side": "BUY", "order_type": "MARKET"},
        "client_order_id",
        "clientOrderId",
    ),
    (
        "binance.mint_tokenized_stock",
        {"underlying_asset": "underlyingasset1", "underlying_asset_amount": "1.5"},
        "client_order_id",
        "clientOrderId",
    ),
    (
        "binance.redeem_tokenized_stock",
        {"tokenized_asset": "tokenizedasset1", "tokenized_asset_amount": "1.5"},
        "client_order_id",
        "clientOrderId",
    ),
]

TOKEN_CASES += [
    (
        "binance.withdraw_travel_rule",
        {
            "coin": "USDT",
            "address": "address1",
            "amount": "1.5",
            "questionnaire": "questionnaire1",
        },
        "withdraw_order_id",
        "withdrawOrderId",
    ),
]


VALID_TOKENS = {
    "client_algo_id": "a" * 32,
    "client_order_id": "order_" + "b" * 26,
}


class TestDedupTokens:
    @pytest.mark.parametrize("cap,params,name,api", TOKEN_CASES)
    def test_generated_when_omitted(self, cap, params, name, api):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(cap, dict(params), _credentials())
        assert uuid.UUID(_sent_query(session)[api]).version == 4

    @pytest.mark.parametrize("cap,params,name,api", TOKEN_CASES)
    def test_caller_value_passed_through(self, cap, params, name, api):
        token = VALID_TOKENS.get(name, "t-1")
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(cap, {**params, name: token}, _credentials())
        assert _sent_query(session)[api] == token

    @pytest.mark.parametrize(
        "cap,params,name,api",
        [c for c in TOKEN_CASES if c[2] in VALID_TOKENS],
    )
    @pytest.mark.parametrize("bad", ["t-1", str(uuid.uuid4()) + "x"])
    def test_route_specific_token_format(self, cap, params, name, api, bad):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                cap, {**params, name: bad}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_algo_token_rejects_uuid_with_dashes(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "binance.create_spot_twap_order",
                {
                    "symbol": "BTCUSDT",
                    "side": "BUY",
                    "quantity": "1",
                    "duration": 3600,
                    "client_algo_id": str(uuid.uuid4()),
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("bad", ["", "x" * 37, "has spaces", 12345])
    def test_rejects_invalid(self, bad):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "binance.create_sor_order",
                {
                    "symbol": "BTCUSDT",
                    "side": "BUY",
                    "type": "MARKET",
                    "quantity": "1",
                    "new_client_order_id": bad,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("cap,params,name,api", TOKEN_CASES)
    def test_schema_requires_token(self, cap, params, name, api):
        schema = next(c for c in CAPABILITIES if c["capability_id"] == cap)[
            "parameter_schema"
        ]
        assert name in schema["required"]


class TestWalletRoutes:
    def test_dust_assets_sent_comma_separated(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "binance.dust_transfer", {"asset": ["ADA", "XRP"]}, _credentials()
        )
        assert _sent_query(session)["asset"] == "ADA,XRP"

    def test_bnb_burn_param_names(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "binance.toggle_bnb_burn",
            {"spot_bnb_burn": False, "interest_bnb_burn": True},
            _credentials(),
        )
        q = _sent_query(session)
        assert q["spotBNBBurn"] == "false"
        assert q["interestBNBBurn"] == "true"

    def test_withdraw_history_finds_token(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": "w1"}])])
        result = _adapter_with(session).execute(
            "binance.get_withdraw_history",
            {"withdraw_order_id": "t-1", "coin": "BTC"},
            _credentials(),
        )
        q = _sent_query(session)
        assert q["withdrawOrderId"] == "t-1"
        assert q["coin"] == "BTC"
        assert result == {"withdrawals": [{"id": "w1"}]}


class TestMarginRoutes:
    def test_special_key_secret_is_scrubbed(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "apiKey": "pub",
                        "secretKey": "s3cr3t",
                        "type": "ED25519",
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "binance.create_margin_special_key",
            {"api_name": "bot", "public_key": "MCowBQYDK2VwAyEA+key="},
            _credentials(),
        )
        assert result == {"special_key": {"apiKey": "pub", "type": "ED25519"}}
        q = _sent_query(session)
        assert q["apiName"] == "bot"
        assert "publicKey" not in q
        form = session.request.call_args.kwargs["data"]
        assert parse_qs(form) == {"publicKey": ["MCowBQYDK2VwAyEA+key="]}

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("binance.get_margin_special_key", {}),
            ("binance.update_margin_special_key_ip", {"ip": "1.2.3.4"}),
        ],
    )
    def test_special_key_calls_require_api_key(self, cap, params):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(cap, params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_delete_special_key_by_api_key(self):
        session = fake_session([FakeResponse(200, json_body={})])
        result = _adapter_with(session).execute(
            "binance.delete_margin_special_key",
            {"api_key": "pub", "symbol": "BTCUSDT"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert urlparse(call.args[1]).path == "/sapi/v1/margin/apiKey"
        q = _sent_query(session)
        assert (q["apiKey"], q["symbol"]) == ("pub", "BTCUSDT")
        assert "apiName" not in q
        assert result == {"result": {}}

    def test_oto_working_iceberg_is_optional(self):
        session = fake_session([FakeResponse(200, json_body={"orderListId": 1})])
        _adapter_with(session).execute(
            "binance.create_margin_oto_order_list",
            {
                "symbol": "BTCUSDT",
                "working_type": "LIMIT",
                "working_side": "BUY",
                "working_price": "100",
                "working_quantity": "1",
                "pending_type": "MARKET",
                "pending_side": "SELL",
                "pending_quantity": "1",
            },
            _credentials(),
        )
        assert "workingIcebergQty" not in _sent_query(session)

    def test_special_key_requires_public_key(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "binance.create_margin_special_key", {"api_name": "bot"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_small_liability_assets_sent_comma_separated(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "binance.exchange_margin_small_liability",
            {"asset_names": ["BTC", "ETH"]},
            _credentials(),
        )
        assert _sent_query(session)["assetNames"] == "BTC,ETH"

    def test_isolated_order_forwards_margin_fields(self):
        session = fake_session([FakeResponse(200, json_body={"orderId": 1})])
        result = _adapter_with(session).execute(
            "binance.create_margin_order",
            {
                "symbol": "BTCUSDT",
                "side": "BUY",
                "type": "MARKET",
                "is_isolated": "TRUE",
                "quote_order_qty": "50",
                "side_effect_type": "AUTO_BORROW_REPAY",
                "auto_repay_at_cancel": False,
            },
            _credentials(),
        )
        q = _sent_query(session)
        assert session.request.call_args.args[0] == "POST"
        assert q["isIsolated"] == "TRUE"
        assert q["quoteOrderQty"] == "50"
        assert q["sideEffectType"] == "AUTO_BORROW_REPAY"
        assert q["autoRepayAtCancel"] == "false"
        assert uuid.UUID(q["newClientOrderId"]).version == 4
        assert result == {"order": {"orderId": 1}}

    def test_borrow_repay_rows(self):
        session = fake_session(
            [FakeResponse(200, json_body={"rows": [{"txId": 9}], "total": 1})]
        )
        result = _adapter_with(session).execute(
            "binance.list_margin_borrow_repay",
            {"type": "BORROW", "asset": "USDT", "current": 2, "size": 50},
            _credentials(),
        )
        q = _sent_query(session)
        assert (q["type"], q["asset"], q["current"], q["size"]) == (
            "BORROW",
            "USDT",
            "2",
            "50",
        )
        assert result == {"records": [{"txId": 9}], "total": 1}

    def test_cancel_needs_order_id_or_client_id(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "binance.cancel_margin_order", {"symbol": "BTCUSDT"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestSubAccountRoutes:
    def test_api_key_public_key_goes_in_signed_form_body(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "apiKey": "pub",
                        "secretKey": "s3cr3t",
                        "canTrade": True,
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "binance.create_sub_account_api_key",
            {
                "email": "sub@example.com",
                "api_name": "bot",
                "status": 1,
                "can_trade": True,
                "public_key": "MCowBQYDK2VwAyEA+key=",
            },
            _credentials(),
        )
        assert result == {"api_key": {"apiKey": "pub", "canTrade": True}}
        call = session.request.call_args
        q = _captured_query(session)
        assert "publicKey" not in q
        assert (q["email"], q["apiName"], q["status"], q["canTrade"]) == (
            "sub@example.com",
            "bot",
            "1",
            "true",
        )
        form = call.kwargs["data"]
        assert parse_qs(form) == {"publicKey": ["MCowBQYDK2VwAyEA+key="]}
        assert (
            call.kwargs["headers"]["Content-Type"]
            == "application/x-www-form-urlencoded"
        )
        from urllib.parse import urlencode

        unsigned = urlencode(sorted((k, v) for k, v in q.items() if k != "signature"))
        expected = hmac.new(
            b"S", (unsigned + form).encode(), hashlib.sha256
        ).hexdigest()
        assert q["signature"] == expected

    def test_api_key_requires_public_key(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "binance.create_sub_account_api_key",
                {"email": "sub@example.com", "api_name": "bot", "status": 1},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_move_position_order_args_sent_as_indexed_form_fields(self):
        session = fake_session([FakeResponse(200, json_body={"success": True})])
        _adapter_with(session).execute(
            "binance.move_sub_account_position",
            {
                "from_user_email": "a@example.com",
                "to_user_email": "b@example.com",
                "product_type": "UM",
                "order_args": [
                    {"symbol": "BTCUSDT", "quantity": "0.1", "position_side": "LONG"},
                    {"symbol": "ETHUSDT", "quantity": 2, "position_side": "BOTH"},
                ],
            },
            _credentials(),
        )
        q = _sent_query(session)
        assert not any(k.startswith("orderArgs") for k in q)
        assert q["fromUserEmail"] == "a@example.com"
        form = session.request.call_args.kwargs["data"]
        assert parse_qs(form) == {
            "orderArgs[0].symbol": ["BTCUSDT"],
            "orderArgs[0].quantity": ["0.1"],
            "orderArgs[0].positionSide": ["LONG"],
            "orderArgs[1].symbol": ["ETHUSDT"],
            "orderArgs[1].quantity": ["2"],
            "orderArgs[1].positionSide": ["BOTH"],
        }

    def test_universal_transfer_forwards_wallets_and_token(self):
        session = fake_session([FakeResponse(200, json_body={"tranId": 11})])
        result = _adapter_with(session).execute(
            "binance.sub_account_universal_transfer",
            {
                "to_email": "sub@example.com",
                "from_account_type": "SPOT",
                "to_account_type": "USDT_FUTURE",
                "asset": "USDT",
                "amount": "25",
                "client_tran_id": "move-1",
            },
            _credentials(),
        )
        q = _sent_query(session)
        assert "fromEmail" not in q
        assert q["toEmail"] == "sub@example.com"
        assert q["fromAccountType"] == "SPOT"
        assert q["toAccountType"] == "USDT_FUTURE"
        assert q["clientTranId"] == "move-1"
        assert result == {"transfer": {"tranId": 11}}


class TestAlgoRoutes:
    def test_generated_algo_token_is_32_hex_chars(self):
        session = fake_session([FakeResponse(200, json_body={"algoId": 1})])
        _adapter_with(session).execute(
            "binance.create_spot_twap_order",
            {"symbol": "BTCUSDT", "side": "BUY", "quantity": "1", "duration": 600},
            _credentials(),
        )
        token = _sent_query(session)["clientAlgoId"]
        assert len(token) == 32
        assert uuid.UUID(hex=token).hex == token

    def test_futures_vp_forwards_position_fields(self):
        session = fake_session(
            [FakeResponse(200, json_body={"clientAlgoId": "c" * 32, "success": True})]
        )
        result = _adapter_with(session).execute(
            "binance.create_futures_vp_order",
            {
                "symbol": "BTCUSDT",
                "side": "SELL",
                "quantity": "2",
                "urgency": "HIGH",
                "position_side": "BOTH",
                "reduce_only": True,
                "limit_price": "60000",
                "client_algo_id": "c" * 32,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert urlparse(call.args[1]).path == "/sapi/v1/algo/futures/newOrderVp"
        q = _sent_query(session)
        assert q["urgency"] == "HIGH"
        assert q["positionSide"] == "BOTH"
        assert q["reduceOnly"] == "true"
        assert q["limitPrice"] == "60000"
        assert q["clientAlgoId"] == "c" * 32
        assert result["order"]["success"] is True

    def test_cancel_needs_an_algo_id(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "binance.cancel_spot_algo_order", {}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestStakingRoutes:
    def test_soft_staking_toggle_is_a_destructive_get(self):
        session = fake_session([FakeResponse(200, json_body={"success": True})])
        result = _adapter_with(session).execute(
            "binance.set_soft_staking", {"soft_staking": False}, _credentials()
        )
        assert session.request.call_args.args[0] == "GET"
        assert _sent_query(session)["softStaking"] == "false"
        assert result == {"result": {"success": True}}
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "binance.set_soft_staking"
        )
        assert cap["destructive"] is True

    def test_onchain_subscribe_forwards_options(self):
        session = fake_session([FakeResponse(200, json_body={"purchaseId": 3})])
        _adapter_with(session).execute(
            "binance.subscribe_onchain_yields",
            {
                "project_id": "ETH*90",
                "amount": "1",
                "auto_subscribe": False,
                "source_account": "FUND",
                "redeem_to": "FLEXIBLE",
                "client_id": "sub-1",
            },
            _credentials(),
        )
        q = _sent_query(session)
        assert q["projectId"] == "ETH*90"
        assert q["autoSubscribe"] == "false"
        assert q["sourceAccount"] == "FUND"
        assert q["redeemTo"] == "FLEXIBLE"
        assert q["clientId"] == "sub-1"


class TestLoanRoutes:
    def test_borrow_needs_an_amount(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "binance.borrow_flexible_loan",
                {"loan_coin": "USDT", "collateral_coin": "BTC"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "loan_amount" in exc.value.message

    def test_repay_with_collateral(self):
        session = fake_session([FakeResponse(200, json_body={"repayStatus": "OK"})])
        result = _adapter_with(session).execute(
            "binance.repay_flexible_loan",
            {
                "loan_coin": "USDT",
                "collateral_coin": "BTC",
                "repay_amount": "100",
                "repayment_type": 2,
                "full_repayment": False,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert urlparse(call.args[1]).path == "/sapi/v2/loan/flexible/repay"
        q = _sent_query(session)
        assert (q["loanCoin"], q["collateralCoin"], q["repayAmount"]) == (
            "USDT",
            "BTC",
            "100",
        )
        assert q["repaymentType"] == "2"
        assert q["fullRepayment"] == "false"
        assert result == {"repayment": {"repayStatus": "OK"}}


class TestDualInvestmentRoutes:
    def test_subscribe_forwards_quote_and_plan(self):
        session = fake_session([FakeResponse(200, json_body={"positionId": 10})])
        result = _adapter_with(session).execute(
            "binance.subscribe_dual_investment",
            {
                "id": "741590",
                "order_id": "8257205859",
                "deposit_amount": "0.1",
                "auto_compound_plan": "NONE",
            },
            _credentials(),
        )
        q = _sent_query(session)
        assert (q["id"], q["orderId"], q["depositAmount"]) == (
            "741590",
            "8257205859",
            "0.1",
        )
        assert q["autoCompoundPlan"] == "NONE"
        assert result == {"position": {"positionId": 10}}

    def test_product_list_is_signed(self):
        session = fake_session([FakeResponse(200, json_body={"total": 0, "list": []})])
        _adapter_with(session).execute(
            "binance.list_dual_investment_products",
            {"option_type": "PUT", "exercised_coin": "BTC", "invest_coin": "USDT"},
            _credentials(),
        )
        q = _sent_query(session)
        assert "signature" in q
        assert q["optionType"] == "PUT"


class TestMiningRoutes:
    def test_envelope_with_numeric_success_code(self):
        session = fake_session(
            [FakeResponse(200, json_body={"code": 0, "msg": "", "data": 171})]
        )
        result = _adapter_with(session).execute(
            "binance.create_hashrate_resale",
            {
                "user_name": "pool1",
                "algo": "sha256",
                "start_date": 1700000000000,
                "end_date": 1700086400000,
                "to_pool_user": "pool2",
                "hash_rate": 600000000000,
            },
            _credentials(),
        )
        assert result == {"config_id": 171}
        q = _sent_query(session)
        assert (q["userName"], q["toPoolUser"], q["hashRate"]) == (
            "pool1",
            "pool2",
            "600000000000",
        )
        assert (q["startDate"], q["endDate"]) == ("1700000000000", "1700086400000")

    def test_envelope_failure_raises(self):
        session = fake_session(
            [FakeResponse(200, json_body={"code": -1, "msg": "user not exist"})]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "binance.list_mining_accounts",
                {"algo": "sha256", "user_name": "nobody"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "user not exist" in exc.value.message

    def test_public_algorithms_skip_signature(self):
        session = fake_session(
            [FakeResponse(200, json_body={"code": 0, "data": [{"algoName": "sha256"}]})]
        )
        result = _adapter_with(session).execute(
            "binance.list_mining_algorithms", {}, {}
        )
        assert result == {"algorithms": [{"algoName": "sha256"}]}


class TestEquityRoutes:
    def test_market_buy_by_notional(self):
        session = fake_session([FakeResponse(200, json_body={"orderId": "e1"})])
        result = _adapter_with(session).execute(
            "binance.create_equity_order",
            {
                "symbol": "AAPL",
                "side": "BUY",
                "order_type": "MARKET",
                "notional": "250",
                "wallet_type": "MAIN",
                "tokenize": False,
            },
            _credentials(),
        )
        q = _sent_query(session)
        assert (q["symbol"], q["side"], q["orderType"], q["notional"]) == (
            "AAPL",
            "BUY",
            "MARKET",
            "250",
        )
        assert q["walletType"] == "MAIN"
        assert q["tokenize"] == "false"
        assert len(q["clientOrderId"]) == 36
        assert result == {"order": {"orderId": "e1"}}

    def test_quote_is_public(self):
        session = fake_session([FakeResponse(200, json_body={"symbol": "AAPL"})])
        _adapter_with(session).execute(
            "binance.get_equity_quote", {"symbol": "AAPL"}, {}
        )
        assert "signature" not in _sent_query(session)


class TestPaymentRoutes:
    def test_fiat_withdraw_sends_account_info_as_camel_json(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "code": "000000",
                        "message": "success",
                        "data": {"orderId": "f1"},
                        "success": True,
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "binance.create_fiat_withdrawal",
            {
                "currency": "BRL",
                "api_payment_method": "bank_transfer",
                "amount": "100",
                "account_info": {"account_number": "123", "bank_code_for_pix": "001"},
            },
            _credentials(),
        )
        q = _sent_query(session)
        assert q["apiPaymentMethod"] == "bank_transfer"
        assert q["accountInfo"] == '{"accountNumber":"123","bankCodeForPix":"001"}'
        assert result == {"withdrawal": {"orderId": "f1"}}

    def test_gift_card_failure_envelope_raises(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "code": "12001",
                        "message": "Gift card does not exist.",
                        "success": False,
                    },
                )
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "binance.verify_gift_card", {"reference_no": "0033"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert "does not exist" in exc.value.message

    def test_rebate_envelope_with_long_zero_code(self):
        data = {"page": 1, "totalRecords": 1, "data": [{"asset": "USDT"}]}
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"status": "OK", "code": "000000000", "data": data},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "binance.list_spot_rebates", {"page": 1}, _credentials()
        )
        assert result == {"rebates": data}
        assert _sent_query(session)["page"] == "1"


class TestTravelRuleRoutes:
    def test_deposit_questionnaire_sent_verbatim_with_put(self):
        answers = '{"depositOriginator":1,"orgType":"VASP"}'
        session = fake_session([FakeResponse(200, json_body={"trId": 7})])
        result = _adapter_with(session).execute(
            "binance.submit_travel_rule_deposit_info",
            {"deposit_id": 42, "questionnaire": answers},
            _credentials(),
        )
        assert session.request.call_args.args[0] == "PUT"
        q = _sent_query(session)
        assert q["depositId"] == "42"
        assert q["questionnaire"] == answers
        assert result == {"result": {"trId": 7}}

    def test_withdraw_requires_questionnaire(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "binance.withdraw_travel_rule",
                {"coin": "BTC", "address": "bc1q", "amount": "1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
