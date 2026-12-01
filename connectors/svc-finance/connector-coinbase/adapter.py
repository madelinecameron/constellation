"""Coinbase Advanced Trade (v3) and Coinbase App (v2) adapter, pure business logic.

Capability map:
    coinbase.list_accounts        -> GET /api/v3/brokerage/accounts
    coinbase.get_account          -> GET /api/v3/brokerage/accounts/{uuid}
    coinbase.list_products        -> GET /api/v3/brokerage/products
    coinbase.get_product_book     -> GET /api/v3/brokerage/product_book?product_id=...
    coinbase.list_orders          -> GET /api/v3/brokerage/orders/historical/batch
    coinbase.create_order         -> POST /api/v3/brokerage/orders
    coinbase.cancel_orders        -> POST /api/v3/brokerage/orders/batch_cancel
    coinbase.get_product          -> GET /api/v3/brokerage/products/{product_id}
    coinbase.get_best_bid_ask     -> GET /api/v3/brokerage/best_bid_ask
    coinbase.get_product_candles  -> GET /api/v3/brokerage/products/{product_id}/candles
    coinbase.get_market_trades    -> GET /api/v3/brokerage/products/{product_id}/ticker
    coinbase.get_order            -> GET /api/v3/brokerage/orders/historical/{order_id}
    coinbase.list_fills           -> GET /api/v3/brokerage/orders/historical/fills
    coinbase.preview_order        -> POST /api/v3/brokerage/orders/preview
    coinbase.edit_order           -> POST /api/v3/brokerage/orders/edit
    coinbase.preview_edit_order   -> POST /api/v3/brokerage/orders/edit_preview
    coinbase.close_position       -> POST /api/v3/brokerage/orders/close_position
    coinbase.list_portfolios      -> GET /api/v3/brokerage/portfolios
    coinbase.create_portfolio     -> POST /api/v3/brokerage/portfolios
    coinbase.get_portfolio_breakdown -> GET /api/v3/brokerage/portfolios/{uuid}
    coinbase.edit_portfolio       -> PUT /api/v3/brokerage/portfolios/{uuid}
    coinbase.delete_portfolio     -> DELETE /api/v3/brokerage/portfolios/{uuid}
    coinbase.move_portfolio_funds -> POST /api/v3/brokerage/portfolios/move_funds
    coinbase.get_futures_balance_summary -> GET /api/v3/brokerage/cfm/balance_summary
    coinbase.list_futures_positions -> GET /api/v3/brokerage/cfm/positions
    coinbase.get_futures_position -> GET /api/v3/brokerage/cfm/positions/{product_id}
    coinbase.schedule_futures_sweep -> POST /api/v3/brokerage/cfm/sweeps/schedule
    coinbase.list_futures_sweeps  -> GET /api/v3/brokerage/cfm/sweeps
    coinbase.cancel_futures_sweep -> DELETE /api/v3/brokerage/cfm/sweeps
    coinbase.get_intraday_margin_setting -> GET /api/v3/brokerage/cfm/intraday/margin_setting
    coinbase.set_intraday_margin_setting -> POST /api/v3/brokerage/cfm/intraday/margin_setting
    coinbase.get_current_margin_window -> GET .../cfm/intraday/current_margin_window
    coinbase.get_transaction_summary -> GET /api/v3/brokerage/transaction_summary
    coinbase.create_convert_quote -> POST /api/v3/brokerage/convert/quote
    coinbase.get_convert_trade    -> GET /api/v3/brokerage/convert/trade/{trade_id}
    coinbase.commit_convert_trade -> POST /api/v3/brokerage/convert/trade/{trade_id}
    coinbase.list_payment_methods -> GET /api/v3/brokerage/payment_methods
    coinbase.get_payment_method   -> GET /api/v3/brokerage/payment_methods/{id}
    coinbase.get_api_key_permissions -> GET /api/v3/brokerage/key_permissions
    coinbase.get_server_time      -> GET /api/v3/brokerage/time

    Coinbase App (v2), same host and JWT; ECDSA keys only:
    coinbase.get_current_user     -> GET /v2/user
    coinbase.list_app_accounts    -> GET /v2/accounts
    coinbase.get_app_account      -> GET /v2/accounts/{account_id}
    coinbase.create_address       -> POST /v2/accounts/{account_id}/addresses
    coinbase.list_addresses       -> GET /v2/accounts/{account_id}/addresses
    coinbase.get_address          -> GET .../addresses/{address_id}
    coinbase.list_address_transactions -> GET .../addresses/{address_id}/transactions
    coinbase.send_money           -> POST /v2/accounts/{account_id}/transactions
    coinbase.list_transactions    -> GET /v2/accounts/{account_id}/transactions
    coinbase.get_transaction      -> GET .../transactions/{transaction_id}
    coinbase.deposit_funds        -> POST /v2/accounts/{account_id}/deposits
    coinbase.commit_deposit       -> POST .../deposits/{deposit_id}/commit
    coinbase.list_deposits        -> GET /v2/accounts/{account_id}/deposits
    coinbase.get_deposit          -> GET .../deposits/{deposit_id}
    coinbase.withdraw_funds       -> POST /v2/accounts/{account_id}/withdrawals
    coinbase.commit_withdrawal    -> POST .../withdrawals/{withdrawal_id}/commit
    coinbase.list_withdrawals     -> GET /v2/accounts/{account_id}/withdrawals
    coinbase.get_withdrawal       -> GET .../withdrawals/{withdrawal_id}
    coinbase.list_fiat_currencies -> GET /v2/currencies
    coinbase.list_crypto_currencies -> GET /v2/currencies/crypto
    coinbase.get_exchange_rates   -> GET /v2/exchange-rates
    coinbase.get_buy_price        -> GET /v2/prices/{currency_pair}/buy
    coinbase.get_sell_price       -> GET /v2/prices/{currency_pair}/sell
    coinbase.get_spot_price       -> GET /v2/prices/{currency_pair}/spot

Auth:
    Coinbase retired the legacy HMAC scheme (CB-ACCESS-KEY / CB-ACCESS-SIGN
    / CB-ACCESS-TIMESTAMP) for new keys. Every key minted through
    portal.cdp.coinbase.com is a CDP key: a UUID-shaped key name plus a PEM
    private key (Ed25519 or ECDSA P-256). Requests are signed with a JWT in
    the Authorization header.

    JWT shape (per Coinbase CDP docs):
        header: { alg, kid, typ: "JWT", nonce }
        claims: { sub: kid, iss: "cdp", nbf, exp (<= nbf+120s),
                  uri: "{METHOD} {host}{path}" (no query string) }

    Algorithm is picked by inspecting the parsed key:
        Ed25519 -> EdDSA
        ECDSA P-256 -> ES256
"""

import json
import re
import secrets
import time
import uuid as uuidlib
from typing import Any, Optional
from urllib.parse import parse_qs, quote, urlparse

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ec import EllipticCurvePrivateKey
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    probe_verify,
)

API_BASE = "https://api.coinbase.com"
API_HOST = "api.coinbase.com"
JWT_TTL_SECONDS = 120


class CoinbaseAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )
        self._now = lambda: int(time.time())
        self._nonce = lambda: secrets.token_hex(16)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "coinbase.list_accounts": self._list_accounts,
            "coinbase.get_account": self._get_account,
            "coinbase.list_products": self._list_products,
            "coinbase.get_product_book": self._get_product_book,
            "coinbase.list_orders": self._list_orders,
            "coinbase.create_order": self._create_order,
            "coinbase.cancel_orders": self._cancel_orders,
            "coinbase.get_product": self._get_product,
            "coinbase.get_best_bid_ask": self._get_best_bid_ask,
            "coinbase.get_product_candles": self._get_product_candles,
            "coinbase.get_market_trades": self._get_market_trades,
            "coinbase.get_order": self._get_order,
            "coinbase.list_fills": self._list_fills,
            "coinbase.preview_order": self._preview_order,
            "coinbase.edit_order": self._edit_order,
            "coinbase.preview_edit_order": self._preview_edit_order,
            "coinbase.close_position": self._close_position,
            "coinbase.list_portfolios": self._list_portfolios,
            "coinbase.create_portfolio": self._create_portfolio,
            "coinbase.get_portfolio_breakdown": self._get_portfolio_breakdown,
            "coinbase.edit_portfolio": self._edit_portfolio,
            "coinbase.delete_portfolio": self._delete_portfolio,
            "coinbase.move_portfolio_funds": self._move_portfolio_funds,
            "coinbase.get_futures_balance_summary": self._get_futures_balance_summary,
            "coinbase.list_futures_positions": self._list_futures_positions,
            "coinbase.get_futures_position": self._get_futures_position,
            "coinbase.schedule_futures_sweep": self._schedule_futures_sweep,
            "coinbase.list_futures_sweeps": self._list_futures_sweeps,
            "coinbase.cancel_futures_sweep": self._cancel_futures_sweep,
            "coinbase.get_intraday_margin_setting": self._get_intraday_margin_setting,
            "coinbase.set_intraday_margin_setting": self._set_intraday_margin_setting,
            "coinbase.get_current_margin_window": self._get_current_margin_window,
            "coinbase.get_transaction_summary": self._get_transaction_summary,
            "coinbase.create_convert_quote": self._create_convert_quote,
            "coinbase.get_convert_trade": self._get_convert_trade,
            "coinbase.commit_convert_trade": self._commit_convert_trade,
            "coinbase.list_payment_methods": self._list_payment_methods,
            "coinbase.get_payment_method": self._get_payment_method,
            "coinbase.get_api_key_permissions": self._get_api_key_permissions,
            "coinbase.get_server_time": self._get_server_time,
            "coinbase.get_current_user": self._get_current_user,
            "coinbase.list_app_accounts": self._list_app_accounts,
            "coinbase.get_app_account": self._get_app_account,
            "coinbase.create_address": self._create_address,
            "coinbase.list_addresses": self._list_addresses,
            "coinbase.get_address": self._get_address,
            "coinbase.list_address_transactions": self._list_address_transactions,
            "coinbase.send_money": self._send_money,
            "coinbase.list_transactions": self._list_transactions,
            "coinbase.get_transaction": self._get_transaction,
            "coinbase.deposit_funds": self._deposit_funds,
            "coinbase.commit_deposit": self._commit_deposit,
            "coinbase.list_deposits": self._list_deposits,
            "coinbase.get_deposit": self._get_deposit,
            "coinbase.withdraw_funds": self._withdraw_funds,
            "coinbase.commit_withdrawal": self._commit_withdrawal,
            "coinbase.list_withdrawals": self._list_withdrawals,
            "coinbase.get_withdrawal": self._get_withdrawal,
            "coinbase.list_fiat_currencies": self._list_fiat_currencies,
            "coinbase.list_crypto_currencies": self._list_crypto_currencies,
            "coinbase.get_exchange_rates": self._get_exchange_rates,
            "coinbase.get_buy_price": self._get_buy_price,
            "coinbase.get_sell_price": self._get_sell_price,
            "coinbase.get_spot_price": self._get_spot_price,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "coinbase.list_accounts", credentials, params={"limit": 1}
        )

    def _signed_request(
        self,
        credentials: dict,
        method: str,
        path: str,
        *,
        query: Optional[dict] = None,
        body: Optional[dict] = None,
        retry: bool = True,
    ) -> dict:
        token = self._build_jwt(credentials, method, path)
        if query:
            query = {k: _query_value(v) for k, v in query.items()}
        body_str = json.dumps(body) if body else ""
        headers = {"Authorization": f"Bearer {token}"}

        http = self._http_factory()
        if not retry:
            http.max_retries = 0
        if method.upper() == "GET":
            return http.get_json(path, params=query, headers=headers)
        if method.upper() == "DELETE":
            resp = http.delete(path, params=query, headers=headers)
            return resp.json() if resp.content else {}
        resp = http.request(
            method,
            path,
            params=query,
            data=body_str,
            headers={**headers, "Content-Type": "application/json"},
        )
        return resp.json() if resp.content else {}

    def _build_jwt(self, credentials: dict, method: str, path: str) -> str:
        key_name = credentials.get("key_name")
        private_key_pem = credentials.get("private_key")
        if not key_name or not private_key_pem:
            raise ExecutionError(BAD_REQUEST, "missing key_name/private_key")

        private_key, alg = _load_private_key(private_key_pem)
        now = self._now()
        claims = {
            "sub": key_name,
            "iss": "cdp",
            "nbf": now,
            "exp": now + JWT_TTL_SECONDS,
            "uri": f"{method.upper()} {API_HOST}{path}",
        }
        headers = {"kid": key_name, "nonce": self._nonce(), "typ": "JWT"}
        return jwt.encode(claims, private_key, algorithm=alg, headers=headers)

    # -- Accounts -------------------------------------------------------------

    def _list_accounts(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {"limit": str(_clamp(params.get("limit", 49), 1, 250))}
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        resp = self._signed_request(
            credentials, "GET", "/api/v3/brokerage/accounts", query=query
        )
        return {
            "accounts": [_strip_account(a) for a in resp.get("accounts", [])],
            "has_next": resp.get("has_next"),
            "cursor": resp.get("cursor"),
        }

    def _get_account(self, params: dict, credentials: dict) -> dict:
        uuid = _required(params, "account_uuid")
        resp = self._signed_request(
            credentials, "GET", f"/api/v3/brokerage/accounts/{_segment(uuid)}"
        )
        return {"account": _strip_account(resp.get("account") or {})}

    # -- Products -------------------------------------------------------------

    def _list_products(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("limit"):
            query["limit"] = str(int(params["limit"]))
        if params.get("offset"):
            query["offset"] = str(int(params["offset"]))
        if params.get("product_type"):
            query["product_type"] = params["product_type"]
        _copy(
            params,
            query,
            "product_ids",
            "contract_expiry_type",
            "expiring_contract_status",
            "get_tradability_status",
            "get_all_products",
            "products_sort_order",
            "futures_underlying_type",
            "cursor",
        )
        resp = self._signed_request(
            credentials, "GET", "/api/v3/brokerage/products", query=query
        )
        return {
            "products": resp.get("products", []),
            "num_products": resp.get("num_products"),
            "pagination": resp.get("pagination"),
        }

    def _get_product(self, params: dict, credentials: dict) -> dict:
        product_id = _segment(_required(params, "product_id"))
        query: dict = {}
        _copy(params, query, "get_tradability_status")
        resp = self._signed_request(
            credentials, "GET", f"/api/v3/brokerage/products/{product_id}", query=query
        )
        return {"product": resp}

    def _get_product_book(self, params: dict, credentials: dict) -> dict:
        product_id = _required(params, "product_id")
        query = {"product_id": product_id}
        if params.get("limit"):
            query["limit"] = str(int(params["limit"]))
        _copy(params, query, "aggregation_price_increment")
        resp = self._signed_request(
            credentials, "GET", "/api/v3/brokerage/product_book", query=query
        )
        return {
            "book": resp.get("pricebook"),
            "last": resp.get("last"),
            "mid_market": resp.get("mid_market"),
            "spread_bps": resp.get("spread_bps"),
            "spread_absolute": resp.get("spread_absolute"),
        }

    def _get_best_bid_ask(self, params: dict, credentials: dict) -> dict:
        query: dict = {}
        _copy(params, query, "product_ids")
        resp = self._signed_request(
            credentials, "GET", "/api/v3/brokerage/best_bid_ask", query=query
        )
        return {"pricebooks": resp.get("pricebooks", [])}

    def _get_product_candles(self, params: dict, credentials: dict) -> dict:
        product_id = _segment(_required(params, "product_id"))
        query = {
            "start": str(_required(params, "start")),
            "end": str(_required(params, "end")),
            "granularity": _required(params, "granularity"),
        }
        if params.get("limit"):
            query["limit"] = str(_clamp(params["limit"], 1, 350))
        resp = self._signed_request(
            credentials,
            "GET",
            f"/api/v3/brokerage/products/{product_id}/candles",
            query=query,
        )
        return {"candles": resp.get("candles", [])}

    def _get_market_trades(self, params: dict, credentials: dict) -> dict:
        product_id = _segment(_required(params, "product_id"))
        query = {"limit": str(_clamp(params.get("limit", 100), 1, 1000))}
        _copy(params, query, "start", "end")
        resp = self._signed_request(
            credentials,
            "GET",
            f"/api/v3/brokerage/products/{product_id}/ticker",
            query=query,
        )
        return {
            "trades": resp.get("trades", []),
            "best_bid": resp.get("best_bid"),
            "best_ask": resp.get("best_ask"),
        }

    # -- Orders ---------------------------------------------------------------

    def _list_orders(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 100), 1, 1000)),
        }
        for src, dst in (
            ("start_date", "start_date"),
            ("end_date", "end_date"),
            ("cursor", "cursor"),
        ):
            if params.get(src):
                query[dst] = params[src]
        product_ids = list(params.get("product_ids") or [])
        if params.get("product_id") and params["product_id"] not in product_ids:
            product_ids.append(params["product_id"])
        if product_ids:
            query["product_ids"] = product_ids
        statuses = params.get("order_status")
        if statuses:
            query["order_status"] = (
                [statuses] if isinstance(statuses, str) else statuses
            )
        _copy(
            params,
            query,
            "order_ids",
            "product_type",
            "order_side",
            "order_types",
            "time_in_forces",
            "asset_filters",
            "contract_expiry_type",
            "order_placement_source",
            "sort_by",
        )
        resp = self._signed_request(
            credentials, "GET", "/api/v3/brokerage/orders/historical/batch", query=query
        )
        return {
            "orders": [_strip_order(o) for o in resp.get("orders", [])],
            "has_next": resp.get("has_next"),
            "cursor": resp.get("cursor"),
        }

    def _create_order(self, params: dict, credentials: dict) -> dict:
        client_order_id = _required(params, "client_order_id")
        product_id = _required(params, "product_id")
        side = _required(params, "side")
        if side not in ("BUY", "SELL"):
            raise ExecutionError(BAD_REQUEST, "side must be BUY or SELL")
        order_config = _required(params, "order_configuration")
        body = {
            "client_order_id": client_order_id,
            "product_id": product_id,
            "side": side,
            "order_configuration": order_config,
        }
        _copy(params, body, *_ORDER_EXTRAS, "preview_id", "sor_preference")
        resp = self._signed_request(
            credentials, "POST", "/api/v3/brokerage/orders", body=body
        )
        return {
            "success": resp.get("success"),
            "order_id": (resp.get("success_response") or {}).get("order_id"),
            "failure_reason": resp.get("failure_reason"),
            "error_response": resp.get("error_response"),
        }

    def _cancel_orders(self, params: dict, credentials: dict) -> dict:
        order_ids = params.get("order_ids") or []
        if not order_ids:
            raise ExecutionError(BAD_REQUEST, "order_ids required")
        resp = self._signed_request(
            credentials,
            "POST",
            "/api/v3/brokerage/orders/batch_cancel",
            body={"order_ids": order_ids},
        )
        return {"results": resp.get("results", [])}

    def _get_order(self, params: dict, credentials: dict) -> dict:
        order_id = _segment(_required(params, "order_id"))
        query: dict = {}
        _copy(params, query, "client_order_id")
        resp = self._signed_request(
            credentials,
            "GET",
            f"/api/v3/brokerage/orders/historical/{order_id}",
            query=query,
        )
        return {"order": _strip_order(resp.get("order") or {})}

    def _list_fills(self, params: dict, credentials: dict) -> dict:
        query: dict = {"limit": str(_clamp(params.get("limit", 100), 1, 1000))}
        _copy(
            params,
            query,
            "order_ids",
            "trade_ids",
            "product_ids",
            "product_types",
            "order_types",
            "order_side",
            "asset_filters",
            "start_sequence_timestamp",
            "end_sequence_timestamp",
            "sort_by",
            "cursor",
        )
        resp = self._signed_request(
            credentials, "GET", "/api/v3/brokerage/orders/historical/fills", query=query
        )
        return {"fills": resp.get("fills", []), "cursor": resp.get("cursor")}

    def _preview_order(self, params: dict, credentials: dict) -> dict:
        side = _required(params, "side")
        if side not in ("BUY", "SELL"):
            raise ExecutionError(BAD_REQUEST, "side must be BUY or SELL")
        body = {
            "product_id": _required(params, "product_id"),
            "side": side,
            "order_configuration": _required(params, "order_configuration"),
        }
        _copy(params, body, *_ORDER_EXTRAS)
        resp = self._signed_request(
            credentials, "POST", "/api/v3/brokerage/orders/preview", body=body
        )
        return {"preview": resp}

    def _edit_body(self, params: dict) -> dict:
        body = {
            "order_id": _required(params, "order_id"),
            "price": str(_required(params, "price")),
            "size": str(_required(params, "size")),
        }
        _copy(
            params,
            body,
            "stop_price",
            "attached_order_configuration",
            "cancel_attached_order",
        )
        return body

    def _edit_order(self, params: dict, credentials: dict) -> dict:
        resp = self._signed_request(
            credentials,
            "POST",
            "/api/v3/brokerage/orders/edit",
            body=self._edit_body(params),
        )
        return {
            "success": resp.get("success"),
            "errors": resp.get("errors", []),
        }

    def _preview_edit_order(self, params: dict, credentials: dict) -> dict:
        resp = self._signed_request(
            credentials,
            "POST",
            "/api/v3/brokerage/orders/edit_preview",
            body=self._edit_body(params),
        )
        return {"preview": resp}

    def _close_position(self, params: dict, credentials: dict) -> dict:
        body = {
            "client_order_id": _required(params, "client_order_id"),
            "product_id": _required(params, "product_id"),
        }
        if params.get("size") not in (None, ""):
            body["size"] = str(params["size"])
        resp = self._signed_request(
            credentials, "POST", "/api/v3/brokerage/orders/close_position", body=body
        )
        return {
            "success": resp.get("success"),
            "order_id": (resp.get("success_response") or {}).get("order_id"),
            "error_response": resp.get("error_response"),
        }

    # -- Portfolios -----------------------------------------------------------

    def _list_portfolios(self, params: dict, credentials: dict) -> dict:
        query: dict = {}
        _copy(params, query, "portfolio_type")
        resp = self._signed_request(
            credentials, "GET", "/api/v3/brokerage/portfolios", query=query
        )
        return {"portfolios": resp.get("portfolios", [])}

    def _create_portfolio(self, params: dict, credentials: dict) -> dict:
        resp = self._signed_request(
            credentials,
            "POST",
            "/api/v3/brokerage/portfolios",
            body={"name": _required(params, "name")},
            retry=False,
        )
        return {"portfolio": resp.get("portfolio")}

    def _get_portfolio_breakdown(self, params: dict, credentials: dict) -> dict:
        uuid = _segment(_required(params, "portfolio_uuid"))
        query: dict = {}
        _copy(params, query, "currency")
        resp = self._signed_request(
            credentials, "GET", f"/api/v3/brokerage/portfolios/{uuid}", query=query
        )
        return {"breakdown": resp.get("breakdown")}

    def _edit_portfolio(self, params: dict, credentials: dict) -> dict:
        uuid = _segment(_required(params, "portfolio_uuid"))
        resp = self._signed_request(
            credentials,
            "PUT",
            f"/api/v3/brokerage/portfolios/{uuid}",
            body={"name": _required(params, "name")},
        )
        return {"portfolio": resp.get("portfolio")}

    def _delete_portfolio(self, params: dict, credentials: dict) -> dict:
        uuid = _segment(_required(params, "portfolio_uuid"))
        self._signed_request(
            credentials, "DELETE", f"/api/v3/brokerage/portfolios/{uuid}"
        )
        return {"deleted": True, "portfolio_uuid": params["portfolio_uuid"]}

    def _move_portfolio_funds(self, params: dict, credentials: dict) -> dict:
        body = {
            "funds": {
                "value": str(_required(params, "value")),
                "currency": _required(params, "currency"),
            },
            "source_portfolio_uuid": _required(params, "source_portfolio_uuid"),
            "target_portfolio_uuid": _required(params, "target_portfolio_uuid"),
        }
        if body["source_portfolio_uuid"] == body["target_portfolio_uuid"]:
            raise ExecutionError(BAD_REQUEST, "source and target portfolio match")
        resp = self._signed_request(
            credentials,
            "POST",
            "/api/v3/brokerage/portfolios/move_funds",
            body=body,
            retry=False,
        )
        return {
            "source_portfolio_uuid": resp.get("source_portfolio_uuid"),
            "target_portfolio_uuid": resp.get("target_portfolio_uuid"),
        }

    # -- Futures (US derivatives, CFM) ----------------------------------------

    def _get_futures_balance_summary(self, params: dict, credentials: dict) -> dict:
        resp = self._signed_request(
            credentials, "GET", "/api/v3/brokerage/cfm/balance_summary"
        )
        return {"balance_summary": resp.get("balance_summary")}

    def _list_futures_positions(self, params: dict, credentials: dict) -> dict:
        resp = self._signed_request(
            credentials, "GET", "/api/v3/brokerage/cfm/positions"
        )
        return {"positions": resp.get("positions", [])}

    def _get_futures_position(self, params: dict, credentials: dict) -> dict:
        product_id = _segment(_required(params, "product_id"))
        resp = self._signed_request(
            credentials, "GET", f"/api/v3/brokerage/cfm/positions/{product_id}"
        )
        return {"position": resp.get("position")}

    def _schedule_futures_sweep(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        if params.get("usd_amount") not in (None, ""):
            body["usd_amount"] = str(params["usd_amount"])
        resp = self._signed_request(
            credentials, "POST", "/api/v3/brokerage/cfm/sweeps/schedule", body=body
        )
        return {"success": resp.get("success")}

    def _list_futures_sweeps(self, params: dict, credentials: dict) -> dict:
        resp = self._signed_request(credentials, "GET", "/api/v3/brokerage/cfm/sweeps")
        return {"sweeps": resp.get("sweeps", [])}

    def _cancel_futures_sweep(self, params: dict, credentials: dict) -> dict:
        resp = self._signed_request(
            credentials, "DELETE", "/api/v3/brokerage/cfm/sweeps"
        )
        return {"success": resp.get("success")}

    def _get_intraday_margin_setting(self, params: dict, credentials: dict) -> dict:
        resp = self._signed_request(
            credentials, "GET", "/api/v3/brokerage/cfm/intraday/margin_setting"
        )
        return {"setting": resp.get("setting")}

    def _set_intraday_margin_setting(self, params: dict, credentials: dict) -> dict:
        setting = _required(params, "setting")
        if setting not in _MARGIN_SETTINGS:
            raise ExecutionError(
                BAD_REQUEST, f"setting must be one of {_MARGIN_SETTINGS}"
            )
        self._signed_request(
            credentials,
            "POST",
            "/api/v3/brokerage/cfm/intraday/margin_setting",
            body={"setting": setting},
        )
        return {"setting": setting}

    def _get_current_margin_window(self, params: dict, credentials: dict) -> dict:
        query: dict = {}
        _copy(params, query, "margin_profile_type")
        resp = self._signed_request(
            credentials,
            "GET",
            "/api/v3/brokerage/cfm/intraday/current_margin_window",
            query=query,
        )
        return {
            "margin_window": resp.get("margin_window"),
            "is_intraday_margin_killswitch_enabled": resp.get(
                "is_intraday_margin_killswitch_enabled"
            ),
            "is_intraday_margin_enrollment_killswitch_enabled": resp.get(
                "is_intraday_margin_enrollment_killswitch_enabled"
            ),
        }

    # -- Fees -----------------------------------------------------------------

    def _get_transaction_summary(self, params: dict, credentials: dict) -> dict:
        query: dict = {}
        _copy(params, query, "product_type", "contract_expiry_type", "product_venue")
        resp = self._signed_request(
            credentials, "GET", "/api/v3/brokerage/transaction_summary", query=query
        )
        return {"summary": resp}

    # -- Converts -------------------------------------------------------------

    def _create_convert_quote(self, params: dict, credentials: dict) -> dict:
        body = {
            "from_account": _required(params, "from_account"),
            "to_account": _required(params, "to_account"),
            "amount": str(_required(params, "amount")),
        }
        _copy(params, body, "trade_incentive_metadata")
        resp = self._signed_request(
            credentials, "POST", "/api/v3/brokerage/convert/quote", body=body
        )
        return {"trade": resp.get("trade")}

    def _get_convert_trade(self, params: dict, credentials: dict) -> dict:
        trade_id = _segment(_required(params, "trade_id"))
        query = {
            "from_account": _required(params, "from_account"),
            "to_account": _required(params, "to_account"),
        }
        resp = self._signed_request(
            credentials,
            "GET",
            f"/api/v3/brokerage/convert/trade/{trade_id}",
            query=query,
        )
        return {"trade": resp.get("trade")}

    def _commit_convert_trade(self, params: dict, credentials: dict) -> dict:
        trade_id = _segment(_required(params, "trade_id"))
        body = {
            "from_account": _required(params, "from_account"),
            "to_account": _required(params, "to_account"),
        }
        resp = self._signed_request(
            credentials,
            "POST",
            f"/api/v3/brokerage/convert/trade/{trade_id}",
            body=body,
        )
        return {"trade": resp.get("trade")}

    # -- Payment methods / key / time -----------------------------------------

    def _list_payment_methods(self, params: dict, credentials: dict) -> dict:
        resp = self._signed_request(
            credentials, "GET", "/api/v3/brokerage/payment_methods"
        )
        return {"payment_methods": resp.get("payment_methods", [])}

    def _get_payment_method(self, params: dict, credentials: dict) -> dict:
        pm_id = _segment(_required(params, "payment_method_id"))
        resp = self._signed_request(
            credentials, "GET", f"/api/v3/brokerage/payment_methods/{pm_id}"
        )
        return {"payment_method": resp.get("payment_method")}

    def _get_api_key_permissions(self, params: dict, credentials: dict) -> dict:
        resp = self._signed_request(
            credentials, "GET", "/api/v3/brokerage/key_permissions"
        )
        return {
            "can_view": resp.get("can_view"),
            "can_trade": resp.get("can_trade"),
            "can_transfer": resp.get("can_transfer"),
            "portfolio_uuid": resp.get("portfolio_uuid"),
            "portfolio_type": resp.get("portfolio_type"),
        }

    def _get_server_time(self, params: dict, credentials: dict) -> dict:
        resp = self._signed_request(credentials, "GET", "/api/v3/brokerage/time")
        return {
            "iso": resp.get("iso"),
            "epoch_seconds": resp.get("epochSeconds"),
            "epoch_millis": resp.get("epochMillis"),
        }

    # -- Coinbase App (v2) ----------------------------------------------------

    def _v2_list(self, credentials: dict, path: str, params: dict, key: str) -> dict:
        query: dict = {"limit": str(_clamp(params.get("limit", 25), 1, 100))}
        _copy(
            params,
            query,
            "order",
            "starting_after",
            "ending_before",
            "include_available_to_send",
        )
        resp = self._signed_request(credentials, "GET", path, query=query)
        next_uri = (resp.get("pagination") or {}).get("next_uri")
        cursor = None
        if next_uri:
            cursor = parse_qs(urlparse(next_uri).query).get("starting_after", [None])[0]
        return {
            key: resp.get("data", []),
            "has_next": bool(next_uri),
            "next_starting_after": cursor,
        }

    def _v2_get(self, credentials: dict, path: str, query: Optional[dict] = None):
        return self._signed_request(credentials, "GET", path, query=query).get("data")

    def _v2_account_path(self, params: dict, *parts: str) -> str:
        """Join literal path parts; parts ending in _id are read from params."""
        segments = ["v2", "accounts", _segment(_required(params, "account_id"))]
        for part in parts:
            if part.endswith("_id"):
                segments.append(_segment(_required(params, part)))
            else:
                segments.append(part)
        return "/" + "/".join(segments)

    def _get_current_user(self, params: dict, credentials: dict) -> dict:
        return {"user": self._v2_get(credentials, "/v2/user")}

    def _list_app_accounts(self, params: dict, credentials: dict) -> dict:
        return self._v2_list(credentials, "/v2/accounts", params, "accounts")

    def _get_app_account(self, params: dict, credentials: dict) -> dict:
        path = self._v2_account_path(params)
        return {"account": self._v2_get(credentials, path)}

    def _create_address(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        _copy(params, body, "name", "network")
        resp = self._signed_request(
            credentials,
            "POST",
            self._v2_account_path(params, "addresses"),
            body=body,
        )
        return {"address": resp.get("data")}

    def _list_addresses(self, params: dict, credentials: dict) -> dict:
        path = self._v2_account_path(params, "addresses")
        return self._v2_list(credentials, path, params, "addresses")

    def _get_address(self, params: dict, credentials: dict) -> dict:
        path = self._v2_account_path(params, "addresses", "address_id")
        return {"address": self._v2_get(credentials, path)}

    def _list_address_transactions(self, params: dict, credentials: dict) -> dict:
        path = self._v2_account_path(params, "addresses", "address_id", "transactions")
        return self._v2_list(credentials, path, params, "transactions")

    def _send_money(self, params: dict, credentials: dict) -> dict:
        body = {
            "type": "send",
            "to": _required(params, "to"),
            "amount": str(_required(params, "amount")),
            "currency": _required(params, "currency"),
            "idem": _idem(params),
        }
        _copy(
            params,
            body,
            "description",
            "skip_notifications",
            "destination_tag",
            "network",
            "travel_rule_data",
        )
        resp = self._signed_request(
            credentials,
            "POST",
            self._v2_account_path(params, "transactions"),
            body=body,
        )
        return {"transaction": resp.get("data")}

    def _list_transactions(self, params: dict, credentials: dict) -> dict:
        path = self._v2_account_path(params, "transactions")
        return self._v2_list(credentials, path, params, "transactions")

    def _get_transaction(self, params: dict, credentials: dict) -> dict:
        path = self._v2_account_path(params, "transactions", "transaction_id")
        return {"transaction": self._v2_get(credentials, path)}

    def _fiat_transfer(self, params: dict, credentials: dict, kind: str) -> dict:
        body = {
            "amount": str(_required(params, "amount")),
            "currency": _required(params, "currency"),
            "payment_method": _required(params, "payment_method"),
            "commit": bool(params.get("commit", False)),
        }
        resp = self._signed_request(
            credentials,
            "POST",
            self._v2_account_path(params, kind),
            body=body,
            retry=False,
        )
        return resp.get("transfer") or resp.get("data")

    def _commit_fiat_transfer(
        self, params: dict, credentials: dict, kind: str, id_param: str
    ) -> dict:
        path = self._v2_account_path(params, kind, id_param, "commit")
        resp = self._signed_request(credentials, "POST", path, retry=False)
        return resp.get("transfer") or resp.get("data")

    def _deposit_funds(self, params: dict, credentials: dict) -> dict:
        return {"deposit": self._fiat_transfer(params, credentials, "deposits")}

    def _commit_deposit(self, params: dict, credentials: dict) -> dict:
        data = self._commit_fiat_transfer(params, credentials, "deposits", "deposit_id")
        return {"deposit": data}

    def _list_deposits(self, params: dict, credentials: dict) -> dict:
        path = self._v2_account_path(params, "deposits")
        return self._v2_list(credentials, path, params, "deposits")

    def _get_deposit(self, params: dict, credentials: dict) -> dict:
        path = self._v2_account_path(params, "deposits", "deposit_id")
        return {"deposit": self._v2_get(credentials, path)}

    def _withdraw_funds(self, params: dict, credentials: dict) -> dict:
        return {"withdrawal": self._fiat_transfer(params, credentials, "withdrawals")}

    def _commit_withdrawal(self, params: dict, credentials: dict) -> dict:
        data = self._commit_fiat_transfer(
            params, credentials, "withdrawals", "withdrawal_id"
        )
        return {"withdrawal": data}

    def _list_withdrawals(self, params: dict, credentials: dict) -> dict:
        path = self._v2_account_path(params, "withdrawals")
        return self._v2_list(credentials, path, params, "withdrawals")

    def _get_withdrawal(self, params: dict, credentials: dict) -> dict:
        path = self._v2_account_path(params, "withdrawals", "withdrawal_id")
        return {"withdrawal": self._v2_get(credentials, path)}

    def _list_fiat_currencies(self, params: dict, credentials: dict) -> dict:
        return {"currencies": self._v2_get(credentials, "/v2/currencies") or []}

    def _list_crypto_currencies(self, params: dict, credentials: dict) -> dict:
        data = self._v2_get(credentials, "/v2/currencies/crypto")
        return {"currencies": data or []}

    def _get_exchange_rates(self, params: dict, credentials: dict) -> dict:
        query: dict = {}
        _copy(params, query, "currency")
        data = self._v2_get(credentials, "/v2/exchange-rates", query) or {}
        return {"currency": data.get("currency"), "rates": data.get("rates", {})}

    def _price(self, params: dict, credentials: dict, side: str) -> dict:
        pair = _required(params, "currency_pair")
        if not CURRENCY_PAIR_RE.fullmatch(pair):
            raise ExecutionError(BAD_REQUEST, "currency_pair must look like BTC-USD")
        query: dict = {}
        if side == "spot":
            _copy(params, query, "date")
        data = self._v2_get(credentials, f"/v2/prices/{pair}/{side}", query) or {}
        return {
            "base": data.get("base"),
            "currency": data.get("currency"),
            "amount": data.get("amount"),
        }

    def _get_buy_price(self, params: dict, credentials: dict) -> dict:
        return self._price(params, credentials, "buy")

    def _get_sell_price(self, params: dict, credentials: dict) -> dict:
        return self._price(params, credentials, "sell")

    def _get_spot_price(self, params: dict, credentials: dict) -> dict:
        return self._price(params, credentials, "spot")


# ---- Module helpers ---------------------------------------------------------

CURRENCY_PAIR_RE = re.compile(r"^[A-Za-z0-9]{1,20}-[A-Za-z0-9]{1,20}$")

_ORDER_EXTRAS = (
    "leverage",
    "margin_type",
    "attached_order_configuration",
    "cost_basis_method",
)

_MARGIN_SETTINGS = (
    "INTRADAY_MARGIN_SETTING_STANDARD",
    "INTRADAY_MARGIN_SETTING_INTRADAY",
)


def _copy(params: dict, target: dict, *names: str) -> None:
    for name in names:
        value = params.get(name)
        if value is None or value == "" or value == []:
            continue
        target[name] = value


def _idem(params: dict) -> str:
    """Send dedup token: Coinbase requires a lowercase hyphenated UUID."""
    token = _required(params, "idem")
    try:
        parsed = uuidlib.UUID(str(token))
    except ValueError:
        raise ExecutionError(BAD_REQUEST, "idem must be a UUID")
    if str(parsed) != token:
        raise ExecutionError(BAD_REQUEST, "idem must be a lowercase hyphenated UUID")
    return token


def _query_value(value: Any) -> Any:
    if isinstance(value, bool):
        return "true" if value else "false"
    return value


def _segment(value: Any) -> str:
    text = str(value)
    if not text or text in (".", "..") or "/" in text or "?" in text or "#" in text:
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _load_private_key(pem: str) -> tuple[Any, str]:
    """Parse a PEM private key and return (key_object, jwt_algorithm).

    Coinbase issues either Ed25519 (recommended, PKCS#8 PEM) or ECDSA P-256
    (legacy SDK keys, SEC1 or PKCS#8 PEM). The same code path handles both
    because cryptography returns a typed object regardless of the on-disk
    encoding; we map the runtime type to the JWT alg name PyJWT expects.

    Accepts JSON-escaped input. Coinbase's downloadable API-key JSON stores
    the PEM as a single quoted string with literal ``\\n`` instead of real
    newlines; users who paste the value verbatim hit InvalidByte at
    position 0 (``\\`` = 0x5C). Normalize by replacing literal ``\\n`` with
    real newlines when the string contains no real ones — a properly
    newlined PEM is left unchanged.
    """
    if "\n" not in pem and "\\n" in pem:
        pem = pem.replace("\\n", "\n")
    pem = pem.strip()
    try:
        key = serialization.load_pem_private_key(pem.encode("utf-8"), password=None)
    except Exception as e:  # noqa: BLE001
        raise ExecutionError(INVALID_TOKEN, f"could not parse private key: {e}")
    if isinstance(key, Ed25519PrivateKey):
        return key, "EdDSA"
    if isinstance(key, EllipticCurvePrivateKey):
        if key.curve.name != "secp256r1":
            raise ExecutionError(
                INVALID_TOKEN,
                f"unsupported EC curve {key.curve.name}; Coinbase JWT keys must be P-256",
            )
        return key, "ES256"
    raise ExecutionError(
        INVALID_TOKEN,
        f"unsupported key type {type(key).__name__}; Coinbase accepts Ed25519 or ECDSA P-256",
    )


def _strip_account(a: dict) -> dict:
    available = a.get("available_balance") or {}
    hold = a.get("hold") or {}
    return {
        "uuid": a.get("uuid"),
        "name": a.get("name"),
        "currency": a.get("currency"),
        "available": available.get("value"),
        "available_currency": available.get("currency"),
        "hold": hold.get("value"),
        "active": a.get("active"),
        "type": a.get("type"),
    }


def _strip_order(o: dict) -> dict:
    return {
        "order_id": o.get("order_id"),
        "client_order_id": o.get("client_order_id"),
        "product_id": o.get("product_id"),
        "user_id": o.get("user_id"),
        "side": o.get("side"),
        "status": o.get("status"),
        "filled_size": o.get("filled_size"),
        "average_filled_price": o.get("average_filled_price"),
        "fee": o.get("fee"),
        "completion_percentage": o.get("completion_percentage"),
        "created_time": o.get("created_time"),
        "order_type": o.get("order_type"),
        "time_in_force": o.get("time_in_force"),
    }
