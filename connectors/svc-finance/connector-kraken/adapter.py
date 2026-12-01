"""Kraken provider adapter — pure business logic, no gRPC or protobuf.

Capability map:
    kraken.get_account_balance  -> POST /0/private/Balance        (signed)
    kraken.get_trade_balance    -> POST /0/private/TradeBalance   (signed)
    kraken.get_open_orders      -> POST /0/private/OpenOrders     (signed)
    kraken.get_closed_orders    -> POST /0/private/ClosedOrders   (signed)
    kraken.get_trade_history    -> POST /0/private/TradesHistory  (signed)
    kraken.get_ledger           -> POST /0/private/Ledgers        (signed)
    kraken.get_ticker           -> GET  /0/public/Ticker          (public)
    kraken.get_ohlc             -> GET  /0/public/OHLC            (public)
    kraken.get_orderbook        -> GET  /0/public/Depth           (public)
    kraken.place_order          -> POST /0/private/AddOrder       (signed)
    kraken.cancel_order         -> POST /0/private/CancelOrder    (signed)

    Market data, account data, exports, batch trading, algo strategies,
    Earn and subaccounts follow the same scheme; see ``execute`` for the full
    table. Batch endpoints (AddOrderBatch, CancelOrderBatch) take a JSON body,
    signed over ``nonce + json_body`` instead of the urlencoded form.

    Funding (Beta) lives under ``/funding/v1`` (and ``/funding/v2``) and uses
    GET/POST/PUT/DELETE with a JSON body. Its signature covers
    ``path?query + SHA256(nonce + json_body)`` and the nonce travels in an
    ``API-Nonce`` header.

Notes:
    - Auth: HMAC-SHA512 over ``url_path + SHA256(nonce + urlencoded body)``,
      base64-encoded. ``API-Key`` and ``API-Sign`` headers carry the auth.
    - Kraken returns HTTP 200 even for application errors; the ``error`` field
      in the JSON body distinguishes business outcomes. We map those to
      ExecutionError codes after the response is unwrapped.
"""

import base64
import hashlib
import hmac
import json
import re
import time
import urllib.parse
import uuid
from typing import Optional

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    probe_verify,
    scrub,
)


class KrakenAdapter:
    _RATE_LIMIT_ERRORS = ("EAPI:Rate limit exceeded", "EGeneral:Too many requests")
    _BAD_REQUEST_ERRORS = (
        "EGeneral:Invalid arguments",
        "EQuery:Unknown asset",
        "EQuery:Invalid asset pair",
        "EFunding:Unknown",
        "EFunding:Invalid",
        "EEarn:",
    )
    _UNAVAILABLE_ERRORS = ("EService:Unavailable", "EService:Busy")

    def __init__(self, base_url: str = "https://api.kraken.com"):
        self.base_url = base_url
        self._http_factory = lambda session=None: HTTPClient(
            base_url=base_url, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "kraken.get_account_balance", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "kraken.get_account_balance": self._get_account_balance,
            "kraken.get_trade_balance": self._get_trade_balance,
            "kraken.get_open_orders": self._get_open_orders,
            "kraken.get_closed_orders": self._get_closed_orders,
            "kraken.get_trade_history": self._get_trade_history,
            "kraken.get_ledger": self._get_ledger,
            "kraken.get_ticker": self._get_ticker,
            "kraken.get_ohlc": self._get_ohlc,
            "kraken.get_orderbook": self._get_orderbook,
            "kraken.place_order": self._place_order,
            "kraken.cancel_order": self._cancel_order,
            "kraken.get_server_time": self._get_server_time,
            "kraken.get_system_status": self._get_system_status,
            "kraken.get_maintenance_schedule": self._get_maintenance_schedule,
            "kraken.get_asset_info": self._get_asset_info,
            "kraken.get_asset_pairs": self._get_asset_pairs,
            "kraken.get_recent_trades": self._get_recent_trades,
            "kraken.get_recent_spreads": self._get_recent_spreads,
            "kraken.get_grouped_orderbook": self._get_grouped_orderbook,
            "kraken.get_level3_orderbook": self._get_level3_orderbook,
            "kraken.get_pre_trade": self._get_pre_trade,
            "kraken.get_post_trade": self._get_post_trade,
            "kraken.get_extended_balance": self._get_extended_balance,
            "kraken.get_credit_lines": self._get_credit_lines,
            "kraken.get_trade_volume": self._get_trade_volume,
            "kraken.query_orders": self._query_orders,
            "kraken.get_order_amends": self._get_order_amends,
            "kraken.query_trades": self._query_trades,
            "kraken.get_open_positions": self._get_open_positions,
            "kraken.query_ledgers": self._query_ledgers,
            "kraken.get_api_key_info": self._get_api_key_info,
            "kraken.list_wallet_accounts": self._list_wallet_accounts,
            "kraken.add_export": self._add_export,
            "kraken.get_export_status": self._get_export_status,
            "kraken.remove_export": self._remove_export,
            "kraken.amend_order": self._amend_order,
            "kraken.edit_order": self._edit_order,
            "kraken.cancel_all_orders": self._cancel_all_orders,
            "kraken.cancel_all_orders_after": self._cancel_all_orders_after,
            "kraken.add_order_batch": self._add_order_batch,
            "kraken.cancel_order_batch": self._cancel_order_batch,
            "kraken.add_strategy": self._add_strategy,
            "kraken.cancel_strategy": self._cancel_strategy,
            "kraken.get_open_strategies": self._get_open_strategies,
            "kraken.query_strategies": self._query_strategies,
            "kraken.get_closed_strategies": self._get_closed_strategies,
            "kraken.list_earn_strategies": self._list_earn_strategies,
            "kraken.list_earn_allocations": self._list_earn_allocations,
            "kraken.allocate_earn_funds": self._allocate_earn_funds,
            "kraken.deallocate_earn_funds": self._deallocate_earn_funds,
            "kraken.get_earn_allocate_status": self._get_earn_allocate_status,
            "kraken.get_earn_deallocate_status": self._get_earn_deallocate_status,
            "kraken.create_subaccount": self._create_subaccount,
            "kraken.account_transfer": self._account_transfer,
            "kraken.list_funding_methods": self._list_funding_methods,
            "kraken.list_funding_assets": self._list_funding_assets,
            "kraken.list_funding_networks": self._list_funding_networks,
            "kraken.calculate_funding_fees": self._calculate_funding_fees,
            "kraken.get_deposit_limits": self._get_deposit_limits,
            "kraken.get_withdrawal_limits": self._get_withdrawal_limits,
            "kraken.list_deposits": self._list_deposits,
            "kraken.list_withdrawals": self._list_withdrawals,
            "kraken.withdraw": self._withdraw,
            "kraken.cancel_withdrawal": self._cancel_withdrawal,
            "kraken.list_withdrawal_addresses": self._list_withdrawal_addresses,
            "kraken.create_withdrawal_address": self._create_withdrawal_address,
            "kraken.update_withdrawal_address": self._update_withdrawal_address,
            "kraken.delete_withdrawal_address": self._delete_withdrawal_address,
            "kraken.claim_deposit_address": self._claim_deposit_address,
            "kraken.list_deposit_addresses": self._list_deposit_addresses,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _sign(self, url_path: str, data: dict, secret: str) -> str:
        """Generate Kraken API signature (HMAC-SHA512)."""
        postdata = urllib.parse.urlencode(data)
        encoded = (str(data["nonce"]) + postdata).encode()
        message = url_path.encode() + hashlib.sha256(encoded).digest()
        mac = hmac.new(base64.b64decode(secret), message, hashlib.sha512)
        return base64.b64encode(mac.digest()).decode()

    def _nonce(self) -> int:
        return int(time.time() * 1000)

    def _public_request(self, endpoint: str, params: Optional[dict] = None) -> dict:
        """Make a public (unauthenticated) Kraken API call."""
        http = self._http_factory()
        resp = http.get(f"/0/public/{endpoint}", params=params or {})
        return self._unwrap(resp.json())

    def _private_request(
        self, endpoint: str, credentials: dict, data: Optional[dict] = None
    ) -> dict:
        """Make an authenticated Kraken API call."""
        api_key = credentials.get("api_key", "")
        api_secret = credentials.get("api_secret", "")
        if not api_key or not api_secret:
            raise ExecutionError(INVALID_TOKEN, "missing api_key or api_secret")

        url_path = f"/0/private/{endpoint}"
        post_data = dict(data or {})
        post_data["nonce"] = self._nonce()

        signature = self._sign(url_path, post_data, api_secret)

        http = self._http_factory()
        resp = http.post(
            url_path,
            data=post_data,
            headers={"API-Key": api_key, "API-Sign": signature},
        )
        return self._unwrap(resp.json())

    def _unwrap(self, body: dict) -> dict:
        """Map Kraken-style ``error`` array onto ExecutionError codes."""
        errors = body.get("error", [])
        if errors:
            error_msg = "; ".join(errors)
            if any("EAPI:Invalid key" in e for e in errors):
                raise ExecutionError(INVALID_TOKEN, error_msg)
            if any("EAPI:Invalid signature" in e for e in errors):
                raise ExecutionError(INVALID_TOKEN, error_msg)
            if any("EAPI:Invalid nonce" in e for e in errors):
                raise ExecutionError(BAD_REQUEST, error_msg, retryable=True)
            if any("EOrder:Rate limit exceeded" in e for e in errors):
                raise ExecutionError(RATE_LIMITED, error_msg, retryable=True)
            if any("EGeneral:Permission denied" in e for e in errors):
                raise ExecutionError(INVALID_TOKEN, error_msg)
            if any("EOrder:Unknown order" in e for e in errors):
                raise ExecutionError(NOT_FOUND, error_msg)
            if any(e.startswith(self._RATE_LIMIT_ERRORS) for e in errors):
                raise ExecutionError(RATE_LIMITED, error_msg, retryable=True)
            if any(e.startswith(self._BAD_REQUEST_ERRORS) for e in errors):
                raise ExecutionError(BAD_REQUEST, error_msg)
            if any(e.startswith(self._UNAVAILABLE_ERRORS) for e in errors):
                raise ExecutionError(UPSTREAM_ERROR, error_msg, retryable=True)
            raise ExecutionError(UPSTREAM_ERROR, error_msg)
        return body.get("result", {})

    # --- Private endpoints ---

    def _get_account_balance(self, params: dict, credentials: dict) -> dict:
        result = self._private_request("Balance", credentials)
        balances = []
        for asset, amount in result.items():
            balances.append({"asset": asset, "balance": amount})
        return {"balances": balances}

    def _get_trade_balance(self, params: dict, credentials: dict) -> dict:
        data = {}
        if params.get("asset"):
            data["asset"] = params["asset"]
        result = self._private_request("TradeBalance", credentials, data)
        return {
            "equivalent_balance": result.get("eb"),
            "trade_balance": result.get("tb"),
            "margin": result.get("m"),
            "unrealized_pnl": result.get("n"),
            "cost_basis": result.get("c"),
            "floating_valuation": result.get("v"),
            "equity": result.get("e"),
            "free_margin": result.get("mf"),
            "margin_level": result.get("ml"),
        }

    def _get_open_orders(self, params: dict, credentials: dict) -> dict:
        data = self._order_filters(params)
        data.update(self._form(params, {"limit": "limit"}))
        if params.get("trades"):
            data["trades"] = True
        result = self._private_request("OpenOrders", credentials, data)
        orders = [
            self._order_record(order_id, order)
            for order_id, order in result.get("open", {}).items()
        ]
        return {"orders": orders, "next_cursor": self._next_cursor(result)}

    def _get_closed_orders(self, params: dict, credentials: dict) -> dict:
        data = self._order_filters(params)
        data.update(
            self._form(
                params,
                {
                    "trades": "trades",
                    "closetime": "closetime",
                    "without_count": "without_count",
                },
            )
        )
        if params.get("start"):
            data["start"] = params["start"]
        if params.get("end"):
            data["end"] = params["end"]
        if params.get("offset"):
            data["ofs"] = params["offset"]
        result = self._private_request("ClosedOrders", credentials, data)
        orders = [
            self._order_record(order_id, order)
            for order_id, order in result.get("closed", {}).items()
        ]
        return {
            "orders": orders,
            "count": result.get("count", 0),
            "next_cursor": self._next_cursor(result),
        }

    def _get_trade_history(self, params: dict, credentials: dict) -> dict:
        data = self._cursor_page(params)
        data.update(
            self._form(
                params,
                {
                    "pair": "pair",
                    "trades": "trades",
                    "ledgers": "ledgers",
                    "consolidate_taker": "consolidate_taker",
                    "without_count": "without_count",
                    "limit": "limit",
                },
            )
        )
        if params.get("type"):
            data["type"] = params["type"]
        if params.get("start"):
            data["start"] = params["start"]
        if params.get("end"):
            data["end"] = params["end"]
        if params.get("offset"):
            data["ofs"] = params["offset"]
        result = self._private_request("TradesHistory", credentials, data)
        trades = []
        for trade_id, trade in result.get("trades", {}).items():
            trades.append(
                {
                    "trade_id": trade_id,
                    "pair": trade.get("pair"),
                    "type": trade.get("type"),
                    "ordertype": trade.get("ordertype"),
                    "price": trade.get("price"),
                    "cost": trade.get("cost"),
                    "fee": trade.get("fee"),
                    "volume": trade.get("vol"),
                    "time": trade.get("time"),
                    "order_id": trade.get("ordertxid"),
                    "ledgers": trade.get("ledgers"),
                }
            )
        return {
            "trades": trades,
            "count": result.get("count", 0),
            "next_cursor": self._next_cursor(result),
        }

    def _get_ledger(self, params: dict, credentials: dict) -> dict:
        data = self._cursor_page(params)
        data.update(self._form(params, {"without_count": "without_count"}))
        if params.get("asset"):
            data["asset"] = params["asset"]
        if params.get("type"):
            data["type"] = params["type"]
        if params.get("start"):
            data["start"] = params["start"]
        if params.get("end"):
            data["end"] = params["end"]
        if params.get("offset"):
            data["ofs"] = params["offset"]
        result = self._private_request("Ledgers", credentials, data)
        entries = []
        for entry_id, entry in result.get("ledger", {}).items():
            entries.append(
                {
                    "entry_id": entry_id,
                    "ref_id": entry.get("refid"),
                    "type": entry.get("type"),
                    "subtype": entry.get("subtype"),
                    "asset": entry.get("asset"),
                    "amount": entry.get("amount"),
                    "fee": entry.get("fee"),
                    "balance": entry.get("balance"),
                    "time": entry.get("time"),
                }
            )
        return {
            "entries": entries,
            "count": result.get("count", 0),
            "next_cursor": self._next_cursor(result),
        }

    # --- Public endpoints ---

    def _get_ticker(self, params: dict, credentials: dict) -> dict:
        pair = params.get("pair", "")
        if not pair:
            raise ExecutionError(BAD_REQUEST, "pair is required")
        result = self._public_request("Ticker", {"pair": pair})
        tickers = []
        for pair_name, data in result.items():
            tickers.append(
                {
                    "pair": pair_name,
                    "ask": data.get("a", [None])[0],
                    "bid": data.get("b", [None])[0],
                    "last_trade": data.get("c", [None])[0],
                    "volume_today": data.get("v", [None, None])[0],
                    "volume_24h": data.get("v", [None, None])[1],
                    "vwap_today": data.get("p", [None, None])[0],
                    "vwap_24h": data.get("p", [None, None])[1],
                    "trades_today": data.get("t", [None, None])[0],
                    "trades_24h": data.get("t", [None, None])[1],
                    "low_today": data.get("l", [None, None])[0],
                    "low_24h": data.get("l", [None, None])[1],
                    "high_today": data.get("h", [None, None])[0],
                    "high_24h": data.get("h", [None, None])[1],
                    "opening_price": data.get("o"),
                }
            )
        return {"tickers": tickers}

    def _get_ohlc(self, params: dict, credentials: dict) -> dict:
        pair = params.get("pair", "")
        if not pair:
            raise ExecutionError(BAD_REQUEST, "pair is required")
        query = {"pair": pair}
        if params.get("interval"):
            query["interval"] = params["interval"]
        if params.get("since"):
            query["since"] = params["since"]
        result = self._public_request("OHLC", query)
        candles = []
        last = None
        for key, value in result.items():
            if key == "last":
                last = value
            else:
                for c in value:
                    candles.append(
                        {
                            "time": c[0],
                            "open": c[1],
                            "high": c[2],
                            "low": c[3],
                            "close": c[4],
                            "vwap": c[5],
                            "volume": c[6],
                            "count": c[7],
                        }
                    )
        return {"pair": pair, "candles": candles, "last": last}

    def _get_orderbook(self, params: dict, credentials: dict) -> dict:
        pair = params.get("pair", "")
        if not pair:
            raise ExecutionError(BAD_REQUEST, "pair is required")
        query = {"pair": pair}
        if params.get("count"):
            query["count"] = params["count"]
        result = self._public_request("Depth", query)
        for pair_name, book in result.items():
            asks = [
                {"price": a[0], "volume": a[1], "timestamp": a[2]}
                for a in book.get("asks", [])
            ]
            bids = [
                {"price": b[0], "volume": b[1], "timestamp": b[2]}
                for b in book.get("bids", [])
            ]
            return {"pair": pair_name, "asks": asks, "bids": bids}
        return {"pair": pair, "asks": [], "bids": []}

    # --- Request helpers ---

    @staticmethod
    def _require(params: dict, key: str):
        value = params.get(key)
        if value is None or value == "":
            raise ExecutionError(BAD_REQUEST, f"{key} is required")
        return value

    @staticmethod
    def _form(params: dict, mapping: dict) -> dict:
        """Copy optional params onto a Kraken request, renaming per ``mapping``."""
        data = {}
        for src, dst in mapping.items():
            value = params.get(src)
            if value is None or value == "":
                continue
            if isinstance(value, bool):
                value = "true" if value else "false"
            elif isinstance(value, float):
                value = str(value)
            data[dst] = value
        return data

    @staticmethod
    def _keyed(mapping: Optional[dict], id_field: str) -> list:
        return [
            {id_field: key, **(value or {})} for key, value in (mapping or {}).items()
        ]

    @classmethod
    def _cursor_page(cls, params: dict) -> dict:
        """Opt into cursor pagination when the caller asks for it or pages on."""
        data = cls._form(params, {"cursor": "cursor"})
        if params.get("with_cursor") or data:
            data["with_cursor"] = "true"
        return data

    @classmethod
    def _order_filters(cls, params: dict) -> dict:
        data = cls._cursor_page(params)
        data.update(
            cls._form(
                params,
                {
                    "userref": "userref",
                    "cl_ord_id": "cl_ord_id",
                    "consolidate_taker": "consolidate_taker",
                },
            )
        )
        return data

    @staticmethod
    def _next_cursor(result) -> Optional[str]:
        if not isinstance(result, dict):
            return None
        return (result.get("cursor") or {}).get("next")

    # --- Market data ---

    def _get_server_time(self, params: dict, credentials: dict) -> dict:
        result = self._public_request("Time")
        return {"unixtime": result.get("unixtime"), "rfc1123": result.get("rfc1123")}

    def _get_system_status(self, params: dict, credentials: dict) -> dict:
        result = self._public_request("SystemStatus")
        return {
            "status": result.get("status"),
            "timestamp": result.get("timestamp"),
            "upcoming_maintenance": result.get("upcoming_maintenance", []),
            "emergency": result.get("emergency", []),
        }

    def _get_maintenance_schedule(self, params: dict, credentials: dict) -> dict:
        result = self._public_request("MaintenanceSchedule")
        return {"events": result.get("events", [])}

    def _get_asset_info(self, params: dict, credentials: dict) -> dict:
        query = self._form(params, {"asset": "asset", "aclass": "aclass"})
        result = self._public_request("Assets", query)
        return {"assets": self._keyed(result, "asset")}

    def _get_asset_pairs(self, params: dict, credentials: dict) -> dict:
        query = self._form(
            params,
            {
                "pair": "pair",
                "info": "info",
                "aclass_base": "aclass_base",
                "country_code": "country_code",
            },
        )
        result = self._public_request("AssetPairs", query)
        return {"pairs": self._keyed(result, "pair")}

    def _get_recent_trades(self, params: dict, credentials: dict) -> dict:
        query = {"pair": self._require(params, "pair")}
        query.update(self._form(params, {"since": "since", "count": "count"}))
        result = self._public_request("Trades", query)
        trades = []
        pair_name = query["pair"]
        for key, rows in result.items():
            if key == "last":
                continue
            pair_name = key
            for row in rows:
                trades.append(
                    {
                        "price": row[0],
                        "volume": row[1],
                        "time": row[2],
                        "side": "buy" if row[3] == "b" else "sell",
                        "ordertype": "market" if row[4] == "m" else "limit",
                        "misc": row[5],
                        "trade_id": row[6] if len(row) > 6 else None,
                    }
                )
        return {"pair": pair_name, "trades": trades, "last": result.get("last")}

    def _get_recent_spreads(self, params: dict, credentials: dict) -> dict:
        query = {"pair": self._require(params, "pair")}
        query.update(self._form(params, {"since": "since"}))
        result = self._public_request("Spread", query)
        spreads = []
        pair_name = query["pair"]
        for key, rows in result.items():
            if key == "last":
                continue
            pair_name = key
            for row in rows:
                spreads.append({"time": row[0], "bid": row[1], "ask": row[2]})
        return {"pair": pair_name, "spreads": spreads, "last": result.get("last")}

    def _get_grouped_orderbook(self, params: dict, credentials: dict) -> dict:
        query = {"pair": self._require(params, "pair")}
        query.update(self._form(params, {"depth": "depth", "grouping": "grouping"}))
        result = self._public_request("GroupedBook", query)
        return {
            "pair": result.get("pair"),
            "grouping": result.get("grouping"),
            "bids": result.get("bids", []),
            "asks": result.get("asks", []),
        }

    def _get_level3_orderbook(self, params: dict, credentials: dict) -> dict:
        data = {"pair": self._require(params, "pair")}
        data.update(self._form(params, {"depth": "depth"}))
        result = self._private_request("Level3", credentials, data)
        return {
            "pair": result.get("pair"),
            "bids": result.get("bids", []),
            "asks": result.get("asks", []),
        }

    def _get_pre_trade(self, params: dict, credentials: dict) -> dict:
        query = {"symbol": self._require(params, "symbol")}
        return self._public_request("PreTrade", query)

    def _get_post_trade(self, params: dict, credentials: dict) -> dict:
        query = self._form(
            params,
            {
                "symbol": "symbol",
                "from_ts": "from_ts",
                "to_ts": "to_ts",
                "count": "count",
            },
        )
        result = self._public_request("PostTrade", query)
        return {
            "trades": result.get("trades", []),
            "count": result.get("count", 0),
            "last_ts": result.get("last_ts"),
        }

    # --- Account data ---

    @staticmethod
    def _order_record(order_id: str, order: dict) -> dict:
        descr = order.get("descr", {}) or {}
        return {
            "order_id": order_id,
            "status": order.get("status"),
            "pair": descr.get("pair"),
            "type": descr.get("type"),
            "ordertype": descr.get("ordertype"),
            "price": descr.get("price"),
            "price2": descr.get("price2"),
            "leverage": descr.get("leverage"),
            "volume": order.get("vol"),
            "volume_executed": order.get("vol_exec"),
            "average_price": order.get("price"),
            "cost": order.get("cost"),
            "fee": order.get("fee"),
            "userref": order.get("userref"),
            "cl_ord_id": order.get("cl_ord_id"),
            "open_time": order.get("opentm"),
            "close_time": order.get("closetm"),
            "reason": order.get("reason"),
            "oflags": order.get("oflags"),
            "trades": order.get("trades"),
            "description": descr.get("order"),
        }

    @staticmethod
    def _trade_record(trade_id: str, trade: dict) -> dict:
        return {
            "trade_id": trade_id,
            "pair": trade.get("pair"),
            "type": trade.get("type"),
            "ordertype": trade.get("ordertype"),
            "price": trade.get("price"),
            "cost": trade.get("cost"),
            "fee": trade.get("fee"),
            "volume": trade.get("vol"),
            "margin": trade.get("margin"),
            "leverage": trade.get("leverage"),
            "time": trade.get("time"),
            "order_id": trade.get("ordertxid"),
            "position_id": trade.get("postxid"),
            "maker": trade.get("maker"),
            "ledgers": trade.get("ledgers"),
            "misc": trade.get("misc"),
        }

    @staticmethod
    def _ledger_record(entry_id: str, entry: dict) -> dict:
        return {
            "entry_id": entry_id,
            "ref_id": entry.get("refid"),
            "type": entry.get("type"),
            "subtype": entry.get("subtype"),
            "asset_class": entry.get("aclass"),
            "asset": entry.get("asset"),
            "amount": entry.get("amount"),
            "fee": entry.get("fee"),
            "balance": entry.get("balance"),
            "time": entry.get("time"),
        }

    def _get_extended_balance(self, params: dict, credentials: dict) -> dict:
        result = self._private_request("BalanceEx", credentials)
        balances = []
        for asset, entry in result.items():
            balances.append(
                {
                    "asset": asset,
                    "balance": entry.get("balance"),
                    "credit": entry.get("credit"),
                    "credit_used": entry.get("credit_used"),
                    "hold_trade": entry.get("hold_trade"),
                }
            )
        return {"balances": balances}

    def _get_credit_lines(self, params: dict, credentials: dict) -> dict:
        result = self._private_request("CreditLines", credentials) or {}
        return {
            "assets": self._keyed(result.get("asset_details"), "asset"),
            "limits_monitor": result.get("limits_monitor"),
        }

    def _get_trade_volume(self, params: dict, credentials: dict) -> dict:
        data = self._form(params, {"pair": "pair", "fee_schedule": "fee_schedule"})
        result = self._private_request("TradeVolume", credentials, data)
        return {
            "currency": result.get("currency"),
            "volume": result.get("volume"),
            "fees": self._keyed(result.get("fees"), "pair"),
            "fees_maker": self._keyed(result.get("fees_maker"), "pair"),
            "schedules": result.get("schedules"),
        }

    def _query_orders(self, params: dict, credentials: dict) -> dict:
        data = {"txid": self._require(params, "txid")}
        data.update(
            self._form(
                params,
                {
                    "trades": "trades",
                    "userref": "userref",
                    "cl_ord_id": "cl_ord_id",
                    "consolidate_taker": "consolidate_taker",
                },
            )
        )
        result = self._private_request("QueryOrders", credentials, data)
        return {
            "orders": [
                self._order_record(order_id, order)
                for order_id, order in result.items()
            ]
        }

    def _get_order_amends(self, params: dict, credentials: dict) -> dict:
        data = {"order_id": self._require(params, "order_id")}
        result = self._private_request("OrderAmends", credentials, data)
        return {"amends": result.get("amends", []), "count": result.get("count", 0)}

    def _query_trades(self, params: dict, credentials: dict) -> dict:
        data = {"txid": self._require(params, "txid")}
        data.update(self._form(params, {"trades": "trades", "ledgers": "ledgers"}))
        result = self._private_request("QueryTrades", credentials, data)
        return {
            "trades": [
                self._trade_record(trade_id, trade)
                for trade_id, trade in result.items()
            ]
        }

    def _get_open_positions(self, params: dict, credentials: dict) -> dict:
        data = self._form(
            params,
            {"txid": "txid", "docalcs": "docalcs", "consolidation": "consolidation"},
        )
        result = self._private_request("OpenPositions", credentials, data)
        if isinstance(result, list):
            return {"positions": result}
        return {"positions": self._keyed(result, "position_id")}

    def _query_ledgers(self, params: dict, credentials: dict) -> dict:
        data = {"id": self._require(params, "id")}
        result = self._private_request("QueryLedgers", credentials, data)
        return {
            "entries": [
                self._ledger_record(entry_id, entry)
                for entry_id, entry in result.items()
            ]
        }

    def _get_api_key_info(self, params: dict, credentials: dict) -> dict:
        result = self._private_request("GetApiKeyInfo", credentials)
        # api_key: Kraken echoes the full public key string.
        return scrub.mask(result, "api_key")

    def _list_wallet_accounts(self, params: dict, credentials: dict) -> dict:
        result = self._private_request("ListWalletAccounts", credentials)
        return {
            "accounts": result.get("accounts", []),
            "next_cursor": self._next_cursor(result),
        }

    # --- Data exports ---

    def _add_export(self, params: dict, credentials: dict) -> dict:
        data = {
            "report": self._require(params, "report"),
            "description": self._require(params, "description"),
        }
        data.update(
            self._form(
                params,
                {
                    "format": "format",
                    "fields": "fields",
                    "start": "starttm",
                    "end": "endtm",
                },
            )
        )
        result = self._private_request("AddExport", credentials, data)
        return {"id": result.get("id")}

    def _get_export_status(self, params: dict, credentials: dict) -> dict:
        data = {"report": self._require(params, "report")}
        result = self._private_request("ExportStatus", credentials, data)
        return {"reports": result or []}

    def _remove_export(self, params: dict, credentials: dict) -> dict:
        data = {
            "id": self._require(params, "id"),
            "type": self._require(params, "type"),
        }
        result = self._private_request("RemoveExport", credentials, data)
        return {
            "deleted": bool(result.get("delete")),
            "cancelled": bool(result.get("cancel")),
        }

    # --- Order management ---

    def _private_json_request(
        self, endpoint: str, credentials: dict, body: dict
    ) -> dict:
        """Authenticated call with a JSON body, for batch and array params."""
        api_key = credentials.get("api_key", "")
        api_secret = credentials.get("api_secret", "")
        if not api_key or not api_secret:
            raise ExecutionError(INVALID_TOKEN, "missing api_key or api_secret")

        url_path = f"/0/private/{endpoint}"
        payload = dict(body)
        payload["nonce"] = self._nonce()
        encoded = json.dumps(payload, separators=(",", ":"))

        digest = hashlib.sha256((str(payload["nonce"]) + encoded).encode()).digest()
        mac = hmac.new(
            base64.b64decode(api_secret), url_path.encode() + digest, hashlib.sha512
        )
        signature = base64.b64encode(mac.digest()).decode()

        http = self._http_factory()
        resp = http.post(
            url_path,
            data=encoded,
            headers={
                "API-Key": api_key,
                "API-Sign": signature,
                "Content-Type": "application/json",
            },
        )
        return self._unwrap(resp.json())

    _BATCH_ORDER_FIELDS = (
        "type",
        "ordertype",
        "volume",
        "displayvol",
        "price",
        "price2",
        "trigger",
        "leverage",
        "reduce_only",
        "stptype",
        "oflags",
        "timeinforce",
        "starttm",
        "expiretm",
        "userref",
        "cl_ord_id",
    )

    def _amend_order(self, params: dict, credentials: dict) -> dict:
        if not params.get("txid") and not params.get("cl_ord_id"):
            raise ExecutionError(BAD_REQUEST, "txid or cl_ord_id is required")
        data = self._form(
            params,
            {
                "txid": "txid",
                "cl_ord_id": "cl_ord_id",
                "order_qty": "order_qty",
                "display_qty": "display_qty",
                "limit_price": "limit_price",
                "trigger_price": "trigger_price",
                "pair": "pair",
                "post_only": "post_only",
                "deadline": "deadline",
            },
        )
        result = self._private_request("AmendOrder", credentials, data)
        return {"amend_id": result.get("amend_id")}

    def _edit_order(self, params: dict, credentials: dict) -> dict:
        data = {
            "txid": self._require(params, "txid"),
            "pair": self._require(params, "pair"),
        }
        data.update(
            self._form(
                params,
                {
                    "asset_class": "asset_class",
                    "volume": "volume",
                    "displayvol": "displayvol",
                    "price": "price",
                    "price2": "price2",
                    "oflags": "oflags",
                    "userref": "userref",
                    "deadline": "deadline",
                    "cancel_response": "cancel_response",
                    "validate": "validate",
                },
            )
        )
        result = self._private_request("EditOrder", credentials, data)
        return {
            "txid": result.get("txid"),
            "original_txid": result.get("originaltxid"),
            "status": result.get("status"),
            "volume": result.get("volume"),
            "price": result.get("price"),
            "price2": result.get("price2"),
            "orders_cancelled": result.get("orders_cancelled"),
            "new_userref": result.get("newuserref"),
            "old_userref": result.get("olduserref"),
            "description": (result.get("descr") or {}).get("order"),
            "error_message": result.get("error_message"),
        }

    def _cancel_all_orders(self, params: dict, credentials: dict) -> dict:
        result = self._private_request("CancelAll", credentials)
        return {
            "count": result.get("count", 0),
            "pending": result.get("pending", False),
        }

    def _cancel_all_orders_after(self, params: dict, credentials: dict) -> dict:
        timeout = params.get("timeout")
        if isinstance(timeout, bool) or not isinstance(timeout, int):
            raise ExecutionError(BAD_REQUEST, "timeout must be an integer")
        if not 0 <= timeout < 86400:
            raise ExecutionError(BAD_REQUEST, "timeout must be between 0 and 86399")
        result = self._private_request(
            "CancelAllOrdersAfter", credentials, {"timeout": timeout}
        )
        return {
            "current_time": result.get("currentTime"),
            "trigger_time": result.get("triggerTime"),
        }

    def _add_order_batch(self, params: dict, credentials: dict) -> dict:
        pair = self._require(params, "pair")
        orders = params.get("orders")
        if not isinstance(orders, list) or not 2 <= len(orders) <= 15:
            raise ExecutionError(
                BAD_REQUEST, "orders must list between 2 and 15 orders"
            )
        batch = []
        for index, order in enumerate(orders):
            if not isinstance(order, dict):
                raise ExecutionError(BAD_REQUEST, f"orders[{index}] must be an object")
            for key in ("type", "ordertype", "volume"):
                if order.get(key) in (None, ""):
                    raise ExecutionError(
                        BAD_REQUEST, f"orders[{index}].{key} is required"
                    )
            entry = {}
            for key in self._BATCH_ORDER_FIELDS:
                value = order.get(key)
                if value is None or value == "":
                    continue
                if key in ("volume", "displayvol", "price", "price2", "leverage"):
                    value = str(value)
                entry[key] = value
            if "userref" not in entry and "cl_ord_id" not in entry:
                entry["cl_ord_id"] = str(uuid.uuid4())
            batch.append(entry)

        body = {"pair": pair, "orders": batch}
        for key in ("deadline", "asset_class"):
            if params.get(key):
                body[key] = params[key]
        if params.get("validate"):
            body["validate"] = True
        result = self._private_json_request("AddOrderBatch", credentials, body)

        placed = []
        for sent, outcome in zip(batch, result.get("orders", [])):
            placed.append(
                {
                    "txid": outcome.get("txid"),
                    "description": (outcome.get("descr") or {}).get("order"),
                    "error": outcome.get("error"),
                    "userref": sent.get("userref"),
                    "cl_ord_id": sent.get("cl_ord_id"),
                }
            )
        return {"orders": placed}

    def _cancel_order_batch(self, params: dict, credentials: dict) -> dict:
        txids = params.get("txids") or []
        cl_ord_ids = params.get("cl_ord_ids") or []
        if not isinstance(txids, list) or not isinstance(cl_ord_ids, list):
            raise ExecutionError(BAD_REQUEST, "txids and cl_ord_ids must be lists")
        if not txids and not cl_ord_ids:
            raise ExecutionError(BAD_REQUEST, "txids or cl_ord_ids is required")
        if len(txids) + len(cl_ord_ids) > 50:
            raise ExecutionError(
                BAD_REQUEST, "at most 50 orders can be cancelled at once"
            )
        body = {}
        if txids:
            body["orders"] = [{"txid": t} for t in txids]
        if cl_ord_ids:
            body["cl_ord_ids"] = [{"cl_ord_id": c} for c in cl_ord_ids]
        result = self._private_json_request("CancelOrderBatch", credentials, body)
        return {"count": result.get("count", 0)}

    # --- Algo strategies ---

    def _add_strategy(self, params: dict, credentials: dict) -> dict:
        data = {
            "strategy_type": params.get("strategy_type") or "twap",
            "symbol": self._require(params, "symbol"),
            "asset_class": params.get("asset_class") or "forex",
            "side": self._require(params, "side"),
            "volume": self._decimal(params, "volume"),
            "ordertype": self._require(params, "ordertype"),
            "expiretm": str(self._require(params, "expiretm")),
        }
        if data["ordertype"] == "limit":
            data["price"] = self._decimal(params, "price")
        data.update(self._form(params, {"starttm": "starttm", "validate": "validate"}))
        result = self._private_request("AddStrategy", credentials, data)
        return {"strategy_id": result.get("strategy_id")}

    def _cancel_strategy(self, params: dict, credentials: dict) -> dict:
        data = {"strategy_id": self._require(params, "strategy_id")}
        result = self._private_request("CancelStrategy", credentials, data)
        return {"strategy_id": result.get("strategy_id")}

    def _get_open_strategies(self, params: dict, credentials: dict) -> dict:
        data = self._form(params, {"strategy_type": "strategy_type"})
        result = self._private_request("GetOpenStrategies", credentials, data)
        return {"strategies": list((result.get("open") or {}).values())}

    def _query_strategies(self, params: dict, credentials: dict) -> dict:
        data = {"strategy_ids": self._require(params, "strategy_ids")}
        result = self._private_request("QueryStrategies", credentials, data)
        return {"strategies": list((result.get("strategies") or {}).values())}

    def _get_closed_strategies(self, params: dict, credentials: dict) -> dict:
        data = self._form(
            params,
            {
                "asset_class": "asset_class",
                "strategy_type": "strategy_type",
                "status": "status",
                "start": "start",
                "end": "end",
                "query_time_mode": "query_time_mode",
                "limit": "limit",
                "cursor": "cursor",
            },
        )
        result = self._private_request("GetClosedStrategies", credentials, data)
        return {
            "strategies": result.get("closed", []),
            "next_cursor": result.get("next_cursor"),
        }

    # --- Earn ---

    def _list_earn_strategies(self, params: dict, credentials: dict) -> dict:
        lock_type = params.get("lock_type")
        if lock_type is not None and not isinstance(lock_type, list):
            raise ExecutionError(BAD_REQUEST, "lock_type must be a list")
        body = {
            key: params[key]
            for key in ("asset", "ascending", "limit", "cursor", "lock_type")
            if params.get(key) not in (None, "", [])
        }
        result = self._private_json_request("Earn/Strategies", credentials, body)
        return {
            "strategies": result.get("items", []),
            "next_cursor": result.get("next_cursor"),
        }

    def _list_earn_allocations(self, params: dict, credentials: dict) -> dict:
        data = self._form(
            params,
            {
                "ascending": "ascending",
                "converted_asset": "converted_asset",
                "hide_zero_allocations": "hide_zero_allocations",
            },
        )
        result = self._private_request("Earn/Allocations", credentials, data)
        return {
            "allocations": result.get("items", []),
            "converted_asset": result.get("converted_asset"),
            "total_allocated": result.get("total_allocated"),
            "total_rewarded": result.get("total_rewarded"),
        }

    def _earn_move(self, endpoint: str, params: dict, credentials: dict) -> dict:
        data = {
            "strategy_id": self._require(params, "strategy_id"),
            "amount": self._decimal(params, "amount"),
        }
        result = self._private_request(endpoint, credentials, data)
        return {"accepted": result is True}

    def _allocate_earn_funds(self, params: dict, credentials: dict) -> dict:
        return self._earn_move("Earn/Allocate", params, credentials)

    def _deallocate_earn_funds(self, params: dict, credentials: dict) -> dict:
        return self._earn_move("Earn/Deallocate", params, credentials)

    def _earn_status(self, endpoint: str, params: dict, credentials: dict) -> dict:
        data = {"strategy_id": self._require(params, "strategy_id")}
        result = self._private_request(endpoint, credentials, data)
        return {"pending": bool((result or {}).get("pending"))}

    def _get_earn_allocate_status(self, params: dict, credentials: dict) -> dict:
        return self._earn_status("Earn/AllocateStatus", params, credentials)

    def _get_earn_deallocate_status(self, params: dict, credentials: dict) -> dict:
        return self._earn_status("Earn/DeallocateStatus", params, credentials)

    # --- Subaccounts ---

    def _create_subaccount(self, params: dict, credentials: dict) -> dict:
        data = {
            "username": self._require(params, "username"),
            "email": self._require(params, "email"),
        }
        result = self._private_request("CreateSubaccount", credentials, data)
        return {"created": result is True}

    def _account_transfer(self, params: dict, credentials: dict) -> dict:
        data = {
            "asset": self._require(params, "asset"),
            "amount": self._decimal(params, "amount"),
            "from": self._require(params, "from_account"),
            "to": self._require(params, "to_account"),
        }
        data.update(self._form(params, {"asset_class": "asset_class"}))
        result = self._private_request("AccountTransfer", credentials, data)
        return {
            "transfer_id": result.get("transfer_id"),
            "status": result.get("status"),
        }

    # --- Funding (Beta) ---

    _UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-?(?:[0-9a-fA-F]{4}-?){3}[0-9a-fA-F]{12}$")
    _ADDRESS_ID_RE = re.compile(r"^AB[a-zA-Z0-9]{5}-[a-zA-Z0-9]{5}-[a-zA-Z0-9]{6}$")
    _ASSET_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.]{0,15}$")
    _DECIMAL_RE = re.compile(r"^(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)$")
    _DIRECTIONS = ("deposit", "withdraw")
    _ASSET_CLASSES = ("currency", "tokenized_asset")
    _SCOPE_KEYS = ("method_id", "network_id", "network_group_id")

    @staticmethod
    def _nested_query(query: dict) -> str:
        """Encode nested objects as ``asset[class]=...`` pairs, as Funding expects."""
        pairs = []

        def add(name: str, value) -> None:
            if isinstance(value, dict):
                for child, child_value in value.items():
                    add(f"{name}[{child}]", child_value)
            elif isinstance(value, bool):
                pairs.append((name, "true" if value else "false"))
            elif value is not None and value != "":
                pairs.append((name, str(value)))

        for key, value in query.items():
            add(key, value)
        return urllib.parse.urlencode(pairs)

    def _funding_request(
        self,
        method: str,
        path: str,
        credentials: dict,
        query: Optional[dict] = None,
        body: Optional[dict] = None,
    ) -> dict:
        """Signed Funding (Beta) call; the signature covers path, query and body."""
        api_key = credentials.get("api_key", "")
        api_secret = credentials.get("api_secret", "")
        if not api_key or not api_secret:
            raise ExecutionError(INVALID_TOKEN, "missing api_key or api_secret")

        encoded_query = self._nested_query(query or {})
        signed_path = f"{path}?{encoded_query}" if encoded_query else path
        nonce = str(self._nonce())
        payload = b""
        if body is not None:
            payload = json.dumps(body, separators=(",", ":")).encode()
        digest = hashlib.sha256(nonce.encode() + payload).digest()
        mac = hmac.new(
            base64.b64decode(api_secret), signed_path.encode() + digest, hashlib.sha512
        )
        headers = {
            "API-Key": api_key,
            "API-Sign": base64.b64encode(mac.digest()).decode(),
            "API-Nonce": nonce,
        }
        kwargs = {"headers": headers}
        if body is not None:
            headers["Content-Type"] = "application/json"
            kwargs["data"] = payload

        resp = self._http_factory().request(method, signed_path, **kwargs)
        result = resp.json() if resp.content else {}
        if not isinstance(result, dict):
            raise ExecutionError(UPSTREAM_ERROR, "unexpected funding response")
        if isinstance(result.get("error"), list) and result["error"]:
            self._unwrap(result)
        return result

    @classmethod
    def _decimal(cls, params: dict, key: str) -> str:
        value = str(cls._require(params, key))
        if not cls._DECIMAL_RE.match(value):
            raise ExecutionError(BAD_REQUEST, f"{key} must be a positive decimal")
        return value

    @classmethod
    def _matching(cls, params: dict, key: str, pattern, required: bool = True):
        value = params.get(key)
        if value is None or value == "":
            if required:
                raise ExecutionError(BAD_REQUEST, f"{key} is required")
            return None
        if not isinstance(value, str) or not pattern.match(value):
            raise ExecutionError(BAD_REQUEST, f"{key} has an invalid format")
        return value

    @classmethod
    def _one_of(cls, params: dict, key: str, allowed: tuple, required: bool = True):
        value = params.get(key)
        if value is None or value == "":
            if required:
                raise ExecutionError(BAD_REQUEST, f"{key} is required")
            return None
        if value not in allowed:
            raise ExecutionError(
                BAD_REQUEST, f"{key} must be one of: {', '.join(allowed)}"
            )
        return value

    @classmethod
    def _funding_scope(
        cls, params: dict, keys: tuple = _SCOPE_KEYS, required: bool = False
    ) -> Optional[dict]:
        given = [k for k in keys if params.get(k) not in (None, "")]
        if len(given) > 1:
            raise ExecutionError(BAD_REQUEST, f"give only one of {', '.join(keys)}")
        if not given:
            if required:
                raise ExecutionError(
                    BAD_REQUEST, f"one of {', '.join(keys)} is required"
                )
            return None
        key = given[0]
        return {key: cls._matching(params, key, cls._UUID_RE)}

    @classmethod
    def _funding_asset(
        cls, params: dict, class_key: str = "asset_class", name_key: str = "asset"
    ) -> Optional[dict]:
        asset_class = cls._one_of(params, class_key, cls._ASSET_CLASSES, False)
        name = cls._matching(params, name_key, cls._ASSET_RE, False)
        if asset_class is None and name is None:
            return None
        asset = {"class": asset_class or "currency"}
        if name:
            asset["name"] = name
        return asset

    @classmethod
    def _funding_page(cls, params: dict) -> dict:
        return cls._form(params, {"limit": "limit", "account_id": "account_id"})

    @staticmethod
    def _funding_next_page(params: dict) -> Optional[dict]:
        """Funding cursors carry the first call's filters; Kraken wants no others."""
        cursor = params.get("cursor")
        if cursor is None or cursor == "":
            return None
        return {"cursor": cursor, "account_id": params.get("account_id")}

    def _list_funding_methods(self, params: dict, credentials: dict) -> dict:
        direction = self._one_of(params, "direction", self._DIRECTIONS)
        query = self._funding_next_page(params)
        if query is None:
            query = {"asset": self._funding_asset(params)}
            query.update(self._form(params, {"rebase_multiplier": "rebase_multiplier"}))
            query.update(self._funding_page(params))
        result = self._funding_request(
            "GET", f"/funding/v1/methods/{direction}", credentials, query
        )
        return {
            "methods": result.get("methods", []),
            "next_cursor": result.get("next_cursor"),
        }

    def _list_funding_assets(self, params: dict, credentials: dict) -> dict:
        direction = self._one_of(params, "direction", self._DIRECTIONS)
        query = {
            "asset_class": self._one_of(
                params, "asset_class", self._ASSET_CLASSES, False
            ),
            "account_id": params.get("account_id"),
        }
        result = self._funding_request(
            "GET", f"/funding/v1/assets/{direction}", credentials, query
        )
        return {
            "currency": result.get("currency", []),
            "tokenized_asset": result.get("tokenized_asset", []),
        }

    def _list_funding_networks(self, params: dict, credentials: dict) -> dict:
        query = {"account_id": params.get("account_id")}
        result = self._funding_request(
            "GET", "/funding/v1/networks", credentials, query
        )
        return {
            "networks": result.get("networks", []),
            "network_groups": result.get("network_groups", []),
        }

    def _calculate_funding_fees(self, params: dict, credentials: dict) -> dict:
        method_id = self._matching(params, "method_id", self._UUID_RE)
        query = {"amount": self._decimal(params, "amount")}
        query.update(
            self._form(
                params,
                {
                    "fee_included": "fee_included",
                    "withdrawal_fee_token": "withdrawal_fee_token",
                    "rebase_multiplier": "rebase_multiplier",
                    "account_id": "account_id",
                },
            )
        )
        result = self._funding_request(
            "GET", f"/funding/v1/fees/{method_id}", credentials, query
        )
        return {
            "fee": result.get("fee"),
            "gross_amount": result.get("gross_amount"),
            "net_amount": result.get("net_amount"),
            "fee_details": result.get("fee_details"),
            "withdrawal_fee_token": result.get("withdrawal_fee_token"),
        }

    def _funding_limits(self, direction: str, params: dict, credentials: dict):
        asset_class = self._one_of(params, "asset_class", self._ASSET_CLASSES)
        asset = self._matching(params, "asset", self._ASSET_RE)
        preferred = None
        preferred_name = self._matching(
            params, "preferred_asset", self._ASSET_RE, False
        )
        if preferred_name:
            preferred = {
                "class": self._one_of(
                    params, "preferred_asset_class", self._ASSET_CLASSES, False
                ),
                "name": preferred_name,
            }
        query = {"preferred_asset": preferred, "account_id": params.get("account_id")}
        segments = "/".join(
            urllib.parse.quote(part, safe="") for part in (asset_class, asset)
        )
        return self._funding_request(
            "GET", f"/funding/v1/limits/{direction}/{segments}", credentials, query
        )

    def _get_deposit_limits(self, params: dict, credentials: dict) -> dict:
        result = self._funding_limits("deposit", params, credentials)
        return {"deposit_limits": result.get("deposit_limits", [])}

    def _get_withdrawal_limits(self, params: dict, credentials: dict) -> dict:
        result = self._funding_limits("withdrawal", params, credentials)
        return {
            "available_balance": result.get("available_balance"),
            "withdrawal_limits": result.get("withdrawal_limits", []),
        }

    def _funding_history_query(self, params: dict) -> dict:
        next_page = self._funding_next_page(params)
        if next_page is not None:
            return next_page
        query = {
            "asset": self._funding_asset(params),
            "scope": self._funding_scope(params),
        }
        query.update(
            self._form(
                params,
                {
                    "start_time": "start_time",
                    "end_time": "end_time",
                    "rebase_multiplier": "rebase_multiplier",
                },
            )
        )
        query.update(self._funding_page(params))
        return query

    _DEPOSIT_STATUSES = ("initial", "pending", "settled", "success", "failure")
    _WITHDRAWAL_STATUSES = ("pending", "success", "failed")

    def _list_deposits(self, params: dict, credentials: dict) -> dict:
        query = self._funding_history_query(params)
        status = self._one_of(params, "status", self._DEPOSIT_STATUSES, False)
        if status and "cursor" not in query:
            query["status"] = {"range": {"start": status, "end": status}}
        result = self._funding_request(
            "GET", "/funding/v1/deposits", credentials, query
        )
        return {
            "deposits": result.get("deposits", []),
            "next_cursor": result.get("next_cursor"),
        }

    def _list_withdrawals(self, params: dict, credentials: dict) -> dict:
        query = self._funding_history_query(params)
        if "cursor" not in query:
            query["status"] = self._one_of(
                params, "status", self._WITHDRAWAL_STATUSES, False
            )
        result = self._funding_request(
            "GET", "/funding/v1/withdrawals", credentials, query
        )
        return {
            "withdrawals": result.get("withdrawals", []),
            "next_cursor": result.get("next_cursor"),
        }

    def _withdraw(self, params: dict, credentials: dict) -> dict:
        scope = self._funding_scope(params, ("method_id", "network_id"), True)
        asset = {
            "class": self._one_of(params, "asset_class", self._ASSET_CLASSES, False)
            or "currency",
            "name": self._matching(params, "asset", self._ASSET_RE),
        }
        amount = {
            "asset_amount": {"asset": asset, "amount": self._decimal(params, "amount")}
        }
        rebase = self._one_of(params, "rebase_multiplier", ("rebased", "base"), False)
        if rebase:
            amount["rebase_multiplier"] = rebase
        body = {
            "scope": scope,
            "address_id": self._matching(params, "address_id", self._ADDRESS_ID_RE),
            "amount": amount,
        }

        token = params.get("withdrawal_fee_token")
        max_fee = params.get("max_fee")
        if token and max_fee not in (None, ""):
            raise ExecutionError(
                BAD_REQUEST, "give withdrawal_fee_token or max_fee, not both"
            )
        fee_included = params.get("fee_included")
        if token or max_fee not in (None, "") or fee_included is not None:
            if token:
                fee = {"quoted_fee": {"token": token}}
            elif max_fee not in (None, ""):
                cap = {"asset": asset, "amount": self._decimal(params, "max_fee")}
                fee = {"current_fee": {"max_fee": {"asset_amount": cap}}}
            else:
                fee = {"current_fee": {}}
            fee["fee_included"] = bool(fee_included)
            body["fee"] = fee
        if params.get("expected_address"):
            body["expected_address"] = params["expected_address"]

        query = {"account_id": params.get("account_id")}
        result = self._funding_request(
            "POST", "/funding/v1/withdrawals", credentials, query, body
        )
        return {
            "withdrawal_id": result.get("withdrawal_id"),
            "net_amount": result.get("net_amount"),
            "gross_amount": result.get("gross_amount"),
            "fee": result.get("fee"),
            "approval_request_id": result.get("approval_request_id"),
        }

    def _cancel_withdrawal(self, params: dict, credentials: dict) -> dict:
        data = {
            "asset": self._require(params, "asset"),
            "refid": self._require(params, "withdrawal_id"),
        }
        result = self._private_request("WithdrawCancel", credentials, data)
        return {"withdrawal_id": data["refid"], "cancelled": result is True}

    def _list_withdrawal_addresses(self, params: dict, credentials: dict) -> dict:
        query = self._funding_next_page(params)
        if query is None:
            query = {"scope": self._funding_scope(params)}
            query.update(self._funding_page(params))
        result = self._funding_request(
            "GET", "/funding/v1/addresses", credentials, query
        )
        return {
            "addresses": result.get("addresses", []),
            "next_cursor": result.get("next_cursor"),
        }

    def _create_withdrawal_address(self, params: dict, credentials: dict) -> dict:
        crypto = {"address": self._require(params, "address")}
        crypto.update(self._form(params, {"tag": "tag", "memo": "memo"}))
        body = {
            "scope": self._funding_scope(params, required=True),
            "address_details": {"crypto": crypto},
            "name": self._require(params, "name"),
        }
        if params.get("description"):
            body["description"] = params["description"]
        query = {"account_id": params.get("account_id")}
        result = self._funding_request(
            "POST", "/funding/v1/addresses", credentials, query, body
        )
        return {
            "address_id": result.get("address_id"),
            "verified": result.get("verified"),
        }

    def _update_withdrawal_address(self, params: dict, credentials: dict) -> dict:
        address_id = self._matching(params, "address_id", self._ADDRESS_ID_RE)
        body = self._form(params, {"name": "name", "description": "description"})
        if not body:
            raise ExecutionError(BAD_REQUEST, "name or description is required")
        query = {"account_id": params.get("account_id")}
        result = self._funding_request(
            "PUT", f"/funding/v1/addresses/{address_id}", credentials, query, body
        )
        return {"address_id": address_id, "verified": result.get("verified")}

    def _delete_withdrawal_address(self, params: dict, credentials: dict) -> dict:
        address_id = self._matching(params, "address_id", self._ADDRESS_ID_RE)
        query = {"account_id": params.get("account_id")}
        result = self._funding_request(
            "DELETE", f"/funding/v1/addresses/{address_id}", credentials, query
        )
        return {"address_id": address_id, "deleted": result.get("result") is True}

    def _claim_deposit_address(self, params: dict, credentials: dict) -> dict:
        body = {"method_id": self._matching(params, "method_id", self._UUID_RE)}
        query = {"account_id": params.get("account_id")}
        result = self._funding_request(
            "PUT", "/funding/v1/deposit/address", credentials, query, body
        )
        return {"address_details": result.get("address_details")}

    def _list_deposit_addresses(self, params: dict, credentials: dict) -> dict:
        query = self._funding_next_page(params)
        if query is None:
            query = {
                "scope": self._funding_scope(params, ("method_id", "network_id")),
                "asset": self._funding_asset(params),
            }
            query.update(self._funding_page(params))
        result = self._funding_request(
            "GET", "/funding/v2/deposit/addresses", credentials, query
        )
        return {
            "addresses": result.get("addresses", []),
            "next_cursor": result.get("next_cursor"),
        }

    # --- Trading ---

    def _place_order(self, params: dict, credentials: dict) -> dict:
        data = {
            "pair": params["pair"],
            "type": params["type"],
            "ordertype": params["ordertype"],
            "volume": str(params["volume"]),
        }
        if params.get("price"):
            data["price"] = str(params["price"])
        if params.get("price2"):
            data["price2"] = str(params["price2"])
        if params.get("leverage"):
            data["leverage"] = str(params["leverage"])
        if params.get("validate"):
            data["validate"] = True
        result = self._private_request("AddOrder", credentials, data)
        return {
            "description": result.get("descr", {}),
            "txid": result.get("txid", []),
        }

    def _cancel_order(self, params: dict, credentials: dict) -> dict:
        data = self._form(params, {"txid": "txid", "cl_ord_id": "cl_ord_id"})
        if not data:
            raise ExecutionError(BAD_REQUEST, "txid or cl_ord_id is required")
        result = self._private_request("CancelOrder", credentials, data)
        return {
            "count": result.get("count", 0),
            "pending": result.get("pending", False),
        }
