"""Tests for the Kraken adapter — mock the Kraken API, test adapter logic."""

import base64
import hashlib
import hmac
import json
import uuid

import pytest
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from clawband_connector.testing import FakeResponse, fake_session

from adapter import KrakenAdapter


CREDS = {
    "api_key": "test-api-key",
    "api_secret": "dGVzdC1hcGktc2VjcmV0LWJhc2U2NA==",  # base64 test value
}


def _adapter_with(session) -> KrakenAdapter:
    adapter = KrakenAdapter(base_url="https://api.kraken.com")
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url="https://api.kraken.com",
        session=bound,
        backoff_base=0,
        backoff_max=0,
        max_retries=0,
    )
    return adapter


def _last_call_kwargs(session) -> dict:
    return session.request.call_args.kwargs


class TestGetAccountBalance:
    def test_returns_balances(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": [],
                        "result": {"ZUSD": "1000.0000", "XXBT": "0.5000"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("kraken.get_account_balance", {}, CREDS)

        assert len(result["balances"]) == 2
        assets = {b["asset"] for b in result["balances"]}
        assert "ZUSD" in assets
        assert "XXBT" in assets

    def test_sends_auth_headers(self):
        session = fake_session(
            [FakeResponse(200, json_body={"error": [], "result": {}})]
        )
        adapter = _adapter_with(session)

        adapter.execute("kraken.get_account_balance", {}, CREDS)

        headers = _last_call_kwargs(session)["headers"]
        assert headers["API-Key"] == "test-api-key"
        assert "API-Sign" in headers


class TestVerify:
    def test_success_issues_one_request(self):
        session = fake_session(
            [FakeResponse(200, json_body={"error": [], "result": {}})]
        )
        adapter = _adapter_with(session)

        result = adapter.verify(CREDS)

        assert result["verified"] is True
        assert result["verified_capability_id"] == "kraken.get_account_balance"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == "https://api.kraken.com/0/private/Balance"

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)

        result = adapter.verify(CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_safe(self):
        from capabilities import CAPABILITIES

        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "kraken.get_account_balance"
        )
        assert not cap.get("destructive")


class TestGetTradeBalance:
    def test_returns_trade_balance(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": [],
                        "result": {
                            "eb": "5000.00",
                            "tb": "4500.00",
                            "m": "100.00",
                            "n": "50.00",
                            "c": "200.00",
                            "v": "150.00",
                            "e": "4550.00",
                            "mf": "4400.00",
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("kraken.get_trade_balance", {}, CREDS)

        assert result["equivalent_balance"] == "5000.00"
        assert result["trade_balance"] == "4500.00"
        assert result["equity"] == "4550.00"

    def test_passes_asset_param(self):
        session = fake_session(
            [FakeResponse(200, json_body={"error": [], "result": {}})]
        )
        adapter = _adapter_with(session)

        adapter.execute("kraken.get_trade_balance", {"asset": "XXBT"}, CREDS)

        call_data = _last_call_kwargs(session)["data"]
        assert call_data["asset"] == "XXBT"


class TestGetOpenOrders:
    def test_returns_open_orders(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": [],
                        "result": {
                            "open": {
                                "OABC-1234-XYZ": {
                                    "status": "open",
                                    "vol": "1.0",
                                    "vol_exec": "0.0",
                                    "cost": "0.0",
                                    "fee": "0.0",
                                    "opentm": 1711670000.0,
                                    "oflags": "post",
                                    "descr": {
                                        "pair": "XBTUSD",
                                        "type": "buy",
                                        "ordertype": "limit",
                                        "price": "50000.0",
                                        "leverage": "none",
                                        "order": "buy 1.0 XBTUSD @ limit 50000.0",
                                    },
                                },
                            },
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("kraken.get_open_orders", {}, CREDS)

        assert result["orders"][0]["oflags"] == "post"
        assert result["orders"][0]["leverage"] == "none"

        assert len(result["orders"]) == 1
        order = result["orders"][0]
        assert order["order_id"] == "OABC-1234-XYZ"
        assert order["pair"] == "XBTUSD"
        assert order["type"] == "buy"
        assert order["ordertype"] == "limit"


class TestGetClosedOrders:
    def test_returns_closed_orders(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": [],
                        "result": {
                            "closed": {
                                "ODEF-5678-ABC": {
                                    "status": "closed",
                                    "vol": "0.5",
                                    "vol_exec": "0.5",
                                    "cost": "25000.0",
                                    "fee": "10.0",
                                    "opentm": 1711660000.0,
                                    "closetm": 1711670000.0,
                                    "reason": None,
                                    "descr": {
                                        "pair": "XBTUSD",
                                        "type": "sell",
                                        "ordertype": "market",
                                        "price": "0",
                                        "order": "sell 0.5 XBTUSD @ market",
                                    },
                                },
                            },
                            "count": 1,
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("kraken.get_closed_orders", {}, CREDS)

        assert len(result["orders"]) == 1
        assert result["count"] == 1
        order = result["orders"][0]
        assert order["status"] == "closed"
        assert order["volume_executed"] == "0.5"

    def test_passes_pagination(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": [],
                        "result": {"closed": {}, "count": 0},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        adapter.execute(
            "kraken.get_closed_orders",
            {"start": 1711660000, "end": 1711670000, "offset": 50},
            CREDS,
        )

        call_data = _last_call_kwargs(session)["data"]
        assert call_data["start"] == 1711660000
        assert call_data["end"] == 1711670000
        assert call_data["ofs"] == 50


class TestGetTradeHistory:
    def test_returns_trades(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": [],
                        "result": {
                            "trades": {
                                "TXXXX-YYYY-ZZZZ": {
                                    "pair": "XBTUSD",
                                    "type": "buy",
                                    "ordertype": "limit",
                                    "price": "50000.0",
                                    "cost": "5000.0",
                                    "fee": "5.0",
                                    "vol": "0.1",
                                    "time": 1711670000.0,
                                    "ordertxid": "OABC-1234-XYZ",
                                },
                            },
                            "count": 1,
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("kraken.get_trade_history", {}, CREDS)

        assert len(result["trades"]) == 1
        trade = result["trades"][0]
        assert trade["trade_id"] == "TXXXX-YYYY-ZZZZ"
        assert trade["pair"] == "XBTUSD"
        assert trade["price"] == "50000.0"
        assert result["count"] == 1


class TestGetLedger:
    def test_returns_ledger_entries(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": [],
                        "result": {
                            "ledger": {
                                "LAAAA-BBBB-CCCC": {
                                    "refid": "TXXXX-YYYY-ZZZZ",
                                    "type": "trade",
                                    "subtype": "",
                                    "asset": "ZUSD",
                                    "amount": "-5000.0",
                                    "fee": "5.0",
                                    "balance": "995.0",
                                    "time": 1711670000.0,
                                },
                            },
                            "count": 1,
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("kraken.get_ledger", {}, CREDS)

        assert len(result["entries"]) == 1
        entry = result["entries"][0]
        assert entry["entry_id"] == "LAAAA-BBBB-CCCC"
        assert entry["type"] == "trade"
        assert entry["asset"] == "ZUSD"
        assert result["count"] == 1


class TestGetTicker:
    def test_returns_ticker(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": [],
                        "result": {
                            "XXBTZUSD": {
                                "a": ["50000.0", "1", "1.000"],
                                "b": ["49999.0", "1", "1.000"],
                                "c": ["50000.0", "0.1"],
                                "v": ["100.0", "500.0"],
                                "p": ["49500.0", "49000.0"],
                                "t": [1000, 5000],
                                "l": ["48000.0", "47000.0"],
                                "h": ["51000.0", "52000.0"],
                                "o": "49000.0",
                            },
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("kraken.get_ticker", {"pair": "XBTUSD"}, CREDS)

        assert len(result["tickers"]) == 1
        ticker = result["tickers"][0]
        assert ticker["pair"] == "XXBTZUSD"
        assert ticker["ask"] == "50000.0"
        assert ticker["bid"] == "49999.0"
        assert ticker["volume_today"] == "100.0"
        assert ticker["opening_price"] == "49000.0"

    def test_requires_pair(self):
        adapter = KrakenAdapter(base_url="https://api.kraken.com")
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("kraken.get_ticker", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetOHLC:
    def test_returns_candles(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": [],
                        "result": {
                            "XXBTZUSD": [
                                [
                                    1711670000,
                                    "50000.0",
                                    "51000.0",
                                    "49000.0",
                                    "50500.0",
                                    "50200.0",
                                    "10.0",
                                    100,
                                ],
                            ],
                            "last": 1711670000,
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("kraken.get_ohlc", {"pair": "XBTUSD"}, CREDS)

        assert len(result["candles"]) == 1
        candle = result["candles"][0]
        assert candle["open"] == "50000.0"
        assert candle["high"] == "51000.0"
        assert candle["close"] == "50500.0"
        assert result["last"] == 1711670000

    def test_passes_interval(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": [],
                        "result": {"XXBTZUSD": [], "last": 0},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        adapter.execute("kraken.get_ohlc", {"pair": "XBTUSD", "interval": 60}, CREDS)

        call_params = _last_call_kwargs(session)["params"]
        assert call_params["interval"] == 60


class TestGetOrderbook:
    def test_returns_orderbook(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": [],
                        "result": {
                            "XXBTZUSD": {
                                "asks": [["50100.0", "1.0", 1711670000]],
                                "bids": [["49900.0", "2.0", 1711670000]],
                            },
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("kraken.get_orderbook", {"pair": "XBTUSD"}, CREDS)

        assert len(result["asks"]) == 1
        assert result["asks"][0]["price"] == "50100.0"
        assert len(result["bids"]) == 1
        assert result["bids"][0]["price"] == "49900.0"


class TestPlaceOrder:
    def test_places_market_order(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": [],
                        "result": {
                            "descr": {"order": "buy 0.1 XBTUSD @ market"},
                            "txid": ["OABC-1234-XYZ"],
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "kraken.place_order",
            {"pair": "XBTUSD", "type": "buy", "ordertype": "market", "volume": 0.1},
            CREDS,
        )

        assert result["txid"] == ["OABC-1234-XYZ"]

    def test_places_limit_order_with_price(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": [],
                        "result": {"descr": {}, "txid": ["ODEF-5678-ABC"]},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        adapter.execute(
            "kraken.place_order",
            {
                "pair": "XBTUSD",
                "type": "buy",
                "ordertype": "limit",
                "volume": 1.0,
                "price": "50000",
            },
            CREDS,
        )

        call_data = _last_call_kwargs(session)["data"]
        assert call_data["price"] == "50000"
        assert call_data["volume"] == "1.0"


class TestCancelOrder:
    def test_cancels_order(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": [],
                        "result": {"count": 1, "pending": False},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "kraken.cancel_order",
            {"txid": "OABC-1234-XYZ"},
            CREDS,
        )

        assert result["count"] == 1

    def test_requires_txid(self):
        adapter = KrakenAdapter(base_url="https://api.kraken.com")
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("kraken.cancel_order", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


def _ok(result) -> object:
    return fake_session([FakeResponse(200, json_body={"error": [], "result": result})])


def _call(session) -> tuple:
    """Return (method, url, kwargs) of the last request."""
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


def _run(capability: str, params: dict, result, creds=CREDS):
    session = _ok(result)
    out = _adapter_with(session).execute(capability, params, creds)
    return out, _call(session)


def _expected_json_sign(url_path: str, body: str, nonce) -> str:
    digest = hashlib.sha256((str(nonce) + body).encode()).digest()
    mac = hmac.new(
        base64.b64decode(CREDS["api_secret"]),
        url_path.encode() + digest,
        hashlib.sha512,
    )
    return base64.b64encode(mac.digest()).decode()


class TestMarketData:
    def test_server_time(self):
        out, (method, url, _) = _run(
            "kraken.get_server_time",
            {},
            {"unixtime": 1700000000, "rfc1123": "Tue, 14 Nov 23 22:13:20 +0000"},
        )
        assert method == "GET"
        assert url == "https://api.kraken.com/0/public/Time"
        assert out["unixtime"] == 1700000000

    def test_system_status(self):
        out, (method, url, _) = _run(
            "kraken.get_system_status",
            {},
            {"status": "online", "timestamp": "2026-10-28T00:00:00Z"},
        )
        assert (method, url) == ("GET", "https://api.kraken.com/0/public/SystemStatus")
        assert out["status"] == "online"
        assert out["upcoming_maintenance"] == []
        assert out["emergency"] == []

    def test_maintenance_schedule(self):
        out, (_, url, _) = _run(
            "kraken.get_maintenance_schedule",
            {},
            {"events": [{"event_id": 7, "title": "Upgrade"}]},
        )
        assert url.endswith("/0/public/MaintenanceSchedule")
        assert out["events"][0]["event_id"] == 7

    def test_asset_info(self):
        out, (method, url, kwargs) = _run(
            "kraken.get_asset_info",
            {"asset": "XBT,ETH", "aclass": "currency"},
            {"XXBT": {"altname": "XBT", "decimals": 10}},
        )
        assert (method, url) == ("GET", "https://api.kraken.com/0/public/Assets")
        assert kwargs["params"] == {"asset": "XBT,ETH", "aclass": "currency"}
        assert out["assets"] == [{"asset": "XXBT", "altname": "XBT", "decimals": 10}]

    def test_asset_pairs(self):
        out, (_, url, kwargs) = _run(
            "kraken.get_asset_pairs",
            {"pair": "XBTUSD", "info": "margin", "country_code": "US"},
            {"XXBTZUSD": {"altname": "XBTUSD", "ordermin": "0.0001"}},
        )
        assert url.endswith("/0/public/AssetPairs")
        assert kwargs["params"] == {
            "pair": "XBTUSD",
            "info": "margin",
            "country_code": "US",
        }
        assert out["pairs"][0]["pair"] == "XXBTZUSD"
        assert out["pairs"][0]["ordermin"] == "0.0001"

    def test_recent_trades(self):
        out, (_, url, kwargs) = _run(
            "kraken.get_recent_trades",
            {"pair": "XBTUSD", "since": "1700000000", "count": 2},
            {
                "XXBTZUSD": [
                    ["50000.1", "0.01", 1700000001.1, "b", "m", "", 101],
                    ["50000.2", "0.02", 1700000002.2, "s", "l", "", 102],
                ],
                "last": "1700000002200000000",
            },
        )
        assert url.endswith("/0/public/Trades")
        assert kwargs["params"] == {
            "pair": "XBTUSD",
            "since": "1700000000",
            "count": 2,
        }
        assert out["pair"] == "XXBTZUSD"
        assert out["last"] == "1700000002200000000"
        assert out["trades"][0]["side"] == "buy"
        assert out["trades"][0]["ordertype"] == "market"
        assert out["trades"][1]["side"] == "sell"
        assert out["trades"][1]["trade_id"] == 102

    def test_recent_trades_requires_pair(self):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute("kraken.get_recent_trades", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_recent_spreads(self):
        out, (_, url, kwargs) = _run(
            "kraken.get_recent_spreads",
            {"pair": "XBTUSD", "since": 5},
            {"XXBTZUSD": [[1700000000, "49999.9", "50000.0"]], "last": 1700000000},
        )
        assert url.endswith("/0/public/Spread")
        assert kwargs["params"] == {"pair": "XBTUSD", "since": 5}
        assert out["spreads"] == [
            {"time": 1700000000, "bid": "49999.9", "ask": "50000.0"}
        ]
        assert out["last"] == 1700000000

    def test_grouped_orderbook(self):
        out, (_, url, kwargs) = _run(
            "kraken.get_grouped_orderbook",
            {"pair": "XBTUSD", "depth": 25, "grouping": 5},
            {
                "pair": "XBT/USD",
                "grouping": 5,
                "bids": [{"price": "49990", "qty": "1.2"}],
                "asks": [{"price": "50010", "qty": "0.8"}],
            },
        )
        assert url.endswith("/0/public/GroupedBook")
        assert kwargs["params"] == {"pair": "XBTUSD", "depth": 25, "grouping": 5}
        assert out["grouping"] == 5
        assert out["bids"][0]["qty"] == "1.2"

    def test_level3_orderbook_is_signed(self):
        out, (method, url, kwargs) = _run(
            "kraken.get_level3_orderbook",
            {"pair": "XBTUSD", "depth": 0},
            {
                "pair": "XBT/USD",
                "bids": [{"price": "1", "qty": "2", "order_id": "O1"}],
                "asks": [],
            },
        )
        assert (method, url) == ("POST", "https://api.kraken.com/0/private/Level3")
        assert kwargs["data"]["pair"] == "XBTUSD"
        assert kwargs["data"]["depth"] == 0
        assert "API-Sign" in kwargs["headers"]
        assert out["bids"][0]["order_id"] == "O1"

    def test_pre_trade(self):
        out, (_, url, kwargs) = _run(
            "kraken.get_pre_trade",
            {"symbol": "BTC/USD"},
            {"symbol": "BTC/USD", "bids": [], "asks": []},
        )
        assert url.endswith("/0/public/PreTrade")
        assert kwargs["params"] == {"symbol": "BTC/USD"}
        assert out["symbol"] == "BTC/USD"

    def test_post_trade(self):
        out, (_, url, kwargs) = _run(
            "kraken.get_post_trade",
            {"symbol": "BTC/USD", "from_ts": "2026-10-01T00:00:00Z", "count": 10},
            {"trades": [{"trade_id": "T1"}], "count": 1, "last_ts": "x"},
        )
        assert url.endswith("/0/public/PostTrade")
        assert kwargs["params"] == {
            "symbol": "BTC/USD",
            "from_ts": "2026-10-01T00:00:00Z",
            "count": 10,
        }
        assert out["count"] == 1
        assert out["last_ts"] == "x"


class TestAccountData:
    def test_extended_balance(self):
        out, (method, url, _) = _run(
            "kraken.get_extended_balance",
            {},
            {"ZUSD": {"balance": "10.0", "hold_trade": "2.0"}},
        )
        assert (method, url) == ("POST", "https://api.kraken.com/0/private/BalanceEx")
        assert out["balances"] == [
            {
                "asset": "ZUSD",
                "balance": "10.0",
                "credit": None,
                "credit_used": None,
                "hold_trade": "2.0",
            }
        ]

    def test_credit_lines(self):
        out, (_, url, _) = _run(
            "kraken.get_credit_lines",
            {},
            {
                "asset_details": {"ZUSD": {"balance": "1", "credit": "100"}},
                "limits_monitor": {"total_credit_usd": "100"},
            },
        )
        assert url.endswith("/0/private/CreditLines")
        assert out["assets"][0] == {"asset": "ZUSD", "balance": "1", "credit": "100"}
        assert out["limits_monitor"]["total_credit_usd"] == "100"

    def test_credit_lines_empty(self):
        out, _ = _run("kraken.get_credit_lines", {}, None)
        assert out == {"assets": [], "limits_monitor": None}

    def test_trade_volume(self):
        out, (_, url, kwargs) = _run(
            "kraken.get_trade_volume",
            {"pair": "XBTUSD", "fee_schedule": True},
            {
                "currency": "ZUSD",
                "volume": "1000",
                "fees": {"XXBTZUSD": {"fee": "0.26"}},
                "fees_maker": {"XXBTZUSD": {"fee": "0.16"}},
            },
        )
        assert url.endswith("/0/private/TradeVolume")
        assert kwargs["data"]["pair"] == "XBTUSD"
        assert kwargs["data"]["fee_schedule"] == "true"
        assert out["fees"] == [{"pair": "XXBTZUSD", "fee": "0.26"}]
        assert out["fees_maker"][0]["fee"] == "0.16"

    def test_query_orders(self):
        out, (_, url, kwargs) = _run(
            "kraken.query_orders",
            {"txid": "O1,O2", "trades": True, "userref": 7, "cl_ord_id": "c-1"},
            {
                "O1": {
                    "status": "closed",
                    "userref": 7,
                    "vol": "1",
                    "vol_exec": "1",
                    "price": "50000",
                    "closetm": 1700000000.5,
                    "descr": {"pair": "XBTUSD", "type": "buy", "ordertype": "limit"},
                }
            },
        )
        assert url.endswith("/0/private/QueryOrders")
        assert kwargs["data"]["txid"] == "O1,O2"
        assert kwargs["data"]["trades"] == "true"
        assert kwargs["data"]["userref"] == 7
        assert kwargs["data"]["cl_ord_id"] == "c-1"
        order = out["orders"][0]
        assert order["order_id"] == "O1"
        assert order["pair"] == "XBTUSD"
        assert order["average_price"] == "50000"
        assert order["close_time"] == 1700000000.5
        assert order["userref"] == 7

    def test_query_orders_requires_txid(self):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute("kraken.query_orders", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_order_amends(self):
        out, (_, url, kwargs) = _run(
            "kraken.get_order_amends",
            {"order_id": "O1"},
            {"count": 2, "amends": [{"amend_id": "A1", "amend_type": "original"}]},
        )
        assert url.endswith("/0/private/OrderAmends")
        assert kwargs["data"]["order_id"] == "O1"
        assert out["count"] == 2
        assert out["amends"][0]["amend_id"] == "A1"

    def test_query_trades(self):
        out, (_, url, kwargs) = _run(
            "kraken.query_trades",
            {"txid": "T1", "ledgers": True},
            {
                "T1": {
                    "ordertxid": "O1",
                    "postxid": "P1",
                    "pair": "XXBTZUSD",
                    "vol": "0.5",
                    "maker": True,
                    "ledgers": ["L1"],
                }
            },
        )
        assert url.endswith("/0/private/QueryTrades")
        assert kwargs["data"]["txid"] == "T1"
        assert kwargs["data"]["ledgers"] == "true"
        trade = out["trades"][0]
        assert trade["trade_id"] == "T1"
        assert trade["order_id"] == "O1"
        assert trade["position_id"] == "P1"
        assert trade["volume"] == "0.5"
        assert trade["ledgers"] == ["L1"]

    def test_open_positions(self):
        out, (_, url, kwargs) = _run(
            "kraken.get_open_positions",
            {"docalcs": True},
            {"TP1": {"pair": "XXBTZUSD", "vol": "1", "net": "+5"}},
        )
        assert url.endswith("/0/private/OpenPositions")
        assert kwargs["data"]["docalcs"] == "true"
        assert out["positions"] == [
            {"position_id": "TP1", "pair": "XXBTZUSD", "vol": "1", "net": "+5"}
        ]

    def test_open_positions_consolidated(self):
        out, (_, _, kwargs) = _run(
            "kraken.get_open_positions",
            {"consolidation": "market"},
            [{"pair": "XXBTZUSD", "positions": "2"}],
        )
        assert kwargs["data"]["consolidation"] == "market"
        assert out["positions"] == [{"pair": "XXBTZUSD", "positions": "2"}]

    def test_query_ledgers(self):
        out, (_, url, kwargs) = _run(
            "kraken.query_ledgers",
            {"id": "L1"},
            {
                "L1": {
                    "refid": "R1",
                    "type": "deposit",
                    "aclass": "currency",
                    "asset": "ZUSD",
                    "amount": "100",
                }
            },
        )
        assert url.endswith("/0/private/QueryLedgers")
        assert kwargs["data"]["id"] == "L1"
        entry = out["entries"][0]
        assert entry["entry_id"] == "L1"
        assert entry["ref_id"] == "R1"
        assert entry["asset_class"] == "currency"

    def test_api_key_info_masks_key(self):
        out, (_, url, _) = _run(
            "kraken.get_api_key_info",
            {},
            {
                "api_key_name": "agent",
                "api_key": "abcdefghijklmnopWXYZ",
                "permissions": ["funds:query"],
            },
        )
        assert url.endswith("/0/private/GetApiKeyInfo")
        assert out["api_key"] == "***WXYZ"
        assert out["api_key_name"] == "agent"
        assert out["permissions"] == ["funds:query"]

    def test_list_wallet_accounts(self):
        out, (_, url, _) = _run(
            "kraken.list_wallet_accounts",
            {},
            {
                "accounts": [{"account_id": "AA11", "type": "main"}],
                "cursor": {"next": None},
            },
        )
        assert url.endswith("/0/private/ListWalletAccounts")
        assert out["accounts"][0]["account_id"] == "AA11"
        assert out["next_cursor"] is None


class TestExports:
    def test_add_export(self):
        out, (_, url, kwargs) = _run(
            "kraken.add_export",
            {
                "report": "ledgers",
                "description": "Q3 ledgers",
                "format": "CSV",
                "start": 1688169600,
                "end": 1696118399,
            },
            {"id": "TCJA"},
        )
        assert url.endswith("/0/private/AddExport")
        data = kwargs["data"]
        assert data["report"] == "ledgers"
        assert data["description"] == "Q3 ledgers"
        assert data["starttm"] == 1688169600
        assert data["endtm"] == 1696118399
        assert out == {"id": "TCJA"}

    def test_add_export_requires_description(self):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute("kraken.add_export", {"report": "trades"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_export_status(self):
        out, (_, url, kwargs) = _run(
            "kraken.get_export_status",
            {"report": "trades"},
            [{"id": "TCJA", "status": "Processed"}],
        )
        assert url.endswith("/0/private/ExportStatus")
        assert kwargs["data"]["report"] == "trades"
        assert out["reports"][0]["status"] == "Processed"

    def test_remove_export(self):
        out, (_, url, kwargs) = _run(
            "kraken.remove_export",
            {"id": "TCJA", "type": "delete"},
            {"delete": True},
        )
        assert url.endswith("/0/private/RemoveExport")
        assert kwargs["data"]["id"] == "TCJA"
        assert kwargs["data"]["type"] == "delete"
        assert out == {"deleted": True, "cancelled": False}


class TestOrderManagement:
    def test_amend_order(self):
        out, (_, url, kwargs) = _run(
            "kraken.amend_order",
            {"txid": "O1", "limit_price": "50100", "post_only": True},
            {"amend_id": "A9"},
        )
        assert url.endswith("/0/private/AmendOrder")
        assert kwargs["data"]["txid"] == "O1"
        assert kwargs["data"]["limit_price"] == "50100"
        assert kwargs["data"]["post_only"] == "true"
        assert out == {"amend_id": "A9"}

    def test_amend_order_requires_identifier(self):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute("kraken.amend_order", {"order_qty": "1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_edit_order(self):
        out, (_, url, kwargs) = _run(
            "kraken.edit_order",
            {"txid": "O1", "pair": "XBTUSD", "volume": "2", "price": "49000"},
            {
                "txid": "O2",
                "originaltxid": "O1",
                "status": "ok",
                "volume": "2",
                "price": "49000",
                "orders_cancelled": 1,
                "descr": {"order": "buy 2 XBTUSD @ limit 49000"},
            },
        )
        assert url.endswith("/0/private/EditOrder")
        assert kwargs["data"]["txid"] == "O1"
        assert kwargs["data"]["pair"] == "XBTUSD"
        assert kwargs["data"]["volume"] == "2"
        assert out["txid"] == "O2"
        assert out["original_txid"] == "O1"
        assert out["description"] == "buy 2 XBTUSD @ limit 49000"

    def test_edit_order_xstocks(self):
        out, (_, _, kwargs) = _run(
            "kraken.edit_order",
            {
                "txid": "O1",
                "pair": "AAPLxUSD",
                "asset_class": "tokenized_asset",
                "userref": 5,
            },
            {"txid": "O2", "newuserref": "5", "olduserref": "4"},
        )
        assert kwargs["data"]["asset_class"] == "tokenized_asset"
        assert kwargs["data"]["userref"] == 5
        assert out["new_userref"] == "5"
        assert out["old_userref"] == "4"

    def test_edit_order_requires_pair(self):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute("kraken.edit_order", {"txid": "O1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_cancel_all_orders(self):
        out, (method, url, _) = _run(
            "kraken.cancel_all_orders", {}, {"count": 4, "pending": False}
        )
        assert (method, url) == ("POST", "https://api.kraken.com/0/private/CancelAll")
        assert out == {"count": 4, "pending": False}

    def test_cancel_all_orders_after(self):
        out, (_, url, kwargs) = _run(
            "kraken.cancel_all_orders_after",
            {"timeout": 60},
            {
                "currentTime": "2026-10-28T00:00:00Z",
                "triggerTime": "2026-10-28T00:01:00Z",
            },
        )
        assert url.endswith("/0/private/CancelAllOrdersAfter")
        assert kwargs["data"]["timeout"] == 60
        assert out["trigger_time"] == "2026-10-28T00:01:00Z"

    def test_cancel_all_orders_after_zero_disables(self):
        _, (_, _, kwargs) = _run(
            "kraken.cancel_all_orders_after",
            {"timeout": 0},
            {"currentTime": "x", "triggerTime": "0"},
        )
        assert kwargs["data"]["timeout"] == 0

    @pytest.mark.parametrize("bad", [None, -1, 86400, "60", True])
    def test_cancel_all_orders_after_rejects_bad_timeout(self, bad):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute(
                "kraken.cancel_all_orders_after", {"timeout": bad}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


BATCH = [
    {"type": "buy", "ordertype": "limit", "volume": 1.25, "price": "49000"},
    {"type": "sell", "ordertype": "limit", "volume": "1", "price": 51000, "userref": 9},
]


class TestAddOrderBatch:
    def test_sends_signed_json_body(self, monkeypatch):
        session = _ok(
            {
                "orders": [
                    {"txid": "O1", "descr": {"order": "buy 1.25 XBTUSD @ 49000"}},
                    {"txid": "O2", "descr": {"order": "sell 1 XBTUSD @ 51000"}},
                ]
            }
        )
        adapter = _adapter_with(session)
        monkeypatch.setattr(adapter, "_nonce", lambda: 1700000000000)

        out = adapter.execute(
            "kraken.add_order_batch",
            {"pair": "XBTUSD", "orders": BATCH, "validate": True},
            CREDS,
        )

        method, url, kwargs = _call(session)
        assert (method, url) == (
            "POST",
            "https://api.kraken.com/0/private/AddOrderBatch",
        )
        assert kwargs["headers"]["Content-Type"] == "application/json"
        body = json.loads(kwargs["data"])
        assert body["pair"] == "XBTUSD"
        assert body["validate"] is True
        assert body["nonce"] == 1700000000000
        assert body["orders"][0]["volume"] == "1.25"
        assert body["orders"][1]["price"] == "51000"
        assert kwargs["headers"]["API-Sign"] == _expected_json_sign(
            "/0/private/AddOrderBatch", kwargs["data"], 1700000000000
        )
        assert out["orders"][0]["txid"] == "O1"
        assert out["orders"][1]["userref"] == 9

    def test_generates_cl_ord_id_unless_reference_given(self):
        session = _ok({"orders": [{"txid": "O1"}, {"txid": "O2"}]})
        adapter = _adapter_with(session)

        out = adapter.execute(
            "kraken.add_order_batch", {"pair": "XBTUSD", "orders": BATCH}, CREDS
        )

        body = json.loads(_call(session)[2]["data"])
        generated = body["orders"][0]["cl_ord_id"]
        assert uuid.UUID(generated).version == 4
        assert "cl_ord_id" not in body["orders"][1]
        assert body["orders"][1]["userref"] == 9
        assert out["orders"][0]["cl_ord_id"] == generated

    def test_caller_cl_ord_id_passed_through(self):
        orders = [
            dict(BATCH[0], cl_ord_id="mine-1"),
            dict(BATCH[0], cl_ord_id="mine-2"),
        ]
        session = _ok({"orders": [{"txid": "O1"}, {"txid": "O2"}]})
        _adapter_with(session).execute(
            "kraken.add_order_batch", {"pair": "XBTUSD", "orders": orders}, CREDS
        )
        body = json.loads(_call(session)[2]["data"])
        assert [o["cl_ord_id"] for o in body["orders"]] == ["mine-1", "mine-2"]

    def test_reports_per_order_errors(self):
        out, _ = _run(
            "kraken.add_order_batch",
            {"pair": "XBTUSD", "orders": BATCH},
            {"orders": [{"txid": "O1"}, {"error": "EOrder:Insufficient funds"}]},
        )
        assert out["orders"][1]["error"] == "EOrder:Insufficient funds"
        assert out["orders"][1]["txid"] is None

    @pytest.mark.parametrize(
        "orders",
        [None, [BATCH[0]], [BATCH[0]] * 16, [BATCH[0], {"type": "buy"}], [BATCH[0], 1]],
    )
    def test_rejects_invalid_orders(self, orders):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute(
                "kraken.add_order_batch", {"pair": "XBTUSD", "orders": orders}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestCancelOrderBatch:
    def test_sends_ids(self):
        session = _ok({"count": 3})
        out = _adapter_with(session).execute(
            "kraken.cancel_order_batch",
            {"txids": ["O1", "O2"], "cl_ord_ids": ["c-1"]},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == (
            "POST",
            "https://api.kraken.com/0/private/CancelOrderBatch",
        )
        body = json.loads(kwargs["data"])
        assert body["orders"] == [{"txid": "O1"}, {"txid": "O2"}]
        assert body["cl_ord_ids"] == [{"cl_ord_id": "c-1"}]
        assert out == {"count": 3}

    def test_requires_ids(self):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute("kraken.cancel_order_batch", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_rejects_more_than_50(self):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute(
                "kraken.cancel_order_batch",
                {"txids": [f"O{i}" for i in range(51)]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestStrategies:
    def test_add_twap_limit(self):
        out, (_, url, kwargs) = _run(
            "kraken.add_strategy",
            {
                "symbol": "BTC/USD",
                "side": "buy",
                "volume": 2,
                "ordertype": "limit",
                "price": "50000",
                "expiretm": "+3600",
            },
            {"strategy_id": "AS123"},
        )
        assert url.endswith("/0/private/AddStrategy")
        data = kwargs["data"]
        assert data["strategy_type"] == "twap"
        assert data["asset_class"] == "forex"
        assert data["volume"] == "2"
        assert data["price"] == "50000"
        assert data["expiretm"] == "+3600"
        assert out == {"strategy_id": "AS123"}

    def test_add_limit_requires_price(self):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute(
                "kraken.add_strategy",
                {
                    "symbol": "BTC/USD",
                    "side": "buy",
                    "volume": "1",
                    "ordertype": "limit",
                    "expiretm": "+3600",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "field,value", [("volume", "-1"), ("volume", 1e-7), ("price", "1,000")]
    )
    def test_add_rejects_bad_decimal(self, field, value):
        params = {
            "symbol": "BTC/USD",
            "side": "buy",
            "volume": "1",
            "ordertype": "limit",
            "price": "50000",
            "expiretm": "+3600",
            field: value,
        }
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("kraken.add_strategy", params, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_cancel(self):
        out, (_, url, kwargs) = _run(
            "kraken.cancel_strategy", {"strategy_id": "AS123"}, {"strategy_id": "AS123"}
        )
        assert url.endswith("/0/private/CancelStrategy")
        assert kwargs["data"]["strategy_id"] == "AS123"
        assert out == {"strategy_id": "AS123"}

    def test_open(self):
        out, (_, url, _) = _run(
            "kraken.get_open_strategies",
            {},
            {"open": {"AS1": {"strategy_id": "AS1", "status": "open"}}},
        )
        assert url.endswith("/0/private/GetOpenStrategies")
        assert out["strategies"] == [{"strategy_id": "AS1", "status": "open"}]

    def test_query(self):
        out, (_, url, kwargs) = _run(
            "kraken.query_strategies",
            {"strategy_ids": "AS1,AS2"},
            {"strategies": {"AS1": {"strategy_id": "AS1"}}},
        )
        assert url.endswith("/0/private/QueryStrategies")
        assert kwargs["data"]["strategy_ids"] == "AS1,AS2"
        assert out["strategies"][0]["strategy_id"] == "AS1"

    def test_closed(self):
        out, (_, url, kwargs) = _run(
            "kraken.get_closed_strategies",
            {
                "status": "expired",
                "asset_class": "tokenized_asset",
                "limit": 10,
                "cursor": "c1",
            },
            {"closed": [{"strategy_id": "AS9"}], "next_cursor": "c2"},
        )
        assert url.endswith("/0/private/GetClosedStrategies")
        assert kwargs["data"]["status"] == "expired"
        assert kwargs["data"]["asset_class"] == "tokenized_asset"
        assert kwargs["data"]["cursor"] == "c1"
        assert out["next_cursor"] == "c2"
        assert out["strategies"][0]["strategy_id"] == "AS9"


class TestEarn:
    def test_list_strategies(self):
        out, (_, url, kwargs) = _run(
            "kraken.list_earn_strategies",
            {
                "asset": "DOT",
                "limit": 5,
                "ascending": False,
                "lock_type": ["bonded", "instant"],
            },
            {"items": [{"id": "ESRF", "asset": "DOT"}], "next_cursor": "2"},
        )
        assert url.endswith("/0/private/Earn/Strategies")
        assert kwargs["headers"]["Content-Type"] == "application/json"
        body = json.loads(kwargs["data"])
        assert body["asset"] == "DOT"
        assert body["limit"] == 5
        assert body["ascending"] is False
        assert body["lock_type"] == ["bonded", "instant"]
        assert kwargs["headers"]["API-Sign"] == _expected_json_sign(
            "/0/private/Earn/Strategies", kwargs["data"], body["nonce"]
        )
        assert out["strategies"][0]["id"] == "ESRF"
        assert out["next_cursor"] == "2"

    def test_list_strategies_rejects_scalar_lock_type(self):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute(
                "kraken.list_earn_strategies", {"lock_type": "bonded"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_allocations(self):
        out, (_, url, kwargs) = _run(
            "kraken.list_earn_allocations",
            {"hide_zero_allocations": True},
            {
                "converted_asset": "USD",
                "items": [{"strategy_id": "ESRF"}],
                "total_allocated": "10",
                "total_rewarded": "1",
            },
        )
        assert url.endswith("/0/private/Earn/Allocations")
        assert kwargs["data"]["hide_zero_allocations"] == "true"
        assert out["allocations"][0]["strategy_id"] == "ESRF"
        assert out["total_allocated"] == "10"

    @pytest.mark.parametrize(
        "capability,endpoint",
        [
            ("kraken.allocate_earn_funds", "Earn/Allocate"),
            ("kraken.deallocate_earn_funds", "Earn/Deallocate"),
        ],
    )
    def test_move_funds(self, capability, endpoint):
        out, (_, url, kwargs) = _run(
            capability, {"strategy_id": "ESRF", "amount": 1.5}, True
        )
        assert url.endswith(f"/0/private/{endpoint}")
        assert kwargs["data"]["strategy_id"] == "ESRF"
        assert kwargs["data"]["amount"] == "1.5"
        assert out == {"accepted": True}

    @pytest.mark.parametrize("amount", ["-5", 1e-7, "abc"])
    def test_move_funds_rejects_bad_amount(self, amount):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "kraken.allocate_earn_funds",
                {"strategy_id": "ESRF", "amount": amount},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_move_funds_requires_amount(self):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute(
                "kraken.allocate_earn_funds", {"strategy_id": "ESRF"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_earn_error_is_bad_request(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"error": ["EEarn:Insufficient funds"], "result": None},
                )
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "kraken.allocate_earn_funds",
                {"strategy_id": "ESRF", "amount": "1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,endpoint",
        [
            ("kraken.get_earn_allocate_status", "Earn/AllocateStatus"),
            ("kraken.get_earn_deallocate_status", "Earn/DeallocateStatus"),
        ],
    )
    def test_status(self, capability, endpoint):
        out, (_, url, kwargs) = _run(
            capability, {"strategy_id": "ESRF"}, {"pending": True}
        )
        assert url.endswith(f"/0/private/{endpoint}")
        assert kwargs["data"]["strategy_id"] == "ESRF"
        assert out == {"pending": True}


class TestErrorMapping:
    @pytest.mark.parametrize(
        "error,code,retryable",
        [
            ("EAPI:Rate limit exceeded", RATE_LIMITED, True),
            ("EGeneral:Too many requests", RATE_LIMITED, True),
            ("EGeneral:Invalid arguments:volume", BAD_REQUEST, False),
            ("EQuery:Unknown asset pair", BAD_REQUEST, False),
            ("EFunding:Unknown withdraw key", BAD_REQUEST, False),
            ("EFunding:Invalid amount", BAD_REQUEST, False),
            ("EEarn:Insufficient funds", BAD_REQUEST, False),
            ("EService:Unavailable", UPSTREAM_ERROR, True),
            ("EService:Busy", UPSTREAM_ERROR, True),
        ],
    )
    def test_maps_error_prefixes(self, error, code, retryable):
        session = fake_session(
            [FakeResponse(200, json_body={"error": [error], "result": {}})]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "kraken.get_recent_trades", {"pair": "XBTUSD"}, CREDS
            )
        assert exc.value.code == code
        assert exc.value.retryable is retryable


class TestOrderAndHistoryFilters:
    def test_open_orders_cursor_and_filters(self):
        out, (_, url, kwargs) = _run(
            "kraken.get_open_orders",
            {"userref": 7, "cl_ord_id": "mine-1", "cursor": "c1", "limit": 20},
            {
                "open": {"O1": {"userref": 7, "cl_ord_id": "mine-1", "descr": {}}},
                "cursor": {"next": "c2"},
            },
        )
        assert url.endswith("/0/private/OpenOrders")
        data = kwargs["data"]
        assert data["userref"] == 7
        assert data["cl_ord_id"] == "mine-1"
        assert data["cursor"] == "c1"
        assert data["with_cursor"] == "true"
        assert data["limit"] == 20
        assert out["orders"][0]["cl_ord_id"] == "mine-1"
        assert out["next_cursor"] == "c2"

    def test_open_orders_without_cursor_omits_paging(self):
        out, (_, _, kwargs) = _run("kraken.get_open_orders", {}, {"open": {}})
        assert "with_cursor" not in kwargs["data"]
        assert out["next_cursor"] is None

    def test_closed_orders_filters(self):
        out, (_, url, kwargs) = _run(
            "kraken.get_closed_orders",
            {"closetime": "close", "without_count": True, "with_cursor": True},
            {"closed": {}, "count": 0, "cursor": {"next": "n"}},
        )
        assert url.endswith("/0/private/ClosedOrders")
        data = kwargs["data"]
        assert data["closetime"] == "close"
        assert data["without_count"] == "true"
        assert data["with_cursor"] == "true"
        assert out["next_cursor"] == "n"

    def test_trade_history_filters(self):
        out, (_, url, kwargs) = _run(
            "kraken.get_trade_history",
            {"pair": "XBTUSD", "ledgers": True, "limit": 50, "with_cursor": True},
            {
                "trades": {"T1": {"pair": "XXBTZUSD", "ledgers": ["L1"]}},
                "count": 1,
                "cursor": {"next": "t2"},
            },
        )
        assert url.endswith("/0/private/TradesHistory")
        data = kwargs["data"]
        assert data["pair"] == "XBTUSD"
        assert data["ledgers"] == "true"
        assert data["limit"] == 50
        assert data["with_cursor"] == "true"
        assert out["trades"][0]["ledgers"] == ["L1"]
        assert out["next_cursor"] == "t2"

    def test_ledger_dividend_type(self):
        _, (_, _, kwargs) = _run("kraken.get_ledger", {"type": "dividend"}, {})
        assert kwargs["data"]["type"] == "dividend"

    def test_ledger_cursor(self):
        out, (_, url, kwargs) = _run(
            "kraken.get_ledger",
            {"cursor": "l1", "without_count": True},
            {"ledger": {}, "count": None, "cursor": {"next": None}},
        )
        assert url.endswith("/0/private/Ledgers")
        assert kwargs["data"]["cursor"] == "l1"
        assert kwargs["data"]["with_cursor"] == "true"
        assert kwargs["data"]["without_count"] == "true"
        assert out["next_cursor"] is None

    def test_cancel_order_by_client_order_id(self):
        out, (_, url, kwargs) = _run(
            "kraken.cancel_order", {"cl_ord_id": "mine-1"}, {"count": 1}
        )
        assert url.endswith("/0/private/CancelOrder")
        assert kwargs["data"]["cl_ord_id"] == "mine-1"
        assert "txid" not in kwargs["data"]
        assert out["count"] == 1


class TestSubaccounts:
    def test_create_subaccount(self):
        out, (method, url, kwargs) = _run(
            "kraken.create_subaccount",
            {"username": "desk-2", "email": "desk2@example.com"},
            True,
        )
        assert (method, url) == (
            "POST",
            "https://api.kraken.com/0/private/CreateSubaccount",
        )
        assert kwargs["data"]["username"] == "desk-2"
        assert kwargs["data"]["email"] == "desk2@example.com"
        assert out == {"created": True}

    def test_account_transfer(self):
        out, (_, url, kwargs) = _run(
            "kraken.account_transfer",
            {
                "asset": "XBT",
                "amount": "0.5",
                "from_account": "ABCD 1234 EFGH 5678",
                "to_account": "WXYZ 1234 EFGH 5678",
            },
            {"transfer_id": "TOH3AS2-LPCWR8-JDQGEU", "status": "complete"},
        )
        assert url.endswith("/0/private/AccountTransfer")
        data = kwargs["data"]
        assert data["from"] == "ABCD 1234 EFGH 5678"
        assert data["to"] == "WXYZ 1234 EFGH 5678"
        assert data["amount"] == "0.5"
        assert out == {"transfer_id": "TOH3AS2-LPCWR8-JDQGEU", "status": "complete"}

    def test_account_transfer_rejects_bad_amount(self):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute(
                "kraken.account_transfer",
                {
                    "asset": "XBT",
                    "amount": "-1",
                    "from_account": "A",
                    "to_account": "B",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


METHOD_ID = "67b765fd-4efd-42dc-8ce7-63352971d566"
NETWORK_ID = "d9d375da-44b7-4be1-8a00-8b281acfe366"
ADDRESS_ID = "AB7J4FF-BGM7G-V2JMIH"
NONCE = 1700000000000


def _funding_run(capability: str, params: dict, body, status: int = 200):
    session = fake_session([FakeResponse(status, json_body=body)])
    adapter = _adapter_with(session)
    adapter._nonce = lambda: NONCE
    out = adapter.execute(capability, params, CREDS)
    return out, _call(session)


def _expected_funding_sign(signed_path: str, body: bytes) -> str:
    digest = hashlib.sha256(str(NONCE).encode() + body).digest()
    mac = hmac.new(
        base64.b64decode(CREDS["api_secret"]),
        signed_path.encode() + digest,
        hashlib.sha512,
    )
    return base64.b64encode(mac.digest()).decode()


def _path(url: str) -> str:
    return url.replace("https://api.kraken.com", "")


class TestFundingSigning:
    def test_signs_path_with_query_and_nonce_header(self):
        out, (method, url, kwargs) = _funding_run(
            "kraken.list_funding_methods",
            {"direction": "withdraw", "asset": "USDC", "limit": 50},
            {"methods": [{"method_id": METHOD_ID}], "next_cursor": "m2"},
        )
        assert method == "GET"
        assert _path(url) == (
            "/funding/v1/methods/withdraw"
            "?asset%5Bclass%5D=currency&asset%5Bname%5D=USDC&limit=50"
        )
        headers = kwargs["headers"]
        assert headers["API-Key"] == "test-api-key"
        assert headers["API-Nonce"] == str(NONCE)
        assert headers["API-Sign"] == _expected_funding_sign(_path(url), b"")
        assert "data" not in kwargs
        assert out["methods"][0]["method_id"] == METHOD_ID
        assert out["next_cursor"] == "m2"

    def test_json_body_is_signed(self):
        _, (method, url, kwargs) = _funding_run(
            "kraken.claim_deposit_address",
            {"method_id": METHOD_ID},
            {"address_details": {"crypto": {"address": "0xabc"}}},
        )
        assert method == "PUT"
        assert _path(url) == "/funding/v1/deposit/address"
        assert kwargs["headers"]["Content-Type"] == "application/json"
        assert json.loads(kwargs["data"]) == {"method_id": METHOD_ID}
        assert kwargs["headers"]["API-Sign"] == _expected_funding_sign(
            _path(url), kwargs["data"]
        )

    def test_missing_credentials(self):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute("kraken.list_funding_networks", {}, {})
        assert exc.value.code == INVALID_TOKEN

    @pytest.mark.parametrize(
        "status,code",
        [(400, BAD_REQUEST), (403, INVALID_TOKEN), (404, NOT_FOUND)],
    )
    def test_http_errors(self, status, code):
        with pytest.raises(ExecutionError) as exc:
            _funding_run(
                "kraken.list_funding_networks",
                {},
                {"error": {"code": "Denied"}},
                status=status,
            )
        assert exc.value.code == code

    def test_error_envelope_on_200(self):
        with pytest.raises(ExecutionError) as exc:
            _funding_run(
                "kraken.list_funding_networks",
                {},
                {"error": ["EGeneral:Permission denied"]},
            )
        assert exc.value.code == INVALID_TOKEN

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("kraken.list_funding_methods", {"direction": "sideways"}),
            ("kraken.calculate_funding_fees", {"method_id": "../x", "amount": "1"}),
            (
                "kraken.get_deposit_limits",
                {"asset_class": "currency", "asset": "BTC/../x"},
            ),
            ("kraken.get_deposit_limits", {"asset_class": "currency", "asset": "."}),
            (
                "kraken.get_withdrawal_limits",
                {"asset_class": "currency", "asset": ".."},
            ),
            (
                "kraken.get_withdrawal_limits",
                {"asset_class": "currency", "asset": ".hidden"},
            ),
            ("kraken.update_withdrawal_address", {"address_id": "AB1/../2"}),
            ("kraken.delete_withdrawal_address", {"address_id": "x?y=1"}),
        ],
    )
    def test_rejects_unsafe_path_segments(self, capability, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestFundingReads:
    def test_list_funding_assets(self):
        out, (method, url, _) = _funding_run(
            "kraken.list_funding_assets",
            {"direction": "deposit", "asset_class": "currency"},
            {"currency": [{"name": "BTC"}]},
        )
        assert method == "GET"
        assert _path(url) == "/funding/v1/assets/deposit?asset_class=currency"
        assert out == {"currency": [{"name": "BTC"}], "tokenized_asset": []}

    def test_list_funding_networks_with_account(self):
        out, (_, url, _) = _funding_run(
            "kraken.list_funding_networks",
            {"account_id": "WX6V-JUKW-KKPB-QE36"},
            {
                "networks": [{"network_id": NETWORK_ID, "name": "Ethereum"}],
                "network_groups": [],
            },
        )
        assert _path(url) == "/funding/v1/networks?account_id=WX6V-JUKW-KKPB-QE36"
        assert out["networks"][0]["name"] == "Ethereum"

    def test_calculate_funding_fees(self):
        quote = {
            "fee": {"asset": {"class": "currency", "name": "USDC"}, "amount": "1"},
            "gross_amount": {"amount": "5"},
            "net_amount": {"amount": "4"},
            "fee_details": {"fee_percentage": "0"},
            "withdrawal_fee_token": "AAAAtoken",
        }
        out, (_, url, _) = _funding_run(
            "kraken.calculate_funding_fees",
            {"method_id": METHOD_ID, "amount": "5", "fee_included": True},
            quote,
        )
        assert _path(url) == (
            f"/funding/v1/fees/{METHOD_ID}?amount=5&fee_included=true"
        )
        assert out == quote

    def test_deposit_limits(self):
        out, (_, url, _) = _funding_run(
            "kraken.get_deposit_limits",
            {"asset_class": "currency", "asset": "BTC", "preferred_asset": "USD"},
            {"deposit_limits": [{"method_id": METHOD_ID, "limits": []}]},
        )
        assert _path(url) == (
            "/funding/v1/limits/deposit/currency/BTC?preferred_asset%5Bname%5D=USD"
        )
        assert out["deposit_limits"][0]["method_id"] == METHOD_ID

    def test_withdrawal_limits(self):
        out, (_, url, _) = _funding_run(
            "kraken.get_withdrawal_limits",
            {"asset_class": "currency", "asset": "BTC"},
            {"available_balance": {"amount": "2"}, "withdrawal_limits": []},
        )
        assert _path(url) == "/funding/v1/limits/withdrawal/currency/BTC"
        assert out["available_balance"] == {"amount": "2"}

    def test_list_deposits(self):
        out, (_, url, _) = _funding_run(
            "kraken.list_deposits",
            {
                "asset": "BTC",
                "method_id": METHOD_ID,
                "status": "success",
                "start_time": "2026-01-01T00:00:00Z",
                "limit": 10,
            },
            {"deposits": [{"deposit_id": "FTAB"}], "next_cursor": "d2"},
        )
        path = _path(url)
        assert path.startswith("/funding/v1/deposits?")
        query = path.split("?", 1)[1]
        assert "asset%5Bclass%5D=currency&asset%5Bname%5D=BTC" in query
        assert f"scope%5Bmethod_id%5D={METHOD_ID}" in query
        assert "status%5Brange%5D%5Bstart%5D=success" in query
        assert "status%5Brange%5D%5Bend%5D=success" in query
        assert "start_time=2026-01-01T00%3A00%3A00Z" in query
        assert "limit=10" in query
        assert out == {"deposits": [{"deposit_id": "FTAB"}], "next_cursor": "d2"}

    def test_list_deposits_rejects_two_scopes(self):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute(
                "kraken.list_deposits",
                {"method_id": METHOD_ID, "network_id": NETWORK_ID},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_withdrawals(self):
        out, (_, url, _) = _funding_run(
            "kraken.list_withdrawals",
            {"network_id": NETWORK_ID, "status": "pending", "limit": 5},
            {"withdrawals": [{"withdrawal_id": "FTW1"}]},
        )
        query = _path(url).split("?", 1)[1]
        assert f"scope%5Bnetwork_id%5D={NETWORK_ID}" in query
        assert "status=pending" in query
        assert "limit=5" in query
        assert out == {"withdrawals": [{"withdrawal_id": "FTW1"}], "next_cursor": None}

    @pytest.mark.parametrize(
        "capability,path",
        [
            ("kraken.list_funding_methods", "/funding/v1/methods/withdraw"),
            ("kraken.list_deposits", "/funding/v1/deposits"),
            ("kraken.list_withdrawals", "/funding/v1/withdrawals"),
            ("kraken.list_withdrawal_addresses", "/funding/v1/addresses"),
            ("kraken.list_deposit_addresses", "/funding/v2/deposit/addresses"),
        ],
    )
    def test_cursor_page_sends_only_cursor(self, capability, path):
        params = {
            "direction": "withdraw",
            "asset": "BTC",
            "method_id": METHOD_ID,
            "status": "pending",
            "start_time": "2026-01-01T00:00:00Z",
            "rebase_multiplier": "base",
            "limit": 10,
            "cursor": "next-1",
            "account_id": "WX6V-JUKW-KKPB-QE36",
        }
        _, (_, url, kwargs) = _funding_run(capability, params, {})
        assert _path(url) == f"{path}?cursor=next-1&account_id=WX6V-JUKW-KKPB-QE36"
        assert kwargs["headers"]["API-Sign"] == _expected_funding_sign(_path(url), b"")

    def test_list_withdrawal_addresses(self):
        out, (_, url, _) = _funding_run(
            "kraken.list_withdrawal_addresses",
            {"network_group_id": NETWORK_ID},
            {"addresses": [{"address_id": ADDRESS_ID, "verified": True}]},
        )
        assert _path(url) == (
            f"/funding/v1/addresses?scope%5Bnetwork_group_id%5D={NETWORK_ID}"
        )
        assert out["addresses"][0]["address_id"] == ADDRESS_ID

    def test_list_deposit_addresses(self):
        out, (_, url, _) = _funding_run(
            "kraken.list_deposit_addresses",
            {"method_id": METHOD_ID, "limit": 20},
            {"addresses": [{"method_id": METHOD_ID}], "next_cursor": "a2"},
        )
        assert _path(url) == (
            f"/funding/v2/deposit/addresses?scope%5Bmethod_id%5D={METHOD_ID}&limit=20"
        )
        assert out["next_cursor"] == "a2"


class TestFundingWrites:
    def test_withdraw_with_fee_token(self):
        response = {
            "withdrawal_id": "FTVZiTI-e02T84mm87JmibnObWNdnW",
            "net_amount": {"asset_amount": {"amount": "4"}},
            "gross_amount": {"asset_amount": {"amount": "5"}},
            "fee": {"asset_amount": {"amount": "1"}},
        }
        out, (method, url, kwargs) = _funding_run(
            "kraken.withdraw",
            {
                "method_id": METHOD_ID,
                "address_id": ADDRESS_ID,
                "asset": "USDC",
                "amount": "5",
                "withdrawal_fee_token": "AAAAtoken",
                "fee_included": True,
            },
            response,
        )
        assert (method, _path(url)) == ("POST", "/funding/v1/withdrawals")
        assert json.loads(kwargs["data"]) == {
            "scope": {"method_id": METHOD_ID},
            "address_id": ADDRESS_ID,
            "amount": {
                "asset_amount": {
                    "asset": {"class": "currency", "name": "USDC"},
                    "amount": "5",
                }
            },
            "fee": {"quoted_fee": {"token": "AAAAtoken"}, "fee_included": True},
        }
        assert kwargs["headers"]["API-Sign"] == _expected_funding_sign(
            "/funding/v1/withdrawals", kwargs["data"]
        )
        assert out == dict(response, approval_request_id=None)

    def test_cancel_withdrawal(self):
        out, (method, url, kwargs) = _run(
            "kraken.cancel_withdrawal",
            {"withdrawal_id": "FTVZiTI-e02T84mm87JmibnObWNdnW", "asset": "USDC"},
            True,
        )
        assert method == "POST"
        assert url == "https://api.kraken.com/0/private/WithdrawCancel"
        assert kwargs["data"]["asset"] == "USDC"
        assert kwargs["data"]["refid"] == "FTVZiTI-e02T84mm87JmibnObWNdnW"
        assert "API-Sign" in kwargs["headers"]
        assert out == {
            "withdrawal_id": "FTVZiTI-e02T84mm87JmibnObWNdnW",
            "cancelled": True,
        }

    def test_cancel_withdrawal_not_cancelled(self):
        out, _ = _run(
            "kraken.cancel_withdrawal", {"withdrawal_id": "FTW", "asset": "XBT"}, False
        )
        assert out["cancelled"] is False

    @pytest.mark.parametrize("params", [{"asset": "XBT"}, {"withdrawal_id": "FTW"}])
    def test_cancel_withdrawal_requires_fields(self, params):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute("kraken.cancel_withdrawal", params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_withdraw_parked_for_approval(self):
        out, _ = _funding_run(
            "kraken.withdraw",
            {
                "method_id": METHOD_ID,
                "address_id": ADDRESS_ID,
                "asset": "USDC",
                "amount": "5",
            },
            {"withdrawal_id": "FTW", "approval_request_id": "AR-123"},
        )
        assert out["withdrawal_id"] == "FTW"
        assert out["approval_request_id"] == "AR-123"

    def test_withdraw_with_max_fee(self):
        _, (_, _, kwargs) = _funding_run(
            "kraken.withdraw",
            {
                "network_id": NETWORK_ID,
                "address_id": ADDRESS_ID,
                "asset": "USDC",
                "amount": "5",
                "max_fee": "1",
                "expected_address": "0xabc",
            },
            {"withdrawal_id": "FTW"},
        )
        body = json.loads(kwargs["data"])
        assert body["scope"] == {"network_id": NETWORK_ID}
        assert body["fee"] == {
            "current_fee": {
                "max_fee": {
                    "asset_amount": {
                        "asset": {"class": "currency", "name": "USDC"},
                        "amount": "1",
                    }
                }
            },
            "fee_included": False,
        }
        assert body["expected_address"] == "0xabc"

    @pytest.mark.parametrize(
        "params",
        [
            {"address_id": ADDRESS_ID, "asset": "USDC", "amount": "5"},
            {
                "network_group_id": NETWORK_ID,
                "address_id": ADDRESS_ID,
                "asset": "USDC",
                "amount": "5",
            },
            {
                "method_id": METHOD_ID,
                "address_id": ADDRESS_ID,
                "asset": "USDC",
                "amount": "5",
                "withdrawal_fee_token": "t",
                "max_fee": "1",
            },
            {
                "method_id": METHOD_ID,
                "address_id": ADDRESS_ID,
                "asset": "USDC",
                "amount": "five",
            },
        ],
    )
    def test_withdraw_rejects_invalid(self, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("kraken.withdraw", params, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_create_withdrawal_address(self):
        out, (method, url, kwargs) = _funding_run(
            "kraken.create_withdrawal_address",
            {
                "network_id": NETWORK_ID,
                "address": "0xBef7",
                "memo": "42",
                "name": "Personal Wallet",
                "description": "Hardware wallet",
            },
            {"address_id": ADDRESS_ID, "verified": True},
        )
        assert (method, _path(url)) == ("POST", "/funding/v1/addresses")
        assert json.loads(kwargs["data"]) == {
            "scope": {"network_id": NETWORK_ID},
            "address_details": {"crypto": {"address": "0xBef7", "memo": "42"}},
            "name": "Personal Wallet",
            "description": "Hardware wallet",
        }
        assert out == {"address_id": ADDRESS_ID, "verified": True}

    def test_create_withdrawal_address_requires_scope(self):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute(
                "kraken.create_withdrawal_address",
                {"address": "0xBef7", "name": "W"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_withdrawal_address(self):
        out, (method, url, kwargs) = _funding_run(
            "kraken.update_withdrawal_address",
            {"address_id": ADDRESS_ID, "name": "Cold storage"},
            {"verified": True},
        )
        assert (method, _path(url)) == ("PUT", f"/funding/v1/addresses/{ADDRESS_ID}")
        assert json.loads(kwargs["data"]) == {"name": "Cold storage"}
        assert out == {"address_id": ADDRESS_ID, "verified": True}

    def test_update_withdrawal_address_requires_change(self):
        with pytest.raises(ExecutionError) as exc:
            KrakenAdapter().execute(
                "kraken.update_withdrawal_address", {"address_id": ADDRESS_ID}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_withdrawal_address(self):
        out, (method, url, kwargs) = _funding_run(
            "kraken.delete_withdrawal_address",
            {"address_id": ADDRESS_ID},
            {"result": True},
        )
        assert (method, _path(url)) == (
            "DELETE",
            f"/funding/v1/addresses/{ADDRESS_ID}",
        )
        assert "data" not in kwargs
        assert out == {"address_id": ADDRESS_ID, "deleted": True}

    def test_claim_deposit_address(self):
        out, _ = _funding_run(
            "kraken.claim_deposit_address",
            {"method_id": METHOD_ID, "account_id": "WX6V-JUKW-KKPB-QE36"},
            {"address_details": {"crypto": {"address": "0xabc", "memo": "9"}}},
        )
        assert out == {"address_details": {"crypto": {"address": "0xabc", "memo": "9"}}}


def _declared() -> list:
    from capabilities import CAPABILITIES

    return CAPABILITIES


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler(self):
        adapter = _adapter_with(fake_session([]))
        for cap in _declared():
            with pytest.raises(Exception) as exc:
                adapter.execute(cap["capability_id"], {"__probe__": True}, {})
            assert "unknown capability" not in str(exc.value)

    def test_scoped_capabilities_listed_in_their_scope(self):
        for cap in _declared():
            for scope in cap["required_scopes"]:
                options = [o for o in cap["scope_options"] if o["scope"] == scope]
                assert options, cap["capability_id"]
                assert cap["capability_id"] in options[0]["capabilities"]

    def test_mutating_capabilities_are_destructive(self):
        mutating = {
            "kraken.add_export",
            "kraken.remove_export",
            "kraken.amend_order",
            "kraken.edit_order",
            "kraken.cancel_all_orders",
            "kraken.cancel_all_orders_after",
            "kraken.add_order_batch",
            "kraken.cancel_order_batch",
            "kraken.add_strategy",
            "kraken.cancel_strategy",
            "kraken.allocate_earn_funds",
            "kraken.deallocate_earn_funds",
            "kraken.create_subaccount",
            "kraken.account_transfer",
            "kraken.withdraw",
            "kraken.cancel_withdrawal",
            "kraken.create_withdrawal_address",
            "kraken.update_withdrawal_address",
            "kraken.delete_withdrawal_address",
            "kraken.claim_deposit_address",
        }
        by_id = {c["capability_id"]: c for c in _declared()}
        for cap_id in mutating:
            assert by_id[cap_id].get("destructive") is True, cap_id


class TestErrorHandling:
    def test_invalid_key(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": ["EAPI:Invalid key"],
                        "result": {},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("kraken.get_account_balance", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_invalid_signature(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": ["EAPI:Invalid signature"],
                        "result": {},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("kraken.get_account_balance", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_rate_limit(self):
        session = fake_session([FakeResponse(429, json_body={})])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("kraken.get_account_balance", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_server_error(self):
        session = fake_session([FakeResponse(500, json_body={})])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("kraken.get_account_balance", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_permission_denied(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": ["EGeneral:Permission denied"],
                        "result": {},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("kraken.get_account_balance", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_unknown_order(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "error": ["EOrder:Unknown order"],
                        "result": {},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("kraken.cancel_order", {"txid": "bad"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_missing_credentials(self):
        adapter = KrakenAdapter(base_url="https://api.kraken.com")
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("kraken.get_account_balance", {}, {})
        assert exc.value.code == INVALID_TOKEN

    def test_unknown_capability(self):
        adapter = KrakenAdapter(base_url="https://api.kraken.com")
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("kraken.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST
