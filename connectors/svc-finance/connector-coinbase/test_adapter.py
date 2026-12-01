"""Tests for the Coinbase Advanced Trade adapter."""

import json

import pytest
import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, API_HOST, CoinbaseAdapter
from capabilities import CAPABILITIES


KEY_NAME = "organizations/org-1/apiKeys/00000000-0000-0000-0000-000000000001"


def _ed25519_pem() -> tuple[str, ed25519.Ed25519PublicKey]:
    sk = ed25519.Ed25519PrivateKey.generate()
    pem = sk.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()
    return pem, sk.public_key()


def _ecdsa_p256_pem() -> tuple[str, ec.EllipticCurvePublicKey]:
    sk = ec.generate_private_key(ec.SECP256R1())
    pem = sk.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()
    return pem, sk.public_key()


def _adapter_with(session, *, now: int = 1_700_000_000) -> CoinbaseAdapter:
    adapter = CoinbaseAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    adapter._now = lambda: now
    adapter._nonce = lambda: "deadbeef" * 4
    return adapter


def _credentials(private_key_pem: str) -> dict:
    return {"key_name": KEY_NAME, "private_key": private_key_pem}


def _decoded_token(headers: dict, public_key, alg: str) -> tuple[dict, dict]:
    raw = headers["Authorization"].removeprefix("Bearer ")
    # Tests pin a fake `now` to make signatures deterministic, so the
    # nbf/exp claims sit in the past relative to wall clock. We're verifying
    # the signature + claim shape, not freshness, so disable time checks.
    claims = jwt.decode(
        raw,
        public_key,
        algorithms=[alg],
        options={"verify_aud": False, "verify_exp": False, "verify_nbf": False},
    )
    header = jwt.get_unverified_header(raw)
    return header, claims


# ---- signing ---------------------------------------------------------------


class TestSigning:
    def test_ed25519_jwt(self):
        pem, public_key = _ed25519_pem()
        session = fake_session([FakeResponse(200, json_body={"accounts": []})])
        adapter = _adapter_with(session, now=1234567890)

        adapter.execute("coinbase.list_accounts", {}, _credentials(pem))

        headers = session.request.call_args.kwargs["headers"]
        header, claims = _decoded_token(headers, public_key, "EdDSA")

        assert header["alg"] == "EdDSA"
        assert header["kid"] == KEY_NAME
        assert header["typ"] == "JWT"
        assert header["nonce"]
        assert claims["sub"] == KEY_NAME
        assert claims["iss"] == "cdp"
        assert claims["nbf"] == 1234567890
        assert claims["exp"] == 1234567890 + 120
        # uri is METHOD host/path with NO query string.
        assert claims["uri"] == f"GET {API_HOST}/api/v3/brokerage/accounts"

    def test_ecdsa_p256_jwt(self):
        pem, public_key = _ecdsa_p256_pem()
        session = fake_session([FakeResponse(200, json_body={"accounts": []})])
        adapter = _adapter_with(session, now=1234567890)

        adapter.execute("coinbase.list_accounts", {}, _credentials(pem))

        headers = session.request.call_args.kwargs["headers"]
        header, claims = _decoded_token(headers, public_key, "ES256")

        assert header["alg"] == "ES256"
        assert claims["iss"] == "cdp"

    def test_post_uri_path_excludes_body_and_query(self):
        pem, public_key = _ed25519_pem()
        session = fake_session([FakeResponse(200, json_body={"success": True})])
        adapter = _adapter_with(session, now=1234567890)

        body = {
            "client_order_id": "abc",
            "product_id": "BTC-USD",
            "side": "BUY",
            "order_configuration": {"market_market_ioc": {"quote_size": "10"}},
        }
        adapter.execute("coinbase.create_order", body, _credentials(pem))

        headers = session.request.call_args.kwargs["headers"]
        _, claims = _decoded_token(headers, public_key, "EdDSA")
        assert claims["uri"] == f"POST {API_HOST}/api/v3/brokerage/orders"

    def test_unsupported_key_curve_rejected(self):
        sk = ec.generate_private_key(ec.SECP384R1())
        pem = sk.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ).decode()
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("coinbase.list_accounts", {}, _credentials(pem))
        assert exc.value.code == INVALID_TOKEN
        assert "P-256" in exc.value.message

    def test_garbage_private_key_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "coinbase.list_accounts",
                {},
                {"key_name": KEY_NAME, "private_key": "not a pem"},
            )
        assert exc.value.code == INVALID_TOKEN

    def test_missing_credentials(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("coinbase.list_accounts", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_pem_with_literal_backslash_n_is_normalised(self):
        """Coinbase's downloadable JSON stores the PEM with literal `\\n`.
        Users pasting that value verbatim used to hit InvalidByte(0, 92).
        Adapter now unescapes when no real newlines are present."""
        pem, _ = _ed25519_pem()
        json_style_pem = pem.replace("\n", "\\n")
        assert "\n" not in json_style_pem
        assert "\\n" in json_style_pem

        session = fake_session([FakeResponse(200, json_body={"accounts": []})])
        adapter = _adapter_with(session, now=1234567890)
        adapter.execute("coinbase.list_accounts", {}, _credentials(json_style_pem))
        # No exception = the unescape worked and the JWT signed.


# ---- accounts / products ---------------------------------------------------


def _creds() -> dict:
    """Most call-level tests don't care about the signing detail; reuse one
    generated Ed25519 key across them."""
    pem, _ = _ed25519_pem()
    return _credentials(pem)


class TestAccounts:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "accounts": [
                            {
                                "uuid": "u1",
                                "name": "BTC Wallet",
                                "currency": "BTC",
                                "available_balance": {
                                    "value": "0.5",
                                    "currency": "BTC",
                                },
                                "hold": {"value": "0", "currency": "BTC"},
                                "active": True,
                            }
                        ],
                        "has_next": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("coinbase.list_accounts", {}, _creds())
        assert result["accounts"][0]["available"] == "0.5"

    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"account": {"uuid": "u1", "currency": "USD"}}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "coinbase.get_account", {"account_uuid": "u1"}, _creds()
        )
        assert result["account"]["uuid"] == "u1"


class TestProducts:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"products": [{"product_id": "BTC-USD"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("coinbase.list_products", {}, _creds())
        assert result["products"][0]["product_id"] == "BTC-USD"

    def test_book(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "pricebook": {"product_id": "BTC-USD", "bids": [], "asks": []}
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "coinbase.get_product_book",
            {"product_id": "BTC-USD"},
            _creds(),
        )
        assert result["book"]["product_id"] == "BTC-USD"


# ---- orders ----------------------------------------------------------------


class TestOrders:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "orders": [
                            {
                                "order_id": "o1",
                                "product_id": "BTC-USD",
                                "side": "BUY",
                                "status": "FILLED",
                                "filled_size": "0.001",
                            }
                        ],
                        "has_next": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "coinbase.list_orders",
            {"product_id": "BTC-USD"},
            _creds(),
        )
        assert result["orders"][0]["order_id"] == "o1"

    def test_create_returns_id_on_success(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": True,
                        "success_response": {"order_id": "newid"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "coinbase.create_order",
            {
                "client_order_id": "c1",
                "product_id": "BTC-USD",
                "side": "BUY",
                "order_configuration": {"market_market_ioc": {"quote_size": "10"}},
            },
            _creds(),
        )
        assert result["order_id"] == "newid"
        assert result["success"] is True

    def test_create_bad_side(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "coinbase.create_order",
                {
                    "client_order_id": "c1",
                    "product_id": "BTC-USD",
                    "side": "long",
                    "order_configuration": {},
                },
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_cancel(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [{"success": True, "order_id": "o1"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "coinbase.cancel_orders", {"order_ids": ["o1"]}, _creds()
        )
        assert result["results"][0]["order_id"] == "o1"

    def test_cancel_no_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("coinbase.cancel_orders", {"order_ids": []}, _creds())
        assert exc.value.code == BAD_REQUEST


# ---- request capture helpers -----------------------------------------------


def _call(capability: str, params: dict, body: dict, status: int = 200):
    session = fake_session([FakeResponse(status, json_body=body)])
    result = _adapter_with(session).execute(capability, params, _creds())
    kwargs = session.request.call_args.kwargs
    method, url = session.request.call_args.args
    sent = json.loads(kwargs["data"]) if kwargs.get("data") else None
    return result, method, url, kwargs.get("params"), sent


V3 = f"{API_BASE}/api/v3/brokerage"


# ---- verify ----------------------------------------------------------------


class TestVerify:
    def test_verify_only_lists_accounts(self):
        session = fake_session([FakeResponse(200, json_body={"accounts": []})])
        result = _adapter_with(session).verify(_creds())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "coinbase.list_accounts"
        session.request.assert_called_once()
        assert session.request.call_args.args == ("GET", f"{V3}/accounts")
        assert session.request.call_args.kwargs["params"] == {"limit": "1"}

    def test_verify_rejected_key_never_falls_back(self):
        session = fake_session([FakeResponse(401)])
        result = _adapter_with(session).verify(_creds())
        assert result["verified"] is False
        assert result["error_code"] == "INVALID_TOKEN"
        session.request.assert_called_once()

    def test_verify_probe_is_declared_and_not_destructive(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "coinbase.list_accounts"
        )
        assert not cap.get("destructive")


# ---- path safety -----------------------------------------------------------


class TestPathSegments:
    @pytest.mark.parametrize("bad", ["../accounts", "a/b", "x?y=1", "..", "a#b"])
    def test_rejects_unsafe_segments(self, bad):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("coinbase.get_order", {"order_id": bad}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_segment_is_percent_encoded(self):
        _, _, url, _, _ = _call(
            "coinbase.get_product", {"product_id": "BTC USD"}, {"product_id": "x"}
        )
        assert url == f"{V3}/products/BTC%20USD"

    def test_jwt_uri_matches_encoded_path(self):
        pem, public_key = _ed25519_pem()
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "coinbase.get_product", {"product_id": "A B"}, _credentials(pem)
        )
        _, claims = _decoded_token(
            session.request.call_args.kwargs["headers"], public_key, "EdDSA"
        )
        assert claims["uri"] == f"GET {API_HOST}/api/v3/brokerage/products/A%20B"


# ---- products (extended) ---------------------------------------------------


class TestProductsExtended:
    def test_list_products_new_filters_and_bool_encoding(self):
        result, method, url, query, _ = _call(
            "coinbase.list_products",
            {
                "product_type": "FUTURE",
                "contract_expiry_type": "PERPETUAL",
                "get_all_products": True,
                "get_tradability_status": False,
                "cursor": "c1",
            },
            {"products": [], "num_products": 0, "pagination": {"has_next": False}},
        )
        assert (method, url) == ("GET", f"{V3}/products")
        assert query["contract_expiry_type"] == "PERPETUAL"
        assert query["get_all_products"] == "true"
        assert query["get_tradability_status"] == "false"
        assert query["cursor"] == "c1"
        assert result["pagination"] == {"has_next": False}

    def test_list_products_repeats_product_ids(self):
        _, _, url, query, _ = _call(
            "coinbase.list_products",
            {"product_ids": ["BTC-USD", "ETH-USD"]},
            {"products": []},
        )
        assert url == f"{V3}/products"
        assert query["product_ids"] == ["BTC-USD", "ETH-USD"]

    def test_get_product(self):
        result, method, url, query, _ = _call(
            "coinbase.get_product",
            {"product_id": "BTC-USD", "get_tradability_status": True},
            {"product_id": "BTC-USD", "price": "60000"},
        )
        assert (method, url) == ("GET", f"{V3}/products/BTC-USD")
        assert query == {"get_tradability_status": "true"}
        assert result["product"]["price"] == "60000"

    def test_book_aggregation(self):
        result, _, url, query, _ = _call(
            "coinbase.get_product_book",
            {"product_id": "BTC-USD", "aggregation_price_increment": "1"},
            {
                "pricebook": {},
                "last": "60000",
                "mid_market": "60000.5",
                "spread_bps": "0.2",
                "spread_absolute": "1",
            },
        )
        assert url == f"{V3}/product_book"
        assert query["aggregation_price_increment"] == "1"
        assert result["last"] == "60000"
        assert result["mid_market"] == "60000.5"
        assert result["spread_bps"] == "0.2"
        assert result["spread_absolute"] == "1"

    def test_best_bid_ask_repeats_product_ids(self):
        result, method, url, query, _ = _call(
            "coinbase.get_best_bid_ask",
            {"product_ids": ["BTC-USD", "ETH-USD"]},
            {"pricebooks": [{"product_id": "BTC-USD"}]},
        )
        assert (method, url) == ("GET", f"{V3}/best_bid_ask")
        assert query["product_ids"] == ["BTC-USD", "ETH-USD"]
        assert result["pricebooks"][0]["product_id"] == "BTC-USD"

    def test_candles(self):
        result, method, url, query, _ = _call(
            "coinbase.get_product_candles",
            {
                "product_id": "BTC-USD",
                "start": "1700000000",
                "end": "1700003600",
                "granularity": "ONE_HOUR",
                "limit": 999,
            },
            {"candles": [{"start": "1700000000", "close": "1"}]},
        )
        assert url == f"{V3}/products/BTC-USD/candles"
        assert query == {
            "start": "1700000000",
            "end": "1700003600",
            "granularity": "ONE_HOUR",
            "limit": "350",
        }
        assert result["candles"][0]["close"] == "1"

    def test_candles_requires_range(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "coinbase.get_product_candles", {"product_id": "BTC-USD"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_market_trades(self):
        result, _, url, query, _ = _call(
            "coinbase.get_market_trades",
            {"product_id": "BTC-USD", "limit": 5, "start": "1"},
            {"trades": [{"trade_id": "t1"}], "best_bid": "1", "best_ask": "2"},
        )
        assert url == f"{V3}/products/BTC-USD/ticker"
        assert query == {"limit": "5", "start": "1"}
        assert result["best_ask"] == "2"
        assert result["trades"][0]["trade_id"] == "t1"


# ---- orders (extended) -----------------------------------------------------


class TestOrdersExtended:
    def test_list_orders_new_filters(self):
        _, _, url, query, _ = _call(
            "coinbase.list_orders",
            {
                "order_side": "SELL",
                "product_ids": ["BTC-USD"],
                "sort_by": "LIMIT_PRICE",
            },
            {"orders": [], "has_next": False},
        )
        assert url == f"{V3}/orders/historical/batch"
        assert query["order_side"] == "SELL"
        assert query["product_ids"] == ["BTC-USD"]
        assert query["sort_by"] == "LIMIT_PRICE"

    def test_list_orders_product_id_joins_product_ids(self):
        _, _, _, query, _ = _call(
            "coinbase.list_orders",
            {"product_id": "ETH-USD", "product_ids": ["BTC-USD"]},
            {"orders": []},
        )
        assert query["product_ids"] == ["BTC-USD", "ETH-USD"]
        assert "product_id" not in query

    @pytest.mark.parametrize(
        "given,sent",
        [("OPEN", ["OPEN"]), (["OPEN", "PENDING"], ["OPEN", "PENDING"])],
    )
    def test_list_orders_order_status_repeats(self, given, sent):
        _, _, _, query, _ = _call(
            "coinbase.list_orders", {"order_status": given}, {"orders": []}
        )
        assert query["order_status"] == sent

    def test_create_order_passes_optional_fields(self):
        _, _, _, _, sent = _call(
            "coinbase.create_order",
            {
                "client_order_id": "c1",
                "product_id": "BIT-28JUL23-CDE",
                "side": "BUY",
                "order_configuration": {"market_market_ioc": {"base_size": "1"}},
                "leverage": "2",
                "margin_type": "CROSS",
                "preview_id": "p1",
            },
            {"success": True, "success_response": {"order_id": "o"}},
        )
        assert sent["leverage"] == "2"
        assert sent["margin_type"] == "CROSS"
        assert sent["preview_id"] == "p1"
        assert sent["client_order_id"] == "c1"

    def test_get_order(self):
        result, method, url, _, _ = _call(
            "coinbase.get_order",
            {"order_id": "o1"},
            {"order": {"order_id": "o1", "status": "OPEN", "extra": "x"}},
        )
        assert (method, url) == ("GET", f"{V3}/orders/historical/o1")
        assert result["order"]["status"] == "OPEN"
        assert "extra" not in result["order"]

    def test_get_order_client_order_id(self):
        _, _, _, query, _ = _call(
            "coinbase.get_order",
            {"order_id": "o1", "client_order_id": "c1"},
            {"order": {"order_id": "o1"}},
        )
        assert query == {"client_order_id": "c1"}

    def test_list_fills(self):
        result, _, url, query, _ = _call(
            "coinbase.list_fills",
            {"order_ids": ["o1"], "limit": 5000, "cursor": "c"},
            {"fills": [{"entry_id": "f1"}], "cursor": "next"},
        )
        assert url == f"{V3}/orders/historical/fills"
        assert query == {"limit": "1000", "order_ids": ["o1"], "cursor": "c"}
        assert result == {"fills": [{"entry_id": "f1"}], "cursor": "next"}

    def test_preview_order(self):
        result, method, url, _, sent = _call(
            "coinbase.preview_order",
            {
                "product_id": "BTC-USD",
                "side": "BUY",
                "order_configuration": {"market_market_ioc": {"quote_size": "10"}},
            },
            {"preview_id": "p1", "commission_total": "0.1"},
        )
        assert (method, url) == ("POST", f"{V3}/orders/preview")
        assert sent["side"] == "BUY"
        assert result["preview"]["preview_id"] == "p1"

    def test_preview_order_bad_side(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "coinbase.preview_order",
                {"product_id": "BTC-USD", "side": "x", "order_configuration": {}},
                _creds(),
            )

    @pytest.mark.parametrize(
        "capability,path",
        [
            ("coinbase.edit_order", "/orders/edit"),
            ("coinbase.preview_edit_order", "/orders/edit_preview"),
        ],
    )
    def test_edit_and_preview(self, capability, path):
        _, method, url, _, sent = _call(
            capability,
            {"order_id": "o1", "price": 100, "size": "0.1", "stop_price": "90"},
            {"success": True, "errors": []},
        )
        assert (method, url) == ("POST", f"{V3}{path}")
        assert sent == {
            "order_id": "o1",
            "price": "100",
            "size": "0.1",
            "stop_price": "90",
        }

    def test_edit_requires_price_and_size(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("coinbase.edit_order", {"order_id": "o1"}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_close_position(self):
        result, method, url, _, sent = _call(
            "coinbase.close_position",
            {"client_order_id": "c1", "product_id": "BIT-28JUL23-CDE", "size": 1},
            {"success": True, "success_response": {"order_id": "o9"}},
        )
        assert (method, url) == ("POST", f"{V3}/orders/close_position")
        assert sent == {
            "client_order_id": "c1",
            "product_id": "BIT-28JUL23-CDE",
            "size": "1",
        }
        assert result["order_id"] == "o9"

    def test_close_position_requires_client_order_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("coinbase.close_position", {"product_id": "BIT"}, _creds())


# ---- portfolios ------------------------------------------------------------


class TestPortfolios:
    def test_list(self):
        result, _, url, query, _ = _call(
            "coinbase.list_portfolios",
            {"portfolio_type": "DEFAULT"},
            {"portfolios": [{"uuid": "p1"}]},
        )
        assert url == f"{V3}/portfolios"
        assert query == {"portfolio_type": "DEFAULT"}
        assert result["portfolios"][0]["uuid"] == "p1"

    def test_create(self):
        result, method, url, _, sent = _call(
            "coinbase.create_portfolio",
            {"name": "Bots"},
            {"portfolio": {"uuid": "p2", "name": "Bots"}},
        )
        assert (method, url) == ("POST", f"{V3}/portfolios")
        assert sent == {"name": "Bots"}
        assert result["portfolio"]["uuid"] == "p2"

    def test_breakdown(self):
        result, _, url, query, _ = _call(
            "coinbase.get_portfolio_breakdown",
            {"portfolio_uuid": "p1", "currency": "EUR"},
            {"breakdown": {"portfolio": {"uuid": "p1"}}},
        )
        assert url == f"{V3}/portfolios/p1"
        assert query == {"currency": "EUR"}
        assert result["breakdown"]["portfolio"]["uuid"] == "p1"

    def test_edit(self):
        _, method, url, _, sent = _call(
            "coinbase.edit_portfolio",
            {"portfolio_uuid": "p1", "name": "New"},
            {"portfolio": {"uuid": "p1"}},
        )
        assert (method, url) == ("PUT", f"{V3}/portfolios/p1")
        assert sent == {"name": "New"}

    def test_delete(self):
        session = fake_session([FakeResponse(200, json_body={})])
        result = _adapter_with(session).execute(
            "coinbase.delete_portfolio", {"portfolio_uuid": "p1"}, _creds()
        )
        assert session.request.call_args.args == ("DELETE", f"{V3}/portfolios/p1")
        assert result == {"deleted": True, "portfolio_uuid": "p1"}

    def test_move_funds(self):
        result, method, url, _, sent = _call(
            "coinbase.move_portfolio_funds",
            {
                "value": "10",
                "currency": "USD",
                "source_portfolio_uuid": "a",
                "target_portfolio_uuid": "b",
            },
            {"source_portfolio_uuid": "a", "target_portfolio_uuid": "b"},
        )
        assert (method, url) == ("POST", f"{V3}/portfolios/move_funds")
        assert sent["funds"] == {"value": "10", "currency": "USD"}
        assert result["target_portfolio_uuid"] == "b"

    def test_move_funds_is_not_retried(self):
        session = fake_session([FakeResponse(500), FakeResponse(200, json_body={})])
        with pytest.raises(ExecutionError):
            _adapter_with(session).execute(
                "coinbase.move_portfolio_funds",
                {
                    "value": "10",
                    "currency": "USD",
                    "source_portfolio_uuid": "a",
                    "target_portfolio_uuid": "b",
                },
                _creds(),
            )
        session.request.assert_called_once()

    def test_create_is_not_retried(self):
        session = fake_session([FakeResponse(500), FakeResponse(200, json_body={})])
        with pytest.raises(ExecutionError):
            _adapter_with(session).execute(
                "coinbase.create_portfolio", {"name": "Bot"}, _creds()
            )
        session.request.assert_called_once()

    def test_edit_still_retries(self):
        session = fake_session(
            [FakeResponse(500), FakeResponse(200, json_body={"portfolio": {}})]
        )
        _adapter_with(session).execute(
            "coinbase.edit_portfolio", {"portfolio_uuid": "p1", "name": "B"}, _creds()
        )
        assert session.request.call_count == 2

    def test_reads_still_retry(self):
        session = fake_session(
            [FakeResponse(500), FakeResponse(200, json_body={"portfolios": []})]
        )
        result = _adapter_with(session).execute(
            "coinbase.list_portfolios", {}, _creds()
        )
        assert result == {"portfolios": []}
        assert session.request.call_count == 2

    def test_move_funds_same_portfolio_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "coinbase.move_portfolio_funds",
                {
                    "value": "1",
                    "currency": "USD",
                    "source_portfolio_uuid": "a",
                    "target_portfolio_uuid": "a",
                },
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- futures ---------------------------------------------------------------


class TestFutures:
    @pytest.mark.parametrize(
        "capability,path,body,key",
        [
            (
                "coinbase.get_futures_balance_summary",
                "/cfm/balance_summary",
                {"balance_summary": {"cfm_usd_balance": {"value": "1"}}},
                "balance_summary",
            ),
            (
                "coinbase.list_futures_positions",
                "/cfm/positions",
                {"positions": [{"product_id": "BIT"}]},
                "positions",
            ),
            (
                "coinbase.list_futures_sweeps",
                "/cfm/sweeps",
                {"sweeps": [{"id": "s1"}]},
                "sweeps",
            ),
            (
                "coinbase.get_intraday_margin_setting",
                "/cfm/intraday/margin_setting",
                {"setting": "INTRADAY_MARGIN_SETTING_STANDARD"},
                "setting",
            ),
        ],
    )
    def test_reads(self, capability, path, body, key):
        result, method, url, _, _ = _call(capability, {}, body)
        assert (method, url) == ("GET", f"{V3}{path}")
        assert result[key] == body[key]

    def test_get_position(self):
        result, _, url, _, _ = _call(
            "coinbase.get_futures_position",
            {"product_id": "BIT-28JUL23-CDE"},
            {"position": {"product_id": "BIT-28JUL23-CDE"}},
        )
        assert url == f"{V3}/cfm/positions/BIT-28JUL23-CDE"
        assert result["position"]["product_id"] == "BIT-28JUL23-CDE"

    def test_schedule_sweep(self):
        result, method, url, _, sent = _call(
            "coinbase.schedule_futures_sweep",
            {"usd_amount": 25},
            {"success": True},
        )
        assert (method, url) == ("POST", f"{V3}/cfm/sweeps/schedule")
        assert sent == {"usd_amount": "25"}
        assert result == {"success": True}

    def test_cancel_sweep(self):
        session = fake_session([FakeResponse(200, json_body={"success": True})])
        result = _adapter_with(session).execute(
            "coinbase.cancel_futures_sweep", {}, _creds()
        )
        assert session.request.call_args.args == ("DELETE", f"{V3}/cfm/sweeps")
        assert result == {"success": True}

    def test_set_margin_setting(self):
        result, method, url, _, sent = _call(
            "coinbase.set_intraday_margin_setting",
            {"setting": "INTRADAY_MARGIN_SETTING_INTRADAY"},
            {},
        )
        assert (method, url) == ("POST", f"{V3}/cfm/intraday/margin_setting")
        assert sent == {"setting": "INTRADAY_MARGIN_SETTING_INTRADAY"}
        assert result == {"setting": "INTRADAY_MARGIN_SETTING_INTRADAY"}

    def test_set_margin_setting_rejects_unknown(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "coinbase.set_intraday_margin_setting", {"setting": "MAX"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_margin_window(self):
        result, _, url, query, _ = _call(
            "coinbase.get_current_margin_window",
            {"margin_profile_type": "MARGIN_PROFILE_TYPE_RETAIL_REGULAR"},
            {
                "margin_window": {
                    "margin_window_type": "FCM_MARGIN_WINDOW_TYPE_OVERNIGHT"
                }
            },
        )
        assert url == f"{V3}/cfm/intraday/current_margin_window"
        assert query == {"margin_profile_type": "MARGIN_PROFILE_TYPE_RETAIL_REGULAR"}
        assert result["margin_window"]["margin_window_type"].endswith("OVERNIGHT")


# ---- fees / converts / payment methods / key / time ------------------------


class TestMisc:
    def test_transaction_summary(self):
        result, _, url, query, _ = _call(
            "coinbase.get_transaction_summary",
            {"product_type": "SPOT"},
            {"total_volume": 100, "fee_tier": {"pricing_tier": "1"}},
        )
        assert url == f"{V3}/transaction_summary"
        assert query == {"product_type": "SPOT"}
        assert result["summary"]["fee_tier"]["pricing_tier"] == "1"

    def test_convert_quote(self):
        result, method, url, _, sent = _call(
            "coinbase.create_convert_quote",
            {"from_account": "usd-acct", "to_account": "usdc-acct", "amount": 10},
            {"trade": {"id": "t1", "status": "TRADE_STATUS_CREATED"}},
        )
        assert (method, url) == ("POST", f"{V3}/convert/quote")
        assert sent == {
            "from_account": "usd-acct",
            "to_account": "usdc-acct",
            "amount": "10",
        }
        assert result["trade"]["id"] == "t1"

    def test_get_convert_trade(self):
        result, method, url, query, _ = _call(
            "coinbase.get_convert_trade",
            {"trade_id": "t1", "from_account": "a", "to_account": "b"},
            {"trade": {"id": "t1"}},
        )
        assert (method, url) == ("GET", f"{V3}/convert/trade/t1")
        assert query == {"from_account": "a", "to_account": "b"}
        assert result["trade"]["id"] == "t1"

    def test_commit_convert_trade(self):
        result, method, url, _, sent = _call(
            "coinbase.commit_convert_trade",
            {"trade_id": "t1", "from_account": "a", "to_account": "b"},
            {"trade": {"id": "t1", "status": "TRADE_STATUS_COMPLETED"}},
        )
        assert (method, url) == ("POST", f"{V3}/convert/trade/t1")
        assert sent == {"from_account": "a", "to_account": "b"}
        assert result["trade"]["status"] == "TRADE_STATUS_COMPLETED"

    def test_list_payment_methods(self):
        result, _, url, _, _ = _call(
            "coinbase.list_payment_methods",
            {},
            {"payment_methods": [{"id": "pm1", "type": "ACH"}]},
        )
        assert url == f"{V3}/payment_methods"
        assert result["payment_methods"][0]["id"] == "pm1"

    def test_get_payment_method(self):
        result, _, url, _, _ = _call(
            "coinbase.get_payment_method",
            {"payment_method_id": "pm1"},
            {"payment_method": {"id": "pm1"}},
        )
        assert url == f"{V3}/payment_methods/pm1"
        assert result["payment_method"]["id"] == "pm1"

    def test_key_permissions(self):
        result, _, url, _, _ = _call(
            "coinbase.get_api_key_permissions",
            {},
            {
                "can_view": True,
                "can_trade": False,
                "can_transfer": False,
                "portfolio_uuid": "p1",
                "portfolio_type": "DEFAULT",
            },
        )
        assert url == f"{V3}/key_permissions"
        assert result["can_view"] is True
        assert result["portfolio_uuid"] == "p1"

    def test_server_time(self):
        result, _, url, _, _ = _call(
            "coinbase.get_server_time",
            {},
            {"iso": "2026-01-01T00:00:00Z", "epochSeconds": "1", "epochMillis": "1000"},
        )
        assert url == f"{V3}/time"
        assert result == {
            "iso": "2026-01-01T00:00:00Z",
            "epoch_seconds": "1",
            "epoch_millis": "1000",
        }


# ---- capability declarations -----------------------------------------------


class TestCapabilities:
    def test_every_capability_has_a_handler_and_scope(self):
        adapter = CoinbaseAdapter()
        scoped = {
            c for s in CAPABILITIES[0]["scope_options"] for c in s["capabilities"]
        }
        for cap in CAPABILITIES:
            cid = cap["capability_id"]
            assert cid in scoped, cid
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cid, {}, {})
            assert "unknown capability" not in exc.value.message

    def test_param_descriptions_are_short(self):
        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"].get("properties", {}).items():
                desc = prop.get("description", "")
                assert len(desc) <= 100, (cap["capability_id"], name)

    def test_enum_from_targets_exist(self):
        from constellation_connector.servicer import _validate_enum_from_references

        _validate_enum_from_references(CAPABILITIES)


# ---- Coinbase App (v2) -----------------------------------------------------


V2 = f"{API_BASE}/v2"
IDEM = "df087dce-92a8-45cf-b112-60aad22c0976"


def _page(items, next_after=None):
    next_uri = (
        f"/v2/accounts?limit=25&starting_after={next_after}" if next_after else None
    )
    return {"data": items, "pagination": {"next_uri": next_uri, "limit": 25}}


class TestAppAccounts:
    def test_current_user(self):
        result, method, url, _, _ = _call(
            "coinbase.get_current_user", {}, {"data": {"id": "u1", "name": "Sam"}}
        )
        assert (method, url) == ("GET", f"{V2}/user")
        assert result["user"]["id"] == "u1"

    def test_list_accounts_paginates(self):
        result, _, url, query, _ = _call(
            "coinbase.list_app_accounts",
            {"limit": 500, "starting_after": "a0", "include_available_to_send": True},
            _page([{"id": "a1"}], next_after="a1"),
        )
        assert url == f"{V2}/accounts"
        assert query == {
            "limit": "100",
            "starting_after": "a0",
            "include_available_to_send": "true",
        }
        assert result == {
            "accounts": [{"id": "a1"}],
            "has_next": True,
            "next_starting_after": "a1",
        }

    def test_list_accounts_last_page(self):
        result, _, _, query, _ = _call("coinbase.list_app_accounts", {}, _page([]))
        assert query == {"limit": "25"}
        assert result["has_next"] is False
        assert result["next_starting_after"] is None

    def test_get_account(self):
        result, _, url, _, _ = _call(
            "coinbase.get_app_account", {"account_id": "a1"}, {"data": {"id": "a1"}}
        )
        assert url == f"{V2}/accounts/a1"
        assert result["account"]["id"] == "a1"

    def test_v2_jwt_uri(self):
        pem, public_key = _ecdsa_p256_pem()
        session = fake_session([FakeResponse(200, json_body={"data": {}})])
        _adapter_with(session).execute(
            "coinbase.get_app_account", {"account_id": "a1"}, _credentials(pem)
        )
        _, claims = _decoded_token(
            session.request.call_args.kwargs["headers"], public_key, "ES256"
        )
        assert claims["uri"] == f"GET {API_HOST}/v2/accounts/a1"

    def test_account_id_is_path_checked(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "coinbase.list_transactions", {"account_id": "../user"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST


class TestAppAddresses:
    def test_create(self):
        result, method, url, _, sent = _call(
            "coinbase.create_address",
            {"account_id": "a1", "name": "cold", "network": "base"},
            {"data": {"id": "ad1", "address": "0xabc"}},
        )
        assert (method, url) == ("POST", f"{V2}/accounts/a1/addresses")
        assert sent == {"name": "cold", "network": "base"}
        assert result["address"]["address"] == "0xabc"

    def test_list(self):
        result, _, url, _, _ = _call(
            "coinbase.list_addresses", {"account_id": "a1"}, _page([{"id": "ad1"}])
        )
        assert url == f"{V2}/accounts/a1/addresses"
        assert result["addresses"][0]["id"] == "ad1"

    def test_get(self):
        result, _, url, _, _ = _call(
            "coinbase.get_address",
            {"account_id": "a1", "address_id": "ad1"},
            {"data": {"id": "ad1"}},
        )
        assert url == f"{V2}/accounts/a1/addresses/ad1"
        assert result["address"]["id"] == "ad1"

    def test_transactions(self):
        result, _, url, _, _ = _call(
            "coinbase.list_address_transactions",
            {"account_id": "a1", "address_id": "ad1", "order": "asc"},
            _page([{"id": "t1"}]),
        )
        assert url == f"{V2}/accounts/a1/addresses/ad1/transactions"
        assert result["transactions"][0]["id"] == "t1"


class TestAppTransactions:
    SEND = {"account_id": "a1", "to": "0xabc", "amount": 0.5, "currency": "ETH"}

    def test_send(self):
        result, method, url, _, sent = _call(
            "coinbase.send_money",
            {**self.SEND, "idem": IDEM, "network": "base"},
            {"data": {"id": "t1", "status": "pending"}},
            status=201,
        )
        assert (method, url) == ("POST", f"{V2}/accounts/a1/transactions")
        assert sent == {
            "type": "send",
            "to": "0xabc",
            "amount": "0.5",
            "currency": "ETH",
            "idem": IDEM,
            "network": "base",
        }
        assert result["transaction"]["status"] == "pending"

    def test_send_requires_idem(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("coinbase.send_money", self.SEND, _creds())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    @pytest.mark.parametrize("bad", ["nope", IDEM.upper(), IDEM.replace("-", "")])
    def test_send_rejects_bad_idem(self, bad):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("coinbase.send_money", {**self.SEND, "idem": bad}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_send_schema_requires_idem(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "coinbase.send_money"
        )
        assert "idem" in cap["parameter_schema"]["required"]
        assert cap["destructive"] is True

    def test_list(self):
        result, _, url, query, _ = _call(
            "coinbase.list_transactions",
            {"account_id": "a1", "limit": 10},
            _page([{"id": "t1"}]),
        )
        assert url == f"{V2}/accounts/a1/transactions"
        assert query == {"limit": "10"}
        assert result["transactions"][0]["id"] == "t1"

    def test_get(self):
        result, _, url, _, _ = _call(
            "coinbase.get_transaction",
            {"account_id": "a1", "transaction_id": "t1"},
            {"data": {"id": "t1"}},
        )
        assert url == f"{V2}/accounts/a1/transactions/t1"
        assert result["transaction"]["id"] == "t1"


class TestAppFiat:
    @pytest.mark.parametrize(
        "capability,kind,key",
        [
            ("coinbase.deposit_funds", "deposits", "deposit"),
            ("coinbase.withdraw_funds", "withdrawals", "withdrawal"),
        ],
    )
    def test_create_defaults_to_uncommitted(self, capability, kind, key):
        result, method, url, _, sent = _call(
            capability,
            {
                "account_id": "usd",
                "amount": "10.00",
                "currency": "USD",
                "payment_method": "pm1",
            },
            {"transfer": {"id": "x1", "committed": False}},
        )
        assert (method, url) == ("POST", f"{V2}/accounts/usd/{kind}")
        assert sent == {
            "amount": "10.00",
            "currency": "USD",
            "payment_method": "pm1",
            "commit": False,
        }
        assert result[key]["id"] == "x1"

    @pytest.mark.parametrize(
        "capability,kind,id_param,key",
        [
            ("coinbase.commit_deposit", "deposits", "deposit_id", "deposit"),
            (
                "coinbase.commit_withdrawal",
                "withdrawals",
                "withdrawal_id",
                "withdrawal",
            ),
        ],
    )
    def test_commit(self, capability, kind, id_param, key):
        result, method, url, _, sent = _call(
            capability,
            {"account_id": "usd", id_param: "x1"},
            {"transfer": {"id": "x1", "committed": True}},
        )
        assert (method, url) == ("POST", f"{V2}/accounts/usd/{kind}/x1/commit")
        assert sent is None
        assert result[key]["committed"] is True

    @pytest.mark.parametrize(
        "capability,kind,key",
        [
            ("coinbase.list_deposits", "deposits", "deposits"),
            ("coinbase.list_withdrawals", "withdrawals", "withdrawals"),
        ],
    )
    def test_list(self, capability, kind, key):
        result, _, url, _, _ = _call(
            capability, {"account_id": "usd"}, _page([{"id": "x1"}])
        )
        assert url == f"{V2}/accounts/usd/{kind}"
        assert result[key][0]["id"] == "x1"

    @pytest.mark.parametrize(
        "capability,kind",
        [
            ("coinbase.deposit_funds", "deposits"),
            ("coinbase.withdraw_funds", "withdrawals"),
        ],
    )
    def test_committed_create_is_not_retried(self, capability, kind):
        session = fake_session([FakeResponse(500), FakeResponse(201, json_body={})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                capability,
                {
                    "account_id": "usd",
                    "amount": "10.00",
                    "currency": "USD",
                    "payment_method": "pm1",
                    "commit": True,
                },
                _creds(),
            )
        assert exc.value.code == "UPSTREAM_ERROR"
        session.request.assert_called_once()
        assert session.request.call_args.args == (
            "POST",
            f"{V2}/accounts/usd/{kind}",
        )

    @pytest.mark.parametrize(
        "capability,id_param",
        [
            ("coinbase.commit_deposit", "deposit_id"),
            ("coinbase.commit_withdrawal", "withdrawal_id"),
        ],
    )
    def test_commit_is_not_retried(self, capability, id_param):
        session = fake_session([FakeResponse(503), FakeResponse(200, json_body={})])
        with pytest.raises(ExecutionError):
            _adapter_with(session).execute(
                capability, {"account_id": "usd", id_param: "x1"}, _creds()
            )
        session.request.assert_called_once()

    @pytest.mark.parametrize(
        "capability,kind,id_param,key",
        [
            ("coinbase.get_deposit", "deposits", "deposit_id", "deposit"),
            ("coinbase.get_withdrawal", "withdrawals", "withdrawal_id", "withdrawal"),
        ],
    )
    def test_get(self, capability, kind, id_param, key):
        result, _, url, _, _ = _call(
            capability, {"account_id": "usd", id_param: "x1"}, {"data": {"id": "x1"}}
        )
        assert url == f"{V2}/accounts/usd/{kind}/x1"
        assert result[key]["id"] == "x1"


class TestAppData:
    def test_fiat_currencies(self):
        result, _, url, _, _ = _call(
            "coinbase.list_fiat_currencies", {}, {"data": [{"id": "USD"}]}
        )
        assert url == f"{V2}/currencies"
        assert result["currencies"][0]["id"] == "USD"

    def test_crypto_currencies(self):
        result, _, url, _, _ = _call(
            "coinbase.list_crypto_currencies", {}, {"data": [{"code": "BTC"}]}
        )
        assert url == f"{V2}/currencies/crypto"
        assert result["currencies"][0]["code"] == "BTC"

    def test_exchange_rates(self):
        result, _, url, query, _ = _call(
            "coinbase.get_exchange_rates",
            {"currency": "BTC"},
            {"data": {"currency": "BTC", "rates": {"USD": "60000"}}},
        )
        assert url == f"{V2}/exchange-rates"
        assert query == {"currency": "BTC"}
        assert result == {"currency": "BTC", "rates": {"USD": "60000"}}

    @pytest.mark.parametrize("side", ["buy", "sell", "spot"])
    def test_prices(self, side):
        result, _, url, _, _ = _call(
            f"coinbase.get_{side}_price",
            {"currency_pair": "BTC-USD"},
            {"data": {"base": "BTC", "currency": "USD", "amount": "60000"}},
        )
        assert url == f"{V2}/prices/BTC-USD/{side}"
        assert result == {"base": "BTC", "currency": "USD", "amount": "60000"}

    def test_spot_price_date(self):
        _, _, _, query, _ = _call(
            "coinbase.get_spot_price",
            {"currency_pair": "BTC-USD", "date": "2024-01-01"},
            {"data": {}},
        )
        assert query == {"date": "2024-01-01"}

    @pytest.mark.parametrize(
        "bad", ["BTC", "BTC/USD", "../x-y", "BTC-USD/buy", "BTC-USD\n"]
    )
    def test_price_rejects_bad_pair(self, bad):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("coinbase.get_spot_price", {"currency_pair": bad}, _creds())
        assert exc.value.code == BAD_REQUEST
