"""Alpaca provider adapter — pure business logic, US equities + crypto trading.

Capability map (Alpaca Trading API v2 unless noted):
    account       -> /v2/account, /v2/account/{configurations,activities}
    portfolio     -> /v2/account/portfolio/history
    orders        -> /v2/orders (incl. mleg), /v2/orders/{id},
                     /v2/orders:by_client_order_id
    positions     -> /v2/positions, /v2/positions/{symbol}/{exercise,do-not-exercise}
    assets        -> /v2/assets, /v2/options/contracts
    watchlists    -> /v2/watchlists, /v2/watchlists/{id}, /v2/watchlists:by_name
    clock         -> /v2/clock, /v2/calendar, /v3/clock, /v3/calendar/{market}
    crypto funds  -> /v2/wallets, /v2/wallets/{transfers,whitelists,fees/estimate}
    locates       -> /v1/locates, /v1/locates/{id}, /v1/locates/quotes (live only)
    market data   -> data.alpaca.markets: /v2/stocks, /v1beta1/options,
                     /v1beta3/crypto/{loc}, /v1beta1/{news,screener,fixed_income},
                     /v1/corporate-actions (same keys, either environment)

Notes:
    - Auth: API-Key + Secret in headers ``APCA-API-KEY-ID`` / ``APCA-API-SECRET-KEY``.
    - Two environments: live (``api.alpaca.markets``) and paper
      (``paper-api.alpaca.markets``). Selected via params or credentials
      ``environment`` field; default ``paper`` for safety.
    - Order types: market, limit, stop, stop_limit, trailing_stop. Bracket
      orders supported via ``order_class`` + ``take_profit`` / ``stop_loss``.
"""

import re
import uuid
from functools import partial
from typing import Any
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

LIVE_BASE = "https://api.alpaca.markets"
PAPER_BASE = "https://paper-api.alpaca.markets"
DATA_BASE = "https://data.alpaca.markets"

_HIST = ("start", "end", "limit", "page_token", "sort")
_STOCK_HIST = (*_HIST, "asof", "feed", "currency")
_STOCK_LATEST = ("feed", "currency")
_OPT = "/v1beta1/options"
_CRYPTO = "/v1beta3/crypto/{loc}"
_PATH_DEFAULTS = {"loc": "us"}

_MARKET_DATA = {
    "alpaca.get_stock_bars": (
        "/v2/stocks/bars",
        ("symbols", "timeframe"),
        (*_STOCK_HIST, "adjustment"),
        ("bars", "next_page_token", "currency"),
    ),
    "alpaca.get_stock_quotes": (
        "/v2/stocks/quotes",
        ("symbols",),
        _STOCK_HIST,
        ("quotes", "next_page_token", "currency"),
    ),
    "alpaca.get_stock_trades": (
        "/v2/stocks/trades",
        ("symbols",),
        _STOCK_HIST,
        ("trades", "next_page_token", "currency"),
    ),
    "alpaca.get_stock_auctions": (
        "/v2/stocks/auctions",
        ("symbols",),
        _STOCK_HIST,
        ("auctions", "next_page_token", "currency"),
    ),
    "alpaca.get_latest_stock_bar": (
        "/v2/stocks/bars/latest",
        ("symbols",),
        _STOCK_LATEST,
        ("bars", "currency"),
    ),
    "alpaca.get_latest_stock_quote": (
        "/v2/stocks/quotes/latest",
        ("symbols",),
        _STOCK_LATEST,
        ("quotes", "currency"),
    ),
    "alpaca.get_latest_stock_trade": (
        "/v2/stocks/trades/latest",
        ("symbols",),
        _STOCK_LATEST,
        ("trades", "currency"),
    ),
    "alpaca.get_stock_snapshots": (
        "/v2/stocks/snapshots",
        ("symbols",),
        _STOCK_LATEST,
        "snapshots",
    ),
    "alpaca.get_stock_condition_codes": (
        "/v2/stocks/meta/conditions/{ticktype}",
        ("ticktype", "tape"),
        (),
        "conditions",
    ),
    "alpaca.get_stock_exchange_codes": (
        "/v2/stocks/meta/exchanges",
        (),
        (),
        "exchanges",
    ),
    "alpaca.get_option_bars": (
        f"{_OPT}/bars",
        ("symbols", "timeframe"),
        _HIST,
        ("bars", "next_page_token"),
    ),
    "alpaca.get_option_trades": (
        f"{_OPT}/trades",
        ("symbols",),
        _HIST,
        ("trades", "next_page_token"),
    ),
    "alpaca.get_latest_option_quote": (
        f"{_OPT}/quotes/latest",
        ("symbols",),
        ("feed",),
        ("quotes",),
    ),
    "alpaca.get_latest_option_trade": (
        f"{_OPT}/trades/latest",
        ("symbols",),
        ("feed",),
        ("trades",),
    ),
    "alpaca.get_option_snapshots": (
        f"{_OPT}/snapshots",
        ("symbols",),
        ("feed", "updated_since", "limit", "page_token"),
        ("snapshots", "next_page_token"),
    ),
    "alpaca.get_option_chain": (
        f"{_OPT}/snapshots/{{underlying_symbol}}",
        ("underlying_symbol",),
        (
            "feed",
            "type",
            "strike_price_gte",
            "strike_price_lte",
            "expiration_date",
            "expiration_date_gte",
            "expiration_date_lte",
            "root_symbol",
            "updated_since",
            "limit",
            "page_token",
        ),
        ("snapshots", "next_page_token"),
    ),
    "alpaca.get_option_condition_codes": (
        f"{_OPT}/meta/conditions/{{ticktype}}",
        ("ticktype",),
        (),
        "conditions",
    ),
    "alpaca.get_option_exchange_codes": (
        f"{_OPT}/meta/exchanges",
        (),
        (),
        "exchanges",
    ),
    "alpaca.get_crypto_bars": (
        f"{_CRYPTO}/bars",
        ("symbols", "timeframe"),
        _HIST,
        ("bars", "next_page_token"),
    ),
    "alpaca.get_crypto_quotes": (
        f"{_CRYPTO}/quotes",
        ("symbols",),
        _HIST,
        ("quotes", "next_page_token"),
    ),
    "alpaca.get_crypto_trades": (
        f"{_CRYPTO}/trades",
        ("symbols",),
        _HIST,
        ("trades", "next_page_token"),
    ),
    "alpaca.get_latest_crypto_bar": (
        f"{_CRYPTO}/latest/bars",
        ("symbols",),
        (),
        ("bars",),
    ),
    "alpaca.get_latest_crypto_quote": (
        f"{_CRYPTO}/latest/quotes",
        ("symbols",),
        (),
        ("quotes",),
    ),
    "alpaca.get_latest_crypto_trade": (
        f"{_CRYPTO}/latest/trades",
        ("symbols",),
        (),
        ("trades",),
    ),
    "alpaca.get_latest_crypto_orderbook": (
        f"{_CRYPTO}/latest/orderbooks",
        ("symbols",),
        (),
        ("orderbooks",),
    ),
    "alpaca.get_crypto_snapshots": (
        f"{_CRYPTO}/snapshots",
        ("symbols",),
        (),
        ("snapshots",),
    ),
    "alpaca.get_latest_fixed_income_prices": (
        "/v1beta1/fixed_income/latest/prices",
        ("isins",),
        (),
        ("prices",),
    ),
    "alpaca.get_latest_fixed_income_quotes": (
        "/v1beta1/fixed_income/latest/quotes",
        ("isins",),
        ("trade_size",),
        ("quotes",),
    ),
    "alpaca.get_most_active_stocks": (
        "/v1beta1/screener/stocks/most-actives",
        (),
        ("by", "top"),
        ("most_actives", "last_updated"),
    ),
    "alpaca.get_top_movers": (
        "/v1beta1/screener/{market_type}/movers",
        ("market_type",),
        ("top",),
        ("gainers", "losers", "market_type", "last_updated"),
    ),
    "alpaca.get_news": (
        "/v1beta1/news",
        (),
        (
            "symbols",
            "start",
            "end",
            "sort",
            "limit",
            "include_content",
            "exclude_contentless",
            "page_token",
        ),
        ("news", "next_page_token"),
    ),
    "alpaca.list_corporate_actions": (
        "/v1/corporate-actions",
        (),
        (
            "symbols",
            "cusips",
            "types",
            "ids",
            "region",
            "start",
            "end",
            "data_quality",
            "limit",
            "page_token",
            "sort",
        ),
        ("corporate_actions", "next_page_token"),
    ),
}


class AlpacaAdapter:
    def __init__(self):
        self._http_factory = lambda base_url, session=None, **kw: HTTPClient(
            base_url=base_url, session=session, **kw
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "alpaca.get_account", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "alpaca.get_account": self._get_account,
            "alpaca.list_positions": self._list_positions,
            "alpaca.get_position": self._get_position,
            "alpaca.list_orders": self._list_orders,
            "alpaca.get_order": self._get_order,
            "alpaca.place_order": self._place_order,
            "alpaca.cancel_order": self._cancel_order,
            "alpaca.cancel_all_orders": self._cancel_all_orders,
            "alpaca.get_clock": self._get_clock,
            "alpaca.get_calendar": self._get_calendar,
            "alpaca.get_account_configurations": self._get_account_configurations,
            "alpaca.update_account_configurations": (
                self._update_account_configurations
            ),
            "alpaca.get_account_activities": self._get_account_activities,
            "alpaca.get_portfolio_history": self._get_portfolio_history,
            "alpaca.get_order_by_client_order_id": (self._get_order_by_client_order_id),
            "alpaca.replace_order": self._replace_order,
            "alpaca.place_multi_leg_order": self._place_multi_leg_order,
            "alpaca.close_position": self._close_position,
            "alpaca.close_all_positions": self._close_all_positions,
            "alpaca.exercise_option": self._exercise_option,
            "alpaca.do_not_exercise_option": self._do_not_exercise_option,
            "alpaca.list_assets": self._list_assets,
            "alpaca.get_asset": self._get_asset,
            "alpaca.list_option_contracts": self._list_option_contracts,
            "alpaca.get_option_contract": self._get_option_contract,
            "alpaca.list_watchlists": self._list_watchlists,
            "alpaca.get_watchlist": self._get_watchlist,
            "alpaca.create_watchlist": self._create_watchlist,
            "alpaca.update_watchlist": self._update_watchlist,
            "alpaca.add_watchlist_symbol": self._add_watchlist_symbol,
            "alpaca.remove_watchlist_symbol": self._remove_watchlist_symbol,
            "alpaca.delete_watchlist": self._delete_watchlist,
            "alpaca.get_market_clock": self._get_market_clock,
            "alpaca.get_market_calendar": self._get_market_calendar,
            "alpaca.list_crypto_wallets": self._list_crypto_wallets,
            "alpaca.get_or_create_crypto_wallet": self._get_or_create_crypto_wallet,
            "alpaca.list_crypto_transfers": self._list_crypto_transfers,
            "alpaca.get_crypto_transfer": self._get_crypto_transfer,
            "alpaca.list_whitelisted_addresses": self._list_whitelisted_addresses,
            "alpaca.create_whitelisted_address": self._create_whitelisted_address,
            "alpaca.delete_whitelisted_address": self._delete_whitelisted_address,
            "alpaca.update_whitelisted_address_travel_rule": (
                self._update_whitelisted_address_travel_rule
            ),
            "alpaca.estimate_crypto_transfer_fee": self._estimate_crypto_transfer_fee,
            "alpaca.search_vasps": self._search_vasps,
            "alpaca.list_locates": self._list_locates,
            "alpaca.create_locate": self._create_locate,
            "alpaca.get_locate": self._get_locate,
            "alpaca.get_locate_quotes": self._get_locate_quotes,
            **{
                cap: partial(self._market_data, spec)
                for cap, spec in _MARKET_DATA.items()
            },
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(
        self, params: dict, credentials: dict, retry: bool = True
    ) -> tuple[HTTPClient, dict]:
        headers = _auth_headers(credentials)
        env = (
            params.get("environment") or credentials.get("environment") or "paper"
        ).lower()
        base = LIVE_BASE if env == "live" else PAPER_BASE
        # Position closes and exercises have no dedup token, so a replay repeats them.
        client = (
            self._http_factory(base)
            if retry
            else self._http_factory(base, max_retries=0)
        )
        return client, headers

    def _data_http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        return self._http_factory(DATA_BASE), _auth_headers(credentials)

    def _market_data(self, spec: tuple, params: dict, credentials: dict) -> dict:
        path, required, optional, result = spec
        for name in required:
            _required(params, name)
        path_names = re.findall(r"{(\w+)}", path)
        url = path.format(
            **{n: _seg(params.get(n) or _PATH_DEFAULTS[n]) for n in path_names}
        )
        names = [n for n in (*required, *optional) if n not in path_names]
        http, h = self._data_http(credentials)
        r = http.get_json(url, params=_query(params, names), headers=h)
        if isinstance(result, str):
            return {result: r}
        return {k: r.get(k) for k in result}

    # -- Account / positions --------------------------------------------------

    def _get_account(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        a = http.get_json("/v2/account", headers=h)
        return {
            "id": a.get("id"),
            "account_number": a.get("account_number"),
            "status": a.get("status"),
            "currency": a.get("currency"),
            "cash": a.get("cash"),
            "portfolio_value": a.get("portfolio_value"),
            "buying_power": a.get("buying_power"),
            "equity": a.get("equity"),
            "long_market_value": a.get("long_market_value"),
            "short_market_value": a.get("short_market_value"),
            "pattern_day_trader": a.get("pattern_day_trader"),
            "trading_blocked": a.get("trading_blocked"),
            "transfers_blocked": a.get("transfers_blocked"),
            "account_blocked": a.get("account_blocked"),
            "shorting_enabled": a.get("shorting_enabled"),
            "multiplier": a.get("multiplier"),
        }

    def _list_positions(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        positions = http.get_json("/v2/positions", headers=h)
        return {"positions": [_strip_position(p) for p in positions]}

    def _get_position(self, params: dict, credentials: dict) -> dict:
        symbol = _required(params, "symbol")
        http, h = self._http(params, credentials)
        p = http.get_json(f"/v2/positions/{_seg(symbol)}", headers=h)
        return {"position": _strip_position(p)}

    # -- Orders ---------------------------------------------------------------

    def _list_orders(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        query: dict[str, str] = {
            "status": params.get("status", "open"),  # open | closed | all
            "limit": str(_clamp(params.get("limit", 50), 1, 500)),
            "direction": params.get("direction", "desc"),
        }
        if params.get("after"):
            query["after"] = params["after"]
        if params.get("until"):
            query["until"] = params["until"]
        if params.get("nested"):
            query["nested"] = "true"
        if params.get("symbols"):
            query["symbols"] = ",".join(params["symbols"])
        query.update(
            _query(params, ("side", "asset_class", "before_order_id", "after_order_id"))
        )
        orders = http.get_json("/v2/orders", params=query, headers=h)
        return {"orders": [_strip_order(o) for o in orders]}

    def _get_order(self, params: dict, credentials: dict) -> dict:
        order_id = _required(params, "order_id")
        http, h = self._http(params, credentials)
        query = {"nested": "true"} if params.get("nested") else None
        o = http.get_json(f"/v2/orders/{_seg(order_id)}", params=query, headers=h)
        return {"order": _strip_order(o)}

    def _place_order(self, params: dict, credentials: dict) -> dict:
        symbol = _required(params, "symbol").upper()
        side = _required(params, "side")  # buy | sell
        if side not in ("buy", "sell"):
            raise ExecutionError(BAD_REQUEST, "side must be 'buy' or 'sell'")
        order_type = params.get("type", "market")
        time_in_force = params.get("time_in_force", "day")

        body: dict = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "time_in_force": time_in_force,
        }
        # Quantity OR notional; mutually exclusive.
        if "qty" in params:
            body["qty"] = str(params["qty"])
        if "notional" in params:
            body["notional"] = str(params["notional"])
        if "qty" not in params and "notional" not in params:
            raise ExecutionError(BAD_REQUEST, "place_order requires qty or notional")

        for src, dst in (
            ("limit_price", "limit_price"),
            ("stop_price", "stop_price"),
            ("trail_price", "trail_price"),
            ("trail_percent", "trail_percent"),
            ("client_order_id", "client_order_id"),
            ("extended_hours", "extended_hours"),
            ("order_class", "order_class"),
            ("take_profit", "take_profit"),
            ("stop_loss", "stop_loss"),
            ("position_intent", "position_intent"),
            ("advanced_instructions", "advanced_instructions"),
        ):
            if src in params:
                body[dst] = (
                    str(params[src])
                    if src
                    in ("limit_price", "stop_price", "trail_price", "trail_percent")
                    else params[src]
                )

        http, h = self._http(params, credentials)
        resp = http.post(
            "/v2/orders",
            json=body,
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"order": _strip_order(resp)}

    def _cancel_order(self, params: dict, credentials: dict) -> dict:
        order_id = _required(params, "order_id")
        http, h = self._http(params, credentials)
        http.delete(f"/v2/orders/{_seg(order_id)}", headers=h)
        return {"cancelled": True, "order_id": order_id}

    def _cancel_all_orders(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        # Returns 207 with per-order results.
        resp = http.delete("/v2/orders", headers=h)
        try:
            results = resp.json() if resp.content else []
        except Exception:
            results = []
        return {
            "results": [
                {"id": r.get("id"), "status_code": r.get("status")} for r in results
            ]
        }

    # -- Clock / calendar -----------------------------------------------------

    def _get_clock(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        c = http.get_json("/v2/clock", headers=h)
        return {
            "timestamp": c.get("timestamp"),
            "is_open": c.get("is_open"),
            "next_open": c.get("next_open"),
            "next_close": c.get("next_close"),
        }

    def _get_calendar(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        query: dict[str, str] = {}
        if params.get("start"):
            query["start"] = params["start"]
        if params.get("end"):
            query["end"] = params["end"]
        query.update(_query(params, ("date_type",)))
        days = http.get_json("/v2/calendar", params=query, headers=h)
        return {
            "days": [
                {
                    "date": d.get("date"),
                    "open": d.get("open"),
                    "close": d.get("close"),
                    "session_open": d.get("session_open"),
                    "session_close": d.get("session_close"),
                }
                for d in days
            ]
        }

    # -- Account configuration / activity / history ---------------------------

    def _get_account_configurations(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        return {
            "configurations": http.get_json("/v2/account/configurations", headers=h)
        }

    def _update_account_configurations(self, params: dict, credentials: dict) -> dict:
        _confirmed(params, "update_account_configurations")
        body = {k: params[k] for k in _ACCOUNT_CONFIG_FIELDS if k in params}
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_account_configurations needs at least one field"
            )
        http, h = self._http(params, credentials)
        resp = http.patch(
            "/v2/account/configurations",
            json=body,
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"configurations": resp}

    def _get_account_activities(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        path = "/v2/account/activities"
        filters: tuple = ("activity_types", "category")
        if params.get("activity_type"):
            if params.get("category"):
                raise ExecutionError(
                    BAD_REQUEST, "category cannot be combined with activity_type"
                )
            path = f"{path}/{_seg(params['activity_type'])}"
            filters = ()
        query = _query(
            params,
            (
                *filters,
                "order_id",
                "date",
                "until",
                "after",
                "direction",
                "page_size",
                "page_token",
            ),
        )
        activities = http.get_json(path, params=query, headers=h) or []
        page_size = int(params.get("page_size") or 100)
        next_token = (
            activities[-1].get("id")
            if activities and len(activities) >= page_size
            else None
        )
        return {"activities": activities, "next_page_token": next_token}

    def _get_portfolio_history(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        query = _query(
            params,
            (
                "period",
                "timeframe",
                "intraday_reporting",
                "start",
                "end",
                "pnl_reset",
                "extended_hours",
                "cashflow_types",
            ),
        )
        r = http.get_json("/v2/account/portfolio/history", params=query, headers=h)
        return {
            k: r.get(k)
            for k in (
                "timestamp",
                "equity",
                "profit_loss",
                "profit_loss_pct",
                "base_value",
                "base_value_asof",
                "timeframe",
                "cashflow",
            )
        }

    # -- Order lookup / replace -----------------------------------------------

    def _get_order_by_client_order_id(self, params: dict, credentials: dict) -> dict:
        client_order_id = _required(params, "client_order_id")
        http, h = self._http(params, credentials)
        o = http.get_json(
            "/v2/orders:by_client_order_id",
            params={"client_order_id": client_order_id},
            headers=h,
        )
        return {"order": _strip_order(o)}

    def _replace_order(self, params: dict, credentials: dict) -> dict:
        order_id = _required(params, "order_id")
        body: dict = {}
        for name in ("qty", "notional", "limit_price", "stop_price", "trail"):
            if params.get(name) not in (None, ""):
                body[name] = str(params[name])
        for name in ("time_in_force", "advanced_instructions"):
            if params.get(name) not in (None, ""):
                body[name] = params[name]
        if not body:
            raise ExecutionError(BAD_REQUEST, "replace_order needs a field to change")
        if "qty" in body and "notional" in body:
            raise ExecutionError(BAD_REQUEST, "qty and notional are mutually exclusive")
        body["client_order_id"] = _dedup_token(params, "client_order_id", 128)
        http, h = self._http(params, credentials)
        resp = http.patch(
            f"/v2/orders/{_seg(order_id)}",
            json=body,
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"order": _strip_order(resp)}

    def _place_multi_leg_order(self, params: dict, credentials: dict) -> dict:
        legs = _required(params, "legs")
        if not isinstance(legs, list) or not 2 <= len(legs) <= 4:
            raise ExecutionError(BAD_REQUEST, "legs must be a list of 2 to 4 legs")
        body: dict = {
            "order_class": "mleg",
            "qty": str(_required(params, "qty")),
            "type": params.get("type", "limit"),
            "time_in_force": params.get("time_in_force", "day"),
            "legs": [_mleg_leg(leg) for leg in legs],
            "client_order_id": _dedup_token(params, "client_order_id", 128),
        }
        if params.get("limit_price") not in (None, ""):
            body["limit_price"] = str(params["limit_price"])
        if body["type"] == "limit" and "limit_price" not in body:
            raise ExecutionError(BAD_REQUEST, "limit orders need limit_price")
        http, h = self._http(params, credentials)
        resp = http.post(
            "/v2/orders",
            json=body,
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"order": _strip_order(resp)}

    # -- Position close / options exercise ------------------------------------

    def _close_position(self, params: dict, credentials: dict) -> dict:
        symbol = _required(params, "symbol")
        query = _query(params, ("qty", "percentage"))
        if len(query) > 1:
            raise ExecutionError(
                BAD_REQUEST, "qty and percentage are mutually exclusive"
            )
        http, h = self._http(params, credentials, retry=False)
        resp = http.delete(
            f"/v2/positions/{_seg(symbol)}", params=query, headers=h
        ).json()
        return {"order": _strip_order(resp)}

    def _close_all_positions(self, params: dict, credentials: dict) -> dict:
        _confirmed(params, "close_all_positions")
        http, h = self._http(params, credentials, retry=False)
        query = {"cancel_orders": "true" if params.get("cancel_orders") else "false"}
        resp = http.delete("/v2/positions", params=query, headers=h)
        results = resp.json() if resp.content else []
        return {
            "results": [
                {
                    "symbol": r.get("symbol"),
                    "status_code": r.get("status"),
                    "order": _strip_order(r["body"])
                    if isinstance(r.get("body"), dict) and r["body"].get("id")
                    else None,
                    "error": r.get("body")
                    if isinstance(r.get("body"), dict) and not r["body"].get("id")
                    else None,
                }
                for r in results or []
            ]
        }

    def _exercise_option(self, params: dict, credentials: dict) -> dict:
        contract = _required(params, "symbol_or_contract_id")
        http, h = self._http(params, credentials, retry=False)
        http.post(f"/v2/positions/{_seg(contract)}/exercise", headers=h)
        return {"exercised": True, "symbol_or_contract_id": contract}

    def _do_not_exercise_option(self, params: dict, credentials: dict) -> dict:
        contract = _required(params, "symbol_or_contract_id")
        http, h = self._http(params, credentials)
        http.post(f"/v2/positions/{_seg(contract)}/do-not-exercise", headers=h)
        return {"do_not_exercise": True, "symbol_or_contract_id": contract}

    # -- Assets / option contracts --------------------------------------------

    def _list_assets(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        query = _query(params, ("status", "asset_class", "exchange", "attributes"))
        assets = http.get_json("/v2/assets", params=query, headers=h) or []
        return {"assets": [_strip_asset(a) for a in assets]}

    def _get_asset(self, params: dict, credentials: dict) -> dict:
        asset = _required(params, "symbol_or_asset_id")
        http, h = self._http(params, credentials)
        a = http.get_json(f"/v2/assets/{_seg(asset)}", headers=h)
        return {"asset": _strip_asset(a)}

    def _list_option_contracts(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        query = _query(
            params,
            (
                "underlying_symbols",
                "show_deliverables",
                "status",
                "expiration_date",
                "expiration_date_gte",
                "expiration_date_lte",
                "root_symbol",
                "type",
                "style",
                "strike_price_gte",
                "strike_price_lte",
                "ppind",
                "limit",
                "page_token",
            ),
        )
        r = http.get_json("/v2/options/contracts", params=query, headers=h)
        return {
            "option_contracts": r.get("option_contracts") or [],
            "next_page_token": r.get("next_page_token"),
        }

    def _get_option_contract(self, params: dict, credentials: dict) -> dict:
        contract = _required(params, "symbol_or_id")
        http, h = self._http(params, credentials)
        return {
            "option_contract": http.get_json(
                f"/v2/options/contracts/{_seg(contract)}", headers=h
            )
        }

    # -- Watchlists -----------------------------------------------------------

    def _list_watchlists(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        lists = http.get_json("/v2/watchlists", headers=h) or []
        return {"watchlists": [_strip_watchlist(w) for w in lists]}

    def _get_watchlist(self, params: dict, credentials: dict) -> dict:
        path, query = _watchlist_target(params)
        http, h = self._http(params, credentials)
        w = http.get_json(path, params=query, headers=h)
        return {"watchlist": _strip_watchlist(w)}

    def _create_watchlist(self, params: dict, credentials: dict) -> dict:
        body: dict = {"name": _required(params, "name")}
        if params.get("symbols"):
            body["symbols"] = list(params["symbols"])
        http, h = self._http(params, credentials)
        w = http.post(
            "/v2/watchlists",
            json=body,
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"watchlist": _strip_watchlist(w)}

    def _update_watchlist(self, params: dict, credentials: dict) -> dict:
        path, query = _watchlist_target(params)
        body: dict = {}
        if params.get("name"):
            body["name"] = params["name"]
        if "symbols" in params:
            body["symbols"] = list(params["symbols"] or [])
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_watchlist needs name or symbols")
        http, h = self._http(params, credentials)
        w = http.put(
            path,
            params=query,
            json=body,
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"watchlist": _strip_watchlist(w)}

    def _add_watchlist_symbol(self, params: dict, credentials: dict) -> dict:
        path, query = _watchlist_target(params)
        symbol = _required(params, "symbol")
        http, h = self._http(params, credentials)
        w = http.post(
            path,
            params=query,
            json={"symbol": symbol},
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"watchlist": _strip_watchlist(w)}

    def _remove_watchlist_symbol(self, params: dict, credentials: dict) -> dict:
        watchlist_id = _required(params, "watchlist_id")
        symbol = _required(params, "symbol")
        http, h = self._http(params, credentials)
        resp = http.delete(
            f"/v2/watchlists/{_seg(watchlist_id)}/{_seg(symbol)}", headers=h
        )
        w = resp.json() if resp.content else {"id": watchlist_id}
        return {"watchlist": _strip_watchlist(w)}

    def _delete_watchlist(self, params: dict, credentials: dict) -> dict:
        path, query = _watchlist_target(params)
        http, h = self._http(params, credentials)
        http.delete(path, params=query, headers=h)
        return {
            "deleted": True,
            "watchlist_id": params.get("watchlist_id"),
            "watchlist_name": params.get("watchlist_name"),
        }

    # -- Multi-market clock / calendar ----------------------------------------

    def _get_market_clock(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        r = http.get_json(
            "/v3/clock", params=_query(params, ("markets", "time")), headers=h
        )
        return {"clocks": r.get("clocks") or []}

    def _get_market_calendar(self, params: dict, credentials: dict) -> dict:
        market = _required(params, "market")
        http, h = self._http(params, credentials)
        r = http.get_json(
            f"/v3/calendar/{_seg(market)}",
            params=_query(params, ("start", "end", "timezone")),
            headers=h,
        )
        return {"market": r.get("market"), "calendar": r.get("calendar") or []}

    # -- Crypto funding -------------------------------------------------------

    def _list_crypto_wallets(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        return {"wallets": _as_list(http.get_json("/v2/wallets", headers=h))}

    def _get_or_create_crypto_wallet(self, params: dict, credentials: dict) -> dict:
        _required(params, "asset")
        http, h = self._http(params, credentials)
        r = http.get_json(
            "/v2/wallets", params=_query(params, ("asset", "chain")), headers=h
        )
        wallets = _as_list(r)
        return {"wallet": wallets[0] if wallets else None}

    def _list_crypto_transfers(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        return {
            "transfers": _as_list(http.get_json("/v2/wallets/transfers", headers=h))
        }

    def _get_crypto_transfer(self, params: dict, credentials: dict) -> dict:
        transfer_id = _required(params, "transfer_id")
        http, h = self._http(params, credentials)
        return {
            "transfer": http.get_json(
                f"/v2/wallets/transfers/{_seg(transfer_id)}", headers=h
            )
        }

    def _list_whitelisted_addresses(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        return {
            "addresses": _as_list(http.get_json("/v2/wallets/whitelists", headers=h))
        }

    def _create_whitelisted_address(self, params: dict, credentials: dict) -> dict:
        body = {
            "address": _required(params, "address"),
            "asset": _required(params, "asset"),
        }
        for name in ("chain", "travel_rule_info"):
            if params.get(name):
                body[name] = params[name]
        http, h = self._http(params, credentials)
        resp = http.post(
            "/v2/wallets/whitelists",
            json=body,
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"address": resp}

    def _delete_whitelisted_address(self, params: dict, credentials: dict) -> dict:
        address_id = _required(params, "whitelisted_address_id")
        http, h = self._http(params, credentials)
        http.delete(f"/v2/wallets/whitelists/{_seg(address_id)}", headers=h)
        return {"deleted": True, "whitelisted_address_id": address_id}

    def _update_whitelisted_address_travel_rule(
        self, params: dict, credentials: dict
    ) -> dict:
        address_id = _required(params, "whitelisted_address_id")
        info = _required(params, "travel_rule_info")
        http, h = self._http(params, credentials)
        resp = http.patch(
            f"/v2/wallets/whitelists/{_seg(address_id)}/travel-rule-info",
            json={"travel_rule_info": info},
            headers={**h, "Content-Type": "application/json"},
        )
        return {"address": resp.json() if resp.content else {"id": address_id}}

    def _estimate_crypto_transfer_fee(self, params: dict, credentials: dict) -> dict:
        query = {
            name: str(_required(params, name))
            for name in ("asset", "from_address", "to_address", "amount")
        }
        http, h = self._http(params, credentials)
        r = http.get_json("/v2/wallets/fees/estimate", params=query, headers=h)
        return {"fee": r.get("fee"), "network_fee": r.get("network_fee")}

    def _search_vasps(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        query = _query(params, ("q", "fields", "page", "per_page", "order"))
        for src, dst in (
            ("email_domain", "emailDomain"),
            ("chainalysis_name", "chainalysisName"),
            ("include_subsidiary_vasps", "includeSubsidiaryVASPs"),
        ):
            if src in (value := _query(params, (src,))):
                query[dst] = value[src]
        r = http.get_json("/v2/wallets/travel-rule/vasps", params=query, headers=h)
        return {
            "vasps": r.get("vasps") or [],
            "page": r.get("page"),
            "pages": r.get("pages"),
            "total": r.get("total"),
        }

    # -- Short-sale locates ---------------------------------------------------

    def _list_locates(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(params, credentials)
        query = _query(
            params, ("status", "symbol", "start", "end", "limit", "page_token")
        )
        r = http.get_json("/v1/locates", params=query, headers=h)
        return {
            "locates": r.get("locates") or [],
            "next_page_token": r.get("next_page_token"),
        }

    def _create_locate(self, params: dict, credentials: dict) -> dict:
        qty = _required(params, "qty")
        if isinstance(qty, str) and qty.isdigit():
            qty = int(qty)
        if not isinstance(qty, int) or isinstance(qty, bool) or qty < 100:
            raise ExecutionError(
                BAD_REQUEST, "qty must be a whole number of at least 100"
            )
        body: dict = {"symbol": str(_required(params, "symbol")).upper(), "qty": qty}
        if "all_or_none" in params:
            if not isinstance(params["all_or_none"], bool):
                raise ExecutionError(BAD_REQUEST, "all_or_none must be true or false")
            body["all_or_none"] = params["all_or_none"]
        if params.get("limit_price") not in (None, ""):
            body["limit_price"] = str(params["limit_price"])
        key = _dedup_token(params, "idempotency_key", 255)
        http, h = self._http(params, credentials)
        resp = http.post(
            "/v1/locates",
            json=body,
            headers={**h, "Content-Type": "application/json", "Idempotency-Key": key},
        ).json()
        return {"locate": resp, "idempotency_key": key}

    def _get_locate(self, params: dict, credentials: dict) -> dict:
        locate_id = _required(params, "locate_id")
        http, h = self._http(params, credentials)
        return {"locate": http.get_json(f"/v1/locates/{_seg(locate_id)}", headers=h)}

    def _get_locate_quotes(self, params: dict, credentials: dict) -> dict:
        _required(params, "symbols")
        http, h = self._http(params, credentials)
        r = http.get_json(
            "/v1/locates/quotes", params=_query(params, ("symbols",)), headers=h
        )
        return {"quotes": r.get("quotes") or [], "errors": r.get("errors") or []}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _strip_position(p: dict) -> dict:
    return {
        "symbol": p.get("symbol"),
        "asset_id": p.get("asset_id"),
        "asset_class": p.get("asset_class"),
        "exchange": p.get("exchange"),
        "qty": p.get("qty"),
        "qty_available": p.get("qty_available"),
        "side": p.get("side"),
        "avg_entry_price": p.get("avg_entry_price"),
        "market_value": p.get("market_value"),
        "cost_basis": p.get("cost_basis"),
        "unrealized_pl": p.get("unrealized_pl"),
        "unrealized_plpc": p.get("unrealized_plpc"),
        "current_price": p.get("current_price"),
        "lastday_price": p.get("lastday_price"),
        "change_today": p.get("change_today"),
    }


def _strip_order(o: dict) -> dict:
    return {
        "id": o.get("id"),
        "client_order_id": o.get("client_order_id"),
        "created_at": o.get("created_at"),
        "updated_at": o.get("updated_at"),
        "submitted_at": o.get("submitted_at"),
        "filled_at": o.get("filled_at"),
        "expired_at": o.get("expired_at"),
        "canceled_at": o.get("canceled_at"),
        "failed_at": o.get("failed_at"),
        "replaced_at": o.get("replaced_at"),
        "asset_id": o.get("asset_id"),
        "symbol": o.get("symbol"),
        "asset_class": o.get("asset_class"),
        "qty": o.get("qty"),
        "filled_qty": o.get("filled_qty"),
        "filled_avg_price": o.get("filled_avg_price"),
        "type": o.get("type"),
        "side": o.get("side"),
        "time_in_force": o.get("time_in_force"),
        "limit_price": o.get("limit_price"),
        "stop_price": o.get("stop_price"),
        "trail_price": o.get("trail_price"),
        "trail_percent": o.get("trail_percent"),
        "status": o.get("status"),
        "order_class": o.get("order_class"),
        "legs": o.get("legs"),
        "extended_hours": o.get("extended_hours"),
    }


_ACCOUNT_CONFIG_FIELDS = (
    "trade_confirm_email",
    "suspend_trade",
    "no_shorting",
    "fractional_trading",
    "max_margin_multiplier",
    "max_options_trading_level",
    "ptp_no_exception_entry",
    "disable_overnight_trading",
)


def _seg(value: Any) -> str:
    text = str(value)
    if not text or text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path value: {text!r}")
    return quote(text, safe="")


def _query(params: dict, names) -> dict[str, str]:
    query: dict[str, str] = {}
    for name in names:
        value = params.get(name)
        if value is None or value == "" or value == []:
            continue
        if isinstance(value, bool):
            query[name] = "true" if value else "false"
        elif isinstance(value, (list, tuple)):
            query[name] = ",".join(str(v) for v in value)
        else:
            query[name] = str(value)
    return query


def _confirmed(params: dict, action: str) -> None:
    if params.get("confirm") is not True:
        raise ExecutionError(BAD_REQUEST, f"{action} requires confirm=true")


def _dedup_token(params: dict, name: str, max_len: int) -> str:
    token = params.get(name)
    if token is None:
        return str(uuid.uuid4())
    if not isinstance(token, str) or not token:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty string")
    if len(token) > max_len:
        raise ExecutionError(BAD_REQUEST, f"{name} exceeds {max_len} chars")
    return token


_POSITION_INTENTS = ("buy_to_open", "buy_to_close", "sell_to_open", "sell_to_close")


def _mleg_leg(leg: Any) -> dict:
    if not isinstance(leg, dict):
        raise ExecutionError(BAD_REQUEST, "each leg must be an object")
    out = {
        "symbol": str(_required(leg, "symbol")),
        "ratio_qty": str(_required(leg, "ratio_qty")),
    }
    if leg.get("side") not in (None, ""):
        if leg["side"] not in ("buy", "sell"):
            raise ExecutionError(BAD_REQUEST, "leg side must be 'buy' or 'sell'")
        out["side"] = leg["side"]
    if leg.get("position_intent") not in (None, ""):
        if leg["position_intent"] not in _POSITION_INTENTS:
            raise ExecutionError(BAD_REQUEST, "invalid leg position_intent")
        out["position_intent"] = leg["position_intent"]
    return out


def _watchlist_target(params: dict) -> tuple[str, dict | None]:
    if params.get("watchlist_id"):
        return f"/v2/watchlists/{_seg(params['watchlist_id'])}", None
    if params.get("watchlist_name"):
        return "/v2/watchlists:by_name", {"name": str(params["watchlist_name"])}
    raise ExecutionError(BAD_REQUEST, "watchlist_id or watchlist_name is required")


def _strip_asset(a: dict) -> dict:
    return {
        "id": a.get("id"),
        "class": a.get("class"),
        "exchange": a.get("exchange"),
        "symbol": a.get("symbol"),
        "name": a.get("name"),
        "status": a.get("status"),
        "tradable": a.get("tradable"),
        "marginable": a.get("marginable"),
        "shortable": a.get("shortable"),
        "easy_to_borrow": a.get("easy_to_borrow"),
        "fractionable": a.get("fractionable"),
        "cusip": a.get("cusip"),
        "attributes": a.get("attributes"),
        "maintenance_margin_requirement": a.get("maintenance_margin_requirement"),
        "margin_requirement_long": a.get("margin_requirement_long"),
        "margin_requirement_short": a.get("margin_requirement_short"),
        "min_order_size": a.get("min_order_size"),
        "min_trade_increment": a.get("min_trade_increment"),
        "price_increment": a.get("price_increment"),
    }


def _strip_watchlist(w: dict) -> dict:
    out = {
        "id": w.get("id"),
        "name": w.get("name"),
        "account_id": w.get("account_id"),
        "created_at": w.get("created_at"),
        "updated_at": w.get("updated_at"),
    }
    if "assets" in w:
        out["assets"] = [
            {
                "id": a.get("id"),
                "symbol": a.get("symbol"),
                "name": a.get("name"),
                "class": a.get("class"),
                "exchange": a.get("exchange"),
                "status": a.get("status"),
                "tradable": a.get("tradable"),
            }
            for a in w.get("assets") or []
        ]
    return out


def _as_list(payload: Any) -> list:
    if payload is None:
        return []
    return payload if isinstance(payload, list) else [payload]


def _auth_headers(credentials: dict) -> dict:
    api_key = credentials.get("api_key") or credentials.get("APCA_API_KEY_ID")
    secret = credentials.get("secret_key") or credentials.get("APCA_API_SECRET_KEY")
    if not api_key or not secret:
        raise ExecutionError(BAD_REQUEST, "missing api_key/secret_key in credentials")
    return {"APCA-API-KEY-ID": api_key, "APCA-API-SECRET-KEY": secret}
