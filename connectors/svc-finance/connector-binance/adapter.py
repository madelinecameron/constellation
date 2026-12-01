"""Binance Spot provider adapter — pure business logic.

Capability map (Binance Spot REST):
    binance.get_account          -> GET /api/v3/account                (signed)
    binance.list_open_orders     -> GET /api/v3/openOrders             (signed)
    binance.list_all_orders      -> GET /api/v3/allOrders              (signed)
    binance.get_order            -> GET /api/v3/order                  (signed)
    binance.create_order         -> POST /api/v3/order                 (signed)
    binance.cancel_order         -> DELETE /api/v3/order               (signed)
    binance.list_my_trades       -> GET /api/v3/myTrades               (signed)
    binance.exchange_info        -> GET /api/v3/exchangeInfo           (public)
    binance.get_ticker           -> GET /api/v3/ticker/24hr            (public)
    binance.get_klines           -> GET /api/v3/klines                 (public)

Notes:
    - Auth: API-key in ``X-MBX-APIKEY`` header. Signed requests add a
      ``signature`` query parameter (HMAC-SHA256 of the alphabetized query
      string + body). Signed requests must include ``timestamp`` (ms).
    - Defaults to live (``api.binance.com``). Pass ``environment="us"`` for
      ``api.binance.us``.
    - Server returns weight-consumed in ``X-MBX-USED-WEIGHT-1m`` headers; not
      consumed by this adapter but available on the response.
    - Everything beyond the hand-written handlers is declared in ``_ROUTES``:
      the listed snake_case params are forwarded as Binance's camelCase names.
      Wallet, Convert, Simple Earn and the other product routes live under
      ``/sapi`` and only exist on ``api.binance.com``; they fail when the
      connection's environment is ``us`` or ``testnet``.
    - Routes that mint API keys name the response fields to ``scrub``.
    - Mining, C2C, Pay, rebate, fiat and gift card routes answer with a
      ``{code, message, data}`` envelope (``shape="data"``); the adapter
      returns ``data`` and raises when the envelope reports a failure.
    - Params listed in a route's ``body`` go in a form body (Binance rejects
      a public key in the query string); objects are sent as compact JSON
      with camelCase keys, and lists named in ``indexed`` are expanded into
      ``name[i].field`` keys.
    - Money-moving routes name a dedup token in ``tokens``; a UUID4 is
      generated when the caller omits it. Binance rejects a repeated client
      order id or list client order id while the original is open, and a
      repeated ``withdrawOrderId`` or dust ``clientId`` can be looked up in
      the history endpoints. Universal transfer, Convert limit orders and
      Simple Earn subscriptions accept no dedup token upstream.
"""

import hashlib
import hmac
import json
import re
import time
import uuid
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Optional
from urllib.parse import urlencode

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    scrub,
    probe_verify,
)

LIVE_BASE = "https://api.binance.com"
US_BASE = "https://api.binance.us"
TESTNET_BASE = "https://testnet.binance.vision"

DEFAULT_RECV_WINDOW = 5000  # ms
CLIENT_TOKEN_MAX = 36
CLIENT_TOKEN_RE = re.compile(r"^[.A-Za-z0-9:/_-]+$")
HEX_TOKENS = {"client_algo_id"}  # Binance wants exactly 32 chars for algo ids
TOKEN_RULES = {
    "client_algo_id": (re.compile(r"^[A-Za-z0-9]{32}$"), "exactly 32 [A-Za-z0-9]"),
    "client_order_id": (
        re.compile(r"^[a-zA-Z0-9_-]{32,36}$"),
        "32 to 36 [a-zA-Z0-9_-]",
    ),
}


class BinanceAdapter:
    def __init__(self):
        self._http_factory = lambda base, session=None: HTTPClient(
            base_url=base, session=session
        )
        self._now_ms = lambda: int(time.time() * 1000)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "binance.get_account", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "binance.get_account": self._get_account,
            "binance.list_open_orders": self._list_open_orders,
            "binance.list_all_orders": self._list_all_orders,
            "binance.get_order": self._get_order,
            "binance.create_order": self._create_order,
            "binance.cancel_order": self._cancel_order,
            "binance.list_my_trades": self._list_my_trades,
            "binance.exchange_info": self._exchange_info,
            "binance.get_ticker": self._get_ticker,
            "binance.get_klines": self._get_klines,
        }
        handler = handlers.get(capability)
        if handler:
            return handler(params, credentials)
        route = _ROUTES.get(capability)
        if not route:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return self._route(capability, route, params, credentials)

    def _http(self, params: dict, credentials: dict) -> tuple[HTTPClient, str, str]:
        base = _base(params, credentials)
        api_key = credentials.get("api_key") or credentials.get("BINANCE_API_KEY") or ""
        secret = (
            credentials.get("secret_key") or credentials.get("BINANCE_API_SECRET") or ""
        )
        return self._http_factory(base), api_key, secret

    def _public_get(
        self, params: dict, credentials: dict, path: str, query: Optional[dict] = None
    ) -> Any:
        http, api_key, _ = self._http(params, credentials)
        # Public endpoints don't require auth, but Binance still accepts the API key
        # header — passing it lets the caller benefit from increased weight limits.
        headers = {"X-MBX-APIKEY": api_key} if api_key else {}
        return http.get_json(path, params=query, headers=headers)

    def _signed_request(
        self,
        params: dict,
        credentials: dict,
        method: str,
        path: str,
        body: Optional[dict] = None,
        form: Optional[dict] = None,
    ) -> dict:
        http, api_key, secret = self._http(params, credentials)
        if not api_key or not secret:
            raise ExecutionError(BAD_REQUEST, "missing api_key/secret_key")

        query: dict[str, str] = {}
        if body:
            for k, v in body.items():
                if v is None:
                    continue
                query[k] = str(v).lower() if isinstance(v, bool) else str(v)
        query.setdefault(
            "recvWindow", str(int(params.get("recv_window", DEFAULT_RECV_WINDOW)))
        )
        query["timestamp"] = str(self._now_ms())

        # Sign sorted query string per Binance docs (signature uses *exact* string sent).
        # A form body is signed as the query string followed directly by the body.
        query_string = urlencode(sorted(query.items()))
        form_string = urlencode(sorted(form.items())) if form else ""
        signature = hmac.new(
            secret.encode("utf-8"),
            (query_string + form_string).encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        signed = f"{query_string}&signature={signature}"

        headers = {"X-MBX-APIKEY": api_key}
        extra: dict = {}
        if form_string:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
            extra["data"] = form_string
        full_path = f"{path}?{signed}"
        if method.upper() == "GET":
            resp = http.get(full_path, headers=headers)
        elif method.upper() == "DELETE":
            resp = http.delete(full_path, headers=headers, **extra)
        elif method.upper() == "PUT":
            resp = http.put(full_path, headers=headers, **extra)
        else:
            # POST: Binance accepts the body in the query string on the same URL.
            resp = http.post(full_path, headers=headers, **extra)
        return resp.json() if resp.content else {}

    # -- Account / orders -----------------------------------------------------

    def _get_account(self, params: dict, credentials: dict) -> dict:
        resp = self._signed_request(params, credentials, "GET", "/api/v3/account")
        return {
            "maker_commission": resp.get("makerCommission"),
            "taker_commission": resp.get("takerCommission"),
            "can_trade": resp.get("canTrade"),
            "can_withdraw": resp.get("canWithdraw"),
            "can_deposit": resp.get("canDeposit"),
            "update_time": resp.get("updateTime"),
            "account_type": resp.get("accountType"),
            "balances": [
                {
                    "asset": b.get("asset"),
                    "free": b.get("free"),
                    "locked": b.get("locked"),
                }
                for b in resp.get("balances", [])
                if float(b.get("free", "0") or 0) + float(b.get("locked", "0") or 0) > 0
            ],
        }

    def _list_open_orders(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        if params.get("symbol"):
            body["symbol"] = params["symbol"]
        resp = self._signed_request(
            params, credentials, "GET", "/api/v3/openOrders", body=body
        )
        return {"orders": [_strip_order(o) for o in resp]}

    def _list_all_orders(self, params: dict, credentials: dict) -> dict:
        symbol = _required(params, "symbol")
        body: dict = {"symbol": symbol, "limit": int(params.get("limit", 500))}
        for src, dst in (
            ("order_id", "orderId"),
            ("start_time", "startTime"),
            ("end_time", "endTime"),
        ):
            if params.get(src):
                body[dst] = params[src]
        resp = self._signed_request(
            params, credentials, "GET", "/api/v3/allOrders", body=body
        )
        return {"orders": [_strip_order(o) for o in resp]}

    def _get_order(self, params: dict, credentials: dict) -> dict:
        symbol = _required(params, "symbol")
        body: dict = {"symbol": symbol}
        if params.get("order_id"):
            body["orderId"] = params["order_id"]
        elif params.get("orig_client_order_id"):
            body["origClientOrderId"] = params["orig_client_order_id"]
        else:
            raise ExecutionError(
                BAD_REQUEST, "get_order requires order_id or orig_client_order_id"
            )
        resp = self._signed_request(
            params, credentials, "GET", "/api/v3/order", body=body
        )
        return {"order": _strip_order(resp)}

    def _create_order(self, params: dict, credentials: dict) -> dict:
        symbol = _required(params, "symbol")
        side = _required(params, "side")
        order_type = _required(params, "type")
        if side not in ("BUY", "SELL"):
            raise ExecutionError(BAD_REQUEST, "side must be BUY or SELL")

        body: dict = {"symbol": symbol, "side": side, "type": order_type}
        for src, dst in (
            ("time_in_force", "timeInForce"),
            ("quantity", "quantity"),
            ("quote_order_qty", "quoteOrderQty"),
            ("price", "price"),
            ("stop_price", "stopPrice"),
            ("trailing_delta", "trailingDelta"),
            ("iceberg_qty", "icebergQty"),
            ("new_client_order_id", "newClientOrderId"),
            ("strategy_id", "strategyId"),
            ("strategy_type", "strategyType"),
            ("new_order_resp_type", "newOrderRespType"),
            ("self_trade_prevention_mode", "selfTradePreventionMode"),
            ("peg_price_type", "pegPriceType"),
            ("peg_offset_value", "pegOffsetValue"),
            ("peg_offset_type", "pegOffsetType"),
        ):
            if src in params and params[src] is not None:
                body[dst] = params[src]

        resp = self._signed_request(
            params, credentials, "POST", "/api/v3/order", body=body
        )
        return {"order": _strip_order(resp)}

    def _cancel_order(self, params: dict, credentials: dict) -> dict:
        symbol = _required(params, "symbol")
        body: dict = {"symbol": symbol}
        if params.get("order_id"):
            body["orderId"] = params["order_id"]
        elif params.get("orig_client_order_id"):
            body["origClientOrderId"] = params["orig_client_order_id"]
        else:
            raise ExecutionError(
                BAD_REQUEST, "cancel_order requires order_id or orig_client_order_id"
            )
        for src, dst in (
            ("new_client_order_id", "newClientOrderId"),
            ("cancel_restrictions", "cancelRestrictions"),
        ):
            if params.get(src):
                body[dst] = params[src]
        resp = self._signed_request(
            params, credentials, "DELETE", "/api/v3/order", body=body
        )
        return {"order": _strip_order(resp)}

    def _list_my_trades(self, params: dict, credentials: dict) -> dict:
        symbol = _required(params, "symbol")
        body: dict = {"symbol": symbol, "limit": int(params.get("limit", 500))}
        for src, dst in (
            ("order_id", "orderId"),
            ("start_time", "startTime"),
            ("end_time", "endTime"),
            ("from_id", "fromId"),
        ):
            if params.get(src):
                body[dst] = params[src]
        trades = self._signed_request(
            params, credentials, "GET", "/api/v3/myTrades", body=body
        )
        return {"trades": [_strip_trade(t) for t in trades]}

    # -- Public ---------------------------------------------------------------

    def _exchange_info(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("symbol"):
            query["symbol"] = params["symbol"]
        if params.get("symbols"):
            # Binance expects JSON-array literal in query for ?symbols=
            query["symbols"] = json.dumps(params["symbols"])
        resp = self._public_get(
            params, credentials, "/api/v3/exchangeInfo", query=query
        )
        return {
            "timezone": resp.get("timezone"),
            "server_time": resp.get("serverTime"),
            "symbols": resp.get("symbols", []),
        }

    def _get_ticker(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("symbol"):
            query["symbol"] = params["symbol"]
        resp = self._public_get(params, credentials, "/api/v3/ticker/24hr", query=query)
        return {"ticker": resp}

    def _get_klines(self, params: dict, credentials: dict) -> dict:
        symbol = _required(params, "symbol")
        interval = _required(params, "interval")
        query: dict[str, str] = {
            "symbol": symbol,
            "interval": interval,
            "limit": str(_clamp(params.get("limit", 500), 1, 1000)),
        }
        for src, dst in (("start_time", "startTime"), ("end_time", "endTime")):
            if params.get(src):
                query[dst] = str(params[src])
        klines = self._public_get(params, credentials, "/api/v3/klines", query=query)
        return {"klines": [_kline(k) for k in klines]}

    # -- Declared routes ------------------------------------------------------

    def _route(
        self, capability: str, route: "_Route", params: dict, credentials: dict
    ) -> dict:
        for name in route.required:
            _required(params, name)
        if route.path.startswith("/sapi") and _base(params, credentials) != LIVE_BASE:
            raise ExecutionError(
                BAD_REQUEST, f"{capability} is only available on api.binance.com"
            )
        if route.one_of and not any(
            params.get(n) not in (None, "") for n in route.one_of
        ):
            raise ExecutionError(
                BAD_REQUEST,
                f"{capability} requires one of: {', '.join(route.one_of)}",
            )
        query: dict[str, str] = {}
        form: dict[str, str] = {}
        for name in route.params:
            value = (
                _client_token(params, name)
                if name in route.tokens
                else params.get(name)
            )
            if value is None or value == "":
                continue
            if name in route.csv and isinstance(value, (list, tuple)):
                value = ",".join(str(v) for v in value)
            target = form if name in route.body else query
            api_name = _API_NAMES.get(name) or _camel(name)
            if name in route.indexed:
                for i, item in enumerate(value):
                    for field, v in item.items():
                        target[f"{api_name}[{i}].{_camel(field)}"] = _encode(v)
            else:
                target[api_name] = _encode(value)
        if route.signed:
            resp = self._signed_request(
                params, credentials, route.method, route.path, body=query, form=form
            )
        else:
            resp = self._public_get(params, credentials, route.path, query=query)
        if route.scrub:
            resp = scrub.drop(resp, route.scrub)
        if route.shape == "klines":
            return {route.key: [_kline(k) for k in resp]}
        if route.shape == "rows":
            resp = resp or {}
            return {route.key: resp.get("rows", []), "total": resp.get("total")}
        if route.shape == "data":
            return _unwrap(route.key, resp)
        return {route.key: resp}


# ---- Module helpers ---------------------------------------------------------


def _base(params: dict, credentials: dict) -> str:
    env = (
        params.get("environment") or credentials.get("environment") or "live"
    ).lower()
    return {"live": LIVE_BASE, "us": US_BASE, "testnet": TESTNET_BASE}.get(
        env, LIVE_BASE
    )


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _client_token(params: dict, name: str) -> str:
    """Dedup token for money-moving calls; generated when the caller omits one."""
    token = params.get(name)
    if token is None:
        return uuid.uuid4().hex if name in HEX_TOKENS else str(uuid.uuid4())
    if not isinstance(token, str) or not token:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty string")
    if len(token) > CLIENT_TOKEN_MAX:
        raise ExecutionError(BAD_REQUEST, f"{name} exceeds {CLIENT_TOKEN_MAX} chars")
    if not CLIENT_TOKEN_RE.match(token):
        raise ExecutionError(BAD_REQUEST, f"{name} allows only [.A-Za-z0-9:/_-]")
    rule = TOKEN_RULES.get(name)
    if rule and not rule[0].match(token):
        raise ExecutionError(BAD_REQUEST, f"{name} must be {rule[1]} chars")
    return token


def _unwrap(key: str, resp: Any) -> dict:
    """Open a ``{code, message, data}`` envelope; it reports failures with HTTP 200."""
    resp = resp or {}
    code = resp.get("code")
    if resp.get("success") is False or (code is not None and str(code).strip("0")):
        message = resp.get("message") or resp.get("msg") or f"binance error {code}"
        raise ExecutionError(BAD_REQUEST, str(message))
    out = {key: resp.get("data")}
    if "total" in resp:
        out["total"] = resp["total"]
    return out


def _camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(part[:1].upper() + part[1:] for part in rest)


def _encode(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return format(Decimal(str(value)), "f")
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(_camel_keys(value), separators=(",", ":"))
    return str(value)


def _camel_keys(value: Any) -> Any:
    if isinstance(value, dict):
        return {_camel(k): _camel_keys(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_camel_keys(v) for v in value]
    return value


def _kline(k: list) -> dict:
    return {
        "open_time": k[0],
        "open": k[1],
        "high": k[2],
        "low": k[3],
        "close": k[4],
        "volume": k[5],
        "close_time": k[6],
        "quote_asset_volume": k[7],
        "trades": k[8],
    }


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _strip_order(o: dict) -> dict:
    return {
        "symbol": o.get("symbol"),
        "order_id": o.get("orderId"),
        "client_order_id": o.get("clientOrderId"),
        "price": o.get("price"),
        "orig_qty": o.get("origQty"),
        "executed_qty": o.get("executedQty"),
        "cumulative_quote_qty": o.get("cummulativeQuoteQty"),
        "status": o.get("status"),
        "time_in_force": o.get("timeInForce"),
        "type": o.get("type"),
        "side": o.get("side"),
        "stop_price": o.get("stopPrice"),
        "iceberg_qty": o.get("icebergQty"),
        "time": o.get("time"),
        "update_time": o.get("updateTime"),
        "is_working": o.get("isWorking"),
        "fills": o.get("fills"),
    }


def _strip_trade(t: dict) -> dict:
    return {
        "id": t.get("id"),
        "order_id": t.get("orderId"),
        "symbol": t.get("symbol"),
        "price": t.get("price"),
        "qty": t.get("qty"),
        "quote_qty": t.get("quoteQty"),
        "commission": t.get("commission"),
        "commission_asset": t.get("commissionAsset"),
        "time": t.get("time"),
        "is_buyer": t.get("isBuyer"),
        "is_maker": t.get("isMaker"),
    }


# ---- Declared routes ---------------------------------------------------------


@dataclass(frozen=True)
class _Route:
    method: str
    path: str
    key: str
    params: tuple = ()
    required: tuple = ()
    one_of: tuple = ()
    tokens: tuple = ()
    csv: tuple = ()
    signed: bool = True
    shape: str = "raw"
    scrub: tuple = ()
    body: tuple = ()
    indexed: tuple = ()


_API_NAMES = {
    "spot_bnb_burn": "spotBNBBurn",
    "interest_bnb_burn": "interestBNBBurn",
}

_SYMBOLS = ("symbol", "symbols", "symbol_status")
_RANGE = ("start_time", "end_time")
_PAGE = ("start_time", "end_time", "current", "size")
_ORDER = (
    "symbol",
    "side",
    "type",
    "time_in_force",
    "quantity",
    "quote_order_qty",
    "price",
    "stop_price",
    "trailing_delta",
    "iceberg_qty",
    "strategy_id",
    "strategy_type",
    "new_order_resp_type",
    "self_trade_prevention_mode",
    "peg_price_type",
    "peg_offset_type",
    "peg_offset_value",
)
_SOR_ORDER = (
    "symbol",
    "side",
    "type",
    "time_in_force",
    "quantity",
    "price",
    "new_client_order_id",
    "strategy_id",
    "strategy_type",
    "iceberg_qty",
    "new_order_resp_type",
    "self_trade_prevention_mode",
)
_WORKING_LEG = (
    "type",
    "side",
    "client_order_id",
    "price",
    "quantity",
    "iceberg_qty",
    "time_in_force",
    "strategy_id",
    "strategy_type",
    "peg_price_type",
    "peg_offset_type",
    "peg_offset_value",
)
_PENDING_LEG = _WORKING_LEG + ("stop_price", "trailing_delta")
_BRACKET_LEG = tuple(f for f in _PENDING_LEG if f not in ("side", "quantity"))
_LIST_COMMON = (
    "symbol",
    "list_client_order_id",
    "new_order_resp_type",
    "self_trade_prevention_mode",
)
_WORKING_REQUIRED = (
    "working_type",
    "working_side",
    "working_price",
    "working_quantity",
)


def _leg(prefix: str, fields: tuple) -> tuple:
    return tuple(f"{prefix}_{f}" for f in fields)


_WORKING = _leg("working", _WORKING_LEG)
_PENDING_BRACKETS = _leg("pending_above", _BRACKET_LEG) + _leg(
    "pending_below", _BRACKET_LEG
)
_PENDING_SINGLE = _leg("pending", _PENDING_LEG)


def _public(path: str, key: str, params: tuple = (), **kw) -> _Route:
    return _Route("GET", path, key, params, signed=False, **kw)


def _get(path: str, key: str, params: tuple = (), **kw) -> _Route:
    return _Route("GET", path, key, params, **kw)


def _post(path: str, key: str, params: tuple = (), **kw) -> _Route:
    return _Route("POST", path, key, params, **kw)


_ROUTES: dict[str, _Route] = {
    # Spot market data
    "binance.ping": _public("/api/v3/ping", "result"),
    "binance.get_server_time": _public("/api/v3/time", "result"),
    "binance.get_execution_rules": _public(
        "/api/v3/executionRules", "execution_rules", _SYMBOLS
    ),
    "binance.get_depth": _public(
        "/api/v3/depth",
        "depth",
        ("symbol", "limit", "symbol_status"),
        required=("symbol",),
    ),
    "binance.get_recent_trades": _public(
        "/api/v3/trades", "trades", ("symbol", "limit"), required=("symbol",)
    ),
    "binance.get_historical_trades": _public(
        "/api/v3/historicalTrades",
        "trades",
        ("symbol", "limit", "from_id"),
        required=("symbol",),
    ),
    "binance.get_historical_block_trades": _public(
        "/api/v3/historicalBlockTrades",
        "trades",
        ("symbol", "from_id", "limit"),
        required=("symbol", "from_id"),
    ),
    "binance.get_agg_trades": _public(
        "/api/v3/aggTrades",
        "trades",
        ("symbol", "from_id", *_RANGE, "limit"),
        required=("symbol",),
    ),
    "binance.get_ui_klines": _public(
        "/api/v3/uiKlines",
        "klines",
        ("symbol", "interval", *_RANGE, "time_zone", "limit"),
        required=("symbol", "interval"),
        shape="klines",
    ),
    "binance.get_avg_price": _public(
        "/api/v3/avgPrice", "avg_price", ("symbol",), required=("symbol",)
    ),
    "binance.get_trading_day_ticker": _public(
        "/api/v3/ticker/tradingDay",
        "ticker",
        ("symbol", "symbols", "time_zone", "type", "symbol_status"),
        one_of=("symbol", "symbols"),
    ),
    "binance.get_ticker_price": _public("/api/v3/ticker/price", "ticker", _SYMBOLS),
    "binance.get_book_ticker": _public("/api/v3/ticker/bookTicker", "ticker", _SYMBOLS),
    "binance.get_rolling_window_ticker": _public(
        "/api/v3/ticker",
        "ticker",
        ("symbol", "symbols", "window_size", "type", "symbol_status"),
        one_of=("symbol", "symbols"),
    ),
    "binance.get_reference_price": _public(
        "/api/v3/referencePrice", "reference_price", ("symbol",), required=("symbol",)
    ),
    "binance.get_reference_price_calculation": _public(
        "/api/v3/referencePrice/calculation",
        "calculation",
        ("symbol", "symbol_status"),
        required=("symbol",),
    ),
    # Spot account
    "binance.get_order_list": _get(
        "/api/v3/orderList",
        "order_list",
        ("order_list_id", "orig_client_order_id"),
        one_of=("order_list_id", "orig_client_order_id"),
    ),
    "binance.list_all_order_lists": _get(
        "/api/v3/allOrderList", "order_lists", ("from_id", *_RANGE, "limit")
    ),
    "binance.list_open_order_lists": _get("/api/v3/openOrderList", "order_lists"),
    "binance.get_order_rate_limit": _get("/api/v3/rateLimit/order", "rate_limits"),
    "binance.list_prevented_matches": _get(
        "/api/v3/myPreventedMatches",
        "prevented_matches",
        (
            "symbol",
            "prevented_match_id",
            "order_id",
            "from_prevented_match_id",
            "limit",
        ),
        required=("symbol",),
    ),
    "binance.list_allocations": _get(
        "/api/v3/myAllocations",
        "allocations",
        ("symbol", *_RANGE, "from_allocation_id", "limit", "order_id"),
        required=("symbol",),
    ),
    "binance.get_commission_rates": _get(
        "/api/v3/account/commission", "commission", ("symbol",), required=("symbol",)
    ),
    "binance.list_order_amendments": _get(
        "/api/v3/order/amendments",
        "amendments",
        ("symbol", "order_id", "from_execution_id", "limit"),
        required=("symbol", "order_id"),
    ),
    "binance.get_symbol_filters": _get(
        "/api/v3/myFilters", "filters", ("symbol",), required=("symbol",)
    ),
    # Spot trading
    "binance.test_create_order": _post(
        "/api/v3/order/test",
        "result",
        (*_ORDER, "new_client_order_id", "compute_commission_rates"),
        required=("symbol", "side", "type"),
    ),
    "binance.cancel_open_orders": _Route(
        "DELETE", "/api/v3/openOrders", "orders", ("symbol",), required=("symbol",)
    ),
    "binance.cancel_replace_order": _post(
        "/api/v3/order/cancelReplace",
        "result",
        (
            *_ORDER,
            "cancel_replace_mode",
            "cancel_order_id",
            "cancel_orig_client_order_id",
            "cancel_new_client_order_id",
            "new_client_order_id",
            "cancel_restrictions",
            "order_rate_limit_exceeded_mode",
        ),
        required=("symbol", "side", "type", "cancel_replace_mode"),
        one_of=("cancel_order_id", "cancel_orig_client_order_id"),
        tokens=("new_client_order_id",),
    ),
    "binance.amend_order": _Route(
        "PUT",
        "/api/v3/order/amend/keepPriority",
        "result",
        (
            "symbol",
            "order_id",
            "orig_client_order_id",
            "new_client_order_id",
            "new_qty",
        ),
        required=("symbol", "new_qty"),
        one_of=("order_id", "orig_client_order_id"),
    ),
    "binance.create_oco_order_list": _post(
        "/api/v3/orderList/oco",
        "order_list",
        (
            *_LIST_COMMON,
            "side",
            "quantity",
            *_leg("above", _BRACKET_LEG),
            *_leg("below", _BRACKET_LEG),
        ),
        required=("symbol", "side", "quantity", "above_type", "below_type"),
        tokens=("list_client_order_id",),
    ),
    "binance.create_oto_order_list": _post(
        "/api/v3/orderList/oto",
        "order_list",
        (*_LIST_COMMON, *_WORKING, *_PENDING_SINGLE),
        required=(
            "symbol",
            *_WORKING_REQUIRED,
            "pending_type",
            "pending_side",
            "pending_quantity",
        ),
        tokens=("list_client_order_id",),
    ),
    "binance.create_otoco_order_list": _post(
        "/api/v3/orderList/otoco",
        "order_list",
        (
            *_LIST_COMMON,
            *_WORKING,
            "pending_side",
            "pending_quantity",
            *_PENDING_BRACKETS,
        ),
        required=(
            "symbol",
            *_WORKING_REQUIRED,
            "pending_side",
            "pending_quantity",
            "pending_above_type",
        ),
        tokens=("list_client_order_id",),
    ),
    "binance.create_opo_order_list": _post(
        "/api/v3/orderList/opo",
        "order_list",
        (
            *_LIST_COMMON,
            *_WORKING,
            *(f for f in _PENDING_SINGLE if f != "pending_quantity"),
        ),
        required=("symbol", *_WORKING_REQUIRED, "pending_type", "pending_side"),
        tokens=("list_client_order_id",),
    ),
    "binance.create_opoco_order_list": _post(
        "/api/v3/orderList/opoco",
        "order_list",
        (*_LIST_COMMON, *_WORKING, "pending_side", *_PENDING_BRACKETS),
        required=("symbol", *_WORKING_REQUIRED, "pending_side", "pending_above_type"),
        tokens=("list_client_order_id",),
    ),
    "binance.cancel_order_list": _Route(
        "DELETE",
        "/api/v3/orderList",
        "order_list",
        ("symbol", "order_list_id", "list_client_order_id", "new_client_order_id"),
        required=("symbol",),
        one_of=("order_list_id", "list_client_order_id"),
    ),
    "binance.create_sor_order": _post(
        "/api/v3/sor/order",
        "order",
        _SOR_ORDER,
        required=("symbol", "side", "type", "quantity"),
        tokens=("new_client_order_id",),
    ),
    "binance.test_create_sor_order": _post(
        "/api/v3/sor/order/test",
        "result",
        (*_SOR_ORDER, "compute_commission_rates"),
        required=("symbol", "side", "type", "quantity"),
    ),
    # Wallet
    "binance.get_system_status": _public("/sapi/v1/system/status", "status"),
    "binance.get_delist_schedule": _public("/sapi/v1/spot/delist-schedule", "schedule"),
    "binance.list_open_symbols": _public("/sapi/v1/spot/open-symbol-list", "listings"),
    "binance.list_asset_tags": _public("/sapi/v1/spot/asset/tags", "tags", ("tag",)),
    "binance.get_account_status": _get("/sapi/v1/account/status", "status"),
    "binance.get_api_trading_status": _get(
        "/sapi/v1/account/apiTradingStatus", "status"
    ),
    "binance.get_account_info": _get("/sapi/v1/account/info", "account"),
    "binance.get_api_key_permissions": _get(
        "/sapi/v1/account/apiRestrictions", "permissions"
    ),
    "binance.get_account_snapshot": _get(
        "/sapi/v1/accountSnapshot",
        "snapshot",
        ("type", *_RANGE, "limit"),
        required=("type",),
    ),
    "binance.list_coins": _get("/sapi/v1/capital/config/getall", "coins"),
    "binance.get_deposit_address": _get(
        "/sapi/v1/capital/deposit/address",
        "address",
        ("coin", "network", "amount"),
        required=("coin",),
    ),
    "binance.list_deposit_addresses": _get(
        "/sapi/v1/capital/deposit/address/list",
        "addresses",
        ("coin", "network"),
        required=("coin",),
    ),
    "binance.get_deposit_history": _get(
        "/sapi/v1/capital/deposit/hisrec",
        "deposits",
        ("coin", "status", *_RANGE, "offset", "limit", "tx_id", "include_source"),
    ),
    "binance.list_withdraw_addresses": _get(
        "/sapi/v1/capital/withdraw/address/list", "addresses"
    ),
    "binance.get_withdraw_quota": _get("/sapi/v1/capital/withdraw/quota", "quota"),
    "binance.get_withdraw_history": _get(
        "/sapi/v1/capital/withdraw/history",
        "withdrawals",
        (
            "coin",
            "withdraw_order_id",
            "status",
            "offset",
            "limit",
            "id_list",
            *_RANGE,
        ),
    ),
    "binance.get_asset_detail": _get(
        "/sapi/v1/asset/assetDetail", "assets", ("asset",)
    ),
    "binance.get_trade_fee": _get("/sapi/v1/asset/tradeFee", "fees", ("symbol",)),
    "binance.list_asset_dividends": _get(
        "/sapi/v1/asset/assetDividend", "dividends", ("asset", *_RANGE, "limit")
    ),
    "binance.list_dust_log": _get(
        "/sapi/v1/asset/dribblet", "dust_log", ("account_type", *_RANGE)
    ),
    "binance.list_dust_assets": _post(
        "/sapi/v1/asset/dust-btc", "dust", ("account_type",)
    ),
    "binance.list_dust_convertible_assets": _post(
        "/sapi/v1/asset/dust-convert/query-convertible-assets",
        "dust",
        ("target_asset", "account_type", "dust_quota_asset_to_target_asset_price"),
        required=("target_asset",),
    ),
    "binance.get_funding_assets": _post(
        "/sapi/v1/asset/get-funding-asset", "balances", ("asset", "need_btc_valuation")
    ),
    "binance.get_user_asset": _post(
        "/sapi/v3/asset/getUserAsset", "balances", ("asset", "need_btc_valuation")
    ),
    "binance.get_wallet_balance": _get(
        "/sapi/v1/asset/wallet/balance",
        "wallets",
        ("quote_asset", "need_balance_detail"),
    ),
    "binance.list_universal_transfers": _get(
        "/sapi/v1/asset/transfer",
        "transfers",
        ("type", *_PAGE, "from_symbol", "to_symbol"),
        required=("type",),
        shape="rows",
    ),
    "binance.list_custody_transfers": _get(
        "/sapi/v1/asset/custody/transfer-history",
        "transfers",
        ("email", *_PAGE, "type", "asset"),
        required=("email", "start_time", "end_time"),
        shape="rows",
    ),
    "binance.list_cloud_mining_transfers": _get(
        "/sapi/v1/asset/ledger-transfer/cloud-mining/queryByPage",
        "transfers",
        (*_PAGE, "tran_id", "client_tran_id", "asset"),
        required=("start_time", "end_time"),
        shape="rows",
    ),
    "binance.withdraw": _post(
        "/sapi/v1/capital/withdraw/apply",
        "withdrawal",
        (
            "coin",
            "address",
            "amount",
            "network",
            "address_tag",
            "withdraw_order_id",
            "transaction_fee_flag",
            "name",
            "wallet_type",
        ),
        required=("coin", "address", "amount"),
        tokens=("withdraw_order_id",),
    ),
    "binance.enable_fast_withdraw": _post(
        "/sapi/v1/account/enableFastWithdrawSwitch", "result"
    ),
    "binance.disable_fast_withdraw": _post(
        "/sapi/v1/account/disableFastWithdrawSwitch", "result"
    ),
    "binance.universal_transfer": _post(
        "/sapi/v1/asset/transfer",
        "transfer",
        ("type", "asset", "amount", "from_symbol", "to_symbol"),
        required=("type", "asset", "amount"),
    ),
    "binance.dust_transfer": _post(
        "/sapi/v1/asset/dust",
        "result",
        ("asset", "account_type"),
        required=("asset",),
        csv=("asset",),
    ),
    "binance.dust_convert": _post(
        "/sapi/v1/asset/dust-convert/convert",
        "result",
        (
            "asset",
            "target_asset",
            "account_type",
            "client_id",
            "third_party_client_id",
            "dust_quota_asset_to_target_asset_price",
        ),
        required=("asset",),
        tokens=("client_id",),
        csv=("asset",),
    ),
    "binance.toggle_bnb_burn": _post(
        "/sapi/v1/bnbBurn",
        "settings",
        ("spot_bnb_burn", "interest_bnb_burn"),
        one_of=("spot_bnb_burn", "interest_bnb_burn"),
    ),
    "binance.apply_deposit_credit": _post(
        "/sapi/v1/capital/deposit/credit-apply",
        "result",
        ("deposit_id", "tx_id", "sub_account_id", "sub_user_id"),
        one_of=("deposit_id", "tx_id"),
    ),
    # Convert
    "binance.list_convert_pairs": _public(
        "/sapi/v1/convert/exchangeInfo",
        "pairs",
        ("from_asset", "to_asset"),
        one_of=("from_asset", "to_asset"),
    ),
    "binance.get_convert_asset_precision": _get("/sapi/v1/convert/assetInfo", "assets"),
    "binance.get_convert_order_status": _get(
        "/sapi/v1/convert/orderStatus",
        "order",
        ("order_id", "quote_id"),
        one_of=("order_id", "quote_id"),
    ),
    "binance.list_convert_trades": _get(
        "/sapi/v1/convert/tradeFlow",
        "trades",
        (*_RANGE, "limit"),
        required=_RANGE,
    ),
    "binance.list_convert_limit_orders": _get(
        "/sapi/v1/convert/limit/queryOpenOrders", "orders"
    ),
    "binance.get_convert_quote": _post(
        "/sapi/v1/convert/getQuote",
        "quote",
        (
            "from_asset",
            "to_asset",
            "from_amount",
            "to_amount",
            "wallet_type",
            "valid_time",
        ),
        required=("from_asset", "to_asset"),
        one_of=("from_amount", "to_amount"),
    ),
    "binance.accept_convert_quote": _post(
        "/sapi/v1/convert/acceptQuote", "order", ("quote_id",), required=("quote_id",)
    ),
    "binance.place_convert_limit_order": _post(
        "/sapi/v1/convert/limit/placeOrder",
        "order",
        (
            "base_asset",
            "quote_asset",
            "limit_price",
            "side",
            "expired_type",
            "base_amount",
            "quote_amount",
            "wallet_type",
        ),
        required=("base_asset", "quote_asset", "limit_price", "side", "expired_type"),
        one_of=("base_amount", "quote_amount"),
    ),
    "binance.cancel_convert_limit_order": _post(
        "/sapi/v1/convert/limit/cancelOrder",
        "order",
        ("order_id",),
        required=("order_id",),
    ),
    # Simple Earn
    "binance.get_earn_account": _get("/sapi/v1/simple-earn/account", "account"),
    "binance.list_earn_flexible_products": _get(
        "/sapi/v1/simple-earn/flexible/list",
        "products",
        ("asset", "current", "size"),
        shape="rows",
    ),
    "binance.list_earn_locked_products": _get(
        "/sapi/v1/simple-earn/locked/list",
        "products",
        ("asset", "current", "size"),
        shape="rows",
    ),
    "binance.list_earn_flexible_positions": _get(
        "/sapi/v1/simple-earn/flexible/position",
        "positions",
        ("asset", "product_id", "current", "size"),
        shape="rows",
    ),
    "binance.list_earn_locked_positions": _get(
        "/sapi/v1/simple-earn/locked/position",
        "positions",
        ("asset", "position_id", "project_id", "current", "size"),
        shape="rows",
    ),
    "binance.get_earn_flexible_quota": _get(
        "/sapi/v1/simple-earn/flexible/personalLeftQuota",
        "quota",
        ("product_id",),
        required=("product_id",),
    ),
    "binance.get_earn_locked_quota": _get(
        "/sapi/v1/simple-earn/locked/personalLeftQuota",
        "quota",
        ("project_id",),
        required=("project_id",),
    ),
    "binance.preview_earn_flexible_subscription": _get(
        "/sapi/v1/simple-earn/flexible/subscriptionPreview",
        "preview",
        ("product_id", "amount"),
        required=("product_id", "amount"),
    ),
    "binance.preview_earn_locked_subscription": _get(
        "/sapi/v1/simple-earn/locked/subscriptionPreview",
        "preview",
        ("project_id", "amount", "auto_subscribe"),
        required=("project_id", "amount"),
    ),
    "binance.list_earn_flexible_subscriptions": _get(
        "/sapi/v1/simple-earn/flexible/history/subscriptionRecord",
        "records",
        ("product_id", "purchase_id", "asset", *_PAGE),
        shape="rows",
    ),
    "binance.list_earn_locked_subscriptions": _get(
        "/sapi/v1/simple-earn/locked/history/subscriptionRecord",
        "records",
        ("purchase_id", "asset", *_PAGE),
        shape="rows",
    ),
    "binance.list_earn_flexible_redemptions": _get(
        "/sapi/v1/simple-earn/flexible/history/redemptionRecord",
        "records",
        ("product_id", "redeem_id", "asset", *_PAGE),
        shape="rows",
    ),
    "binance.list_earn_locked_redemptions": _get(
        "/sapi/v1/simple-earn/locked/history/redemptionRecord",
        "records",
        ("position_id", "redeem_id", "asset", *_PAGE),
        shape="rows",
    ),
    "binance.list_earn_flexible_rewards": _get(
        "/sapi/v1/simple-earn/flexible/history/rewardsRecord",
        "records",
        ("product_id", "asset", "type", *_PAGE),
        shape="rows",
    ),
    "binance.list_earn_locked_rewards": _get(
        "/sapi/v1/simple-earn/locked/history/rewardsRecord",
        "records",
        ("position_id", "asset", *_PAGE),
        shape="rows",
    ),
    "binance.list_earn_flexible_rate_history": _get(
        "/sapi/v1/simple-earn/flexible/history/rateHistory",
        "records",
        ("product_id", "apr_period", *_PAGE),
        required=("product_id",),
        shape="rows",
    ),
    "binance.list_earn_collateral_records": _get(
        "/sapi/v1/simple-earn/flexible/history/collateralRecord",
        "records",
        ("product_id", *_PAGE),
        shape="rows",
    ),
    "binance.list_earn_arena_activities": _get(
        "/sapi/v1/earn/arena/activities", "activities", ("lang",)
    ),
    "binance.subscribe_earn_flexible": _post(
        "/sapi/v1/simple-earn/flexible/subscribe",
        "result",
        ("product_id", "amount", "auto_subscribe", "source_account"),
        required=("product_id", "amount"),
    ),
    "binance.subscribe_earn_locked": _post(
        "/sapi/v1/simple-earn/locked/subscribe",
        "result",
        ("project_id", "amount", "auto_subscribe", "source_account", "redeem_to"),
        required=("project_id", "amount"),
    ),
    "binance.redeem_earn_flexible": _post(
        "/sapi/v1/simple-earn/flexible/redeem",
        "result",
        ("product_id", "redeem_all", "amount", "dest_account"),
        required=("product_id",),
        one_of=("redeem_all", "amount"),
    ),
    "binance.redeem_earn_locked": _post(
        "/sapi/v1/simple-earn/locked/redeem",
        "result",
        ("position_id",),
        required=("position_id",),
    ),
    "binance.set_earn_flexible_auto_subscribe": _post(
        "/sapi/v1/simple-earn/flexible/setAutoSubscribe",
        "result",
        ("product_id", "auto_subscribe"),
        required=("product_id", "auto_subscribe"),
    ),
    "binance.set_earn_locked_auto_subscribe": _post(
        "/sapi/v1/simple-earn/locked/setAutoSubscribe",
        "result",
        ("position_id", "auto_subscribe"),
        required=("position_id", "auto_subscribe"),
    ),
    "binance.set_earn_locked_redeem_option": _post(
        "/sapi/v1/simple-earn/locked/setRedeemOption",
        "result",
        ("position_id", "redeem_to"),
        required=("position_id", "redeem_to"),
    ),
}


def _stable_product_routes(name: str) -> dict:
    base = f"/sapi/v1/{name}"
    return {
        f"binance.get_{name}_account": _get(f"{base}/account", "account"),
        f"binance.get_{name}_quota": _get(f"{base}/quota", "quota"),
        f"binance.list_{name}_subscriptions": _get(
            f"{base}/history/subscriptionHistory",
            "records",
            ("asset", *_PAGE),
            shape="rows",
        ),
        f"binance.list_{name}_redemptions": _get(
            f"{base}/history/redemptionHistory", "records", _PAGE, shape="rows"
        ),
        f"binance.list_{name}_rewards": _get(
            f"{base}/history/rewardsHistory", "records", _PAGE, shape="rows"
        ),
        f"binance.list_{name}_rate_history": _get(
            f"{base}/history/rateHistory", "records", _PAGE, shape="rows"
        ),
        f"binance.subscribe_{name}": _post(
            f"{base}/subscribe",
            "result",
            ("asset", "amount"),
            required=("asset", "amount"),
        ),
        f"binance.redeem_{name}": _post(
            f"{base}/redeem", "result", ("amount", "type"), required=("amount", "type")
        ),
    }


_ROUTES.update(_stable_product_routes("bfusd"))
_ROUTES.update(_stable_product_routes("rwusd"))

_ROUTES.update(
    {
        # Margin
        "binance.get_margin_account": _get("/sapi/v1/margin/account", "account"),
        "binance.get_margin_summary": _get("/sapi/v1/margin/tradeCoeff", "summary"),
        "binance.list_margin_capital_flow": _get(
            "/sapi/v1/margin/capital-flow",
            "flows",
            ("asset", "symbol", "type", "start_time", "end_time", "from_id", "limit"),
        ),
        "binance.list_cross_margin_fee_data": _get(
            "/sapi/v1/margin/crossMarginData", "fees", ("vip_level", "coin")
        ),
        "binance.get_isolated_margin_account_limit": _get(
            "/sapi/v1/margin/isolated/accountLimit", "limit"
        ),
        "binance.get_isolated_margin_account": _get(
            "/sapi/v1/margin/isolated/account", "account", ("symbols",)
        ),
        "binance.list_isolated_margin_fee_data": _get(
            "/sapi/v1/margin/isolatedMarginData", "fees", ("vip_level", "symbol")
        ),
        "binance.get_bnb_burn_status": _get("/sapi/v1/bnbBurn", "settings"),
        "binance.set_margin_max_leverage": _post(
            "/sapi/v1/margin/max-leverage",
            "result",
            ("max_leverage",),
            required=("max_leverage",),
        ),
        "binance.enable_isolated_margin_account": _post(
            "/sapi/v1/margin/isolated/account",
            "result",
            ("symbol",),
            required=("symbol",),
        ),
        "binance.disable_isolated_margin_account": _Route(
            "DELETE",
            "/sapi/v1/margin/isolated/account",
            "result",
            ("symbol",),
            required=("symbol",),
        ),
        "binance.list_margin_next_hourly_rates": _get(
            "/sapi/v1/margin/next-hourly-interest-rate",
            "rates",
            ("assets", "is_isolated"),
            required=("assets", "is_isolated"),
        ),
        "binance.list_margin_interest_history": _get(
            "/sapi/v1/margin/interestHistory",
            "records",
            ("asset", "isolated_symbol", "start_time", "end_time", "current", "size"),
            shape="rows",
        ),
        "binance.margin_borrow_repay": _post(
            "/sapi/v1/margin/borrow-repay",
            "result",
            ("asset", "is_isolated", "amount", "type", "symbol"),
            required=("asset", "is_isolated", "amount", "type"),
        ),
        "binance.list_margin_borrow_repay": _get(
            "/sapi/v1/margin/borrow-repay",
            "records",
            (
                "type",
                "asset",
                "isolated_symbol",
                "tx_id",
                "start_time",
                "end_time",
                "current",
                "size",
            ),
            required=("type",),
            shape="rows",
        ),
        "binance.list_margin_interest_rate_history": _get(
            "/sapi/v1/margin/interestRateHistory",
            "rates",
            ("asset", "vip_level", "start_time", "end_time"),
            required=("asset",),
        ),
        "binance.get_margin_max_borrowable": _get(
            "/sapi/v1/margin/maxBorrowable",
            "borrowable",
            ("asset", "isolated_symbol"),
            required=("asset",),
        ),
        "binance.get_cross_margin_collateral_ratio": _public(
            "/sapi/v1/margin/crossMarginCollateralRatio", "ratios"
        ),
        "binance.list_cross_margin_pairs": _public(
            "/sapi/v1/margin/allPairs", "pairs", ("symbol",)
        ),
        "binance.list_isolated_margin_pairs": _get(
            "/sapi/v1/margin/isolated/allPairs", "pairs", ("symbol",)
        ),
        "binance.list_margin_assets": _public(
            "/sapi/v1/margin/allAssets", "assets", ("asset",)
        ),
        "binance.get_margin_delist_schedule": _public(
            "/sapi/v1/margin/delist-schedule", "schedule"
        ),
        "binance.list_margin_limit_price_pairs": _public(
            "/sapi/v1/margin/limit-price-pairs", "pairs"
        ),
        "binance.get_margin_list_schedule": _public(
            "/sapi/v1/margin/list-schedule", "schedule"
        ),
        "binance.list_margin_liquidation_ratios": _public(
            "/sapi/v1/margin/risk-based-liquidation-ratio", "ratios"
        ),
        "binance.list_margin_restricted_assets": _public(
            "/sapi/v1/margin/restricted-asset", "assets"
        ),
        "binance.list_isolated_margin_tiers": _get(
            "/sapi/v1/margin/isolatedMarginTier",
            "tiers",
            ("symbol", "tier"),
            required=("symbol",),
        ),
        "binance.list_margin_leverage_brackets": _public(
            "/sapi/v1/margin/leverageBracket", "brackets"
        ),
        "binance.get_margin_available_inventory": _get(
            "/sapi/v1/margin/available-inventory",
            "inventory",
            ("type",),
            required=("type",),
        ),
        "binance.get_margin_price_index": _public(
            "/sapi/v1/margin/priceIndex",
            "price_index",
            ("symbol",),
            required=("symbol",),
        ),
        "binance.list_margin_force_liquidations": _get(
            "/sapi/v1/margin/forceLiquidationRec",
            "records",
            ("start_time", "end_time", "isolated_symbol", "current", "size"),
            shape="rows",
        ),
        "binance.list_margin_small_liability_assets": _get(
            "/sapi/v1/margin/exchange-small-liability", "assets"
        ),
        "binance.list_margin_small_liability_exchanges": _get(
            "/sapi/v1/margin/exchange-small-liability-history",
            "records",
            ("current", "size", "start_time", "end_time"),
            required=("current", "size"),
            shape="rows",
        ),
        "binance.get_margin_order_rate_limit": _get(
            "/sapi/v1/margin/rateLimit/order", "rate_limits", ("is_isolated", "symbol")
        ),
        "binance.get_margin_liquidation_loan": _get(
            "/sapi/v1/margin/liquidation-loan", "loan"
        ),
        "binance.list_margin_liquidation_loan_repayments": _get(
            "/sapi/v1/margin/liquidation-loan/repay-history",
            "records",
            ("start_time", "end_time", "current", "size"),
        ),
        "binance.list_margin_order_lists": _get(
            "/sapi/v1/margin/allOrderList",
            "order_lists",
            ("is_isolated", "symbol", "from_id", "start_time", "end_time", "limit"),
        ),
        "binance.list_margin_orders": _get(
            "/sapi/v1/margin/allOrders",
            "orders",
            ("symbol", "is_isolated", "order_id", "start_time", "end_time", "limit"),
            required=("symbol",),
        ),
        "binance.get_margin_order_list": _get(
            "/sapi/v1/margin/orderList",
            "order_list",
            ("is_isolated", "symbol", "order_list_id", "orig_client_order_id"),
            one_of=("order_list_id", "orig_client_order_id"),
        ),
        "binance.list_margin_open_order_lists": _get(
            "/sapi/v1/margin/openOrderList", "order_lists", ("is_isolated", "symbol")
        ),
        "binance.list_margin_open_orders": _get(
            "/sapi/v1/margin/openOrders", "orders", ("symbol", "is_isolated")
        ),
        "binance.list_margin_open_oto_order_lists": _get(
            "/sapi/v1/margin/oto/openOrderList", "order_lists", ("symbol",)
        ),
        "binance.get_margin_order": _get(
            "/sapi/v1/margin/order",
            "order",
            ("symbol", "is_isolated", "order_id", "orig_client_order_id"),
            required=("symbol",),
            one_of=("order_id", "orig_client_order_id"),
        ),
        "binance.list_margin_trades": _get(
            "/sapi/v1/margin/myTrades",
            "trades",
            (
                "symbol",
                "is_isolated",
                "order_id",
                "start_time",
                "end_time",
                "from_id",
                "limit",
            ),
            required=("symbol",),
        ),
        "binance.list_margin_prevented_matches": _get(
            "/sapi/v1/margin/myPreventedMatches",
            "prevented_matches",
            (
                "symbol",
                "prevented_match_id",
                "order_id",
                "from_prevented_match_id",
                "is_isolated",
            ),
            required=("symbol",),
        ),
        "binance.list_margin_transfers": _get(
            "/sapi/v1/margin/transfer",
            "records",
            (
                "asset",
                "type",
                "start_time",
                "end_time",
                "current",
                "size",
                "isolated_symbol",
            ),
            shape="rows",
        ),
        "binance.get_margin_max_transferable": _get(
            "/sapi/v1/margin/maxTransferable",
            "transferable",
            ("asset", "isolated_symbol"),
            required=("asset",),
        ),
        "binance.create_margin_order": _post(
            "/sapi/v1/margin/order",
            "order",
            (
                "symbol",
                "side",
                "type",
                "is_isolated",
                "quantity",
                "quote_order_qty",
                "price",
                "stop_price",
                "new_client_order_id",
                "iceberg_qty",
                "new_order_resp_type",
                "side_effect_type",
                "time_in_force",
                "self_trade_prevention_mode",
                "trailing_delta",
                "auto_repay_at_cancel",
            ),
            required=("symbol", "side", "type"),
            tokens=("new_client_order_id",),
        ),
        "binance.cancel_margin_order": _Route(
            "DELETE",
            "/sapi/v1/margin/order",
            "order",
            (
                "symbol",
                "is_isolated",
                "order_id",
                "orig_client_order_id",
                "new_client_order_id",
            ),
            required=("symbol",),
            one_of=("order_id", "orig_client_order_id"),
        ),
        "binance.cancel_margin_open_orders": _Route(
            "DELETE",
            "/sapi/v1/margin/openOrders",
            "orders",
            ("symbol", "is_isolated"),
            required=("symbol",),
        ),
        "binance.create_margin_oco_order_list": _post(
            "/sapi/v1/margin/order/oco",
            "order_list",
            (
                "symbol",
                "side",
                "quantity",
                "price",
                "stop_price",
                "is_isolated",
                "list_client_order_id",
                "limit_client_order_id",
                "limit_iceberg_qty",
                "stop_client_order_id",
                "stop_limit_price",
                "stop_iceberg_qty",
                "stop_limit_time_in_force",
                "new_order_resp_type",
                "side_effect_type",
                "self_trade_prevention_mode",
                "auto_repay_at_cancel",
            ),
            required=("symbol", "side", "quantity", "price", "stop_price"),
            tokens=("list_client_order_id",),
        ),
        "binance.cancel_margin_order_list": _Route(
            "DELETE",
            "/sapi/v1/margin/orderList",
            "order_list",
            (
                "symbol",
                "is_isolated",
                "order_list_id",
                "list_client_order_id",
                "new_client_order_id",
            ),
            required=("symbol",),
            one_of=("order_list_id", "list_client_order_id"),
        ),
        "binance.create_margin_oto_order_list": _post(
            "/sapi/v1/margin/order/oto",
            "order_list",
            (
                "symbol",
                "working_type",
                "working_side",
                "working_price",
                "working_quantity",
                "working_iceberg_qty",
                "pending_type",
                "pending_side",
                "pending_quantity",
                "is_isolated",
                "list_client_order_id",
                "new_order_resp_type",
                "side_effect_type",
                "self_trade_prevention_mode",
                "auto_repay_at_cancel",
                "working_client_order_id",
                "working_time_in_force",
                "pending_client_order_id",
                "pending_price",
                "pending_stop_price",
                "pending_trailing_delta",
                "pending_iceberg_qty",
                "pending_time_in_force",
            ),
            required=(
                "symbol",
                "working_type",
                "working_side",
                "working_price",
                "working_quantity",
                "pending_type",
                "pending_side",
                "pending_quantity",
            ),
            tokens=("list_client_order_id",),
        ),
        "binance.create_margin_otoco_order_list": _post(
            "/sapi/v1/margin/order/otoco",
            "order_list",
            (
                "symbol",
                "working_type",
                "working_side",
                "working_price",
                "working_quantity",
                "pending_side",
                "pending_quantity",
                "pending_above_type",
                "is_isolated",
                "side_effect_type",
                "auto_repay_at_cancel",
                "list_client_order_id",
                "new_order_resp_type",
                "self_trade_prevention_mode",
                "working_client_order_id",
                "working_iceberg_qty",
                "working_time_in_force",
                "pending_above_client_order_id",
                "pending_above_price",
                "pending_above_stop_price",
                "pending_above_trailing_delta",
                "pending_above_iceberg_qty",
                "pending_above_time_in_force",
                "pending_below_type",
                "pending_below_client_order_id",
                "pending_below_price",
                "pending_below_stop_price",
                "pending_below_trailing_delta",
                "pending_below_iceberg_qty",
                "pending_below_time_in_force",
            ),
            required=(
                "symbol",
                "working_type",
                "working_side",
                "working_price",
                "working_quantity",
                "pending_side",
                "pending_quantity",
                "pending_above_type",
            ),
            tokens=("list_client_order_id",),
        ),
        "binance.liquidate_margin_account": _post(
            "/sapi/v1/margin/manual-liquidation",
            "result",
            ("type", "symbol"),
            required=("type",),
        ),
        "binance.repay_margin_liquidation_loan": _post(
            "/sapi/v1/margin/liquidation-loan/repay",
            "result",
            ("asset", "amount"),
            required=("asset", "amount"),
        ),
        "binance.exchange_margin_small_liability": _post(
            "/sapi/v1/margin/exchange-small-liability",
            "result",
            ("asset_names",),
            required=("asset_names",),
            csv=("asset_names",),
        ),
        "binance.get_margin_special_key": _get(
            "/sapi/v1/margin/apiKey",
            "special_key",
            ("api_key", "symbol"),
            required=("api_key",),
        ),
        "binance.list_margin_special_keys": _get(
            "/sapi/v1/margin/api-key-list", "special_keys", ("symbol",)
        ),
        "binance.create_margin_special_key": _post(
            "/sapi/v1/margin/apiKey",
            "special_key",
            ("api_name", "symbol", "ip", "public_key", "permission_mode"),
            required=("api_name", "public_key"),
            scrub=("secretKey",),  # HMAC secret Binance returns for a new key
            body=("public_key",),
        ),
        "binance.delete_margin_special_key": _Route(
            "DELETE",
            "/sapi/v1/margin/apiKey",
            "result",
            ("api_key", "api_name", "symbol"),
        ),
        "binance.update_margin_special_key_ip": _Route(
            "PUT",
            "/sapi/v1/margin/apiKey/ip",
            "result",
            ("api_key", "ip", "symbol"),
            required=("api_key", "ip"),
        ),
        "binance.exit_margin_special_key_mode": _post(
            "/sapi/v1/margin/exit-special-key-mode", "result"
        ),
    }
)

_ROUTES.update(
    {
        # Sub accounts
        "binance.list_sub_accounts": _get(
            "/sapi/v1/sub-account/list",
            "sub_accounts",
            ("email", "is_freeze", "page", "limit"),
        ),
        "binance.get_sub_account_status": _get(
            "/sapi/v1/sub-account/status", "status", ("email",)
        ),
        "binance.get_sub_account_transaction_stats": _get(
            "/sapi/v1/sub-account/transaction-statistics", "statistics", ("email",)
        ),
        "binance.get_sub_account_futures_positions": _get(
            "/sapi/v2/sub-account/futures/positionRisk",
            "positions",
            ("email", "futures_type"),
            required=("email", "futures_type"),
        ),
        "binance.create_virtual_sub_account": _post(
            "/sapi/v1/sub-account/virtualSubAccount",
            "sub_account",
            ("sub_account_string",),
            required=("sub_account_string",),
        ),
        "binance.enable_sub_account_futures": _post(
            "/sapi/v1/sub-account/futures/enable",
            "result",
            ("email",),
            required=("email",),
        ),
        "binance.enable_sub_account_options": _post(
            "/sapi/v1/sub-account/eoptions/enable",
            "result",
            ("email",),
            required=("email",),
        ),
        "binance.list_sub_account_api_keys": _get(
            "/sapi/v1/sub-account/subAccountApi",
            "api_keys",
            ("email", "sub_account_api_key", "page", "size"),
            required=("email",),
        ),
        "binance.get_sub_account_api_ip_restriction": _get(
            "/sapi/v1/sub-account/subAccountApi/ipRestriction",
            "restriction",
            ("email", "sub_account_api_key"),
            required=("email", "sub_account_api_key"),
        ),
        "binance.create_sub_account_api_key": _post(
            "/sapi/v2/sub-account/subAccountApi",
            "api_key",
            (
                "email",
                "api_name",
                "status",
                "can_trade",
                "can_margin_loan_repay",
                "can_futures_trade",
                "can_universal_transfer",
                "can_vanilla_options",
                "can_fix_api_trading",
                "can_fix_api_reading",
                "ip_address",
                "third_party_name",
                "public_key",
            ),
            required=("email", "api_name", "status", "public_key"),
            body=("public_key",),
            scrub=("secretKey",),  # HMAC secret Binance returns for a new key
        ),
        "binance.update_sub_account_api_permissions": _post(
            "/sapi/v1/sub-account/subAccountApiPermission",
            "api_key",
            (
                "email",
                "sub_account_api_key",
                "can_trade",
                "can_margin_loan_repay",
                "can_futures_trade",
                "can_universal_transfer",
                "can_vanilla_options",
                "can_fix_api_trading",
                "can_fix_api_reading",
            ),
            required=("email", "sub_account_api_key"),
        ),
        "binance.add_sub_account_api_ip_restriction": _post(
            "/sapi/v2/sub-account/subAccountApi/ipRestriction",
            "restriction",
            ("email", "sub_account_api_key", "status", "ip_address"),
            required=("email", "sub_account_api_key", "status"),
        ),
        "binance.delete_sub_account_api_ips": _Route(
            "DELETE",
            "/sapi/v1/sub-account/subAccountApi/ipRestriction/ipList",
            "restriction",
            ("email", "sub_account_api_key", "ip_address"),
            required=("email", "sub_account_api_key", "ip_address"),
        ),
        "binance.delete_sub_account_api_key": _Route(
            "DELETE",
            "/sapi/v1/sub-account/subAccountApi",
            "result",
            ("email", "sub_account_api_key"),
            required=("email", "sub_account_api_key"),
        ),
        "binance.get_sub_account_assets": _get(
            "/sapi/v4/sub-account/assets", "balances", ("email",), required=("email",)
        ),
        "binance.get_sub_account_spot_summary": _get(
            "/sapi/v1/sub-account/spotSummary", "summary", ("email", "page", "size")
        ),
        "binance.get_sub_account_futures_account": _get(
            "/sapi/v2/sub-account/futures/account",
            "account",
            ("email", "futures_type"),
            required=("email", "futures_type"),
        ),
        "binance.get_sub_account_futures_summary": _get(
            "/sapi/v2/sub-account/futures/accountSummary",
            "summary",
            ("futures_type", "page", "limit"),
            required=("futures_type",),
        ),
        "binance.get_sub_account_margin_account": _get(
            "/sapi/v1/sub-account/margin/account",
            "account",
            ("email",),
            required=("email",),
        ),
        "binance.get_sub_account_margin_summary": _get(
            "/sapi/v1/sub-account/margin/accountSummary", "summary"
        ),
        "binance.get_sub_account_deposit_address": _get(
            "/sapi/v1/capital/deposit/subAddress",
            "address",
            ("email", "coin", "network", "amount"),
            required=("email", "coin"),
        ),
        "binance.list_sub_account_deposits": _get(
            "/sapi/v1/capital/deposit/subHisrec",
            "deposits",
            (
                "email",
                "include_source",
                "coin",
                "status",
                "start_time",
                "end_time",
                "limit",
                "offset",
                "tx_id",
            ),
            required=("email",),
        ),
        "binance.list_sub_account_position_moves": _get(
            "/sapi/v1/sub-account/futures/move-position",
            "moves",
            ("symbol", "page", "rows", "product_type", "start_time", "end_time"),
            required=("symbol", "page", "rows"),
        ),
        "binance.list_sub_account_futures_transfers": _get(
            "/sapi/v1/sub-account/futures/internalTransfer",
            "transfers",
            ("email", "futures_type", "start_time", "end_time", "page", "limit"),
            required=("email", "futures_type"),
        ),
        "binance.list_sub_account_spot_transfers": _get(
            "/sapi/v1/sub-account/sub/transfer/history",
            "transfers",
            ("from_email", "to_email", "start_time", "end_time", "page", "limit"),
        ),
        "binance.list_sub_account_universal_transfers": _get(
            "/sapi/v1/sub-account/universalTransfer",
            "transfers",
            (
                "from_email",
                "to_email",
                "client_tran_id",
                "start_time",
                "end_time",
                "page",
                "limit",
            ),
        ),
        "binance.list_sub_account_transfer_history": _get(
            "/sapi/v1/sub-account/transfer/subUserHistory",
            "transfers",
            ("asset", "type", "start_time", "end_time", "limit", "return_fail_history"),
        ),
        "binance.transfer_sub_account_futures": _post(
            "/sapi/v1/sub-account/futures/transfer",
            "transfer",
            ("email", "asset", "amount", "type"),
            required=("email", "asset", "amount", "type"),
        ),
        "binance.transfer_sub_account_margin": _post(
            "/sapi/v1/sub-account/margin/transfer",
            "transfer",
            ("email", "asset", "amount", "type"),
            required=("email", "asset", "amount", "type"),
        ),
        "binance.transfer_sub_account_futures_internal": _post(
            "/sapi/v1/sub-account/futures/internalTransfer",
            "transfer",
            ("from_email", "to_email", "futures_type", "asset", "amount"),
            required=("from_email", "to_email", "futures_type", "asset", "amount"),
        ),
        "binance.move_sub_account_position": _post(
            "/sapi/v1/sub-account/futures/move-position",
            "result",
            ("from_user_email", "to_user_email", "product_type", "order_args"),
            required=("from_user_email", "to_user_email", "product_type", "order_args"),
            body=("order_args",),
            indexed=("order_args",),
        ),
        "binance.transfer_sub_to_master": _post(
            "/sapi/v1/sub-account/transfer/subToMaster",
            "transfer",
            ("asset", "amount"),
            required=("asset", "amount"),
        ),
        "binance.transfer_sub_to_sub": _post(
            "/sapi/v1/sub-account/transfer/subToSub",
            "transfer",
            ("to_email", "asset", "amount"),
            required=("to_email", "asset", "amount"),
        ),
        "binance.sub_account_universal_transfer": _post(
            "/sapi/v1/sub-account/universalTransfer",
            "transfer",
            (
                "from_email",
                "to_email",
                "from_account_type",
                "to_account_type",
                "client_tran_id",
                "symbol",
                "asset",
                "amount",
            ),
            required=("from_account_type", "to_account_type", "asset", "amount"),
            tokens=("client_tran_id",),
        ),
        "binance.list_managed_sub_accounts": _get(
            "/sapi/v1/managed-subaccount/info",
            "sub_accounts",
            ("email", "page", "limit"),
        ),
        "binance.get_managed_sub_account_assets": _get(
            "/sapi/v1/managed-subaccount/asset",
            "balances",
            ("email",),
            required=("email",),
        ),
        "binance.get_managed_sub_account_futures_assets": _get(
            "/sapi/v1/managed-subaccount/fetch-future-asset",
            "balances",
            ("email", "account_type"),
            required=("email",),
        ),
        "binance.get_managed_sub_account_margin_assets": _get(
            "/sapi/v1/managed-subaccount/marginAsset",
            "balances",
            ("email", "account_type"),
            required=("email",),
        ),
        "binance.get_managed_sub_account_snapshot": _get(
            "/sapi/v1/managed-subaccount/accountSnapshot",
            "snapshot",
            ("email", "type", "start_time", "end_time", "limit"),
            required=("email", "type"),
        ),
        "binance.get_managed_sub_account_deposit_address": _get(
            "/sapi/v1/managed-subaccount/deposit/address",
            "address",
            ("email", "coin", "network", "amount"),
            required=("email", "coin"),
        ),
        "binance.list_managed_sub_account_investor_transfers": _get(
            "/sapi/v1/managed-subaccount/queryTransLogForInvestor",
            "transfers",
            (
                "email",
                "start_time",
                "end_time",
                "page",
                "limit",
                "transfers",
                "transfer_function_account_type",
            ),
            required=("email", "start_time", "end_time", "page", "limit"),
        ),
        "binance.list_managed_sub_account_team_transfers": _get(
            "/sapi/v1/managed-subaccount/queryTransLogForTradeParent",
            "transfers",
            (
                "email",
                "start_time",
                "end_time",
                "page",
                "limit",
                "transfers",
                "transfer_function_account_type",
            ),
            required=("email", "start_time", "end_time", "page", "limit"),
        ),
        "binance.list_managed_sub_account_transfers": _get(
            "/sapi/v1/managed-subaccount/query-trans-log",
            "transfers",
            (
                "start_time",
                "end_time",
                "page",
                "limit",
                "transfers",
                "transfer_function_account_type",
            ),
            required=("start_time", "end_time", "page", "limit"),
        ),
        "binance.deposit_managed_sub_account": _post(
            "/sapi/v1/managed-subaccount/deposit",
            "transfer",
            ("to_email", "asset", "amount"),
            required=("to_email", "asset", "amount"),
        ),
        "binance.withdraw_managed_sub_account": _post(
            "/sapi/v1/managed-subaccount/withdraw",
            "transfer",
            ("from_email", "asset", "amount", "transfer_date"),
            required=("from_email", "asset", "amount"),
        ),
    }
)

_ROUTES.update(
    {
        # Algo orders
        "binance.list_spot_algo_open_orders": _get(
            "/sapi/v1/algo/spot/openOrders", "orders"
        ),
        "binance.list_spot_algo_orders": _get(
            "/sapi/v1/algo/spot/historicalOrders",
            "orders",
            ("symbol", "side", "start_time", "end_time", "page", "page_size"),
        ),
        "binance.list_spot_algo_sub_orders": _get(
            "/sapi/v1/algo/spot/subOrders",
            "sub_orders",
            ("algo_id", "page", "page_size"),
            required=("algo_id",),
        ),
        "binance.create_spot_twap_order": _post(
            "/sapi/v1/algo/spot/newOrderTwap",
            "order",
            ("symbol", "side", "quantity", "duration", "client_algo_id", "limit_price"),
            required=("symbol", "side", "quantity", "duration"),
            tokens=("client_algo_id",),
        ),
        "binance.create_spot_vp_order": _post(
            "/sapi/v1/algo/spot/newOrderVp",
            "order",
            (
                "symbol",
                "side",
                "quantity",
                "urgency",
                "client_algo_id",
                "vp_time_limit",
            ),
            required=("symbol", "side", "quantity", "urgency"),
            tokens=("client_algo_id",),
        ),
        "binance.cancel_spot_algo_order": _Route(
            "DELETE",
            "/sapi/v1/algo/spot/order",
            "result",
            ("algo_id", "client_algo_id"),
            one_of=("algo_id", "client_algo_id"),
        ),
        "binance.list_futures_algo_open_orders": _get(
            "/sapi/v1/algo/futures/openOrders", "orders"
        ),
        "binance.list_futures_algo_orders": _get(
            "/sapi/v1/algo/futures/historicalOrders",
            "orders",
            ("symbol", "side", "start_time", "end_time", "page", "page_size"),
        ),
        "binance.list_futures_algo_sub_orders": _get(
            "/sapi/v1/algo/futures/subOrders",
            "sub_orders",
            ("algo_id", "page", "page_size"),
            required=("algo_id",),
        ),
        "binance.create_futures_twap_order": _post(
            "/sapi/v1/algo/futures/newOrderTwap",
            "order",
            (
                "symbol",
                "side",
                "quantity",
                "duration",
                "position_side",
                "client_algo_id",
                "reduce_only",
                "limit_price",
            ),
            required=("symbol", "side", "quantity", "duration"),
            tokens=("client_algo_id",),
        ),
        "binance.create_futures_vp_order": _post(
            "/sapi/v1/algo/futures/newOrderVp",
            "order",
            (
                "symbol",
                "side",
                "quantity",
                "urgency",
                "position_side",
                "client_algo_id",
                "reduce_only",
                "limit_price",
            ),
            required=("symbol", "side", "quantity", "urgency"),
            tokens=("client_algo_id",),
        ),
        "binance.cancel_futures_algo_order": _Route(
            "DELETE",
            "/sapi/v1/algo/futures/order",
            "result",
            ("algo_id", "client_algo_id"),
            one_of=("algo_id", "client_algo_id"),
        ),
    }
)

_ROUTES.update(
    {
        # Staking
        "binance.get_eth_staking_account": _get(
            "/sapi/v2/eth-staking/account", "account"
        ),
        "binance.get_eth_staking_quota": _get(
            "/sapi/v1/eth-staking/eth/quota", "quota"
        ),
        "binance.list_eth_stakings": _get(
            "/sapi/v1/eth-staking/eth/history/stakingHistory",
            "records",
            ("purchase_id", "start_time", "end_time", "current", "size"),
            shape="rows",
        ),
        "binance.list_eth_redemptions": _get(
            "/sapi/v1/eth-staking/eth/history/redemptionHistory",
            "records",
            ("redeem_id", "start_time", "end_time", "current", "size"),
            shape="rows",
        ),
        "binance.list_wbeth_rate_history": _get(
            "/sapi/v1/eth-staking/eth/history/rateHistory",
            "records",
            ("start_time", "end_time", "current", "size"),
            shape="rows",
        ),
        "binance.list_wbeth_rewards": _get(
            "/sapi/v1/eth-staking/eth/history/wbethRewardsHistory",
            "records",
            ("start_time", "end_time", "current", "size"),
            shape="rows",
        ),
        "binance.list_wbeth_wraps": _get(
            "/sapi/v1/eth-staking/wbeth/history/wrapHistory",
            "records",
            ("start_time", "end_time", "current", "size"),
            shape="rows",
        ),
        "binance.list_wbeth_unwraps": _get(
            "/sapi/v1/eth-staking/wbeth/history/unwrapHistory",
            "records",
            ("start_time", "end_time", "current", "size"),
            shape="rows",
        ),
        "binance.stake_eth": _post(
            "/sapi/v2/eth-staking/eth/stake",
            "result",
            ("amount",),
            required=("amount",),
        ),
        "binance.redeem_eth": _post(
            "/sapi/v1/eth-staking/eth/redeem",
            "result",
            ("amount", "asset"),
            required=("amount",),
        ),
        "binance.wrap_beth": _post(
            "/sapi/v1/eth-staking/wbeth/wrap",
            "result",
            ("amount",),
            required=("amount",),
        ),
        "binance.get_sol_staking_account": _get(
            "/sapi/v1/sol-staking/account", "account"
        ),
        "binance.get_sol_staking_quota": _get(
            "/sapi/v1/sol-staking/sol/quota", "quota"
        ),
        "binance.list_sol_stakings": _get(
            "/sapi/v1/sol-staking/sol/history/stakingHistory",
            "records",
            ("purchase_id", "start_time", "end_time", "current", "size"),
            shape="rows",
        ),
        "binance.list_sol_redemptions": _get(
            "/sapi/v1/sol-staking/sol/history/redemptionHistory",
            "records",
            ("redeem_id", "start_time", "end_time", "current", "size"),
            shape="rows",
        ),
        "binance.list_bnsol_rate_history": _get(
            "/sapi/v1/sol-staking/sol/history/rateHistory",
            "records",
            ("start_time", "end_time", "current", "size"),
            shape="rows",
        ),
        "binance.list_bnsol_rewards": _get(
            "/sapi/v1/sol-staking/sol/history/bnsolRewardsHistory",
            "records",
            ("start_time", "end_time", "current", "size"),
            shape="rows",
        ),
        "binance.list_sol_boost_rewards": _get(
            "/sapi/v1/sol-staking/sol/history/boostRewardsHistory",
            "records",
            ("type", "start_time", "end_time", "current", "size"),
            required=("type",),
            shape="rows",
        ),
        "binance.list_sol_unclaimed_rewards": _get(
            "/sapi/v1/sol-staking/sol/history/unclaimedRewards", "rewards"
        ),
        "binance.stake_sol": _post(
            "/sapi/v1/sol-staking/sol/stake",
            "result",
            ("amount",),
            required=("amount",),
        ),
        "binance.redeem_sol": _post(
            "/sapi/v1/sol-staking/sol/redeem",
            "result",
            ("amount",),
            required=("amount",),
        ),
        "binance.claim_sol_boost_rewards": _post(
            "/sapi/v1/sol-staking/sol/claim", "result"
        ),
        "binance.get_onchain_yields_account": _get(
            "/sapi/v1/onchain-yields/account", "account"
        ),
        "binance.list_onchain_yields_products": _get(
            "/sapi/v1/onchain-yields/locked/list",
            "products",
            ("asset", "current", "size"),
            shape="rows",
        ),
        "binance.list_onchain_yields_positions": _get(
            "/sapi/v1/onchain-yields/locked/position",
            "positions",
            ("asset", "position_id", "project_id", "current", "size"),
            shape="rows",
        ),
        "binance.get_onchain_yields_quota": _get(
            "/sapi/v1/onchain-yields/locked/personalLeftQuota",
            "quota",
            ("project_id",),
            required=("project_id",),
        ),
        "binance.preview_onchain_yields_subscription": _get(
            "/sapi/v1/onchain-yields/locked/subscriptionPreview",
            "preview",
            ("project_id", "amount", "auto_subscribe"),
            required=("project_id", "amount"),
        ),
        "binance.list_onchain_yields_subscriptions": _get(
            "/sapi/v1/onchain-yields/locked/history/subscriptionRecord",
            "records",
            (
                "purchase_id",
                "client_id",
                "asset",
                "start_time",
                "end_time",
                "current",
                "size",
            ),
            shape="rows",
        ),
        "binance.list_onchain_yields_redemptions": _get(
            "/sapi/v1/onchain-yields/locked/history/redemptionRecord",
            "records",
            (
                "position_id",
                "redeem_id",
                "asset",
                "start_time",
                "end_time",
                "current",
                "size",
            ),
            shape="rows",
        ),
        "binance.list_onchain_yields_rewards": _get(
            "/sapi/v1/onchain-yields/locked/history/rewardsRecord",
            "records",
            ("position_id", "asset", "start_time", "end_time", "current", "size"),
            shape="rows",
        ),
        "binance.subscribe_onchain_yields": _post(
            "/sapi/v1/onchain-yields/locked/subscribe",
            "result",
            (
                "project_id",
                "amount",
                "auto_subscribe",
                "source_account",
                "redeem_to",
                "channel_id",
                "client_id",
            ),
            required=("project_id", "amount"),
        ),
        "binance.redeem_onchain_yields": _post(
            "/sapi/v1/onchain-yields/locked/redeem",
            "result",
            ("position_id", "channel_id"),
            required=("position_id",),
        ),
        "binance.set_onchain_yields_auto_subscribe": _post(
            "/sapi/v1/onchain-yields/locked/setAutoSubscribe",
            "result",
            ("position_id", "auto_subscribe"),
            required=("position_id", "auto_subscribe"),
        ),
        "binance.set_onchain_yields_redeem_option": _post(
            "/sapi/v1/onchain-yields/locked/setRedeemOption",
            "result",
            ("position_id", "redeem_to"),
            required=("position_id", "redeem_to"),
        ),
        "binance.list_soft_staking_products": _get(
            "/sapi/v1/soft-staking/list",
            "products",
            ("asset", "current", "size"),
            shape="rows",
        ),
        "binance.list_soft_staking_rewards": _get(
            "/sapi/v1/soft-staking/history/rewardsRecord",
            "records",
            ("asset", "start_time", "end_time", "current", "size"),
            shape="rows",
        ),
        "binance.set_soft_staking": _get(
            "/sapi/v1/soft-staking/set",
            "result",
            ("soft_staking",),
            required=("soft_staking",),
        ),
    }
)

_ROUTES.update(
    {
        # Flexible crypto loans
        "binance.list_flexible_loan_assets": _get(
            "/sapi/v2/loan/flexible/loanable/data", "assets", ("loan_coin",)
        ),
        "binance.list_flexible_loan_collateral_assets": _get(
            "/sapi/v2/loan/flexible/collateral/data", "assets", ("collateral_coin",)
        ),
        "binance.list_flexible_loan_orders": _get(
            "/sapi/v2/loan/flexible/ongoing/orders",
            "orders",
            ("loan_coin", "collateral_coin", "current", "limit"),
            shape="rows",
        ),
        "binance.list_flexible_loan_borrows": _get(
            "/sapi/v2/loan/flexible/borrow/history",
            "records",
            (
                "loan_coin",
                "collateral_coin",
                "start_time",
                "end_time",
                "current",
                "limit",
            ),
            shape="rows",
        ),
        "binance.list_flexible_loan_repayments": _get(
            "/sapi/v2/loan/flexible/repay/history",
            "records",
            (
                "loan_coin",
                "collateral_coin",
                "start_time",
                "end_time",
                "current",
                "limit",
            ),
            shape="rows",
        ),
        "binance.list_flexible_loan_ltv_adjustments": _get(
            "/sapi/v2/loan/flexible/ltv/adjustment/history",
            "records",
            (
                "loan_coin",
                "collateral_coin",
                "start_time",
                "end_time",
                "current",
                "limit",
            ),
            shape="rows",
        ),
        "binance.list_flexible_loan_liquidations": _get(
            "/sapi/v2/loan/flexible/liquidation/history",
            "records",
            (
                "loan_coin",
                "collateral_coin",
                "start_time",
                "end_time",
                "current",
                "limit",
            ),
            shape="rows",
        ),
        "binance.list_flexible_loan_interest_rates": _get(
            "/sapi/v2/loan/interestRateHistory",
            "records",
            ("coin", "start_time", "end_time", "current", "limit"),
            required=("coin",),
            shape="rows",
        ),
        "binance.get_flexible_loan_repay_rate": _get(
            "/sapi/v2/loan/flexible/repay/rate",
            "rate",
            ("loan_coin", "collateral_coin"),
            required=("loan_coin", "collateral_coin"),
        ),
        "binance.borrow_flexible_loan": _post(
            "/sapi/v2/loan/flexible/borrow",
            "loan",
            ("loan_coin", "collateral_coin", "loan_amount", "collateral_amount"),
            required=("loan_coin", "collateral_coin"),
            one_of=("loan_amount", "collateral_amount"),
        ),
        "binance.repay_flexible_loan": _post(
            "/sapi/v2/loan/flexible/repay",
            "repayment",
            (
                "loan_coin",
                "collateral_coin",
                "repay_amount",
                "collateral_return",
                "full_repayment",
                "repayment_type",
            ),
            required=("loan_coin", "collateral_coin", "repay_amount"),
        ),
        "binance.adjust_flexible_loan_ltv": _post(
            "/sapi/v2/loan/flexible/adjust/ltv",
            "adjustment",
            ("loan_coin", "collateral_coin", "adjustment_amount", "direction"),
            required=("loan_coin", "collateral_coin", "adjustment_amount", "direction"),
        ),
    }
)

_ROUTES.update(
    {
        # Dual Investment
        "binance.list_dual_investment_products": _get(
            "/sapi/v1/dci/product/list",
            "products",
            ("option_type", "exercised_coin", "invest_coin", "page_size", "page_index"),
            required=("option_type", "exercised_coin", "invest_coin"),
        ),
        "binance.get_dual_investment_accounts": _get(
            "/sapi/v1/dci/product/accounts", "accounts"
        ),
        "binance.list_dual_investment_positions": _get(
            "/sapi/v1/dci/product/positions",
            "positions",
            ("status", "page_size", "page_index"),
        ),
        "binance.subscribe_dual_investment": _post(
            "/sapi/v1/dci/product/subscribe",
            "position",
            ("id", "order_id", "deposit_amount", "auto_compound_plan"),
            required=("id", "order_id", "deposit_amount"),
        ),
    }
)

_ROUTES.update(
    {
        # Mining
        "binance.list_mining_algorithms": _public(
            "/sapi/v1/mining/pub/algoList", "algorithms", shape="data"
        ),
        "binance.list_mining_coins": _public(
            "/sapi/v1/mining/pub/coinList", "coins", shape="data"
        ),
        "binance.list_mining_accounts": _get(
            "/sapi/v1/mining/statistics/user/list",
            "accounts",
            ("algo", "user_name"),
            required=("algo", "user_name"),
            shape="data",
        ),
        "binance.get_mining_statistics": _get(
            "/sapi/v1/mining/statistics/user/status",
            "statistics",
            ("algo", "user_name"),
            required=("algo", "user_name"),
            shape="data",
        ),
        "binance.list_mining_workers": _get(
            "/sapi/v1/mining/worker/list",
            "workers",
            ("algo", "user_name", "page_index", "sort", "sort_column", "worker_status"),
            required=("algo", "user_name"),
            shape="data",
        ),
        "binance.get_mining_worker": _get(
            "/sapi/v1/mining/worker/detail",
            "worker",
            ("algo", "user_name", "worker_name"),
            required=("algo", "user_name", "worker_name"),
            shape="data",
        ),
        "binance.list_mining_earnings": _get(
            "/sapi/v1/mining/payment/list",
            "earnings",
            (
                "algo",
                "user_name",
                "coin",
                "start_date",
                "end_date",
                "page_index",
                "page_size",
            ),
            required=("algo", "user_name"),
            shape="data",
        ),
        "binance.list_mining_bonuses": _get(
            "/sapi/v1/mining/payment/other",
            "bonuses",
            (
                "algo",
                "user_name",
                "coin",
                "start_date",
                "end_date",
                "page_index",
                "page_size",
            ),
            required=("algo", "user_name"),
            shape="data",
        ),
        "binance.list_mining_account_earnings": _get(
            "/sapi/v1/mining/payment/uid",
            "earnings",
            ("algo", "start_date", "end_date", "page_index", "page_size"),
            required=("algo",),
            shape="data",
        ),
        "binance.list_hashrate_resales": _get(
            "/sapi/v1/mining/hash-transfer/config/details/list",
            "resales",
            ("page_index", "page_size"),
            shape="data",
        ),
        "binance.get_hashrate_resale_details": _get(
            "/sapi/v1/mining/hash-transfer/profit/details",
            "details",
            ("config_id", "page_index", "page_size"),
            required=("config_id",),
            shape="data",
        ),
        "binance.create_hashrate_resale": _post(
            "/sapi/v1/mining/hash-transfer/config",
            "config_id",
            (
                "user_name",
                "algo",
                "start_date",
                "end_date",
                "to_pool_user",
                "hash_rate",
            ),
            required=(
                "user_name",
                "algo",
                "end_date",
                "start_date",
                "to_pool_user",
                "hash_rate",
            ),
            shape="data",
        ),
        "binance.cancel_hashrate_resale": _post(
            "/sapi/v1/mining/hash-transfer/config/cancel",
            "result",
            ("config_id", "user_name"),
            required=("config_id", "user_name"),
            shape="data",
        ),
    }
)

_ROUTES.update(
    {
        # US equities
        "binance.get_equity_exchange_info": _public(
            "/sapi/v1/equity/market/exchangeInfo", "exchange_info", ("symbol",)
        ),
        "binance.get_equity_quote": _public(
            "/sapi/v1/equity/market/quote", "quote", ("symbol",), required=("symbol",)
        ),
        "binance.list_tokenized_assets": _public(
            "/sapi/v1/equity/market/tokenized-assets", "assets"
        ),
        "binance.list_equity_open_orders": _get(
            "/sapi/v1/equity/order/open-orders", "orders"
        ),
        "binance.get_equity_order": _get(
            "/sapi/v1/equity/order/detail",
            "order",
            ("order_id", "client_order_id"),
            one_of=("order_id", "client_order_id"),
        ),
        "binance.list_equity_orders": _get(
            "/sapi/v1/equity/order/history",
            "orders",
            (
                "start_time",
                "end_time",
                "symbol",
                "order_type",
                "side",
                "order_status",
                "current",
                "size",
            ),
            required=("start_time", "end_time"),
        ),
        "binance.list_equity_trades": _get(
            "/sapi/v1/equity/trade/history",
            "trades",
            ("start_time", "end_time", "symbol", "side", "order_id", "current", "size"),
            required=("start_time", "end_time"),
        ),
        "binance.list_tokenized_conversions": _get(
            "/sapi/v1/equity/tokenized/history",
            "records",
            ("start_time", "end_time", "last_id", "size"),
        ),
        "binance.get_tokenized_conversion_status": _get(
            "/sapi/v1/equity/tokenized/convert-status",
            "status",
            ("issuer_request_id", "convert_type"),
            required=("issuer_request_id", "convert_type"),
        ),
        "binance.sign_equity_disclaimer": _post(
            "/sapi/v1/equity/account/disclaimer", "result"
        ),
        "binance.create_equity_order": _post(
            "/sapi/v1/equity/order/place",
            "order",
            (
                "symbol",
                "side",
                "order_type",
                "quote_asset",
                "price",
                "quantity",
                "notional",
                "time_in_force",
                "trading_session",
                "wallet_type",
                "client_order_id",
                "tokenize",
            ),
            required=("symbol", "side", "order_type"),
            tokens=("client_order_id",),
        ),
        "binance.cancel_equity_order": _post(
            "/sapi/v1/equity/order/cancel",
            "order",
            ("order_id",),
            required=("order_id",),
        ),
        "binance.cancel_all_equity_orders": _post(
            "/sapi/v1/equity/order/cancel-all", "orders"
        ),
        "binance.mint_tokenized_stock": _post(
            "/sapi/v1/equity/tokenized/mint",
            "conversion",
            ("underlying_asset", "underlying_asset_amount", "client_order_id"),
            required=("underlying_asset", "underlying_asset_amount"),
            tokens=("client_order_id",),
        ),
        "binance.redeem_tokenized_stock": _post(
            "/sapi/v1/equity/tokenized/redeem",
            "conversion",
            ("tokenized_asset", "tokenized_asset_amount", "client_order_id"),
            required=("tokenized_asset", "tokenized_asset_amount"),
            tokens=("client_order_id",),
        ),
    }
)

_ROUTES.update(
    {
        # Fiat, C2C, Pay, rebates and gift cards
        "binance.list_c2c_trades": _get(
            "/sapi/v1/c2c/orderMatch/listUserOrderHistory",
            "trades",
            ("trade_type", "start_timestamp", "end_timestamp", "page", "rows"),
            shape="data",
        ),
        "binance.list_pay_transactions": _get(
            "/sapi/v1/pay/transactions",
            "transactions",
            ("start_time", "end_time", "limit"),
            shape="data",
        ),
        "binance.list_spot_rebates": _get(
            "/sapi/v1/rebate/taxQuery",
            "rebates",
            ("start_time", "end_time", "page"),
            shape="data",
        ),
        "binance.list_fiat_orders": _get(
            "/sapi/v1/fiat/orders",
            "orders",
            ("transaction_type", "begin_time", "end_time", "page", "rows"),
            required=("transaction_type",),
            shape="data",
        ),
        "binance.list_fiat_payments": _get(
            "/sapi/v1/fiat/payments",
            "payments",
            ("transaction_type", "begin_time", "end_time", "page", "rows"),
            required=("transaction_type",),
            shape="data",
        ),
        "binance.get_fiat_order": _get(
            "/sapi/v1/fiat/get-order-detail",
            "order",
            ("order_no",),
            required=("order_no",),
            shape="data",
        ),
        "binance.create_fiat_deposit": _post(
            "/sapi/v1/fiat/deposit",
            "deposit",
            ("currency", "api_payment_method", "amount"),
            required=("currency", "api_payment_method", "amount"),
            shape="data",
        ),
        "binance.create_fiat_withdrawal": _post(
            "/sapi/v2/fiat/withdraw",
            "withdrawal",
            ("currency", "api_payment_method", "amount", "account_info"),
            required=("currency", "api_payment_method", "amount", "account_info"),
            shape="data",
        ),
        "binance.get_gift_card_rsa_key": _get(
            "/sapi/v1/giftcard/cryptography/rsa-public-key", "public_key", shape="data"
        ),
        "binance.get_gift_card_token_limit": _get(
            "/sapi/v1/giftcard/buyCode/token-limit",
            "limits",
            ("base_token",),
            required=("base_token",),
            shape="data",
        ),
        "binance.verify_gift_card": _get(
            "/sapi/v1/giftcard/verify",
            "gift_card",
            ("reference_no",),
            required=("reference_no",),
            shape="data",
        ),
        "binance.create_gift_card": _post(
            "/sapi/v1/giftcard/createCode",
            "gift_card",
            ("token", "amount"),
            required=("token", "amount"),
            shape="data",
        ),
        "binance.create_dual_token_gift_card": _post(
            "/sapi/v1/giftcard/buyCode",
            "gift_card",
            ("base_token", "face_token", "base_token_amount"),
            required=("base_token", "face_token", "base_token_amount"),
            shape="data",
        ),
        "binance.redeem_gift_card": _post(
            "/sapi/v1/giftcard/redeemCode",
            "redemption",
            ("code", "external_uid"),
            required=("code",),
            shape="data",
        ),
    }
)

_ROUTES.update(
    {
        # Travel rule
        "binance.get_travel_rule_questionnaire_requirements": _get(
            "/sapi/v1/localentity/questionnaire-requirements", "requirements"
        ),
        "binance.list_travel_rule_countries": _get(
            "/sapi/v1/localentity/country/list", "countries"
        ),
        "binance.list_travel_rule_regions": _get(
            "/sapi/v1/localentity/region/list",
            "regions",
            ("country_code",),
            required=("country_code",),
        ),
        "binance.list_travel_rule_vasps": _get("/sapi/v1/localentity/vasp", "vasps"),
        "binance.list_address_verifications": _get(
            "/sapi/v1/addressVerify/list", "addresses"
        ),
        "binance.list_travel_rule_deposit_records": _get(
            "/sapi/v1/localentity/deposit/history",
            "deposits",
            (
                "tr_id",
                "tx_id",
                "tran_id",
                "network",
                "coin",
                "travel_rule_status",
                "pending_questionnaire",
                "start_time",
                "end_time",
                "offset",
                "limit",
            ),
        ),
        "binance.list_travel_rule_deposits": _get(
            "/sapi/v2/localentity/deposit/history",
            "deposits",
            (
                "deposit_id",
                "tx_id",
                "network",
                "coin",
                "retrieve_questionnaire",
                "start_time",
                "end_time",
                "offset",
                "limit",
            ),
        ),
        "binance.list_travel_rule_withdrawals": _get(
            "/sapi/v2/localentity/withdraw/history",
            "withdrawals",
            (
                "tr_id",
                "tx_id",
                "withdraw_order_id",
                "network",
                "coin",
                "travel_rule_status",
                "offset",
                "limit",
                "start_time",
                "end_time",
            ),
        ),
        "binance.submit_travel_rule_deposit_info": _Route(
            "PUT",
            "/sapi/v2/localentity/deposit/provide-info",
            "result",
            ("deposit_id", "questionnaire"),
            required=("deposit_id", "questionnaire"),
        ),
        "binance.withdraw_travel_rule": _post(
            "/sapi/v1/localentity/withdraw/apply",
            "withdrawal",
            (
                "coin",
                "address",
                "amount",
                "questionnaire",
                "withdraw_order_id",
                "network",
                "address_tag",
                "transaction_fee_flag",
                "name",
                "wallet_type",
            ),
            required=("coin", "address", "amount", "questionnaire"),
            tokens=("withdraw_order_id",),
        ),
    }
)
