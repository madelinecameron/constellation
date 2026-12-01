"""Tests for the Shopify adapter."""

from unittest.mock import MagicMock

import pytest
import requests
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from constellation_connector.testing import FakeResponse, fake_session

from constellation_connector.servicer import _validate_enum_from_references

from adapter import (
    GQL_ROUTES,
    ROUTES,
    SINGLE_SHOT,
    ShopifyAdapter,
    _PATH_FIELD_RE,
    _ShopifyHTTPClient,
    _camel,
)
from capabilities import CAPABILITIES


CREDS = {
    "access_token": "shpat_test_token",
    "shop_domain": "test-store.myshopify.com",
}


def _adapter_with(session) -> ShopifyAdapter:
    adapter = ShopifyAdapter()
    bound = session
    adapter._http_factory = lambda base_url, session=None: _ShopifyHTTPClient(
        base_url=base_url, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


class TestHTTPErrors:
    def test_401_raises_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.list_products", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_402_raises_invalid_token(self):
        session = fake_session([FakeResponse(402, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.list_products", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_404_raises_not_found(self):
        session = fake_session([FakeResponse(404, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.get_product", {"product_id": "999"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_429_raises_rate_limited_after_retries(self):
        # initial + 3 retries
        session = fake_session(
            [FakeResponse(429, headers={"Retry-After": "0"}) for _ in range(4)]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.list_products", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_500_raises_upstream_error(self):
        session = fake_session([FakeResponse(500) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.list_products", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_422_raises_bad_request(self):
        session = fake_session(
            [FakeResponse(422, json_body={"errors": {"title": ["can't be blank"]}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.create_product", {"title": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability_raises_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_shop_domain_raises_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.list_products", {}, {"access_token": "x"})
        assert exc.value.code == BAD_REQUEST

    def test_missing_access_token_raises_invalid_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "shopify.list_products", {}, {"shop_domain": "x.myshopify.com"}
            )
        assert exc.value.code == INVALID_TOKEN


class TestListProducts:
    def test_returns_products(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "products": [
                            {"id": 1, "title": "Shirt", "vendor": "Acme"},
                            {"id": 2, "title": "Hat", "vendor": "Acme"},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "shopify.list_products", {"limit": 10, "status": "active"}, CREDS
        )
        assert len(result["products"]) == 2
        assert result["products"][0]["title"] == "Shirt"

        call_kwargs = session.request.call_args.kwargs
        assert call_kwargs["params"]["limit"] == 10
        assert call_kwargs["params"]["status"] == "active"

    def test_uses_shop_domain_in_url(self):
        session = fake_session([FakeResponse(200, json_body={"products": []})])
        adapter = _adapter_with(session)
        adapter.execute("shopify.list_products", {}, CREDS)
        called_url = session.request.call_args.args[1]
        assert "test-store.myshopify.com/admin/api/2026-10/products.json" in called_url

    def test_sends_access_token_header(self):
        session = fake_session([FakeResponse(200, json_body={"products": []})])
        adapter = _adapter_with(session)
        adapter.execute("shopify.list_products", {}, CREDS)
        headers = session.request.call_args.kwargs["headers"]
        assert headers["X-Shopify-Access-Token"] == "shpat_test_token"

    def test_extracts_next_page_info_from_link_header(self):
        link = (
            "<https://test-store.myshopify.com/admin/api/2026-10/products.json"
            '?page_info=NEXTCURSOR&limit=50>; rel="next"'
        )
        session = fake_session(
            [FakeResponse(200, json_body={"products": []}, headers={"Link": link})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("shopify.list_products", {}, CREDS)
        assert result["next_page_info"] == "NEXTCURSOR"

    def test_next_page_info_none_when_link_absent(self):
        session = fake_session([FakeResponse(200, json_body={"products": []})])
        adapter = _adapter_with(session)
        result = adapter.execute("shopify.list_products", {}, CREDS)
        assert result["next_page_info"] is None

    def test_next_page_info_none_when_only_previous_link(self):
        link = (
            "<https://test-store.myshopify.com/admin/api/2026-10/products.json"
            '?page_info=PREVCURSOR&limit=50>; rel="previous"'
        )
        session = fake_session(
            [FakeResponse(200, json_body={"products": []}, headers={"Link": link})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("shopify.list_products", {}, CREDS)
        assert result["next_page_info"] is None


class TestGetProduct:
    def test_returns_product(self):
        session = fake_session(
            [FakeResponse(200, json_body={"product": {"id": 123, "title": "Shirt"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("shopify.get_product", {"product_id": "123"}, CREDS)
        assert result["product"]["id"] == 123

    def test_missing_product_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.get_product", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateProduct:
    def test_creates_product(self):
        session = fake_session(
            [FakeResponse(201, json_body={"product": {"id": 99, "title": "New Item"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "shopify.create_product",
            {
                "title": "New Item",
                "vendor": "Acme",
                "variants": [{"price": "9.99", "sku": "NEW-1"}],
            },
            CREDS,
        )
        assert result["product"]["id"] == 99

        sent_body = session.request.call_args.kwargs["json"]
        assert sent_body["product"]["title"] == "New Item"
        assert sent_body["product"]["vendor"] == "Acme"
        assert sent_body["product"]["variants"][0]["sku"] == "NEW-1"

    def test_missing_title(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.create_product", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestUpdateProduct:
    def test_updates_product(self):
        session = fake_session(
            [FakeResponse(200, json_body={"product": {"id": 123, "title": "Renamed"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "shopify.update_product",
            {"product_id": "123", "title": "Renamed", "status": "active"},
            CREDS,
        )
        assert result["product"]["title"] == "Renamed"

        sent_body = session.request.call_args.kwargs["json"]
        assert sent_body["product"]["id"] == "123"
        assert sent_body["product"]["status"] == "active"


class TestDeleteProduct:
    def test_deletes_product(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "shopify.delete_product",
            {"product_id": "123"},
            CREDS,
        )
        assert result == {"deleted": True, "product_id": "123"}
        method = session.request.call_args.args[0]
        assert method == "DELETE"

    def test_missing_product_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.delete_product", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListVariants:
    def test_returns_variants(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"variants": [{"id": 11, "sku": "V1"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "shopify.list_variants",
            {"product_id": "999", "limit": 10},
            CREDS,
        )
        assert result["variants"][0]["sku"] == "V1"
        url = session.request.call_args.args[1]
        assert "/products/999/variants.json" in url

    def test_missing_product_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.list_variants", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetVariant:
    def test_returns_variant(self):
        session = fake_session(
            [FakeResponse(200, json_body={"variant": {"id": 11, "sku": "V1"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("shopify.get_variant", {"variant_id": "11"}, CREDS)
        assert result["variant"]["sku"] == "V1"


class TestUpdateVariant:
    def test_updates_variant_partial(self):
        session = fake_session(
            [FakeResponse(200, json_body={"variant": {"id": 11, "price": "12.50"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "shopify.update_variant",
            {"variant_id": "11", "price": "12.50", "sku": "V1"},
            CREDS,
        )
        assert result["variant"]["price"] == "12.50"
        sent = session.request.call_args.kwargs["json"]["variant"]
        assert sent["price"] == "12.50"
        assert sent["sku"] == "V1"
        assert "barcode" not in sent


class TestCancelOrder:
    def test_cancels_order(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"order": {"id": 1001, "cancelled_at": "now"}}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "shopify.cancel_order",
            {"order_id": "1001", "reason": "customer"},
            CREDS,
        )
        assert result["order"]["id"] == 1001
        body = session.request.call_args.kwargs["json"]
        assert body["reason"] == "customer"


class TestCancelFulfillment:
    def test_cancels_fulfillment(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"fulfillment": {"id": 5001, "status": "cancelled"}}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "shopify.cancel_fulfillment",
            {"fulfillment_id": "5001"},
            CREDS,
        )
        assert result["fulfillment"]["status"] == "cancelled"


class TestRefundOrder:
    def test_refunds_order(self):
        session = fake_session(
            [FakeResponse(201, json_body={"refund": {"id": 7001, "currency": "USD"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "shopify.refund_order",
            {
                "order_id": "1001",
                "refund": {"currency": "USD", "notify": True},
            },
            CREDS,
        )
        assert result["refund"]["id"] == 7001
        body = session.request.call_args.kwargs["json"]
        assert body["refund"]["currency"] == "USD"


class TestListOrders:
    def test_returns_orders_with_filters(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "orders": [
                            {"id": 1001, "name": "#1001", "financial_status": "paid"}
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "shopify.list_orders",
            {
                "status": "open",
                "financial_status": "paid",
                "fulfillment_status": "unshipped",
            },
            CREDS,
        )
        assert len(result["orders"]) == 1
        sent_params = session.request.call_args.kwargs["params"]
        assert sent_params["status"] == "open"
        assert sent_params["financial_status"] == "paid"
        assert sent_params["fulfillment_status"] == "unshipped"

    def test_defaults_status_to_any(self):
        session = fake_session([FakeResponse(200, json_body={"orders": []})])
        adapter = _adapter_with(session)
        adapter.execute("shopify.list_orders", {}, CREDS)
        assert session.request.call_args.kwargs["params"]["status"] == "any"


class TestGetOrder:
    def test_returns_order(self):
        session = fake_session(
            [FakeResponse(200, json_body={"order": {"id": 1001, "name": "#1001"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("shopify.get_order", {"order_id": "1001"}, CREDS)
        assert result["order"]["name"] == "#1001"

    def test_missing_order_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.get_order", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFulfillOrder:
    def test_fulfills_with_explicit_structure(self):
        session = fake_session(
            [
                FakeResponse(
                    201, json_body={"fulfillment": {"id": 5001, "status": "success"}}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "shopify.fulfill_order",
            {
                "order_id": "1001",
                "line_items_by_fulfillment_order": [{"fulfillment_order_id": 9001}],
                "tracking_info": {"number": "TRACK123", "company": "UPS"},
            },
            CREDS,
        )
        assert result["fulfillment"]["id"] == 5001

        sent_body = session.request.call_args.kwargs["json"]
        assert sent_body["fulfillment"]["tracking_info"]["number"] == "TRACK123"
        assert sent_body["fulfillment"]["notify_customer"] is True

    def test_fulfills_all_when_structure_omitted(self):
        # First call: GET fulfillment_orders -> two open FOs.
        # Second call: POST /fulfillments.json -> fulfillment created.
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "fulfillment_orders": [
                            {"id": 9001, "status": "open"},
                            {"id": 9002, "status": "open"},
                        ]
                    },
                ),
                FakeResponse(201, json_body={"fulfillment": {"id": 5002}}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "shopify.fulfill_order",
            {"order_id": "1001", "notify_customer": False},
            CREDS,
        )
        assert result["fulfillment"]["id"] == 5002

        post_call = session.request.call_args_list[1]
        sent_body = post_call.kwargs["json"]
        sent_fo_ids = [
            entry["fulfillment_order_id"]
            for entry in sent_body["fulfillment"]["line_items_by_fulfillment_order"]
        ]
        assert sent_fo_ids == [9001, 9002]
        assert sent_body["fulfillment"]["notify_customer"] is False

    def test_no_fulfillment_orders_raises_not_found(self):
        session = fake_session(
            [FakeResponse(200, json_body={"fulfillment_orders": []})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.fulfill_order", {"order_id": "1001"}, CREDS)
        assert exc.value.code == NOT_FOUND


class TestListCustomers:
    def test_returns_customers(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"customers": [{"id": 1, "email": "a@example.com"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("shopify.list_customers", {}, CREDS)
        assert result["customers"][0]["email"] == "a@example.com"

    def test_ids_are_comma_joined(self):
        session = fake_session([FakeResponse(200, json_body={"customers": []})])
        adapter = _adapter_with(session)
        adapter.execute("shopify.list_customers", {"ids": ["1", "2", "3"]}, CREDS)
        assert session.request.call_args.kwargs["params"]["ids"] == "1,2,3"


class TestGetCustomer:
    def test_returns_customer(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"customer": {"id": 7, "email": "x@example.com"}}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("shopify.get_customer", {"customer_id": "7"}, CREDS)
        assert result["customer"]["id"] == 7

    def test_missing_customer_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.get_customer", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListInventoryLevels:
    def test_returns_levels_by_location(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "inventory_levels": [
                            {
                                "inventory_item_id": 10,
                                "location_id": 100,
                                "available": 5,
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "shopify.list_inventory_levels",
            {"location_ids": ["100", "200"]},
            CREDS,
        )
        assert result["inventory_levels"][0]["available"] == 5
        assert session.request.call_args.kwargs["params"]["location_ids"] == "100,200"

    def test_returns_levels_by_inventory_item(self):
        session = fake_session([FakeResponse(200, json_body={"inventory_levels": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "shopify.list_inventory_levels",
            {"inventory_item_ids": ["10", "11"]},
            CREDS,
        )
        assert (
            session.request.call_args.kwargs["params"]["inventory_item_ids"] == "10,11"
        )

    def test_missing_filters_raises_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.list_inventory_levels", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_verify_gets_shop_once(self):
        session = fake_session([FakeResponse(200, json_body={"shop": {"id": 1}})])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "shopify.get_shop"
        assert session.request.call_count == 1
        method, url, kwargs = _last_call(session)
        assert method == "GET"
        assert url == "https://test-store.myshopify.com/admin/api/2026-10/shop.json"
        assert kwargs["headers"]["X-Shopify-Access-Token"] == "shpat_test_token"

    def test_verify_401_has_no_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"errors": "Invalid API key or access token"})]
        )
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_read_only(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "shopify.get_shop")
        assert not cap.get("destructive")


_ORIGINAL_CAPABILITIES = {
    "shopify.list_products",
    "shopify.get_product",
    "shopify.create_product",
    "shopify.update_product",
    "shopify.delete_product",
    "shopify.list_variants",
    "shopify.get_variant",
    "shopify.update_variant",
    "shopify.list_orders",
    "shopify.get_order",
    "shopify.cancel_order",
    "shopify.cancel_fulfillment",
    "shopify.refund_order",
    "shopify.fulfill_order",
    "shopify.list_customers",
    "shopify.get_customer",
    "shopify.list_inventory_levels",
}


def _walk_props(schema):
    for name, prop in schema.get("properties", {}).items():
        yield name, prop
        if prop.get("type") == "object":
            yield from _walk_props(prop)


class TestCapabilityDeclarations:
    def test_ids_are_unique(self):
        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))

    def test_every_capability_has_a_handler(self):
        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as e:
                assert "unknown capability" not in e.message, cap["capability_id"]

    def test_every_scoped_capability_is_under_its_scope_option(self):
        options = {}
        for cap in CAPABILITIES:
            for option in cap.get("scope_options", []):
                assert option["scope"] not in options, option["scope"]
                options[option["scope"]] = set(option["capabilities"])
        for cap in CAPABILITIES:
            for scope in cap["required_scopes"]:
                assert cap["capability_id"] in options.get(scope, set()), (
                    cap["capability_id"],
                    scope,
                )

    def test_every_capability_declares_a_scope(self):
        unscoped = [
            c["capability_id"] for c in CAPABILITIES if not c["required_scopes"]
        ]
        assert unscoped == []

    def test_unscoped_shopify_calls_use_constellation_shop_scopes(self):
        caps = {c["capability_id"]: c for c in CAPABILITIES}
        assert caps["shopify.get_shop"]["required_scopes"] == ["shop_settings"]
        assert caps["shopify.list_webhooks"]["required_scopes"] == ["shop_settings"]
        assert caps["shopify.create_webhook"]["required_scopes"] == ["shop_admin"]
        assert caps["shopify.cancel_bulk_operation"]["required_scopes"] == [
            "shop_admin"
        ]

    def test_enum_references_resolve(self):
        _validate_enum_from_references(CAPABILITIES)

    def test_writes_are_not_read_only(self):
        prefixes = (
            "shopify.create_",
            "shopify.update_",
            "shopify.delete_",
            "shopify.cancel_",
            "shopify.refund_",
            "shopify.fulfill_",
        )
        for cap in CAPABILITIES:
            if cap["capability_id"].startswith(prefixes):
                assert cap["effect"] in ("write", "destructive"), cap["capability_id"]

    def test_new_parameter_descriptions_follow_conventions(self):
        for cap in CAPABILITIES:
            assert len(cap["description"]) <= 100, cap["capability_id"]
            if cap["capability_id"] in _ORIGINAL_CAPABILITIES:
                continue
            for name, prop in _walk_props(cap["parameter_schema"]):
                desc = prop.get("description", "")
                where = (cap["capability_id"], name)
                assert desc, where
                assert len(desc) <= 100, where
                assert "—" not in desc and "–" not in desc, where
            for text in [cap["description"]]:
                assert "—" not in text and "–" not in text, cap["capability_id"]


class TestPathValidation:
    def test_non_numeric_id_rejected_before_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.get_product", {"product_id": "../shop"}, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_trailing_newline_id_rejected(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("shopify.get_product", {"product_id": "123\n"}, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


def _last_call(session):
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


class TestStore:
    def test_get_shop(self):
        session = fake_session([FakeResponse(200, json_body={"shop": {"id": 1}})])
        result = _adapter_with(session).execute("shopify.get_shop", {}, CREDS)
        assert result == {"shop": {"id": 1}}
        method, url, _ = _last_call(session)
        assert method == "GET"
        assert url.endswith("/admin/api/2026-10/shop.json")

    def test_list_currencies(self):
        session = fake_session(
            [FakeResponse(200, json_body={"currencies": [{"currency": "EUR"}]})]
        )
        result = _adapter_with(session).execute("shopify.list_currencies", {}, CREDS)
        assert result["currencies"][0]["currency"] == "EUR"
        assert _last_call(session)[1].endswith("/currencies.json")


class TestLocations:
    def test_list_locations(self):
        session = fake_session(
            [FakeResponse(200, json_body={"locations": [{"id": 5, "name": "WH"}]})]
        )
        result = _adapter_with(session).execute("shopify.list_locations", {}, CREDS)
        assert result["locations"][0]["name"] == "WH"
        assert result["next_page_info"] is None
        assert _last_call(session)[1].endswith("/locations.json")

    def test_get_location(self):
        session = fake_session([FakeResponse(200, json_body={"location": {"id": 5}})])
        result = _adapter_with(session).execute(
            "shopify.get_location", {"location_id": "5"}, CREDS
        )
        assert result["location"]["id"] == 5
        assert _last_call(session)[1].endswith("/locations/5.json")

    def test_get_location_missing_body_raises_not_found(self):
        session = fake_session([FakeResponse(200, json_body={})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "shopify.get_location", {"location_id": "5"}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    def test_count_locations(self):
        session = fake_session([FakeResponse(200, json_body={"count": 3})])
        result = _adapter_with(session).execute("shopify.count_locations", {}, CREDS)
        assert result == {"count": 3}
        assert _last_call(session)[1].endswith("/locations/count.json")

    def test_list_location_inventory_levels_paginates(self):
        link = (
            "<https://test-store.myshopify.com/admin/api/2026-10/locations/5/"
            'inventory_levels.json?page_info=NXT>; rel="next"'
        )
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"inventory_levels": [{"available": 2}]},
                    headers={"Link": link},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "shopify.list_location_inventory_levels",
            {"location_id": "5", "limit": 20},
            CREDS,
        )
        assert result["next_page_info"] == "NXT"
        _, url, kwargs = _last_call(session)
        assert url.endswith("/locations/5/inventory_levels.json")
        assert kwargs["params"] == {"limit": 20}


class TestInventoryItems:
    def test_list_inventory_items_joins_ids(self):
        session = fake_session(
            [FakeResponse(200, json_body={"inventory_items": [{"id": 1}]})]
        )
        result = _adapter_with(session).execute(
            "shopify.list_inventory_items", {"ids": ["1", "2"]}, CREDS
        )
        assert result["inventory_items"] == [{"id": 1}]
        _, url, kwargs = _last_call(session)
        assert url.endswith("/inventory_items.json")
        assert kwargs["params"]["ids"] == "1,2"

    def test_list_inventory_items_page_info_drops_ids(self):
        session = fake_session([FakeResponse(200, json_body={"inventory_items": []})])
        _adapter_with(session).execute(
            "shopify.list_inventory_items",
            {"ids": ["1"], "page_info": "CUR"},
            CREDS,
        )
        assert _last_call(session)[2]["params"] == {"limit": 50, "page_info": "CUR"}

    def test_list_inventory_items_requires_ids(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "shopify.list_inventory_items", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_inventory_items_caps_ids(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "shopify.list_inventory_items",
                {"ids": [str(i) for i in range(101)]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_inventory_item(self):
        session = fake_session(
            [FakeResponse(200, json_body={"inventory_item": {"id": 9, "sku": "A"}})]
        )
        result = _adapter_with(session).execute(
            "shopify.get_inventory_item", {"inventory_item_id": "9"}, CREDS
        )
        assert result["inventory_item"]["sku"] == "A"
        assert _last_call(session)[1].endswith("/inventory_items/9.json")

    def test_update_inventory_item_partial(self):
        session = fake_session(
            [FakeResponse(200, json_body={"inventory_item": {"id": 9, "cost": "4.50"}})]
        )
        result = _adapter_with(session).execute(
            "shopify.update_inventory_item",
            {"inventory_item_id": "9", "cost": "4.50", "tracked": False},
            CREDS,
        )
        assert result["inventory_item"]["cost"] == "4.50"
        method, url, kwargs = _last_call(session)
        assert method == "PUT"
        assert url.endswith("/inventory_items/9.json")
        assert kwargs["json"] == {
            "inventory_item": {"id": "9", "cost": "4.50", "tracked": False}
        }


class TestInventoryLevels:
    def test_adjust(self):
        session = fake_session(
            [FakeResponse(200, json_body={"inventory_level": {"available": 7}})]
        )
        result = _adapter_with(session).execute(
            "shopify.adjust_inventory_level",
            {"inventory_item_id": "9", "location_id": "5", "available_adjustment": -3},
            CREDS,
        )
        assert result["inventory_level"]["available"] == 7
        method, url, kwargs = _last_call(session)
        assert method == "POST"
        assert url.endswith("/inventory_levels/adjust.json")
        assert kwargs["json"] == {
            "inventory_item_id": 9,
            "location_id": 5,
            "available_adjustment": -3,
        }

    def test_adjust_rejects_non_integer(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "shopify.adjust_inventory_level",
                {
                    "inventory_item_id": "9",
                    "location_id": "5",
                    "available_adjustment": "3",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_set(self):
        session = fake_session(
            [FakeResponse(200, json_body={"inventory_level": {"available": 10}})]
        )
        _adapter_with(session).execute(
            "shopify.set_inventory_level",
            {
                "inventory_item_id": "9",
                "location_id": "5",
                "available": 10,
                "disconnect_if_necessary": True,
            },
            CREDS,
        )
        _, url, kwargs = _last_call(session)
        assert url.endswith("/inventory_levels/set.json")
        assert kwargs["json"]["available"] == 10
        assert kwargs["json"]["disconnect_if_necessary"] is True

    def test_set_requires_available(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "shopify.set_inventory_level",
                {"inventory_item_id": "9", "location_id": "5"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_connect(self):
        session = fake_session(
            [FakeResponse(201, json_body={"inventory_level": {"location_id": 5}})]
        )
        result = _adapter_with(session).execute(
            "shopify.connect_inventory_level",
            {"inventory_item_id": "9", "location_id": "5"},
            CREDS,
        )
        assert result["inventory_level"]["location_id"] == 5
        assert _last_call(session)[1].endswith("/inventory_levels/connect.json")

    def test_delete(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter_with(session).execute(
            "shopify.delete_inventory_level",
            {"inventory_item_id": "9", "location_id": "5"},
            CREDS,
        )
        assert result == {"deleted": True, "inventory_item_id": 9, "location_id": 5}
        method, url, kwargs = _last_call(session)
        assert method == "DELETE"
        assert url.endswith("/inventory_levels.json")
        assert kwargs["params"] == {"inventory_item_id": 9, "location_id": 5}


def _case(cap, params, method, path, body=None, query=None, response=None, result=None):
    return pytest.param(
        cap, params, method, path, body, query, response, result, id=cap
    )


def _run_case(cap, params, method, path, body, query, response, result):
    status = 204 if response is None else 200
    session = fake_session([FakeResponse(status, json_body=response)])
    out = _adapter_with(session).execute(cap, params, CREDS)
    sent_method, url, kwargs = _last_call(session)
    assert sent_method == method
    assert url == f"https://test-store.myshopify.com/admin/api/2026-10{path}"
    if body is not None:
        assert kwargs["json"] == body
    if query is not None:
        assert kwargs["params"] == query
    if result is not None:
        assert out == result


CATALOG_CASES = [
    _case(
        "shopify.count_products",
        {"vendor": "Acme", "published_status": "published"},
        "GET",
        "/products/count.json",
        query={"vendor": "Acme", "published_status": "published"},
        response={"count": 4},
        result={"count": 4},
    ),
    _case(
        "shopify.list_custom_collections",
        {"ids": ["1", "2"], "title": "Sale"},
        "GET",
        "/custom_collections.json",
        query={"limit": 50, "ids": "1,2", "title": "Sale"},
        response={"custom_collections": [{"id": 1}]},
        result={"custom_collections": [{"id": 1}], "next_page_info": None},
    ),
    _case(
        "shopify.get_custom_collection",
        {"custom_collection_id": "4"},
        "GET",
        "/custom_collections/4.json",
        response={"custom_collection": {"id": 4}},
        result={"custom_collection": {"id": 4}},
    ),
    _case(
        "shopify.count_custom_collections",
        {},
        "GET",
        "/custom_collections/count.json",
        response={"count": 2},
        result={"count": 2},
    ),
    _case(
        "shopify.create_custom_collection",
        {"title": "Sale", "collects": [{"product_id": 1}]},
        "POST",
        "/custom_collections.json",
        body={"custom_collection": {"title": "Sale", "collects": [{"product_id": 1}]}},
        response={"custom_collection": {"id": 4}},
    ),
    _case(
        "shopify.update_custom_collection",
        {"custom_collection_id": "4", "published": False},
        "PUT",
        "/custom_collections/4.json",
        body={"custom_collection": {"published": False}},
        response={"custom_collection": {"id": 4}},
    ),
    _case(
        "shopify.delete_custom_collection",
        {"custom_collection_id": "4"},
        "DELETE",
        "/custom_collections/4.json",
        result={"deleted": True, "custom_collection_id": "4"},
    ),
    _case(
        "shopify.list_smart_collections",
        {"handle": "sale"},
        "GET",
        "/smart_collections.json",
        query={"limit": 50, "handle": "sale"},
        response={"smart_collections": []},
    ),
    _case(
        "shopify.get_smart_collection",
        {"smart_collection_id": "5"},
        "GET",
        "/smart_collections/5.json",
        response={"smart_collection": {"id": 5}},
        result={"smart_collection": {"id": 5}},
    ),
    _case(
        "shopify.count_smart_collections",
        {"product_id": "1"},
        "GET",
        "/smart_collections/count.json",
        query={"product_id": "1"},
        response={"count": 1},
    ),
    _case(
        "shopify.create_smart_collection",
        {
            "title": "Sale",
            "rules": [{"column": "tag", "relation": "equals", "condition": "sale"}],
            "disjunctive": False,
        },
        "POST",
        "/smart_collections.json",
        body={
            "smart_collection": {
                "title": "Sale",
                "rules": [{"column": "tag", "relation": "equals", "condition": "sale"}],
                "disjunctive": False,
            }
        },
        response={"smart_collection": {"id": 5}},
    ),
    _case(
        "shopify.update_smart_collection",
        {"smart_collection_id": "5", "title": "New"},
        "PUT",
        "/smart_collections/5.json",
        body={"smart_collection": {"title": "New"}},
        response={"smart_collection": {"id": 5}},
    ),
    _case(
        "shopify.delete_smart_collection",
        {"smart_collection_id": "5"},
        "DELETE",
        "/smart_collections/5.json",
        result={"deleted": True, "smart_collection_id": "5"},
    ),
    _case(
        "shopify.reorder_smart_collection",
        {"smart_collection_id": "5", "product_ids": ["2", "1"], "sort_order": "manual"},
        "PUT",
        "/smart_collections/5/order.json",
        query={"products[]": ["2", "1"], "sort_order": "manual"},
        result={"reordered": True, "smart_collection_id": "5"},
    ),
    _case(
        "shopify.get_collection",
        {"collection_id": "5"},
        "GET",
        "/collections/5.json",
        response={"collection": {"id": 5}},
        result={"collection": {"id": 5}},
    ),
    _case(
        "shopify.list_collection_products",
        {"collection_id": "5", "limit": 10},
        "GET",
        "/collections/5/products.json",
        query={"limit": 10},
        response={"products": [{"id": 1}]},
        result={"products": [{"id": 1}], "next_page_info": None},
    ),
    _case(
        "shopify.list_collects",
        {"since_id": "9"},
        "GET",
        "/collects.json",
        query={"limit": 50, "since_id": "9"},
        response={"collects": [{"id": 10}]},
    ),
    _case(
        "shopify.get_collect",
        {"collect_id": "10"},
        "GET",
        "/collects/10.json",
        response={"collect": {"id": 10}},
        result={"collect": {"id": 10}},
    ),
    _case(
        "shopify.count_collects",
        {},
        "GET",
        "/collects/count.json",
        response={"count": 3},
        result={"count": 3},
    ),
    _case(
        "shopify.create_collect",
        {"product_id": "1", "collection_id": "4"},
        "POST",
        "/collects.json",
        body={"collect": {"product_id": "1", "collection_id": "4"}},
        response={"collect": {"id": 10}},
        result={"collect": {"id": 10}},
    ),
    _case(
        "shopify.delete_collect",
        {"collect_id": "10"},
        "DELETE",
        "/collects/10.json",
        result={"deleted": True, "collect_id": "10"},
    ),
]


ORDER_CASES = [
    _case(
        "shopify.count_orders",
        {"status": "open", "created_at_min": "2026-01-01T00:00:00Z"},
        "GET",
        "/orders/count.json",
        query={"status": "open", "created_at_min": "2026-01-01T00:00:00Z"},
        response={"count": 12},
        result={"count": 12},
    ),
    _case(
        "shopify.create_order",
        {"line_items": [{"variant_id": 7, "quantity": 1}], "send_receipt": False},
        "POST",
        "/orders.json",
        body={
            "order": {
                "line_items": [{"variant_id": 7, "quantity": 1}],
                "send_receipt": False,
            }
        },
        response={"order": {"id": 100}},
        result={"order": {"id": 100}},
    ),
    _case(
        "shopify.update_order",
        {"order_id": "100", "note": "gift", "tags": "vip"},
        "PUT",
        "/orders/100.json",
        body={"order": {"note": "gift", "tags": "vip"}},
        response={"order": {"id": 100}},
    ),
    _case(
        "shopify.delete_order",
        {"order_id": "100"},
        "DELETE",
        "/orders/100.json",
        result={"deleted": True, "order_id": "100"},
    ),
    _case(
        "shopify.close_order",
        {"order_id": "100"},
        "POST",
        "/orders/100/close.json",
        body={},
        response={"order": {"id": 100, "closed_at": "x"}},
        result={"order": {"id": 100, "closed_at": "x"}},
    ),
    _case(
        "shopify.reopen_order",
        {"order_id": "100"},
        "POST",
        "/orders/100/open.json",
        body={},
        response={"order": {"id": 100}},
    ),
    _case(
        "shopify.list_order_transactions",
        {"order_id": "100", "in_shop_currency": True},
        "GET",
        "/orders/100/transactions.json",
        query={"in_shop_currency": True},
        response={"transactions": [{"id": 1}]},
        result={"transactions": [{"id": 1}], "next_page_info": None},
    ),
    _case(
        "shopify.get_order_transaction",
        {"order_id": "100", "transaction_id": "1"},
        "GET",
        "/orders/100/transactions/1.json",
        response={"transaction": {"id": 1}},
        result={"transaction": {"id": 1}},
    ),
    _case(
        "shopify.count_order_transactions",
        {"order_id": "100"},
        "GET",
        "/orders/100/transactions/count.json",
        response={"count": 2},
    ),
    _case(
        "shopify.create_order_transaction",
        {"order_id": "100", "kind": "capture", "amount": "10.00", "parent_id": "1"},
        "POST",
        "/orders/100/transactions.json",
        body={"transaction": {"kind": "capture", "amount": "10.00", "parent_id": "1"}},
        response={"transaction": {"id": 2}},
        result={"transaction": {"id": 2}},
    ),
    _case(
        "shopify.list_order_refunds",
        {"order_id": "100"},
        "GET",
        "/orders/100/refunds.json",
        query={"limit": 50},
        response={"refunds": [{"id": 8}]},
        result={"refunds": [{"id": 8}], "next_page_info": None},
    ),
    _case(
        "shopify.get_order_refund",
        {"order_id": "100", "refund_id": "8"},
        "GET",
        "/orders/100/refunds/8.json",
        response={"refund": {"id": 8}},
        result={"refund": {"id": 8}},
    ),
    _case(
        "shopify.calculate_refund",
        {"order_id": "100", "shipping": {"full_refund": True}},
        "POST",
        "/orders/100/refunds/calculate.json",
        body={"refund": {"shipping": {"full_refund": True}}},
        response={"refund": {"transactions": []}},
        result={"refund": {"transactions": []}},
    ),
    _case(
        "shopify.list_abandoned_checkouts",
        {"status": "open"},
        "GET",
        "/checkouts.json",
        query={"limit": 50, "status": "open"},
        response={"checkouts": [{"id": 1}]},
    ),
    _case(
        "shopify.count_abandoned_checkouts",
        {},
        "GET",
        "/checkouts/count.json",
        response={"count": 5},
        result={"count": 5},
    ),
    _case(
        "shopify.list_tender_transactions",
        {"order": "processed_at DESC"},
        "GET",
        "/tender_transactions.json",
        query={"limit": 50, "order": "processed_at DESC"},
        response={"tender_transactions": [{"id": 1}]},
    ),
    _case(
        "shopify.list_draft_orders",
        {"status": "open"},
        "GET",
        "/draft_orders.json",
        query={"limit": 50, "status": "open"},
        response={"draft_orders": [{"id": 3}]},
        result={"draft_orders": [{"id": 3}], "next_page_info": None},
    ),
    _case(
        "shopify.get_draft_order",
        {"draft_order_id": "3"},
        "GET",
        "/draft_orders/3.json",
        response={"draft_order": {"id": 3}},
        result={"draft_order": {"id": 3}},
    ),
    _case(
        "shopify.count_draft_orders",
        {"status": "completed"},
        "GET",
        "/draft_orders/count.json",
        query={"status": "completed"},
        response={"count": 1},
    ),
    _case(
        "shopify.create_draft_order",
        {"line_items": [{"title": "Custom", "price": "5.00", "quantity": 1}]},
        "POST",
        "/draft_orders.json",
        body={
            "draft_order": {
                "line_items": [{"title": "Custom", "price": "5.00", "quantity": 1}]
            }
        },
        response={"draft_order": {"id": 3}},
    ),
    _case(
        "shopify.update_draft_order",
        {"draft_order_id": "3", "note": "rush"},
        "PUT",
        "/draft_orders/3.json",
        body={"draft_order": {"note": "rush"}},
        response={"draft_order": {"id": 3}},
    ),
    _case(
        "shopify.delete_draft_order",
        {"draft_order_id": "3"},
        "DELETE",
        "/draft_orders/3.json",
        result={"deleted": True, "draft_order_id": "3"},
    ),
    _case(
        "shopify.complete_draft_order",
        {"draft_order_id": "3", "payment_pending": True},
        "PUT",
        "/draft_orders/3/complete.json",
        query={"payment_pending": True},
        response={"draft_order": {"id": 3, "status": "completed"}},
        result={"draft_order": {"id": 3, "status": "completed"}},
    ),
    _case(
        "shopify.send_draft_order_invoice",
        {"draft_order_id": "3", "subject": "Your invoice"},
        "POST",
        "/draft_orders/3/send_invoice.json",
        body={"draft_order_invoice": {"subject": "Your invoice"}},
        response={"draft_order_invoice": {"to": "a@b.test"}},
        result={"draft_order_invoice": {"to": "a@b.test"}},
    ),
]


FULFILLMENT_CASES = [
    _case(
        "shopify.list_order_fulfillment_orders",
        {"order_id": "100"},
        "GET",
        "/orders/100/fulfillment_orders.json",
        response={"fulfillment_orders": [{"id": 20}]},
        result={"fulfillment_orders": [{"id": 20}], "next_page_info": None},
    ),
    _case(
        "shopify.get_fulfillment_order",
        {"fulfillment_order_id": "20"},
        "GET",
        "/fulfillment_orders/20.json",
        response={"fulfillment_order": {"id": 20}},
        result={"fulfillment_order": {"id": 20}},
    ),
    _case(
        "shopify.cancel_fulfillment_order",
        {"fulfillment_order_id": "20"},
        "POST",
        "/fulfillment_orders/20/cancel.json",
        body={},
        response={
            "fulfillment_order": {"id": 20},
            "replacement_fulfillment_order": {"id": 21},
        },
        result={
            "fulfillment_order": {"id": 20},
            "replacement_fulfillment_order": {"id": 21},
        },
    ),
    _case(
        "shopify.hold_fulfillment_order",
        {"fulfillment_order_id": "20", "reason": "other", "reason_notes": "check"},
        "POST",
        "/fulfillment_orders/20/hold.json",
        body={"fulfillment_hold": {"reason": "other", "reason_notes": "check"}},
        response={"fulfillment_order": {"id": 20, "status": "on_hold"}},
        result={"fulfillment_order": {"id": 20, "status": "on_hold"}},
    ),
    _case(
        "shopify.release_fulfillment_order_hold",
        {"fulfillment_order_id": "20"},
        "POST",
        "/fulfillment_orders/20/release_hold.json",
        body={},
        response={"fulfillment_order": {"id": 20}},
    ),
    _case(
        "shopify.move_fulfillment_order",
        {"fulfillment_order_id": "20", "new_location_id": "5"},
        "POST",
        "/fulfillment_orders/20/move.json",
        body={"fulfillment_order": {"new_location_id": "5"}},
        response={"moved_fulfillment_order": {"id": 22}},
        result={"moved_fulfillment_order": {"id": 22}},
    ),
    _case(
        "shopify.list_fulfillment_order_move_locations",
        {"fulfillment_order_id": "20"},
        "GET",
        "/fulfillment_orders/20/locations_for_move.json",
        response={"locations_for_move": [{"location": {"id": 5}}]},
    ),
    _case(
        "shopify.open_fulfillment_order",
        {"fulfillment_order_id": "20"},
        "POST",
        "/fulfillment_orders/20/open.json",
        body={},
        response={"fulfillment_order": {"id": 20}},
    ),
    _case(
        "shopify.reschedule_fulfillment_order",
        {"fulfillment_order_id": "20", "new_fulfill_at": "2026-12-01T00:00:00Z"},
        "POST",
        "/fulfillment_orders/20/reschedule.json",
        body={"fulfillment_order": {"new_fulfill_at": "2026-12-01T00:00:00Z"}},
        response={"fulfillment_order": {"id": 20}},
    ),
    _case(
        "shopify.set_fulfillment_orders_deadline",
        {
            "fulfillment_order_ids": ["20", "21"],
            "fulfillment_deadline": "2026-12-01T00:00:00Z",
        },
        "POST",
        "/fulfillment_orders/set_fulfillment_orders_deadline.json",
        body={
            "fulfillment_order_ids": ["20", "21"],
            "fulfillment_deadline": "2026-12-01T00:00:00Z",
        },
        response={},
        result={},
    ),
    _case(
        "shopify.list_order_fulfillments",
        {"order_id": "100"},
        "GET",
        "/orders/100/fulfillments.json",
        query={"limit": 50},
        response={"fulfillments": [{"id": 30}]},
        result={"fulfillments": [{"id": 30}], "next_page_info": None},
    ),
    _case(
        "shopify.get_order_fulfillment",
        {"order_id": "100", "fulfillment_id": "30"},
        "GET",
        "/orders/100/fulfillments/30.json",
        response={"fulfillment": {"id": 30}},
        result={"fulfillment": {"id": 30}},
    ),
    _case(
        "shopify.count_order_fulfillments",
        {"order_id": "100"},
        "GET",
        "/orders/100/fulfillments/count.json",
        response={"count": 1},
    ),
    _case(
        "shopify.list_fulfillment_order_fulfillments",
        {"fulfillment_order_id": "20"},
        "GET",
        "/fulfillment_orders/20/fulfillments.json",
        response={"fulfillments": [{"id": 30}]},
    ),
    _case(
        "shopify.update_fulfillment_tracking",
        {
            "fulfillment_id": "30",
            "tracking_info": {"number": "1Z", "company": "UPS"},
            "notify_customer": True,
        },
        "POST",
        "/fulfillments/30/update_tracking.json",
        body={
            "fulfillment": {
                "tracking_info": {"number": "1Z", "company": "UPS"},
                "notify_customer": True,
            }
        },
        response={"fulfillment": {"id": 30}},
        result={"fulfillment": {"id": 30}},
    ),
    _case(
        "shopify.list_fulfillment_events",
        {"order_id": "100", "fulfillment_id": "30"},
        "GET",
        "/orders/100/fulfillments/30/events.json",
        response={"fulfillment_events": [{"id": 40}]},
    ),
    _case(
        "shopify.get_fulfillment_event",
        {"order_id": "100", "fulfillment_id": "30", "event_id": "40"},
        "GET",
        "/orders/100/fulfillments/30/events/40.json",
        response={"fulfillment_event": {"id": 40}},
        result={"fulfillment_event": {"id": 40}},
    ),
    _case(
        "shopify.create_fulfillment_event",
        {"order_id": "100", "fulfillment_id": "30", "status": "in_transit"},
        "POST",
        "/orders/100/fulfillments/30/events.json",
        body={"event": {"status": "in_transit"}},
        response={"fulfillment_event": {"id": 40}},
        result={"fulfillment_event": {"id": 40}},
    ),
    _case(
        "shopify.delete_fulfillment_event",
        {"order_id": "100", "fulfillment_id": "30", "event_id": "40"},
        "DELETE",
        "/orders/100/fulfillments/30/events/40.json",
        result={
            "deleted": True,
            "order_id": "100",
            "fulfillment_id": "30",
            "event_id": "40",
        },
    ),
    _case(
        "shopify.list_fulfillment_services",
        {"scope": "all"},
        "GET",
        "/fulfillment_services.json",
        query={"scope": "all"},
        response={"fulfillment_services": [{"id": 50}]},
    ),
    _case(
        "shopify.get_fulfillment_service",
        {"fulfillment_service_id": "50"},
        "GET",
        "/fulfillment_services/50.json",
        response={"fulfillment_service": {"id": 50}},
    ),
    _case(
        "shopify.create_fulfillment_service",
        {"name": "WH", "callback_url": "https://wh.test", "tracking_support": True},
        "POST",
        "/fulfillment_services.json",
        body={
            "fulfillment_service": {
                "name": "WH",
                "callback_url": "https://wh.test",
                "tracking_support": True,
            }
        },
        response={"fulfillment_service": {"id": 50}},
    ),
    _case(
        "shopify.update_fulfillment_service",
        {"fulfillment_service_id": "50", "name": "WH2"},
        "PUT",
        "/fulfillment_services/50.json",
        body={"fulfillment_service": {"name": "WH2"}},
        response={"fulfillment_service": {"id": 50}},
    ),
    _case(
        "shopify.delete_fulfillment_service",
        {"fulfillment_service_id": "50"},
        "DELETE",
        "/fulfillment_services/50.json",
        result={"deleted": True, "fulfillment_service_id": "50"},
    ),
    _case(
        "shopify.list_carrier_services",
        {},
        "GET",
        "/carrier_services.json",
        response={"carrier_services": [{"id": 60}]},
        result={"carrier_services": [{"id": 60}], "next_page_info": None},
    ),
    _case(
        "shopify.get_carrier_service",
        {"carrier_service_id": "60"},
        "GET",
        "/carrier_services/60.json",
        response={"carrier_service": {"id": 60}},
    ),
    _case(
        "shopify.create_carrier_service",
        {"name": "Rates", "callback_url": "https://rates.test"},
        "POST",
        "/carrier_services.json",
        body={
            "carrier_service": {"name": "Rates", "callback_url": "https://rates.test"}
        },
        response={"carrier_service": {"id": 60}},
    ),
    _case(
        "shopify.update_carrier_service",
        {"carrier_service_id": "60", "active": False},
        "PUT",
        "/carrier_services/60.json",
        body={"carrier_service": {"active": False}},
        response={"carrier_service": {"id": 60}},
    ),
    _case(
        "shopify.delete_carrier_service",
        {"carrier_service_id": "60"},
        "DELETE",
        "/carrier_services/60.json",
        result={"deleted": True, "carrier_service_id": "60"},
    ),
]


CUSTOMER_CASES = [
    _case(
        "shopify.search_customers",
        {"query": "email:bob@example.com"},
        "GET",
        "/customers/search.json",
        query={"limit": 50, "query": "email:bob@example.com"},
        response={"customers": [{"id": 1}]},
        result={"customers": [{"id": 1}], "next_page_info": None},
    ),
    _case(
        "shopify.count_customers",
        {},
        "GET",
        "/customers/count.json",
        response={"count": 9},
        result={"count": 9},
    ),
    _case(
        "shopify.create_customer",
        {"email": "bob@example.com", "send_email_welcome": False},
        "POST",
        "/customers.json",
        body={"customer": {"email": "bob@example.com", "send_email_welcome": False}},
        response={"customer": {"id": 1}},
        result={"customer": {"id": 1}},
    ),
    _case(
        "shopify.update_customer",
        {"customer_id": "1", "note": "vip"},
        "PUT",
        "/customers/1.json",
        body={"customer": {"note": "vip"}},
        response={"customer": {"id": 1}},
    ),
    _case(
        "shopify.delete_customer",
        {"customer_id": "1"},
        "DELETE",
        "/customers/1.json",
        result={"deleted": True, "customer_id": "1"},
    ),
    _case(
        "shopify.list_customer_orders",
        {"customer_id": "1", "status": "any"},
        "GET",
        "/customers/1/orders.json",
        query={"limit": 50, "status": "any"},
        response={"orders": [{"id": 100}]},
        result={"orders": [{"id": 100}], "next_page_info": None},
    ),
    _case(
        "shopify.send_customer_invite",
        {"customer_id": "1", "custom_message": "Welcome"},
        "POST",
        "/customers/1/send_invite.json",
        body={"customer_invite": {"custom_message": "Welcome"}},
        response={"customer_invite": {"to": "bob@example.com"}},
        result={"customer_invite": {"to": "bob@example.com"}},
    ),
    _case(
        "shopify.list_customer_addresses",
        {"customer_id": "1"},
        "GET",
        "/customers/1/addresses.json",
        query={"limit": 50},
        response={"addresses": [{"id": 2}]},
        result={"addresses": [{"id": 2}], "next_page_info": None},
    ),
    _case(
        "shopify.get_customer_address",
        {"customer_id": "1", "address_id": "2"},
        "GET",
        "/customers/1/addresses/2.json",
        response={"customer_address": {"id": 2}},
        result={"customer_address": {"id": 2}},
    ),
    _case(
        "shopify.create_customer_address",
        {"customer_id": "1", "address1": "1 Main St", "city": "Ottawa"},
        "POST",
        "/customers/1/addresses.json",
        body={"address": {"address1": "1 Main St", "city": "Ottawa"}},
        response={"customer_address": {"id": 2}},
        result={"customer_address": {"id": 2}},
    ),
    _case(
        "shopify.update_customer_address",
        {"customer_id": "1", "address_id": "2", "zip": "K1A"},
        "PUT",
        "/customers/1/addresses/2.json",
        body={"address": {"zip": "K1A"}},
        response={"customer_address": {"id": 2}},
    ),
    _case(
        "shopify.delete_customer_address",
        {"customer_id": "1", "address_id": "2"},
        "DELETE",
        "/customers/1/addresses/2.json",
        result={"deleted": True, "customer_id": "1", "address_id": "2"},
    ),
    _case(
        "shopify.bulk_delete_customer_addresses",
        {"customer_id": "1", "address_ids": ["2", "3"]},
        "PUT",
        "/customers/1/addresses/set.json",
        query={"address_ids[]": ["2", "3"], "operation": "destroy"},
        result={"deleted": True, "customer_id": "1", "address_ids": ["2", "3"]},
    ),
    _case(
        "shopify.set_default_customer_address",
        {"customer_id": "1", "address_id": "2"},
        "PUT",
        "/customers/1/addresses/2/default.json",
        response={"customer_address": {"id": 2, "default": True}},
        result={"customer_address": {"id": 2, "default": True}},
    ),
]


DISCOUNT_CASES = [
    _case(
        "shopify.list_price_rules",
        {"times_used": 0},
        "GET",
        "/price_rules.json",
        query={"limit": 50, "times_used": 0},
        response={"price_rules": [{"id": 70}]},
        result={"price_rules": [{"id": 70}], "next_page_info": None},
    ),
    _case(
        "shopify.get_price_rule",
        {"price_rule_id": "70"},
        "GET",
        "/price_rules/70.json",
        response={"price_rule": {"id": 70}},
        result={"price_rule": {"id": 70}},
    ),
    _case(
        "shopify.count_price_rules",
        {},
        "GET",
        "/price_rules/count.json",
        response={"count": 2},
    ),
    _case(
        "shopify.create_price_rule",
        {
            "title": "SUMMER10",
            "target_type": "line_item",
            "target_selection": "all",
            "allocation_method": "across",
            "value_type": "percentage",
            "value": "-10.0",
            "customer_selection": "all",
            "starts_at": "2026-06-01T00:00:00Z",
        },
        "POST",
        "/price_rules.json",
        body={
            "price_rule": {
                "title": "SUMMER10",
                "target_type": "line_item",
                "target_selection": "all",
                "allocation_method": "across",
                "value_type": "percentage",
                "value": "-10.0",
                "customer_selection": "all",
                "starts_at": "2026-06-01T00:00:00Z",
            }
        },
        response={"price_rule": {"id": 70}},
        result={"price_rule": {"id": 70}},
    ),
    _case(
        "shopify.update_price_rule",
        {"price_rule_id": "70", "usage_limit": 5},
        "PUT",
        "/price_rules/70.json",
        body={"price_rule": {"usage_limit": 5}},
        response={"price_rule": {"id": 70}},
    ),
    _case(
        "shopify.delete_price_rule",
        {"price_rule_id": "70"},
        "DELETE",
        "/price_rules/70.json",
        result={"deleted": True, "price_rule_id": "70"},
    ),
    _case(
        "shopify.list_discount_codes",
        {"price_rule_id": "70"},
        "GET",
        "/price_rules/70/discount_codes.json",
        query={"limit": 50},
        response={"discount_codes": [{"id": 71}]},
        result={"discount_codes": [{"id": 71}], "next_page_info": None},
    ),
    _case(
        "shopify.get_discount_code",
        {"price_rule_id": "70", "discount_code_id": "71"},
        "GET",
        "/price_rules/70/discount_codes/71.json",
        response={"discount_code": {"id": 71}},
        result={"discount_code": {"id": 71}},
    ),
    _case(
        "shopify.count_discount_codes",
        {"times_used_min": 1},
        "GET",
        "/discount_codes/count.json",
        query={"times_used_min": 1},
        response={"count": 3},
    ),
    _case(
        "shopify.create_discount_code",
        {"price_rule_id": "70", "code": "SUMMER10"},
        "POST",
        "/price_rules/70/discount_codes.json",
        body={"discount_code": {"code": "SUMMER10"}},
        response={"discount_code": {"id": 71}},
        result={"discount_code": {"id": 71}},
    ),
    _case(
        "shopify.update_discount_code",
        {"price_rule_id": "70", "discount_code_id": "71", "code": "FALL10"},
        "PUT",
        "/price_rules/70/discount_codes/71.json",
        body={"discount_code": {"code": "FALL10"}},
        response={"discount_code": {"id": 71}},
    ),
    _case(
        "shopify.delete_discount_code",
        {"price_rule_id": "70", "discount_code_id": "71"},
        "DELETE",
        "/price_rules/70/discount_codes/71.json",
        result={"deleted": True, "price_rule_id": "70", "discount_code_id": "71"},
    ),
    _case(
        "shopify.create_discount_code_batch",
        {"price_rule_id": "70", "discount_codes": [{"code": "A"}, {"code": "B"}]},
        "POST",
        "/price_rules/70/batch.json",
        body={"discount_codes": [{"code": "A"}, {"code": "B"}]},
        response={"discount_code_creation": {"id": 80, "status": "queued"}},
        result={"discount_code_creation": {"id": 80, "status": "queued"}},
    ),
    _case(
        "shopify.get_discount_code_batch",
        {"price_rule_id": "70", "batch_id": "80"},
        "GET",
        "/price_rules/70/batch/80.json",
        response={"discount_code_creation": {"id": 80}},
        result={"discount_code_creation": {"id": 80}},
    ),
    _case(
        "shopify.list_discount_code_batch_codes",
        {"price_rule_id": "70", "batch_id": "80"},
        "GET",
        "/price_rules/70/batch/80/discount_codes.json",
        response={"discount_codes": [{"code": "A", "errors": {}}]},
    ),
]


@pytest.mark.parametrize(
    "cap,params,method,path,body,query,response,result",
    CATALOG_CASES + ORDER_CASES + FULFILLMENT_CASES + CUSTOMER_CASES + DISCOUNT_CASES,
)
def test_route_request_and_response(
    cap, params, method, path, body, query, response, result
):
    _run_case(cap, params, method, path, body, query, response, result)


class TestRouteValidation:
    def test_every_route_matches_its_schema(self):
        caps = {c["capability_id"]: c for c in CAPABILITIES}
        for cap_id, route in ROUTES.items():
            schema = caps[cap_id]["parameter_schema"]
            props = set(schema["properties"])
            required = set(schema.get("required", []))
            path_ids = set(_PATH_FIELD_RE.findall(route.path))
            used = path_ids | set(route.fields) | set(route.filters)
            if route.kind == "list":
                used |= {"limit", "page_info"}
            assert props <= used, (cap_id, props - used)
            assert used - {"limit", "page_info"} <= props, cap_id
            assert path_ids | set(route.required) <= required, cap_id

    def test_mutating_routes_are_not_read_only(self):
        caps = {c["capability_id"]: c for c in CAPABILITIES}
        for cap_id, route in ROUTES.items():
            if route.kind not in ("send", "delete"):
                continue
            if cap_id == "shopify.calculate_refund":
                assert caps[cap_id]["effect"] == "read", cap_id
                continue
            assert caps[cap_id]["effect"] in ("write", "destructive"), cap_id

    def test_path_id_validated_before_request(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "shopify.get_order_refund",
                {"order_id": "100", "refund_id": "1/../../shop"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_required_body_field_enforced(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "shopify.create_smart_collection", {"title": "Sale"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_get_with_empty_body_raises_not_found(self):
        session = fake_session([FakeResponse(200, json_body={})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "shopify.get_draft_order", {"draft_order_id": "3"}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    def test_list_passes_back_page_info_without_filters(self):
        link = (
            "<https://test-store.myshopify.com/admin/api/2026-10/price_rules.json"
            '?page_info=NEXT>; rel="next"'
        )
        session = fake_session(
            [FakeResponse(200, json_body={"price_rules": []}, headers={"Link": link})]
        )
        result = _adapter_with(session).execute(
            "shopify.list_price_rules",
            {"page_info": "CUR", "times_used": 0},
            CREDS,
        )
        assert result["next_page_info"] == "NEXT"
        assert _last_call(session)[2]["params"] == {"limit": 50, "page_info": "CUR"}

    def test_reorder_rejects_non_numeric_product(self):
        session = fake_session([])
        with pytest.raises(ExecutionError):
            _adapter_with(session).execute(
                "shopify.reorder_smart_collection",
                {"smart_collection_id": "5", "product_ids": ["1", "x"]},
                CREDS,
            )
        session.request.assert_not_called()

    def test_bulk_address_delete_requires_ids(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "shopify.bulk_delete_customer_addresses",
                {"customer_id": "1", "address_ids": []},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


def _crud_cases(noun, base, key, create_params, filters_case):
    item_path = f"{base}/9.json"
    id_name = f"{noun}_id"
    collection_key = f"{key}s"
    return [
        _case(
            f"shopify.list_{noun}s",
            filters_case,
            "GET",
            f"{base}.json",
            query={"limit": 50, **filters_case},
            response={collection_key: [{"id": 9}]},
            result={collection_key: [{"id": 9}], "next_page_info": None},
        ),
        _case(
            f"shopify.get_{noun}",
            {id_name: "9"},
            "GET",
            item_path,
            response={key: {"id": 9}},
            result={key: {"id": 9}},
        ),
        _case(
            f"shopify.count_{noun}s",
            {},
            "GET",
            f"{base}/count.json",
            response={"count": 1},
            result={"count": 1},
        ),
        _case(
            f"shopify.create_{noun}",
            create_params,
            "POST",
            f"{base}.json",
            body={key: create_params},
            response={key: {"id": 9}},
            result={key: {"id": 9}},
        ),
        _case(
            f"shopify.update_{noun}",
            {id_name: "9", **create_params},
            "PUT",
            item_path,
            body={key: create_params},
            response={key: {"id": 9}},
            result={key: {"id": 9}},
        ),
        _case(
            f"shopify.delete_{noun}",
            {id_name: "9"},
            "DELETE",
            item_path,
            result={"deleted": True, id_name: "9"},
        ),
    ]


CONTENT_CASES = (
    _crud_cases("page", "/pages", "page", {"title": "About"}, {"handle": "about"})
    + _crud_cases("blog", "/blogs", "blog", {"title": "News"}, {"handle": "news"})
    + _crud_cases(
        "redirect",
        "/redirects",
        "redirect",
        {"path": "/old", "target": "/new"},
        {"path": "/old"},
    )
    + _crud_cases(
        "script_tag",
        "/script_tags",
        "script_tag",
        {"src": "https://js.test/a.js", "event": "onload"},
        {"src": "https://js.test/a.js"},
    )
    + [
        _case(
            "shopify.list_articles",
            {"blog_id": "2", "tag": "news"},
            "GET",
            "/blogs/2/articles.json",
            query={"limit": 50, "tag": "news"},
            response={"articles": [{"id": 3}]},
            result={"articles": [{"id": 3}], "next_page_info": None},
        ),
        _case(
            "shopify.get_article",
            {"blog_id": "2", "article_id": "3"},
            "GET",
            "/blogs/2/articles/3.json",
            response={"article": {"id": 3}},
            result={"article": {"id": 3}},
        ),
        _case(
            "shopify.count_articles",
            {"blog_id": "2", "published_status": "published"},
            "GET",
            "/blogs/2/articles/count.json",
            query={"published_status": "published"},
            response={"count": 4},
        ),
        _case(
            "shopify.create_article",
            {"blog_id": "2", "title": "Hello", "body_html": "<p>Hi</p>"},
            "POST",
            "/blogs/2/articles.json",
            body={"article": {"title": "Hello", "body_html": "<p>Hi</p>"}},
            response={"article": {"id": 3}},
            result={"article": {"id": 3}},
        ),
        _case(
            "shopify.update_article",
            {"blog_id": "2", "article_id": "3", "published": False},
            "PUT",
            "/blogs/2/articles/3.json",
            body={"article": {"published": False}},
            response={"article": {"id": 3}},
        ),
        _case(
            "shopify.delete_article",
            {"blog_id": "2", "article_id": "3"},
            "DELETE",
            "/blogs/2/articles/3.json",
            result={"deleted": True, "blog_id": "2", "article_id": "3"},
        ),
        _case(
            "shopify.list_article_authors",
            {},
            "GET",
            "/articles/authors.json",
            response={"authors": ["Ana"]},
            result={"authors": ["Ana"], "next_page_info": None},
        ),
        _case(
            "shopify.list_article_tags",
            {"popular": True, "limit": 5},
            "GET",
            "/articles/tags.json",
            query={"limit": 5, "popular": True},
            response={"tags": ["news"]},
        ),
        _case(
            "shopify.list_comments",
            {"status": "pending"},
            "GET",
            "/comments.json",
            query={"limit": 50, "status": "pending"},
            response={"comments": [{"id": 4}]},
        ),
        _case(
            "shopify.get_comment",
            {"comment_id": "4"},
            "GET",
            "/comments/4.json",
            response={"comment": {"id": 4}},
            result={"comment": {"id": 4}},
        ),
        _case(
            "shopify.count_comments",
            {"article_id": "3"},
            "GET",
            "/comments/count.json",
            query={"article_id": "3"},
            response={"count": 2},
        ),
        _case(
            "shopify.create_comment",
            {
                "blog_id": "2",
                "article_id": "3",
                "body": "Nice",
                "author": "Bo",
                "email": "bo@example.com",
            },
            "POST",
            "/comments.json",
            body={
                "comment": {
                    "blog_id": "2",
                    "article_id": "3",
                    "body": "Nice",
                    "author": "Bo",
                    "email": "bo@example.com",
                }
            },
            response={"comment": {"id": 4}},
        ),
        _case(
            "shopify.update_comment",
            {"comment_id": "4", "body": "Edited"},
            "PUT",
            "/comments/4.json",
            body={"comment": {"body": "Edited"}},
            response={"comment": {"id": 4}},
        ),
        *[
            _case(
                f"shopify.{action}_comment",
                {"comment_id": "4"},
                "POST",
                f"/comments/4/{action}.json",
                body={},
                response={"id": 4, "status": action},
                result={"id": 4, "status": action},
            )
            for action in ("spam", "not_spam", "approve", "remove", "restore")
        ],
        _case(
            "shopify.list_themes",
            {"role": "main"},
            "GET",
            "/themes.json",
            query={"role": "main"},
            response={"themes": [{"id": 6}]},
            result={"themes": [{"id": 6}], "next_page_info": None},
        ),
        _case(
            "shopify.get_theme",
            {"theme_id": "6"},
            "GET",
            "/themes/6.json",
            response={"theme": {"id": 6}},
        ),
        _case(
            "shopify.create_theme",
            {"name": "Dawn copy", "role": "unpublished"},
            "POST",
            "/themes.json",
            body={"theme": {"name": "Dawn copy", "role": "unpublished"}},
            response={"theme": {"id": 7}},
        ),
        _case(
            "shopify.update_theme",
            {"theme_id": "7", "role": "main"},
            "PUT",
            "/themes/7.json",
            body={"theme": {"role": "main"}},
            response={"theme": {"id": 7}},
        ),
        _case(
            "shopify.delete_theme",
            {"theme_id": "7"},
            "DELETE",
            "/themes/7.json",
            result={"deleted": True, "theme_id": "7"},
        ),
        _case(
            "shopify.list_theme_assets",
            {"theme_id": "6"},
            "GET",
            "/themes/6/assets.json",
            response={"assets": [{"key": "layout/theme.liquid"}]},
        ),
        _case(
            "shopify.get_theme_asset",
            {"theme_id": "6", "key": "templates/index.json"},
            "GET",
            "/themes/6/assets.json",
            query={"asset[key]": "templates/index.json"},
            response={"asset": {"key": "templates/index.json", "value": "{}"}},
            result={"asset": {"key": "templates/index.json", "value": "{}"}},
        ),
        _case(
            "shopify.put_theme_asset",
            {"theme_id": "6", "key": "snippets/a.liquid", "value": "hi"},
            "PUT",
            "/themes/6/assets.json",
            body={"asset": {"key": "snippets/a.liquid", "value": "hi"}},
            response={"asset": {"key": "snippets/a.liquid"}},
            result={"asset": {"key": "snippets/a.liquid"}},
        ),
        _case(
            "shopify.delete_theme_asset",
            {"theme_id": "6", "key": "snippets/a.liquid"},
            "DELETE",
            "/themes/6/assets.json",
            query={"asset[key]": "snippets/a.liquid"},
            result={"deleted": True, "theme_id": "6", "key": "snippets/a.liquid"},
        ),
    ]
)


@pytest.mark.parametrize(
    "cap,params,method,path,body,query,response,result", CONTENT_CASES
)
def test_content_request_and_response(
    cap, params, method, path, body, query, response, result
):
    _run_case(cap, params, method, path, body, query, response, result)


class TestThemeAssets:
    def test_put_requires_exactly_one_source(self):
        for params in (
            {"theme_id": "6", "key": "a.liquid"},
            {"theme_id": "6", "key": "a.liquid", "value": "x", "src": "https://x.test"},
        ):
            with pytest.raises(ExecutionError) as exc:
                _adapter_with(fake_session([])).execute(
                    "shopify.put_theme_asset", params, CREDS
                )
            assert exc.value.code == BAD_REQUEST

    def test_get_requires_key(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "shopify.get_theme_asset", {"theme_id": "6"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


ADMIN_CASES = [
    _case(
        "shopify.list_webhooks",
        {"topic": "orders/create"},
        "GET",
        "/webhooks.json",
        query={"limit": 50, "topic": "orders/create"},
        response={"webhooks": [{"id": 1}]},
        result={"webhooks": [{"id": 1}], "next_page_info": None},
    ),
    _case(
        "shopify.get_webhook",
        {"webhook_id": "1"},
        "GET",
        "/webhooks/1.json",
        response={"webhook": {"id": 1}},
        result={"webhook": {"id": 1}},
    ),
    _case(
        "shopify.count_webhooks",
        {"topic": "orders/create"},
        "GET",
        "/webhooks/count.json",
        query={"topic": "orders/create"},
        response={"count": 1},
    ),
    _case(
        "shopify.create_webhook",
        {"topic": "orders/create", "address": "https://hooks.test/o", "format": "json"},
        "POST",
        "/webhooks.json",
        body={
            "webhook": {
                "topic": "orders/create",
                "address": "https://hooks.test/o",
                "format": "json",
            }
        },
        response={"webhook": {"id": 1}},
        result={"webhook": {"id": 1}},
    ),
    _case(
        "shopify.update_webhook",
        {"webhook_id": "1", "address": "https://hooks.test/n"},
        "PUT",
        "/webhooks/1.json",
        body={"webhook": {"address": "https://hooks.test/n"}},
        response={"webhook": {"id": 1}},
    ),
    _case(
        "shopify.delete_webhook",
        {"webhook_id": "1"},
        "DELETE",
        "/webhooks/1.json",
        result={"deleted": True, "webhook_id": "1"},
    ),
    _case(
        "shopify.list_events",
        {"filter": "Order,Product", "verb": "create"},
        "GET",
        "/events.json",
        query={"limit": 50, "filter": "Order,Product", "verb": "create"},
        response={"events": [{"id": 2}]},
    ),
    _case(
        "shopify.get_event",
        {"event_id": "2"},
        "GET",
        "/events/2.json",
        response={"event": {"id": 2}},
        result={"event": {"id": 2}},
    ),
    _case(
        "shopify.count_events",
        {"created_at_min": "2026-01-01T00:00:00Z"},
        "GET",
        "/events/count.json",
        query={"created_at_min": "2026-01-01T00:00:00Z"},
        response={"count": 7},
    ),
    _case(
        "shopify.list_order_events",
        {"order_id": "100"},
        "GET",
        "/orders/100/events.json",
        query={"limit": 50},
        response={"events": [{"id": 3}]},
    ),
    _case(
        "shopify.list_product_events",
        {"product_id": "1", "verb": "update"},
        "GET",
        "/products/1/events.json",
        query={"limit": 50, "verb": "update"},
        response={"events": [{"id": 4}]},
    ),
    _case(
        "shopify.list_gift_cards",
        {"status": "enabled"},
        "GET",
        "/gift_cards.json",
        query={"limit": 50, "status": "enabled"},
        response={"gift_cards": [{"id": 5}]},
        result={"gift_cards": [{"id": 5}], "next_page_info": None},
    ),
    _case(
        "shopify.get_gift_card",
        {"gift_card_id": "5"},
        "GET",
        "/gift_cards/5.json",
        response={"gift_card": {"id": 5}},
        result={"gift_card": {"id": 5}},
    ),
    _case(
        "shopify.count_gift_cards",
        {},
        "GET",
        "/gift_cards/count.json",
        response={"count": 2},
    ),
    _case(
        "shopify.search_gift_cards",
        {"query": "last_characters:abcd"},
        "GET",
        "/gift_cards/search.json",
        query={"limit": 50, "query": "last_characters:abcd"},
        response={"gift_cards": [{"id": 5}]},
    ),
    _case(
        "shopify.create_gift_card",
        {"initial_value": "25.00", "note": "promo"},
        "POST",
        "/gift_cards.json",
        body={"gift_card": {"initial_value": "25.00", "note": "promo"}},
        response={"gift_card": {"id": 5, "code": "abcd1234efgh"}},
        result={"gift_card": {"id": 5, "code": "abcd1234efgh"}},
    ),
    _case(
        "shopify.update_gift_card",
        {"gift_card_id": "5", "expires_on": "2027-01-01"},
        "PUT",
        "/gift_cards/5.json",
        body={"gift_card": {"expires_on": "2027-01-01"}},
        response={"gift_card": {"id": 5}},
    ),
    _case(
        "shopify.disable_gift_card",
        {"gift_card_id": "5"},
        "POST",
        "/gift_cards/5/disable.json",
        body={"gift_card": {"id": 5}},
        response={"gift_card": {"id": 5, "disabled_at": "x"}},
        result={"gift_card": {"id": 5, "disabled_at": "x"}},
    ),
    _case(
        "shopify.get_payments_balance",
        {},
        "GET",
        "/shopify_payments/balance.json",
        response={"balance": [{"currency": "USD", "amount": "10.00"}]},
        result={"balance": [{"currency": "USD", "amount": "10.00"}]},
    ),
    _case(
        "shopify.list_payouts",
        {"status": "paid", "date_min": "2026-01-01"},
        "GET",
        "/shopify_payments/payouts.json",
        query={"limit": 50, "status": "paid", "date_min": "2026-01-01"},
        response={"payouts": [{"id": 6}]},
        result={"payouts": [{"id": 6}], "next_page_info": None},
    ),
    _case(
        "shopify.get_payout",
        {"payout_id": "6"},
        "GET",
        "/shopify_payments/payouts/6.json",
        response={"payout": {"id": 6}},
        result={"payout": {"id": 6}},
    ),
    _case(
        "shopify.list_payment_balance_transactions",
        {"payout_id": "6"},
        "GET",
        "/shopify_payments/balance/transactions.json",
        query={"limit": 50, "payout_id": "6"},
        response={"transactions": [{"id": 7}]},
    ),
    _case(
        "shopify.list_disputes",
        {"status": "needs_response"},
        "GET",
        "/shopify_payments/disputes.json",
        query={"limit": 50, "status": "needs_response"},
        response={"disputes": [{"id": 8}]},
    ),
    _case(
        "shopify.get_dispute",
        {"dispute_id": "8"},
        "GET",
        "/shopify_payments/disputes/8.json",
        response={"dispute": {"id": 8}},
        result={"dispute": {"id": 8}},
    ),
    _case(
        "shopify.list_marketing_events",
        {"limit": 10, "offset": 20},
        "GET",
        "/marketing_events.json",
        query={"limit": 10, "offset": 20},
        response={"marketing_events": [{"id": 9}]},
        result={"marketing_events": [{"id": 9}], "next_page_info": None},
    ),
    _case(
        "shopify.get_marketing_event",
        {"marketing_event_id": "9"},
        "GET",
        "/marketing_events/9.json",
        response={"marketing_event": {"id": 9}},
    ),
    _case(
        "shopify.count_marketing_events",
        {},
        "GET",
        "/marketing_events/count.json",
        response={"count": 1},
    ),
    _case(
        "shopify.create_marketing_event",
        {
            "event_type": "ad",
            "marketing_channel": "social",
            "paid": True,
            "started_at": "2026-10-01T00:00:00Z",
            "utm_campaign": "fall",
        },
        "POST",
        "/marketing_events.json",
        body={
            "marketing_event": {
                "event_type": "ad",
                "marketing_channel": "social",
                "paid": True,
                "started_at": "2026-10-01T00:00:00Z",
                "utm_campaign": "fall",
            }
        },
        response={"marketing_event": {"id": 9}},
        result={"marketing_event": {"id": 9}},
    ),
    _case(
        "shopify.update_marketing_event",
        {"marketing_event_id": "9", "budget": "50.00"},
        "PUT",
        "/marketing_events/9.json",
        body={"marketing_event": {"budget": "50.00"}},
        response={"marketing_event": {"id": 9}},
    ),
    _case(
        "shopify.delete_marketing_event",
        {"marketing_event_id": "9"},
        "DELETE",
        "/marketing_events/9.json",
        result={"deleted": True, "marketing_event_id": "9"},
    ),
    _case(
        "shopify.create_marketing_engagements",
        {
            "marketing_event_id": "9",
            "engagements": [{"occurred_on": "2026-10-02", "views_count": 10}],
        },
        "POST",
        "/marketing_events/9/engagements.json",
        body={"engagements": [{"occurred_on": "2026-10-02", "views_count": 10}]},
        response={"engagements": [{"occurred_on": "2026-10-02"}]},
        result={"engagements": [{"occurred_on": "2026-10-02"}]},
    ),
    _case(
        "shopify.list_users",
        {},
        "GET",
        "/users.json",
        query={"limit": 50},
        response={"users": [{"id": 10}]},
        result={"users": [{"id": 10}], "next_page_info": None},
    ),
    _case(
        "shopify.get_user",
        {"user_id": "10"},
        "GET",
        "/users/10.json",
        response={"user": {"id": 10}},
        result={"user": {"id": 10}},
    ),
    _case(
        "shopify.get_current_user",
        {},
        "GET",
        "/users/current.json",
        response={"user": {"id": 10}},
        result={"user": {"id": 10}},
    ),
    _case(
        "shopify.list_countries",
        {},
        "GET",
        "/countries.json",
        response={"countries": [{"id": 11, "code": "CA"}]},
        result={"countries": [{"id": 11, "code": "CA"}], "next_page_info": None},
    ),
    _case(
        "shopify.get_country",
        {"country_id": "11"},
        "GET",
        "/countries/11.json",
        response={"country": {"id": 11}},
    ),
    _case(
        "shopify.count_countries",
        {},
        "GET",
        "/countries/count.json",
        response={"count": 3},
    ),
    _case(
        "shopify.list_provinces",
        {"country_id": "11"},
        "GET",
        "/countries/11/provinces.json",
        response={"provinces": [{"id": 12}]},
    ),
    _case(
        "shopify.get_province",
        {"country_id": "11", "province_id": "12"},
        "GET",
        "/countries/11/provinces/12.json",
        response={"province": {"id": 12}},
        result={"province": {"id": 12}},
    ),
    _case(
        "shopify.count_provinces",
        {"country_id": "11"},
        "GET",
        "/countries/11/provinces/count.json",
        response={"count": 13},
    ),
    _case(
        "shopify.list_policies",
        {},
        "GET",
        "/policies.json",
        response={"policies": [{"title": "Refund policy"}]},
        result={"policies": [{"title": "Refund policy"}], "next_page_info": None},
    ),
    _case(
        "shopify.list_shipping_zones",
        {},
        "GET",
        "/shipping_zones.json",
        response={"shipping_zones": [{"id": 14}]},
    ),
    _case(
        "shopify.list_deprecated_api_calls",
        {},
        "GET",
        "/deprecated_api_calls.json",
        response={"deprecated_api_calls": [{"api_type": "REST"}]},
    ),
]


@pytest.mark.parametrize(
    "cap,params,method,path,body,query,response,result", ADMIN_CASES
)
def test_admin_request_and_response(
    cap, params, method, path, body, query, response, result
):
    _run_case(cap, params, method, path, body, query, response, result)


def test_list_access_scopes_uses_unversioned_oauth_path():
    session = fake_session(
        [FakeResponse(200, json_body={"access_scopes": [{"handle": "read_orders"}]})]
    )
    result = _adapter_with(session).execute("shopify.list_access_scopes", {}, CREDS)
    assert result == {"access_scopes": [{"handle": "read_orders"}]}
    method, url, kwargs = _last_call(session)
    assert method == "GET"
    assert url == "https://test-store.myshopify.com/admin/oauth/access_scopes.json"
    assert kwargs["headers"]["X-Shopify-Access-Token"] == "shpat_test_token"


FULFILLMENT_REQUEST_CASES = [
    _case(
        "shopify.request_fulfillment",
        {
            "fulfillment_order_id": "21",
            "message": "Ship fast",
            "fulfillment_order_line_items": [{"id": 3, "quantity": 1}],
        },
        "POST",
        "/fulfillment_orders/21/fulfillment_request.json",
        body={
            "fulfillment_request": {
                "message": "Ship fast",
                "fulfillment_order_line_items": [{"id": 3, "quantity": 1}],
            }
        },
        response={
            "original_fulfillment_order": {"id": 21},
            "submitted_fulfillment_order": {"id": 21},
            "unsubmitted_fulfillment_order": None,
        },
        result={
            "original_fulfillment_order": {"id": 21},
            "submitted_fulfillment_order": {"id": 21},
            "unsubmitted_fulfillment_order": None,
        },
    ),
    _case(
        "shopify.request_fulfillment_cancellation",
        {"fulfillment_order_id": "21", "message": "Customer cancelled"},
        "POST",
        "/fulfillment_orders/21/cancellation_request.json",
        body={"cancellation_request": {"message": "Customer cancelled"}},
        response={"fulfillment_order": {"id": 21, "request_status": "x"}},
        result={"fulfillment_order": {"id": 21, "request_status": "x"}},
    ),
    _case(
        "shopify.list_gift_card_adjustments",
        {"gift_card_id": "8"},
        "GET",
        "/gift_cards/8/adjustments.json",
        response={"adjustments": [{"id": 4, "amount": "5.00"}]},
        result={"adjustments": [{"id": 4, "amount": "5.00"}], "next_page_info": None},
    ),
    _case(
        "shopify.get_gift_card_adjustment",
        {"gift_card_id": "8", "adjustment_id": "4"},
        "GET",
        "/gift_cards/8/adjustments/4.json",
        response={"adjustment": {"id": 4}},
        result={"adjustment": {"id": 4}},
    ),
    _case(
        "shopify.create_gift_card_adjustment",
        {
            "gift_card_id": "8",
            "amount": "-2.50",
            "note": "Refund",
            "remote_transaction_ref": "r-1",
        },
        "POST",
        "/gift_cards/8/adjustments.json",
        body={
            "adjustment": {
                "amount": "-2.50",
                "note": "Refund",
                "remote_transaction_ref": "r-1",
            }
        },
        response={"adjustment": {"id": 5, "amount": "-2.50"}},
        result={"adjustment": {"id": 5, "amount": "-2.50"}},
    ),
]


def _metafield_cases(owner, id_name, prefix):
    owner_params = {id_name: "7"} if id_name else {}
    item = {**owner_params, "metafield_id": "42"}
    return [
        _case(
            f"shopify.list_{owner}_metafields",
            {**owner_params, "namespace": "custom", "updated_at_min": "2026-10-01"},
            "GET",
            f"{prefix}/metafields.json",
            query={"limit": 50, "namespace": "custom", "updated_at_min": "2026-10-01"},
            response={"metafields": [{"id": 42, "key": "color"}]},
            result={"metafields": [{"id": 42, "key": "color"}], "next_page_info": None},
        ),
        _case(
            f"shopify.count_{owner}_metafields",
            owner_params,
            "GET",
            f"{prefix}/metafields/count.json",
            response={"count": 2},
            result={"count": 2},
        ),
        _case(
            f"shopify.get_{owner}_metafield",
            item,
            "GET",
            f"{prefix}/metafields/42.json",
            response={"metafield": {"id": 42}},
            result={"metafield": {"id": 42}},
        ),
        _case(
            f"shopify.create_{owner}_metafield",
            {
                **owner_params,
                "namespace": "custom",
                "key": "color",
                "value": "red",
                "type": "single_line_text_field",
            },
            "POST",
            f"{prefix}/metafields.json",
            body={
                "metafield": {
                    "namespace": "custom",
                    "key": "color",
                    "value": "red",
                    "type": "single_line_text_field",
                }
            },
            response={"metafield": {"id": 42}},
            result={"metafield": {"id": 42}},
        ),
        _case(
            f"shopify.update_{owner}_metafield",
            {**item, "value": "blue"},
            "PUT",
            f"{prefix}/metafields/42.json",
            body={"metafield": {"value": "blue"}},
            response={"metafield": {"id": 42, "value": "blue"}},
            result={"metafield": {"id": 42, "value": "blue"}},
        ),
        _case(
            f"shopify.delete_{owner}_metafield",
            item,
            "DELETE",
            f"{prefix}/metafields/42.json",
            result={"deleted": True, **item},
        ),
    ]


METAFIELD_CASES = [
    case
    for owner, id_name, prefix in [
        ("shop", None, ""),
        ("product", "product_id", "/products/7"),
        ("variant", "variant_id", "/variants/7"),
        ("product_image", "image_id", "/product_images/7"),
        ("collection", "collection_id", "/collections/7"),
        ("customer", "customer_id", "/customers/7"),
        ("order", "order_id", "/orders/7"),
        ("draft_order", "draft_order_id", "/draft_orders/7"),
        ("location", "location_id", "/locations/7"),
        ("page", "page_id", "/pages/7"),
        ("blog", "blog_id", "/blogs/7"),
        ("article", "article_id", "/articles/7"),
    ]
    for case in _metafield_cases(owner, id_name, prefix)
]


@pytest.mark.parametrize(
    "cap,params,method,path,body,query,response,result",
    FULFILLMENT_REQUEST_CASES + METAFIELD_CASES,
)
def test_metafield_and_request_routes(
    cap, params, method, path, body, query, response, result
):
    _run_case(cap, params, method, path, body, query, response, result)


class TestMetafields:
    def test_create_requires_type_before_request(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "shopify.create_product_metafield",
                {"product_id": "1", "namespace": "custom", "key": "k", "value": "v"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_owner_id_must_be_numeric(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "shopify.list_order_metafields", {"order_id": "../shop"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_scopes_follow_owner_resource(self):
        caps = {c["capability_id"]: c for c in CAPABILITIES}
        assert caps["shopify.list_customer_metafields"]["required_scopes"] == [
            "read_customers"
        ]
        assert caps["shopify.update_location_metafield"]["required_scopes"] == [
            "write_locations"
        ]
        assert caps["shopify.create_shop_metafield"]["required_scopes"] == [
            "shop_admin"
        ]

    def test_gift_card_adjustment_requires_amount(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "shopify.create_gift_card_adjustment", {"gift_card_id": "8"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


GQL_URL = "https://test-store.myshopify.com/admin/api/2026-10/graphql.json"
_MO = "gid://shopify/Metaobject/5"
_DEF = "gid://shopify/MetaobjectDefinition/3"
_PRODUCT = "gid://shopify/Product/1"
_PAGE_END = {"hasNextPage": False, "endCursor": "c1"}


def _gql_case(cap, params, operation, variables, data, result):
    return pytest.param(cap, params, operation, variables, data, result, id=cap)


GQL_CASES = [
    _gql_case(
        "shopify.list_metaobject_definitions",
        {"limit": 5},
        "query ListMetaobjectDefinitions",
        {"first": 5},
        {
            "metaobjectDefinitions": {
                "nodes": [{"id": _DEF, "type": "lookbook"}],
                "pageInfo": {"hasNextPage": True, "endCursor": "c2"},
            }
        },
        {
            "metaobject_definitions": [{"id": _DEF, "type": "lookbook"}],
            "next_page_info": "c2",
        },
    ),
    _gql_case(
        "shopify.get_metaobject_definition",
        {"metaobject_definition_id": "3"},
        "query GetMetaobjectDefinition",
        {"id": _DEF},
        {"metaobjectDefinition": {"id": _DEF}},
        {"metaobject_definition": {"id": _DEF}},
    ),
    _gql_case(
        "shopify.get_metaobject_definition_by_type",
        {"type": "lookbook"},
        "query GetMetaobjectDefinitionByType",
        {"type": "lookbook"},
        {"metaobjectDefinitionByType": {"id": _DEF}},
        {"metaobject_definition": {"id": _DEF}},
    ),
    _gql_case(
        "shopify.create_metaobject_definition",
        {
            "type": "lookbook",
            "name": "Lookbook",
            "field_definitions": [{"key": "title", "type": "single_line_text_field"}],
            "display_name_key": "title",
        },
        "mutation CreateMetaobjectDefinition",
        {
            "definition": {
                "type": "lookbook",
                "name": "Lookbook",
                "fieldDefinitions": [
                    {"key": "title", "type": "single_line_text_field"}
                ],
                "displayNameKey": "title",
            }
        },
        {"metaobjectDefinitionCreate": {"metaobjectDefinition": {"id": _DEF}}},
        {"metaobjectDefinition": {"id": _DEF}},
    ),
    _gql_case(
        "shopify.update_metaobject_definition",
        {"metaobject_definition_id": _DEF, "name": "Looks"},
        "mutation UpdateMetaobjectDefinition",
        {"id": _DEF, "definition": {"name": "Looks"}},
        {
            "metaobjectDefinitionUpdate": {
                "metaobjectDefinition": {"id": _DEF},
                "userErrors": [],
            }
        },
        {"metaobjectDefinition": {"id": _DEF}},
    ),
    _gql_case(
        "shopify.delete_metaobject_definition",
        {"metaobject_definition_id": "3"},
        "mutation DeleteMetaobjectDefinition",
        {"id": _DEF},
        {"metaobjectDefinitionDelete": {"deletedId": _DEF, "userErrors": []}},
        {"deletedId": _DEF},
    ),
    _gql_case(
        "shopify.list_metaobjects",
        {"type": "lookbook", "sort_key": "updated_at", "page_info": "c1"},
        "query ListMetaobjects",
        {"type": "lookbook", "sortKey": "updated_at", "first": 50, "after": "c1"},
        {"metaobjects": {"nodes": [{"id": _MO}], "pageInfo": _PAGE_END}},
        {"metaobjects": [{"id": _MO}], "next_page_info": None},
    ),
    _gql_case(
        "shopify.get_metaobject",
        {"metaobject_id": "5"},
        "query GetMetaobject",
        {"id": _MO},
        {"metaobject": {"id": _MO}},
        {"metaobject": {"id": _MO}},
    ),
    _gql_case(
        "shopify.get_metaobject_by_handle",
        {"type": "lookbook", "handle": "summer"},
        "query GetMetaobjectByHandle",
        {"handle": {"type": "lookbook", "handle": "summer"}},
        {"metaobjectByHandle": {"id": _MO}},
        {"metaobject": {"id": _MO}},
    ),
    _gql_case(
        "shopify.create_metaobject",
        {"type": "lookbook", "fields": [{"key": "title", "value": "Summer"}]},
        "mutation CreateMetaobject",
        {
            "metaobject": {
                "type": "lookbook",
                "fields": [{"key": "title", "value": "Summer"}],
            }
        },
        {"metaobjectCreate": {"metaobject": {"id": _MO}, "userErrors": []}},
        {"metaobject": {"id": _MO}},
    ),
    _gql_case(
        "shopify.update_metaobject",
        {"metaobject_id": _MO, "handle": "fall", "redirect_new_handle": True},
        "mutation UpdateMetaobject",
        {"id": _MO, "metaobject": {"handle": "fall", "redirectNewHandle": True}},
        {"metaobjectUpdate": {"metaobject": {"id": _MO}, "userErrors": []}},
        {"metaobject": {"id": _MO}},
    ),
    _gql_case(
        "shopify.delete_metaobject",
        {"metaobject_id": "5"},
        "mutation DeleteMetaobject",
        {"id": _MO},
        {"metaobjectDelete": {"deletedId": _MO, "userErrors": []}},
        {"deletedId": _MO},
    ),
    _gql_case(
        "shopify.list_files",
        {"query": "media_type:IMAGE", "sort_key": "CREATED_AT", "reverse": True},
        "query ListFiles",
        {
            "query": "media_type:IMAGE",
            "sortKey": "CREATED_AT",
            "reverse": True,
            "first": 50,
        },
        {
            "files": {
                "nodes": [{"id": "gid://shopify/MediaImage/9"}],
                "pageInfo": _PAGE_END,
            }
        },
        {"files": [{"id": "gid://shopify/MediaImage/9"}], "next_page_info": None},
    ),
    _gql_case(
        "shopify.create_files",
        {"files": [{"originalSource": "https://x.test/a.png", "contentType": "IMAGE"}]},
        "mutation CreateFiles",
        {"files": [{"originalSource": "https://x.test/a.png", "contentType": "IMAGE"}]},
        {
            "fileCreate": {
                "files": [{"id": "gid://shopify/MediaImage/9"}],
                "userErrors": [],
            }
        },
        {"files": [{"id": "gid://shopify/MediaImage/9"}]},
    ),
    _gql_case(
        "shopify.update_files",
        {"files": [{"id": "gid://shopify/MediaImage/9", "alt": "Logo"}]},
        "mutation UpdateFiles",
        {"files": [{"id": "gid://shopify/MediaImage/9", "alt": "Logo"}]},
        {
            "fileUpdate": {
                "files": [{"id": "gid://shopify/MediaImage/9"}],
                "userErrors": [],
            }
        },
        {"files": [{"id": "gid://shopify/MediaImage/9"}]},
    ),
    _gql_case(
        "shopify.delete_files",
        {"file_ids": ["gid://shopify/MediaImage/9", "gid://shopify/GenericFile/8"]},
        "mutation DeleteFiles",
        {"fileIds": ["gid://shopify/MediaImage/9", "gid://shopify/GenericFile/8"]},
        {
            "fileDelete": {
                "deletedFileIds": ["gid://shopify/MediaImage/9"],
                "userErrors": [],
            }
        },
        {"deletedFileIds": ["gid://shopify/MediaImage/9"]},
    ),
    _gql_case(
        "shopify.bulk_create_variants",
        {"product_id": "1", "variants": [{"price": "5.00"}]},
        "mutation BulkCreateVariants",
        {"productId": _PRODUCT, "variants": [{"price": "5.00"}]},
        {
            "productVariantsBulkCreate": {
                "productVariants": [{"id": "v"}],
                "userErrors": [],
            }
        },
        {"productVariants": [{"id": "v"}]},
    ),
    _gql_case(
        "shopify.bulk_update_variants",
        {
            "product_id": "1",
            "variants": [{"id": "gid://shopify/ProductVariant/2", "price": "6.00"}],
            "allow_partial_updates": True,
        },
        "mutation BulkUpdateVariants",
        {
            "productId": _PRODUCT,
            "variants": [{"id": "gid://shopify/ProductVariant/2", "price": "6.00"}],
            "allowPartialUpdates": True,
        },
        {
            "productVariantsBulkUpdate": {
                "productVariants": [{"id": "v"}],
                "userErrors": [],
            }
        },
        {"productVariants": [{"id": "v"}]},
    ),
    _gql_case(
        "shopify.bulk_delete_variants",
        {"product_id": "1", "variant_ids": ["2", "gid://shopify/ProductVariant/3"]},
        "mutation BulkDeleteVariants",
        {
            "productId": _PRODUCT,
            "variantsIds": [
                "gid://shopify/ProductVariant/2",
                "gid://shopify/ProductVariant/3",
            ],
        },
        {"productVariantsBulkDelete": {"product": {"id": _PRODUCT}, "userErrors": []}},
        {"product": {"id": _PRODUCT}},
    ),
    _gql_case(
        "shopify.reorder_variants",
        {
            "product_id": _PRODUCT,
            "positions": [{"id": "gid://shopify/ProductVariant/2", "position": 1}],
        },
        "mutation ReorderVariants",
        {
            "productId": _PRODUCT,
            "positions": [{"id": "gid://shopify/ProductVariant/2", "position": 1}],
        },
        {"productVariantsBulkReorder": {"product": {"id": _PRODUCT}, "userErrors": []}},
        {"product": {"id": _PRODUCT}},
    ),
    _gql_case(
        "shopify.list_publications",
        {},
        "query ListPublications",
        {"first": 50},
        {
            "publications": {
                "nodes": [{"id": "gid://shopify/Publication/4"}],
                "pageInfo": _PAGE_END,
            }
        },
        {
            "publications": [{"id": "gid://shopify/Publication/4"}],
            "next_page_info": None,
        },
    ),
    _gql_case(
        "shopify.publish_resource",
        {
            "resource_id": _PRODUCT,
            "input": [{"publicationId": "gid://shopify/Publication/4"}],
        },
        "mutation PublishResource",
        {"id": _PRODUCT, "input": [{"publicationId": "gid://shopify/Publication/4"}]},
        {"publishablePublish": {"publishable": {"id": _PRODUCT}, "userErrors": []}},
        {"publishable": {"id": _PRODUCT}},
    ),
    _gql_case(
        "shopify.unpublish_resource",
        {
            "resource_id": _PRODUCT,
            "input": [{"publicationId": "gid://shopify/Publication/4"}],
        },
        "mutation UnpublishResource",
        {"id": _PRODUCT, "input": [{"publicationId": "gid://shopify/Publication/4"}]},
        {"publishableUnpublish": {"publishable": {"id": _PRODUCT}, "userErrors": []}},
        {"publishable": {"id": _PRODUCT}},
    ),
    _gql_case(
        "shopify.list_shop_locales",
        {"published": True},
        "query ListShopLocales",
        {"published": True},
        {"shopLocales": [{"locale": "en", "primary": True}]},
        {"shop_locales": [{"locale": "en", "primary": True}]},
    ),
    _gql_case(
        "shopify.list_available_locales",
        {},
        "query ListAvailableLocales",
        {},
        {"availableLocales": [{"isoCode": "fr", "name": "French"}]},
        {"available_locales": [{"isoCode": "fr", "name": "French"}]},
    ),
    _gql_case(
        "shopify.enable_shop_locale",
        {"locale": "fr"},
        "mutation EnableShopLocale",
        {"locale": "fr"},
        {"shopLocaleEnable": {"shopLocale": {"locale": "fr"}, "userErrors": []}},
        {"shopLocale": {"locale": "fr"}},
    ),
    _gql_case(
        "shopify.update_shop_locale",
        {"locale": "fr", "published": False},
        "mutation UpdateShopLocale",
        {"locale": "fr", "shopLocale": {"published": False}},
        {"shopLocaleUpdate": {"shopLocale": {"locale": "fr"}, "userErrors": []}},
        {"shopLocale": {"locale": "fr"}},
    ),
    _gql_case(
        "shopify.disable_shop_locale",
        {"locale": "fr"},
        "mutation DisableShopLocale",
        {"locale": "fr"},
        {"shopLocaleDisable": {"locale": "fr", "userErrors": []}},
        {"locale": "fr"},
    ),
    _gql_case(
        "shopify.list_translatable_resources",
        {"resource_type": "PRODUCT", "limit": 10},
        "query ListTranslatableResources",
        {"resourceType": "PRODUCT", "first": 10},
        {
            "translatableResources": {
                "nodes": [{"resourceId": _PRODUCT}],
                "pageInfo": _PAGE_END,
            }
        },
        {"translatable_resources": [{"resourceId": _PRODUCT}], "next_page_info": None},
    ),
    _gql_case(
        "shopify.get_translatable_resource",
        {"resource_id": _PRODUCT, "locale": "fr"},
        "query GetTranslatableResource",
        {"resourceId": _PRODUCT, "locale": "fr"},
        {"translatableResource": {"resourceId": _PRODUCT, "translations": []}},
        {"translatable_resource": {"resourceId": _PRODUCT, "translations": []}},
    ),
    _gql_case(
        "shopify.register_translations",
        {
            "resource_id": _PRODUCT,
            "translations": [
                {
                    "locale": "fr",
                    "key": "title",
                    "value": "Chemise",
                    "translatableContentDigest": "d",
                }
            ],
        },
        "mutation RegisterTranslations",
        {
            "resourceId": _PRODUCT,
            "translations": [
                {
                    "locale": "fr",
                    "key": "title",
                    "value": "Chemise",
                    "translatableContentDigest": "d",
                }
            ],
        },
        {
            "translationsRegister": {
                "translations": [{"key": "title"}],
                "userErrors": [],
            }
        },
        {"translations": [{"key": "title"}]},
    ),
    _gql_case(
        "shopify.remove_translations",
        {"resource_id": _PRODUCT, "translation_keys": ["title"], "locales": ["fr"]},
        "mutation RemoveTranslations",
        {"resourceId": _PRODUCT, "translationKeys": ["title"], "locales": ["fr"]},
        {"translationsRemove": {"translations": [{"key": "title"}], "userErrors": []}},
        {"translations": [{"key": "title"}]},
    ),
]

GQL_CASES += [
    _gql_case(
        "shopify.list_discounts",
        {
            "query": "query-value",
            "sort_key": "CREATED_AT",
            "reverse": True,
            "limit": 5,
            "page_info": "c0",
        },
        "query ListDiscounts",
        {
            "query": "query-value",
            "sortKey": "CREATED_AT",
            "reverse": True,
            "first": 5,
            "after": "c0",
        },
        {
            "discountNodes": {
                "nodes": [{"id": "gid://shopify/Thing/1"}],
                "pageInfo": {"hasNextPage": False, "endCursor": "c1"},
            }
        },
        {"discounts": [{"id": "gid://shopify/Thing/1"}], "next_page_info": None},
    ),
    _gql_case(
        "shopify.get_discount",
        {"discount_id": "gid://shopify/Thing/7"},
        "query GetDiscount",
        {"id": "gid://shopify/Thing/7"},
        {"discountNode": {"id": "gid://shopify/Thing/1"}},
        {"discount": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.count_discounts",
        {"query": "query-value"},
        "query CountDiscounts",
        {"query": "query-value"},
        {"discountNodesCount": {"count": 3, "precision": "EXACT"}},
        {"discounts_count": {"count": 3, "precision": "EXACT"}},
    ),
    _gql_case(
        "shopify.get_code_discount_by_code",
        {"code": "code-value"},
        "query GetCodeDiscountByCode",
        {"code": "code-value"},
        {"codeDiscountNodeByCode": {"id": "gid://shopify/Thing/1"}},
        {"code_discount": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.create_basic_code_discount",
        {
            "title": "title-value",
            "starts_at": "2026-01-01T00:00:00Z",
            "ends_at": "2026-01-01T00:00:00Z",
            "combines_with": {"key": "value"},
            "context": {"key": "value"},
            "code": "code-value",
            "usage_limit": 2,
            "applies_once_per_customer": True,
            "minimum_requirement": {"key": "value"},
            "customer_gets": {"key": "value"},
            "recurring_cycle_limit": 2,
        },
        "mutation CreateBasicCodeDiscount",
        {
            "discount": {
                "title": "title-value",
                "startsAt": "2026-01-01T00:00:00Z",
                "endsAt": "2026-01-01T00:00:00Z",
                "combinesWith": {"key": "value"},
                "context": {"key": "value"},
                "code": "code-value",
                "usageLimit": 2,
                "appliesOncePerCustomer": True,
                "minimumRequirement": {"key": "value"},
                "customerGets": {"key": "value"},
                "recurringCycleLimit": 2,
            }
        },
        {
            "discountCodeBasicCreate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.update_basic_code_discount",
        {
            "discount_id": "7",
            "title": "title-value",
            "starts_at": "2026-01-01T00:00:00Z",
            "ends_at": "2026-01-01T00:00:00Z",
            "combines_with": {"key": "value"},
            "context": {"key": "value"},
            "code": "code-value",
            "usage_limit": 2,
            "applies_once_per_customer": True,
            "minimum_requirement": {"key": "value"},
            "customer_gets": {"key": "value"},
            "recurring_cycle_limit": 2,
        },
        "mutation UpdateBasicCodeDiscount",
        {
            "id": "gid://shopify/DiscountCodeNode/7",
            "discount": {
                "title": "title-value",
                "startsAt": "2026-01-01T00:00:00Z",
                "endsAt": "2026-01-01T00:00:00Z",
                "combinesWith": {"key": "value"},
                "context": {"key": "value"},
                "code": "code-value",
                "usageLimit": 2,
                "appliesOncePerCustomer": True,
                "minimumRequirement": {"key": "value"},
                "customerGets": {"key": "value"},
                "recurringCycleLimit": 2,
            },
        },
        {
            "discountCodeBasicUpdate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.create_bxgy_code_discount",
        {
            "title": "title-value",
            "starts_at": "2026-01-01T00:00:00Z",
            "ends_at": "2026-01-01T00:00:00Z",
            "combines_with": {"key": "value"},
            "context": {"key": "value"},
            "code": "code-value",
            "usage_limit": 2,
            "applies_once_per_customer": True,
            "customer_buys": {"key": "value"},
            "customer_gets": {"key": "value"},
            "uses_per_order_limit": 2,
        },
        "mutation CreateBxgyCodeDiscount",
        {
            "discount": {
                "title": "title-value",
                "startsAt": "2026-01-01T00:00:00Z",
                "endsAt": "2026-01-01T00:00:00Z",
                "combinesWith": {"key": "value"},
                "context": {"key": "value"},
                "code": "code-value",
                "usageLimit": 2,
                "appliesOncePerCustomer": True,
                "customerBuys": {"key": "value"},
                "customerGets": {"key": "value"},
                "usesPerOrderLimit": 2,
            }
        },
        {
            "discountCodeBxgyCreate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.update_bxgy_code_discount",
        {
            "discount_id": "7",
            "title": "title-value",
            "starts_at": "2026-01-01T00:00:00Z",
            "ends_at": "2026-01-01T00:00:00Z",
            "combines_with": {"key": "value"},
            "context": {"key": "value"},
            "code": "code-value",
            "usage_limit": 2,
            "applies_once_per_customer": True,
            "customer_buys": {"key": "value"},
            "customer_gets": {"key": "value"},
            "uses_per_order_limit": 2,
        },
        "mutation UpdateBxgyCodeDiscount",
        {
            "id": "gid://shopify/DiscountCodeNode/7",
            "discount": {
                "title": "title-value",
                "startsAt": "2026-01-01T00:00:00Z",
                "endsAt": "2026-01-01T00:00:00Z",
                "combinesWith": {"key": "value"},
                "context": {"key": "value"},
                "code": "code-value",
                "usageLimit": 2,
                "appliesOncePerCustomer": True,
                "customerBuys": {"key": "value"},
                "customerGets": {"key": "value"},
                "usesPerOrderLimit": 2,
            },
        },
        {
            "discountCodeBxgyUpdate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.create_free_shipping_code_discount",
        {
            "title": "title-value",
            "starts_at": "2026-01-01T00:00:00Z",
            "ends_at": "2026-01-01T00:00:00Z",
            "combines_with": {"key": "value"},
            "context": {"key": "value"},
            "code": "code-value",
            "usage_limit": 2,
            "applies_once_per_customer": True,
            "minimum_requirement": {"key": "value"},
            "destination": {"key": "value"},
            "maximum_shipping_price": "maximum_shipping_price-value",
            "recurring_cycle_limit": 2,
            "applies_on_one_time_purchase": True,
            "applies_on_subscription": True,
        },
        "mutation CreateFreeShippingCodeDiscount",
        {
            "discount": {
                "title": "title-value",
                "startsAt": "2026-01-01T00:00:00Z",
                "endsAt": "2026-01-01T00:00:00Z",
                "combinesWith": {"key": "value"},
                "context": {"key": "value"},
                "code": "code-value",
                "usageLimit": 2,
                "appliesOncePerCustomer": True,
                "minimumRequirement": {"key": "value"},
                "destination": {"key": "value"},
                "maximumShippingPrice": "maximum_shipping_price-value",
                "recurringCycleLimit": 2,
                "appliesOnOneTimePurchase": True,
                "appliesOnSubscription": True,
            }
        },
        {
            "discountCodeFreeShippingCreate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.update_free_shipping_code_discount",
        {
            "discount_id": "7",
            "title": "title-value",
            "starts_at": "2026-01-01T00:00:00Z",
            "ends_at": "2026-01-01T00:00:00Z",
            "combines_with": {"key": "value"},
            "context": {"key": "value"},
            "code": "code-value",
            "usage_limit": 2,
            "applies_once_per_customer": True,
            "minimum_requirement": {"key": "value"},
            "destination": {"key": "value"},
            "maximum_shipping_price": "maximum_shipping_price-value",
            "recurring_cycle_limit": 2,
            "applies_on_one_time_purchase": True,
            "applies_on_subscription": True,
        },
        "mutation UpdateFreeShippingCodeDiscount",
        {
            "id": "gid://shopify/DiscountCodeNode/7",
            "discount": {
                "title": "title-value",
                "startsAt": "2026-01-01T00:00:00Z",
                "endsAt": "2026-01-01T00:00:00Z",
                "combinesWith": {"key": "value"},
                "context": {"key": "value"},
                "code": "code-value",
                "usageLimit": 2,
                "appliesOncePerCustomer": True,
                "minimumRequirement": {"key": "value"},
                "destination": {"key": "value"},
                "maximumShippingPrice": "maximum_shipping_price-value",
                "recurringCycleLimit": 2,
                "appliesOnOneTimePurchase": True,
                "appliesOnSubscription": True,
            },
        },
        {
            "discountCodeFreeShippingUpdate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.create_basic_automatic_discount",
        {
            "title": "title-value",
            "starts_at": "2026-01-01T00:00:00Z",
            "ends_at": "2026-01-01T00:00:00Z",
            "combines_with": {"key": "value"},
            "context": {"key": "value"},
            "minimum_requirement": {"key": "value"},
            "customer_gets": {"key": "value"},
            "recurring_cycle_limit": 2,
        },
        "mutation CreateBasicAutomaticDiscount",
        {
            "discount": {
                "title": "title-value",
                "startsAt": "2026-01-01T00:00:00Z",
                "endsAt": "2026-01-01T00:00:00Z",
                "combinesWith": {"key": "value"},
                "context": {"key": "value"},
                "minimumRequirement": {"key": "value"},
                "customerGets": {"key": "value"},
                "recurringCycleLimit": 2,
            }
        },
        {
            "discountAutomaticBasicCreate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.update_basic_automatic_discount",
        {
            "discount_id": "7",
            "title": "title-value",
            "starts_at": "2026-01-01T00:00:00Z",
            "ends_at": "2026-01-01T00:00:00Z",
            "combines_with": {"key": "value"},
            "context": {"key": "value"},
            "minimum_requirement": {"key": "value"},
            "customer_gets": {"key": "value"},
            "recurring_cycle_limit": 2,
        },
        "mutation UpdateBasicAutomaticDiscount",
        {
            "id": "gid://shopify/DiscountAutomaticNode/7",
            "discount": {
                "title": "title-value",
                "startsAt": "2026-01-01T00:00:00Z",
                "endsAt": "2026-01-01T00:00:00Z",
                "combinesWith": {"key": "value"},
                "context": {"key": "value"},
                "minimumRequirement": {"key": "value"},
                "customerGets": {"key": "value"},
                "recurringCycleLimit": 2,
            },
        },
        {
            "discountAutomaticBasicUpdate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.create_bxgy_automatic_discount",
        {
            "title": "title-value",
            "starts_at": "2026-01-01T00:00:00Z",
            "ends_at": "2026-01-01T00:00:00Z",
            "combines_with": {"key": "value"},
            "context": {"key": "value"},
            "customer_buys": {"key": "value"},
            "customer_gets": {"key": "value"},
            "uses_per_order_limit": "2",
        },
        "mutation CreateBxgyAutomaticDiscount",
        {
            "discount": {
                "title": "title-value",
                "startsAt": "2026-01-01T00:00:00Z",
                "endsAt": "2026-01-01T00:00:00Z",
                "combinesWith": {"key": "value"},
                "context": {"key": "value"},
                "customerBuys": {"key": "value"},
                "customerGets": {"key": "value"},
                "usesPerOrderLimit": "2",
            }
        },
        {
            "discountAutomaticBxgyCreate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.update_bxgy_automatic_discount",
        {
            "discount_id": "7",
            "title": "title-value",
            "starts_at": "2026-01-01T00:00:00Z",
            "ends_at": "2026-01-01T00:00:00Z",
            "combines_with": {"key": "value"},
            "context": {"key": "value"},
            "customer_buys": {"key": "value"},
            "customer_gets": {"key": "value"},
            "uses_per_order_limit": "2",
        },
        "mutation UpdateBxgyAutomaticDiscount",
        {
            "id": "gid://shopify/DiscountAutomaticNode/7",
            "discount": {
                "title": "title-value",
                "startsAt": "2026-01-01T00:00:00Z",
                "endsAt": "2026-01-01T00:00:00Z",
                "combinesWith": {"key": "value"},
                "context": {"key": "value"},
                "customerBuys": {"key": "value"},
                "customerGets": {"key": "value"},
                "usesPerOrderLimit": "2",
            },
        },
        {
            "discountAutomaticBxgyUpdate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.create_free_shipping_automatic_discount",
        {
            "title": "title-value",
            "starts_at": "2026-01-01T00:00:00Z",
            "ends_at": "2026-01-01T00:00:00Z",
            "combines_with": {"key": "value"},
            "context": {"key": "value"},
            "minimum_requirement": {"key": "value"},
            "destination": {"key": "value"},
            "maximum_shipping_price": "maximum_shipping_price-value",
            "recurring_cycle_limit": 2,
            "applies_on_one_time_purchase": True,
            "applies_on_subscription": True,
        },
        "mutation CreateFreeShippingAutomaticDiscount",
        {
            "discount": {
                "title": "title-value",
                "startsAt": "2026-01-01T00:00:00Z",
                "endsAt": "2026-01-01T00:00:00Z",
                "combinesWith": {"key": "value"},
                "context": {"key": "value"},
                "minimumRequirement": {"key": "value"},
                "destination": {"key": "value"},
                "maximumShippingPrice": "maximum_shipping_price-value",
                "recurringCycleLimit": 2,
                "appliesOnOneTimePurchase": True,
                "appliesOnSubscription": True,
            }
        },
        {
            "discountAutomaticFreeShippingCreate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.update_free_shipping_automatic_discount",
        {
            "discount_id": "7",
            "title": "title-value",
            "starts_at": "2026-01-01T00:00:00Z",
            "ends_at": "2026-01-01T00:00:00Z",
            "combines_with": {"key": "value"},
            "context": {"key": "value"},
            "minimum_requirement": {"key": "value"},
            "destination": {"key": "value"},
            "maximum_shipping_price": "maximum_shipping_price-value",
            "recurring_cycle_limit": 2,
            "applies_on_one_time_purchase": True,
            "applies_on_subscription": True,
        },
        "mutation UpdateFreeShippingAutomaticDiscount",
        {
            "id": "gid://shopify/DiscountAutomaticNode/7",
            "discount": {
                "title": "title-value",
                "startsAt": "2026-01-01T00:00:00Z",
                "endsAt": "2026-01-01T00:00:00Z",
                "combinesWith": {"key": "value"},
                "context": {"key": "value"},
                "minimumRequirement": {"key": "value"},
                "destination": {"key": "value"},
                "maximumShippingPrice": "maximum_shipping_price-value",
                "recurringCycleLimit": 2,
                "appliesOnOneTimePurchase": True,
                "appliesOnSubscription": True,
            },
        },
        {
            "discountAutomaticFreeShippingUpdate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.activate_code_discount",
        {"discount_id": "7"},
        "mutation ActivateCodeDiscount",
        {"id": "gid://shopify/DiscountCodeNode/7"},
        {
            "discountCodeActivate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.deactivate_code_discount",
        {"discount_id": "7"},
        "mutation DeactivateCodeDiscount",
        {"id": "gid://shopify/DiscountCodeNode/7"},
        {
            "discountCodeDeactivate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.delete_code_discount",
        {"discount_id": "7"},
        "mutation DeleteCodeDiscount",
        {"id": "gid://shopify/DiscountCodeNode/7"},
        {
            "discountCodeDelete": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.activate_automatic_discount",
        {"discount_id": "7"},
        "mutation ActivateAutomaticDiscount",
        {"id": "gid://shopify/DiscountAutomaticNode/7"},
        {
            "discountAutomaticActivate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.deactivate_automatic_discount",
        {"discount_id": "7"},
        "mutation DeactivateAutomaticDiscount",
        {"id": "gid://shopify/DiscountAutomaticNode/7"},
        {
            "discountAutomaticDeactivate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.delete_automatic_discount",
        {"discount_id": "7"},
        "mutation DeleteAutomaticDiscount",
        {"id": "gid://shopify/DiscountAutomaticNode/7"},
        {
            "discountAutomaticDelete": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.bulk_activate_code_discounts",
        {"discount_ids": ["7"]},
        "mutation BulkActivateCodeDiscounts",
        {"ids": ["gid://shopify/DiscountCodeNode/7"]},
        {
            "discountCodeBulkActivate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.bulk_deactivate_code_discounts",
        {"discount_ids": ["7"]},
        "mutation BulkDeactivateCodeDiscounts",
        {"ids": ["gid://shopify/DiscountCodeNode/7"]},
        {
            "discountCodeBulkDeactivate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.bulk_delete_code_discounts",
        {"discount_ids": ["7"]},
        "mutation BulkDeleteCodeDiscounts",
        {"ids": ["gid://shopify/DiscountCodeNode/7"]},
        {
            "discountCodeBulkDelete": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.bulk_delete_automatic_discounts",
        {"discount_ids": ["7"]},
        "mutation BulkDeleteAutomaticDiscounts",
        {"ids": ["gid://shopify/DiscountAutomaticNode/7"]},
        {
            "discountAutomaticBulkDelete": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.add_discount_redeem_codes",
        {"discount_id": "7", "codes": [{"key": "value"}]},
        "mutation AddDiscountRedeemCodes",
        {"discountId": "gid://shopify/DiscountCodeNode/7", "codes": [{"key": "value"}]},
        {
            "discountRedeemCodeBulkAdd": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.get_discount_redeem_code_bulk_creation",
        {"bulk_creation_id": "7"},
        "query GetDiscountRedeemCodeBulkCreation",
        {"id": "gid://shopify/DiscountRedeemCodeBulkCreation/7"},
        {"discountRedeemCodeBulkCreation": {"id": "gid://shopify/Thing/1"}},
        {"bulk_creation": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.bulk_delete_discount_redeem_codes",
        {"discount_id": "7", "redeem_code_ids": ["7"]},
        "mutation BulkDeleteDiscountRedeemCodes",
        {
            "discountId": "gid://shopify/DiscountCodeNode/7",
            "ids": ["gid://shopify/DiscountRedeemCode/7"],
        },
        {
            "discountCodeRedeemCodeBulkDelete": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.list_markets",
        {
            "type": "NONE",
            "query": "query-value",
            "sort_key": "CREATED_AT",
            "reverse": True,
            "limit": 5,
            "page_info": "c0",
        },
        "query ListMarkets",
        {
            "type": "NONE",
            "query": "query-value",
            "sortKey": "CREATED_AT",
            "reverse": True,
            "first": 5,
            "after": "c0",
        },
        {
            "markets": {
                "nodes": [{"id": "gid://shopify/Thing/1"}],
                "pageInfo": {"hasNextPage": False, "endCursor": "c1"},
            }
        },
        {"markets": [{"id": "gid://shopify/Thing/1"}], "next_page_info": None},
    ),
    _gql_case(
        "shopify.get_market",
        {"market_id": "7"},
        "query GetMarket",
        {"id": "gid://shopify/Market/7"},
        {"market": {"id": "gid://shopify/Thing/1"}},
        {"market": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.create_market",
        {
            "name": "name-value",
            "handle": "handle-value",
            "status": "ACTIVE",
            "conditions": {"key": "value"},
            "currency_settings": {"key": "value"},
            "price_inclusions": {"key": "value"},
            "catalogs": ["a"],
            "web_presences": ["a"],
        },
        "mutation CreateMarket",
        {
            "input": {
                "name": "name-value",
                "handle": "handle-value",
                "status": "ACTIVE",
                "conditions": {"key": "value"},
                "currencySettings": {"key": "value"},
                "priceInclusions": {"key": "value"},
                "catalogs": ["a"],
                "webPresences": ["a"],
            }
        },
        {"marketCreate": {"result": {"id": "gid://shopify/Thing/1"}, "userErrors": []}},
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.update_market",
        {
            "market_id": "7",
            "name": "name-value",
            "handle": "handle-value",
            "status": "ACTIVE",
            "conditions": {"key": "value"},
            "currency_settings": {"key": "value"},
            "price_inclusions": {"key": "value"},
            "catalogs_to_add": ["a"],
            "catalogs_to_delete": ["a"],
            "web_presences_to_add": ["a"],
            "web_presences_to_delete": ["a"],
            "remove_currency_settings": True,
            "remove_price_inclusions": True,
        },
        "mutation UpdateMarket",
        {
            "id": "gid://shopify/Market/7",
            "input": {
                "name": "name-value",
                "handle": "handle-value",
                "status": "ACTIVE",
                "conditions": {"key": "value"},
                "currencySettings": {"key": "value"},
                "priceInclusions": {"key": "value"},
                "catalogsToAdd": ["a"],
                "catalogsToDelete": ["a"],
                "webPresencesToAdd": ["a"],
                "webPresencesToDelete": ["a"],
                "removeCurrencySettings": True,
                "removePriceInclusions": True,
            },
        },
        {"marketUpdate": {"result": {"id": "gid://shopify/Thing/1"}, "userErrors": []}},
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.delete_market",
        {"market_id": "7"},
        "mutation DeleteMarket",
        {"id": "gid://shopify/Market/7"},
        {"marketDelete": {"result": {"id": "gid://shopify/Thing/1"}, "userErrors": []}},
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.list_web_presences",
        {"limit": 5, "page_info": "c0"},
        "query ListWebPresences",
        {"first": 5, "after": "c0"},
        {
            "webPresences": {
                "nodes": [{"id": "gid://shopify/Thing/1"}],
                "pageInfo": {"hasNextPage": False, "endCursor": "c1"},
            }
        },
        {"web_presences": [{"id": "gid://shopify/Thing/1"}], "next_page_info": None},
    ),
    _gql_case(
        "shopify.create_web_presence",
        {
            "domain_id": "7",
            "default_locale": "default_locale-value",
            "alternate_locales": ["a"],
            "subfolder_suffix": "subfolder_suffix-value",
        },
        "mutation CreateWebPresence",
        {
            "domainId": "gid://shopify/Domain/7",
            "defaultLocale": "default_locale-value",
            "alternateLocales": ["a"],
            "subfolderSuffix": "subfolder_suffix-value",
        },
        {
            "webPresenceCreate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.update_web_presence",
        {
            "web_presence_id": "7",
            "default_locale": "default_locale-value",
            "alternate_locales": ["a"],
            "subfolder_suffix": "subfolder_suffix-value",
        },
        "mutation UpdateWebPresence",
        {
            "id": "gid://shopify/MarketWebPresence/7",
            "input": {
                "defaultLocale": "default_locale-value",
                "alternateLocales": ["a"],
                "subfolderSuffix": "subfolder_suffix-value",
            },
        },
        {
            "webPresenceUpdate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.delete_web_presence",
        {"web_presence_id": "7"},
        "mutation DeleteWebPresence",
        {"id": "gid://shopify/MarketWebPresence/7"},
        {
            "webPresenceDelete": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.list_market_localizable_resources",
        {"resource_type": "METAFIELD", "limit": 5, "page_info": "c0"},
        "query ListMarketLocalizableResources",
        {"resourceType": "METAFIELD", "first": 5, "after": "c0"},
        {
            "marketLocalizableResources": {
                "nodes": [{"id": "gid://shopify/Thing/1"}],
                "pageInfo": {"hasNextPage": False, "endCursor": "c1"},
            }
        },
        {
            "market_localizable_resources": [{"id": "gid://shopify/Thing/1"}],
            "next_page_info": None,
        },
    ),
    _gql_case(
        "shopify.get_market_localizable_resource",
        {"resource_id": "gid://shopify/Thing/7", "market_id": "7"},
        "query GetMarketLocalizableResource",
        {"resourceId": "gid://shopify/Thing/7", "marketId": "gid://shopify/Market/7"},
        {"marketLocalizableResource": {"id": "gid://shopify/Thing/1"}},
        {"market_localizable_resource": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.register_market_localizations",
        {
            "resource_id": "gid://shopify/Thing/7",
            "market_localizations": [{"key": "value"}],
        },
        "mutation RegisterMarketLocalizations",
        {
            "resourceId": "gid://shopify/Thing/7",
            "marketLocalizations": [{"key": "value"}],
        },
        {
            "marketLocalizationsRegister": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.remove_market_localizations",
        {
            "resource_id": "gid://shopify/Thing/7",
            "market_ids": ["7"],
            "market_localization_keys": ["a"],
        },
        "mutation RemoveMarketLocalizations",
        {
            "resourceId": "gid://shopify/Thing/7",
            "marketIds": ["gid://shopify/Market/7"],
            "marketLocalizationKeys": ["a"],
        },
        {
            "marketLocalizationsRemove": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.list_segments",
        {
            "query": "query-value",
            "sort_key": "CREATION_DATE",
            "reverse": True,
            "limit": 5,
            "page_info": "c0",
        },
        "query ListSegments",
        {
            "query": "query-value",
            "sortKey": "CREATION_DATE",
            "reverse": True,
            "first": 5,
            "after": "c0",
        },
        {
            "segments": {
                "nodes": [{"id": "gid://shopify/Thing/1"}],
                "pageInfo": {"hasNextPage": False, "endCursor": "c1"},
            }
        },
        {"segments": [{"id": "gid://shopify/Thing/1"}], "next_page_info": None},
    ),
    _gql_case(
        "shopify.get_segment",
        {"segment_id": "7"},
        "query GetSegment",
        {"id": "gid://shopify/Segment/7"},
        {"segment": {"id": "gid://shopify/Thing/1"}},
        {"segment": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.count_segments",
        {},
        "query CountSegments",
        {},
        {"segmentsCount": {"count": 3, "precision": "EXACT"}},
        {"segments_count": {"count": 3, "precision": "EXACT"}},
    ),
    _gql_case(
        "shopify.create_segment",
        {"name": "name-value", "query": "query-value"},
        "mutation CreateSegment",
        {"name": "name-value", "query": "query-value"},
        {
            "segmentCreate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.update_segment",
        {"segment_id": "7", "name": "name-value", "query": "query-value"},
        "mutation UpdateSegment",
        {"id": "gid://shopify/Segment/7", "name": "name-value", "query": "query-value"},
        {
            "segmentUpdate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.delete_segment",
        {"segment_id": "7"},
        "mutation DeleteSegment",
        {"id": "gid://shopify/Segment/7"},
        {
            "segmentDelete": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.list_segment_members",
        {
            "segment_id": "7",
            "sort_key": "sort_key-value",
            "reverse": True,
            "limit": 5,
            "page_info": "c0",
        },
        "query ListSegmentMembers",
        {
            "segmentId": "gid://shopify/Segment/7",
            "sortKey": "sort_key-value",
            "reverse": True,
            "first": 5,
            "after": "c0",
        },
        {
            "customerSegmentMembers": {
                "edges": [{"node": {"id": "gid://shopify/Thing/1"}}],
                "pageInfo": {"hasNextPage": True, "endCursor": "c2"},
            }
        },
        {"members": [{"id": "gid://shopify/Thing/1"}], "next_page_info": "c2"},
    ),
    _gql_case(
        "shopify.list_segment_filters",
        {"limit": 5, "page_info": "c0"},
        "query ListSegmentFilters",
        {"first": 5, "after": "c0"},
        {
            "segmentFilters": {
                "nodes": [{"id": "gid://shopify/Thing/1"}],
                "pageInfo": {"hasNextPage": False, "endCursor": "c1"},
            }
        },
        {"segment_filters": [{"id": "gid://shopify/Thing/1"}], "next_page_info": None},
    ),
    _gql_case(
        "shopify.get_customer_segment_membership",
        {"segment_ids": ["7"], "customer_id": "7"},
        "query GetCustomerSegmentMembership",
        {
            "segmentIds": ["gid://shopify/Segment/7"],
            "customerId": "gid://shopify/Customer/7",
        },
        {"customerSegmentMembership": {"id": "gid://shopify/Thing/1"}},
        {"segment_membership": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.list_returnable_fulfillments",
        {"order_id": "7", "limit": 5, "page_info": "c0"},
        "query ListReturnableFulfillments",
        {"orderId": "gid://shopify/Order/7", "first": 5, "after": "c0"},
        {
            "returnableFulfillments": {
                "nodes": [{"id": "gid://shopify/Thing/1"}],
                "pageInfo": {"hasNextPage": False, "endCursor": "c1"},
            }
        },
        {
            "returnable_fulfillments": [{"id": "gid://shopify/Thing/1"}],
            "next_page_info": None,
        },
    ),
    _gql_case(
        "shopify.list_order_returns",
        {"order_id": "7"},
        "query ListOrderReturns",
        {"id": "gid://shopify/Order/7"},
        {"order": {"id": "gid://shopify/Thing/1"}},
        {"order": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.get_return",
        {"return_id": "7"},
        "query GetReturn",
        {"id": "gid://shopify/Return/7"},
        {"return": {"id": "gid://shopify/Thing/1"}},
        {"return": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.calculate_return",
        {
            "order_id": "7",
            "return_line_items": [{"key": "value"}],
            "exchange_line_items": [{"key": "value"}],
            "return_shipping_fee": {"key": "value"},
        },
        "query CalculateReturn",
        {
            "orderId": "gid://shopify/Order/7",
            "returnLineItems": [{"key": "value"}],
            "exchangeLineItems": [{"key": "value"}],
            "returnShippingFee": {"key": "value"},
        },
        {"returnCalculate": {"id": "gid://shopify/Thing/1"}},
        {"calculated_return": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.create_return",
        {
            "order_id": "7",
            "return_line_items": [{"key": "value"}],
            "exchange_line_items": [{"key": "value"}],
            "return_shipping_fee": {"key": "value"},
            "requested_at": "2026-01-01T00:00:00Z",
        },
        "mutation CreateReturn",
        {
            "orderId": "gid://shopify/Order/7",
            "returnLineItems": [{"key": "value"}],
            "exchangeLineItems": [{"key": "value"}],
            "returnShippingFee": {"key": "value"},
            "requestedAt": "2026-01-01T00:00:00Z",
        },
        {"returnCreate": {"result": {"id": "gid://shopify/Thing/1"}, "userErrors": []}},
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.request_return",
        {
            "order_id": "7",
            "return_line_items": [{"key": "value"}],
            "return_shipping_fee": {"key": "value"},
        },
        "mutation RequestReturn",
        {
            "orderId": "gid://shopify/Order/7",
            "returnLineItems": [{"key": "value"}],
            "returnShippingFee": {"key": "value"},
        },
        {
            "returnRequest": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.approve_return_request",
        {"return_id": "7", "notify_customer": True},
        "mutation ApproveReturnRequest",
        {"id": "gid://shopify/Return/7", "notifyCustomer": True},
        {
            "returnApproveRequest": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.decline_return_request",
        {
            "return_id": "7",
            "decline_reason": "RETURN_PERIOD_ENDED",
            "decline_note": "decline_note-value",
            "notify_customer": True,
        },
        "mutation DeclineReturnRequest",
        {
            "id": "gid://shopify/Return/7",
            "declineReason": "RETURN_PERIOD_ENDED",
            "declineNote": "decline_note-value",
            "notifyCustomer": True,
        },
        {
            "returnDeclineRequest": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.cancel_return",
        {"return_id": "7"},
        "mutation CancelReturn",
        {"id": "gid://shopify/Return/7"},
        {"returnCancel": {"result": {"id": "gid://shopify/Thing/1"}, "userErrors": []}},
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.close_return",
        {"return_id": "7"},
        "mutation CloseReturn",
        {"id": "gid://shopify/Return/7"},
        {"returnClose": {"result": {"id": "gid://shopify/Thing/1"}, "userErrors": []}},
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.reopen_return",
        {"return_id": "7"},
        "mutation ReopenReturn",
        {"id": "gid://shopify/Return/7"},
        {"returnReopen": {"result": {"id": "gid://shopify/Thing/1"}, "userErrors": []}},
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.process_return",
        {
            "return_id": "7",
            "return_line_items": [{"key": "value"}],
            "exchange_line_items": [{"key": "value"}],
            "refund_duties": [{"key": "value"}],
            "refund_shipping": {"key": "value"},
            "financial_transfer": {"key": "value"},
            "note": "note-value",
            "notify_customer": True,
        },
        "mutation ProcessReturn",
        {
            "returnId": "gid://shopify/Return/7",
            "returnLineItems": [{"key": "value"}],
            "exchangeLineItems": [{"key": "value"}],
            "refundDuties": [{"key": "value"}],
            "refundShipping": {"key": "value"},
            "financialTransfer": {"key": "value"},
            "note": "note-value",
            "notifyCustomer": True,
        },
        {
            "returnProcess": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.create_reverse_delivery",
        {
            "reverse_fulfillment_order_id": "7",
            "line_items": [{"key": "value"}],
            "tracking": {"key": "value"},
            "label": {"key": "value"},
            "notify_customer": True,
        },
        "mutation CreateReverseDelivery",
        {
            "reverseFulfillmentOrderId": "gid://shopify/ReverseFulfillmentOrder/7",
            "lineItems": [{"key": "value"}],
            "tracking": {"key": "value"},
            "label": {"key": "value"},
            "notifyCustomer": True,
        },
        {
            "reverseDeliveryCreateWithShipping": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.dispose_reverse_fulfillment_order_items",
        {"dispositions": [{"key": "value"}]},
        "mutation DisposeReverseFulfillmentOrderItems",
        {"dispositions": [{"key": "value"}]},
        {
            "reverseFulfillmentOrderDispose": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.begin_order_edit",
        {"order_id": "7"},
        "mutation BeginOrderEdit",
        {"id": "gid://shopify/Order/7"},
        {
            "orderEditBegin": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.add_order_edit_variant",
        {
            "calculated_order_id": "7",
            "variant_id": "7",
            "location_id": "7",
            "quantity": 2,
            "allow_duplicates": True,
        },
        "mutation AddOrderEditVariant",
        {
            "id": "gid://shopify/CalculatedOrder/7",
            "variantId": "gid://shopify/ProductVariant/7",
            "locationId": "gid://shopify/Location/7",
            "quantity": 2,
            "allowDuplicates": True,
        },
        {
            "orderEditAddVariant": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.add_order_edit_custom_item",
        {
            "calculated_order_id": "7",
            "location_id": "7",
            "title": "title-value",
            "price": {"amount": "5.00", "currencyCode": "USD"},
            "quantity": 2,
            "taxable": True,
            "requires_shipping": True,
        },
        "mutation AddOrderEditCustomItem",
        {
            "id": "gid://shopify/CalculatedOrder/7",
            "locationId": "gid://shopify/Location/7",
            "title": "title-value",
            "price": {"amount": "5.00", "currencyCode": "USD"},
            "quantity": 2,
            "taxable": True,
            "requiresShipping": True,
        },
        {
            "orderEditAddCustomItem": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.set_order_edit_quantity",
        {
            "calculated_order_id": "7",
            "line_item_id": "7",
            "quantity": 2,
            "restock": True,
        },
        "mutation SetOrderEditQuantity",
        {
            "id": "gid://shopify/CalculatedOrder/7",
            "lineItemId": "gid://shopify/CalculatedLineItem/7",
            "quantity": 2,
            "restock": True,
        },
        {
            "orderEditSetQuantity": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.add_order_edit_line_item_discount",
        {"calculated_order_id": "7", "line_item_id": "7", "discount": {"key": "value"}},
        "mutation AddOrderEditLineItemDiscount",
        {
            "id": "gid://shopify/CalculatedOrder/7",
            "lineItemId": "gid://shopify/CalculatedLineItem/7",
            "discount": {"key": "value"},
        },
        {
            "orderEditAddLineItemDiscount": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.update_order_edit_discount",
        {
            "calculated_order_id": "7",
            "discount_application_id": "gid://shopify/Thing/7",
            "discount": {"key": "value"},
        },
        "mutation UpdateOrderEditDiscount",
        {
            "id": "gid://shopify/CalculatedOrder/7",
            "discountApplicationId": "gid://shopify/Thing/7",
            "discount": {"key": "value"},
        },
        {
            "orderEditUpdateDiscount": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.remove_order_edit_discount",
        {
            "calculated_order_id": "7",
            "discount_application_id": "gid://shopify/Thing/7",
        },
        "mutation RemoveOrderEditDiscount",
        {
            "id": "gid://shopify/CalculatedOrder/7",
            "discountApplicationId": "gid://shopify/Thing/7",
        },
        {
            "orderEditRemoveDiscount": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.add_order_edit_shipping_line",
        {"calculated_order_id": "7", "shipping_line": {"key": "value"}},
        "mutation AddOrderEditShippingLine",
        {"id": "gid://shopify/CalculatedOrder/7", "shippingLine": {"key": "value"}},
        {
            "orderEditAddShippingLine": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.update_order_edit_shipping_line",
        {
            "calculated_order_id": "7",
            "shipping_line_id": "7",
            "shipping_line": {"key": "value"},
        },
        "mutation UpdateOrderEditShippingLine",
        {
            "id": "gid://shopify/CalculatedOrder/7",
            "shippingLineId": "gid://shopify/CalculatedShippingLine/7",
            "shippingLine": {"key": "value"},
        },
        {
            "orderEditUpdateShippingLine": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.remove_order_edit_shipping_line",
        {"calculated_order_id": "7", "shipping_line_id": "7"},
        "mutation RemoveOrderEditShippingLine",
        {
            "id": "gid://shopify/CalculatedOrder/7",
            "shippingLineId": "gid://shopify/CalculatedShippingLine/7",
        },
        {
            "orderEditRemoveShippingLine": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.commit_order_edit",
        {
            "calculated_order_id": "7",
            "notify_customer": True,
            "staff_note": "staff_note-value",
        },
        "mutation CommitOrderEdit",
        {
            "id": "gid://shopify/CalculatedOrder/7",
            "notifyCustomer": True,
            "staffNote": "staff_note-value",
        },
        {
            "orderEditCommit": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.list_selling_plan_groups",
        {
            "query": "query-value",
            "sort_key": "CREATED_AT",
            "reverse": True,
            "limit": 5,
            "page_info": "c0",
        },
        "query ListSellingPlanGroups",
        {
            "query": "query-value",
            "sortKey": "CREATED_AT",
            "reverse": True,
            "first": 5,
            "after": "c0",
        },
        {
            "sellingPlanGroups": {
                "nodes": [{"id": "gid://shopify/Thing/1"}],
                "pageInfo": {"hasNextPage": False, "endCursor": "c1"},
            }
        },
        {
            "selling_plan_groups": [{"id": "gid://shopify/Thing/1"}],
            "next_page_info": None,
        },
    ),
    _gql_case(
        "shopify.get_selling_plan_group",
        {"selling_plan_group_id": "7"},
        "query GetSellingPlanGroup",
        {"id": "gid://shopify/SellingPlanGroup/7"},
        {"sellingPlanGroup": {"id": "gid://shopify/Thing/1"}},
        {"selling_plan_group": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.create_selling_plan_group",
        {
            "resources": {"key": "value"},
            "name": "name-value",
            "merchant_code": "merchant_code-value",
            "description": "description-value",
            "options": ["a"],
            "position": 2,
            "selling_plans_to_create": [{"key": "value"}],
        },
        "mutation CreateSellingPlanGroup",
        {
            "resources": {"key": "value"},
            "input": {
                "name": "name-value",
                "merchantCode": "merchant_code-value",
                "description": "description-value",
                "options": ["a"],
                "position": 2,
                "sellingPlansToCreate": [{"key": "value"}],
            },
        },
        {
            "sellingPlanGroupCreate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.update_selling_plan_group",
        {
            "selling_plan_group_id": "7",
            "name": "name-value",
            "merchant_code": "merchant_code-value",
            "description": "description-value",
            "options": ["a"],
            "position": 2,
            "selling_plans_to_create": [{"key": "value"}],
            "selling_plans_to_update": [{"key": "value"}],
            "selling_plans_to_delete": ["a"],
        },
        "mutation UpdateSellingPlanGroup",
        {
            "id": "gid://shopify/SellingPlanGroup/7",
            "input": {
                "name": "name-value",
                "merchantCode": "merchant_code-value",
                "description": "description-value",
                "options": ["a"],
                "position": 2,
                "sellingPlansToCreate": [{"key": "value"}],
                "sellingPlansToUpdate": [{"key": "value"}],
                "sellingPlansToDelete": ["a"],
            },
        },
        {
            "sellingPlanGroupUpdate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.delete_selling_plan_group",
        {"selling_plan_group_id": "7"},
        "mutation DeleteSellingPlanGroup",
        {"id": "gid://shopify/SellingPlanGroup/7"},
        {
            "sellingPlanGroupDelete": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.add_selling_plan_group_products",
        {"selling_plan_group_id": "7", "product_ids": ["7"]},
        "mutation AddSellingPlanGroupProducts",
        {
            "id": "gid://shopify/SellingPlanGroup/7",
            "productIds": ["gid://shopify/Product/7"],
        },
        {
            "sellingPlanGroupAddProducts": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.remove_selling_plan_group_products",
        {"selling_plan_group_id": "7", "product_ids": ["7"]},
        "mutation RemoveSellingPlanGroupProducts",
        {
            "id": "gid://shopify/SellingPlanGroup/7",
            "productIds": ["gid://shopify/Product/7"],
        },
        {
            "sellingPlanGroupRemoveProducts": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.add_selling_plan_group_variants",
        {"selling_plan_group_id": "7", "variant_ids": ["7"]},
        "mutation AddSellingPlanGroupVariants",
        {
            "id": "gid://shopify/SellingPlanGroup/7",
            "productVariantIds": ["gid://shopify/ProductVariant/7"],
        },
        {
            "sellingPlanGroupAddProductVariants": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.remove_selling_plan_group_variants",
        {"selling_plan_group_id": "7", "variant_ids": ["7"]},
        "mutation RemoveSellingPlanGroupVariants",
        {
            "id": "gid://shopify/SellingPlanGroup/7",
            "productVariantIds": ["gid://shopify/ProductVariant/7"],
        },
        {
            "sellingPlanGroupRemoveProductVariants": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.list_companies",
        {
            "query": "query-value",
            "sort_key": "CREATED_AT",
            "reverse": True,
            "limit": 5,
            "page_info": "c0",
        },
        "query ListCompanies",
        {
            "query": "query-value",
            "sortKey": "CREATED_AT",
            "reverse": True,
            "first": 5,
            "after": "c0",
        },
        {
            "companies": {
                "nodes": [{"id": "gid://shopify/Thing/1"}],
                "pageInfo": {"hasNextPage": False, "endCursor": "c1"},
            }
        },
        {"companies": [{"id": "gid://shopify/Thing/1"}], "next_page_info": None},
    ),
    _gql_case(
        "shopify.get_company",
        {"company_id": "7"},
        "query GetCompany",
        {"id": "gid://shopify/Company/7"},
        {"company": {"id": "gid://shopify/Thing/1"}},
        {"company": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.count_companies",
        {},
        "query CountCompanies",
        {},
        {"companiesCount": {"count": 3, "precision": "EXACT"}},
        {"companies_count": {"count": 3, "precision": "EXACT"}},
    ),
    _gql_case(
        "shopify.create_company",
        {
            "company": {"key": "value"},
            "company_contact": {"key": "value"},
            "company_location": {"key": "value"},
        },
        "mutation CreateCompany",
        {
            "input": {
                "company": {"key": "value"},
                "companyContact": {"key": "value"},
                "companyLocation": {"key": "value"},
            }
        },
        {
            "companyCreate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.update_company",
        {
            "company_id": "7",
            "name": "name-value",
            "note": "note-value",
            "external_id": "external_id-value",
            "customer_since": "2026-01-01T00:00:00Z",
        },
        "mutation UpdateCompany",
        {
            "companyId": "gid://shopify/Company/7",
            "input": {
                "name": "name-value",
                "note": "note-value",
                "externalId": "external_id-value",
                "customerSince": "2026-01-01T00:00:00Z",
            },
        },
        {
            "companyUpdate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.delete_company",
        {"company_id": "7"},
        "mutation DeleteCompany",
        {"id": "gid://shopify/Company/7"},
        {
            "companyDelete": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.list_company_locations",
        {
            "query": "query-value",
            "sort_key": "COMPANY_AND_LOCATION_NAME",
            "reverse": True,
            "limit": 5,
            "page_info": "c0",
        },
        "query ListCompanyLocations",
        {
            "query": "query-value",
            "sortKey": "COMPANY_AND_LOCATION_NAME",
            "reverse": True,
            "first": 5,
            "after": "c0",
        },
        {
            "companyLocations": {
                "nodes": [{"id": "gid://shopify/Thing/1"}],
                "pageInfo": {"hasNextPage": False, "endCursor": "c1"},
            }
        },
        {
            "company_locations": [{"id": "gid://shopify/Thing/1"}],
            "next_page_info": None,
        },
    ),
    _gql_case(
        "shopify.get_company_location",
        {"company_location_id": "7"},
        "query GetCompanyLocation",
        {"id": "gid://shopify/CompanyLocation/7"},
        {"companyLocation": {"id": "gid://shopify/Thing/1"}},
        {"company_location": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.create_company_location",
        {
            "company_id": "7",
            "name": "name-value",
            "phone": "phone-value",
            "locale": "locale-value",
            "external_id": "external_id-value",
            "note": "note-value",
            "buyer_experience_configuration": {"key": "value"},
            "billing_address": {"key": "value"},
            "shipping_address": {"key": "value"},
            "billing_same_as_shipping": True,
            "tax_exempt": True,
            "tax_registration_id": "tax_registration_id-value",
        },
        "mutation CreateCompanyLocation",
        {
            "companyId": "gid://shopify/Company/7",
            "input": {
                "name": "name-value",
                "phone": "phone-value",
                "locale": "locale-value",
                "externalId": "external_id-value",
                "note": "note-value",
                "buyerExperienceConfiguration": {"key": "value"},
                "billingAddress": {"key": "value"},
                "shippingAddress": {"key": "value"},
                "billingSameAsShipping": True,
                "taxExempt": True,
                "taxRegistrationId": "tax_registration_id-value",
            },
        },
        {
            "companyLocationCreate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.update_company_location",
        {
            "company_location_id": "7",
            "name": "name-value",
            "phone": "phone-value",
            "locale": "locale-value",
            "external_id": "external_id-value",
            "note": "note-value",
            "buyer_experience_configuration": {"key": "value"},
        },
        "mutation UpdateCompanyLocation",
        {
            "companyLocationId": "gid://shopify/CompanyLocation/7",
            "input": {
                "name": "name-value",
                "phone": "phone-value",
                "locale": "locale-value",
                "externalId": "external_id-value",
                "note": "note-value",
                "buyerExperienceConfiguration": {"key": "value"},
            },
        },
        {
            "companyLocationUpdate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.delete_company_location",
        {"company_location_id": "7"},
        "mutation DeleteCompanyLocation",
        {"companyLocationId": "gid://shopify/CompanyLocation/7"},
        {
            "companyLocationDelete": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.get_company_contact",
        {"company_contact_id": "7"},
        "query GetCompanyContact",
        {"id": "gid://shopify/CompanyContact/7"},
        {"companyContact": {"id": "gid://shopify/Thing/1"}},
        {"company_contact": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.create_company_contact",
        {
            "company_id": "7",
            "first_name": "first_name-value",
            "last_name": "last_name-value",
            "email": "email-value",
            "title": "title-value",
            "locale": "locale-value",
            "phone": "phone-value",
        },
        "mutation CreateCompanyContact",
        {
            "companyId": "gid://shopify/Company/7",
            "input": {
                "firstName": "first_name-value",
                "lastName": "last_name-value",
                "email": "email-value",
                "title": "title-value",
                "locale": "locale-value",
                "phone": "phone-value",
            },
        },
        {
            "companyContactCreate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.update_company_contact",
        {
            "company_contact_id": "7",
            "first_name": "first_name-value",
            "last_name": "last_name-value",
            "email": "email-value",
            "title": "title-value",
            "locale": "locale-value",
            "phone": "phone-value",
        },
        "mutation UpdateCompanyContact",
        {
            "companyContactId": "gid://shopify/CompanyContact/7",
            "input": {
                "firstName": "first_name-value",
                "lastName": "last_name-value",
                "email": "email-value",
                "title": "title-value",
                "locale": "locale-value",
                "phone": "phone-value",
            },
        },
        {
            "companyContactUpdate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.delete_company_contact",
        {"company_contact_id": "7"},
        "mutation DeleteCompanyContact",
        {"companyContactId": "gid://shopify/CompanyContact/7"},
        {
            "companyContactDelete": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.assign_customer_as_company_contact",
        {"company_id": "7", "customer_id": "7"},
        "mutation AssignCustomerAsCompanyContact",
        {
            "companyId": "gid://shopify/Company/7",
            "customerId": "gid://shopify/Customer/7",
        },
        {
            "companyAssignCustomerAsContact": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.assign_company_main_contact",
        {"company_id": "7", "company_contact_id": "7"},
        "mutation AssignCompanyMainContact",
        {
            "companyId": "gid://shopify/Company/7",
            "companyContactId": "gid://shopify/CompanyContact/7",
        },
        {
            "companyAssignMainContact": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.revoke_company_main_contact",
        {"company_id": "7"},
        "mutation RevokeCompanyMainContact",
        {"companyId": "gid://shopify/Company/7"},
        {
            "companyRevokeMainContact": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.assign_company_contact_roles",
        {"company_contact_id": "7", "roles_to_assign": [{"key": "value"}]},
        "mutation AssignCompanyContactRoles",
        {
            "companyContactId": "gid://shopify/CompanyContact/7",
            "rolesToAssign": [{"key": "value"}],
        },
        {
            "companyContactAssignRoles": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.revoke_company_contact_roles",
        {"company_contact_id": "7", "role_assignment_ids": ["7"]},
        "mutation RevokeCompanyContactRoles",
        {
            "companyContactId": "gid://shopify/CompanyContact/7",
            "roleAssignmentIds": ["gid://shopify/CompanyContactRoleAssignment/7"],
        },
        {
            "companyContactRevokeRoles": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.get_store_credit_account",
        {"store_credit_account_id": "7"},
        "query GetStoreCreditAccount",
        {"id": "gid://shopify/StoreCreditAccount/7"},
        {"storeCreditAccount": {"id": "gid://shopify/Thing/1"}},
        {"store_credit_account": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.list_customer_store_credit_accounts",
        {"customer_id": "7"},
        "query ListCustomerStoreCreditAccounts",
        {"id": "gid://shopify/Customer/7"},
        {"customer": {"id": "gid://shopify/Thing/1"}},
        {"customer": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.credit_store_credit_account",
        {
            "store_credit_account_id": "gid://shopify/Thing/7",
            "amount": {"amount": "5.00", "currencyCode": "USD"},
            "expires_at": "2026-01-01T00:00:00Z",
            "notify": True,
        },
        "mutation CreditStoreCreditAccount",
        {
            "id": "gid://shopify/Thing/7",
            "amount": {"amount": "5.00", "currencyCode": "USD"},
            "expiresAt": "2026-01-01T00:00:00Z",
            "notify": True,
        },
        {
            "storeCreditAccountCredit": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.debit_store_credit_account",
        {
            "store_credit_account_id": "gid://shopify/Thing/7",
            "amount": {"amount": "5.00", "currencyCode": "USD"},
        },
        "mutation DebitStoreCreditAccount",
        {
            "id": "gid://shopify/Thing/7",
            "amount": {"amount": "5.00", "currencyCode": "USD"},
        },
        {
            "storeCreditAccountDebit": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.credit_gift_card",
        {
            "gift_card_id": "7",
            "amount": {"amount": "5.00", "currencyCode": "USD"},
            "note": "note-value",
            "processed_at": "2026-01-01T00:00:00Z",
        },
        "mutation CreditGiftCard",
        {
            "id": "gid://shopify/GiftCard/7",
            "amount": {"amount": "5.00", "currencyCode": "USD"},
            "note": "note-value",
            "processedAt": "2026-01-01T00:00:00Z",
        },
        {
            "giftCardCredit": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.debit_gift_card",
        {
            "gift_card_id": "7",
            "amount": {"amount": "5.00", "currencyCode": "USD"},
            "note": "note-value",
            "processed_at": "2026-01-01T00:00:00Z",
        },
        "mutation DebitGiftCard",
        {
            "id": "gid://shopify/GiftCard/7",
            "amount": {"amount": "5.00", "currencyCode": "USD"},
            "note": "note-value",
            "processedAt": "2026-01-01T00:00:00Z",
        },
        {
            "giftCardDebit": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.send_gift_card_notification_to_customer",
        {"gift_card_id": "7"},
        "mutation SendGiftCardNotificationToCustomer",
        {"id": "gid://shopify/GiftCard/7"},
        {
            "giftCardSendNotificationToCustomer": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.send_gift_card_notification_to_recipient",
        {"gift_card_id": "7"},
        "mutation SendGiftCardNotificationToRecipient",
        {"id": "gid://shopify/GiftCard/7"},
        {
            "giftCardSendNotificationToRecipient": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.get_inventory_item_levels",
        {"inventory_item_id": "7", "names": ["a"]},
        "query GetInventoryItemLevels",
        {"id": "gid://shopify/InventoryItem/7", "names": ["a"]},
        {"inventoryItem": {"id": "gid://shopify/Thing/1"}},
        {"inventory_item": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.adjust_inventory_quantities",
        {
            "idempotency_key": "idempotency_key-value",
            "reason": "reason-value",
            "name": "name-value",
            "reference_document_uri": "reference_document_uri-value",
            "changes": [{"key": "value"}],
        },
        "mutation AdjustInventoryQuantities",
        {
            "idempotencyKey": "idempotency_key-value",
            "input": {
                "reason": "reason-value",
                "name": "name-value",
                "referenceDocumentUri": "reference_document_uri-value",
                "changes": [{"key": "value"}],
            },
        },
        {
            "inventoryAdjustQuantities": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.move_inventory_quantities",
        {
            "idempotency_key": "idempotency_key-value",
            "reason": "reason-value",
            "reference_document_uri": "reference_document_uri-value",
            "changes": [{"key": "value"}],
        },
        "mutation MoveInventoryQuantities",
        {
            "idempotencyKey": "idempotency_key-value",
            "input": {
                "reason": "reason-value",
                "referenceDocumentUri": "reference_document_uri-value",
                "changes": [{"key": "value"}],
            },
        },
        {
            "inventoryMoveQuantities": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.set_inventory_quantities",
        {
            "idempotency_key": "idempotency_key-value",
            "reason": "reason-value",
            "name": "name-value",
            "reference_document_uri": "reference_document_uri-value",
            "quantities": [{"key": "value"}],
        },
        "mutation SetInventoryQuantities",
        {
            "idempotencyKey": "idempotency_key-value",
            "input": {
                "reason": "reason-value",
                "name": "name-value",
                "referenceDocumentUri": "reference_document_uri-value",
                "quantities": [{"key": "value"}],
            },
        },
        {
            "inventorySetQuantities": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.list_inventory_transfers",
        {
            "query": "query-value",
            "sort_key": "CREATED_AT",
            "reverse": True,
            "limit": 5,
            "page_info": "c0",
        },
        "query ListInventoryTransfers",
        {
            "query": "query-value",
            "sortKey": "CREATED_AT",
            "reverse": True,
            "first": 5,
            "after": "c0",
        },
        {
            "inventoryTransfers": {
                "nodes": [{"id": "gid://shopify/Thing/1"}],
                "pageInfo": {"hasNextPage": False, "endCursor": "c1"},
            }
        },
        {
            "inventory_transfers": [{"id": "gid://shopify/Thing/1"}],
            "next_page_info": None,
        },
    ),
    _gql_case(
        "shopify.get_inventory_transfer",
        {"inventory_transfer_id": "7"},
        "query GetInventoryTransfer",
        {"id": "gid://shopify/InventoryTransfer/7"},
        {"inventoryTransfer": {"id": "gid://shopify/Thing/1"}},
        {"inventory_transfer": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.create_inventory_transfer",
        {
            "origin_location_id": "7",
            "destination_location_id": "7",
            "line_items": [{"key": "value"}],
            "date_created": "2026-01-01T00:00:00Z",
            "note": "note-value",
            "tags": ["a"],
            "reference_name": "reference_name-value",
            "idempotency_key": "idempotency_key-value",
        },
        "mutation CreateInventoryTransfer",
        {
            "originLocationId": "gid://shopify/Location/7",
            "destinationLocationId": "gid://shopify/Location/7",
            "lineItems": [{"key": "value"}],
            "dateCreated": "2026-01-01T00:00:00Z",
            "note": "note-value",
            "tags": ["a"],
            "referenceName": "reference_name-value",
            "idempotencyKey": "idempotency_key-value",
        },
        {
            "inventoryTransferCreate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.create_ready_to_ship_inventory_transfer",
        {
            "origin_location_id": "7",
            "destination_location_id": "7",
            "line_items": [{"key": "value"}],
            "date_created": "2026-01-01T00:00:00Z",
            "note": "note-value",
            "tags": ["a"],
            "reference_name": "reference_name-value",
            "idempotency_key": "idempotency_key-value",
        },
        "mutation CreateReadyToShipInventoryTransfer",
        {
            "originLocationId": "gid://shopify/Location/7",
            "destinationLocationId": "gid://shopify/Location/7",
            "lineItems": [{"key": "value"}],
            "dateCreated": "2026-01-01T00:00:00Z",
            "note": "note-value",
            "tags": ["a"],
            "referenceName": "reference_name-value",
            "idempotencyKey": "idempotency_key-value",
        },
        {
            "inventoryTransferCreateAsReadyToShip": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.edit_inventory_transfer",
        {
            "inventory_transfer_id": "7",
            "origin_location_id": "7",
            "destination_location_id": "7",
            "date_created": "date_created-value",
            "note": "note-value",
            "tags": ["a"],
            "reference_name": "reference_name-value",
        },
        "mutation EditInventoryTransfer",
        {
            "id": "gid://shopify/InventoryTransfer/7",
            "originId": "gid://shopify/Location/7",
            "destinationId": "gid://shopify/Location/7",
            "dateCreated": "date_created-value",
            "note": "note-value",
            "tags": ["a"],
            "referenceName": "reference_name-value",
        },
        {
            "inventoryTransferEdit": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.set_inventory_transfer_items",
        {
            "inventory_transfer_id": "7",
            "line_items": [{"key": "value"}],
            "idempotency_key": "idempotency_key-value",
        },
        "mutation SetInventoryTransferItems",
        {
            "id": "gid://shopify/InventoryTransfer/7",
            "lineItems": [{"key": "value"}],
            "idempotencyKey": "idempotency_key-value",
        },
        {
            "inventoryTransferSetItems": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.remove_inventory_transfer_items",
        {"inventory_transfer_id": "7", "transfer_line_item_ids": ["7"]},
        "mutation RemoveInventoryTransferItems",
        {
            "id": "gid://shopify/InventoryTransfer/7",
            "transferLineItemIds": ["gid://shopify/InventoryTransferLineItem/7"],
        },
        {
            "inventoryTransferRemoveItems": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.mark_inventory_transfer_ready_to_ship",
        {"inventory_transfer_id": "7"},
        "mutation MarkInventoryTransferReadyToShip",
        {"id": "gid://shopify/InventoryTransfer/7"},
        {
            "inventoryTransferMarkAsReadyToShip": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.cancel_inventory_transfer",
        {"inventory_transfer_id": "7"},
        "mutation CancelInventoryTransfer",
        {"id": "gid://shopify/InventoryTransfer/7"},
        {
            "inventoryTransferCancel": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.delete_inventory_transfer",
        {"inventory_transfer_id": "7"},
        "mutation DeleteInventoryTransfer",
        {"id": "gid://shopify/InventoryTransfer/7"},
        {
            "inventoryTransferDelete": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.duplicate_inventory_transfer",
        {"inventory_transfer_id": "7", "idempotency_key": "idempotency_key-value"},
        "mutation DuplicateInventoryTransfer",
        {
            "id": "gid://shopify/InventoryTransfer/7",
            "idempotencyKey": "idempotency_key-value",
        },
        {
            "inventoryTransferDuplicate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.get_inventory_shipment",
        {"inventory_shipment_id": "7"},
        "query GetInventoryShipment",
        {"id": "gid://shopify/InventoryShipment/7"},
        {"inventoryShipment": {"id": "gid://shopify/Thing/1"}},
        {"inventory_shipment": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.create_inventory_shipment",
        {
            "inventory_transfer_id": "7",
            "line_items": [{"key": "value"}],
            "tracking": {"key": "value"},
            "date_created": "2026-01-01T00:00:00Z",
            "idempotency_key": "idempotency_key-value",
        },
        "mutation CreateInventoryShipment",
        {
            "movementId": "gid://shopify/InventoryTransfer/7",
            "lineItems": [{"key": "value"}],
            "tracking": {"key": "value"},
            "dateCreated": "2026-01-01T00:00:00Z",
            "idempotencyKey": "idempotency_key-value",
        },
        {
            "inventoryShipmentCreate": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.create_in_transit_inventory_shipment",
        {
            "inventory_transfer_id": "7",
            "line_items": [{"key": "value"}],
            "tracking": {"key": "value"},
            "date_created": "2026-01-01T00:00:00Z",
            "idempotency_key": "idempotency_key-value",
        },
        "mutation CreateInTransitInventoryShipment",
        {
            "movementId": "gid://shopify/InventoryTransfer/7",
            "lineItems": [{"key": "value"}],
            "tracking": {"key": "value"},
            "dateCreated": "2026-01-01T00:00:00Z",
            "idempotencyKey": "idempotency_key-value",
        },
        {
            "inventoryShipmentCreateInTransit": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.add_inventory_shipment_items",
        {
            "inventory_shipment_id": "7",
            "line_items": [{"key": "value"}],
            "idempotency_key": "idempotency_key-value",
        },
        "mutation AddInventoryShipmentItems",
        {
            "id": "gid://shopify/InventoryShipment/7",
            "lineItems": [{"key": "value"}],
            "idempotencyKey": "idempotency_key-value",
        },
        {
            "inventoryShipmentAddItems": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.remove_inventory_shipment_items",
        {"inventory_shipment_id": "7", "shipment_line_item_ids": ["7"]},
        "mutation RemoveInventoryShipmentItems",
        {
            "id": "gid://shopify/InventoryShipment/7",
            "lineItems": ["gid://shopify/InventoryShipmentLineItem/7"],
        },
        {
            "inventoryShipmentRemoveItems": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.mark_inventory_shipment_in_transit",
        {"inventory_shipment_id": "7", "date_shipped": "2026-01-01T00:00:00Z"},
        "mutation MarkInventoryShipmentInTransit",
        {
            "id": "gid://shopify/InventoryShipment/7",
            "dateShipped": "2026-01-01T00:00:00Z",
        },
        {
            "inventoryShipmentMarkInTransit": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.set_inventory_shipment_tracking",
        {"inventory_shipment_id": "7", "tracking": {"key": "value"}},
        "mutation SetInventoryShipmentTracking",
        {"id": "gid://shopify/InventoryShipment/7", "tracking": {"key": "value"}},
        {
            "inventoryShipmentSetTracking": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.update_inventory_shipment_item_quantities",
        {"inventory_shipment_id": "7", "items": [{"key": "value"}]},
        "mutation UpdateInventoryShipmentItemQuantities",
        {"id": "gid://shopify/InventoryShipment/7", "items": [{"key": "value"}]},
        {
            "inventoryShipmentUpdateItemQuantities": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.receive_inventory_shipment",
        {
            "inventory_shipment_id": "7",
            "line_items": [{"key": "value"}],
            "date_received": "2026-01-01T00:00:00Z",
            "bulk_receive_action": "ACCEPTED",
            "idempotency_key": "idempotency_key-value",
        },
        "mutation ReceiveInventoryShipment",
        {
            "id": "gid://shopify/InventoryShipment/7",
            "lineItems": [{"key": "value"}],
            "dateReceived": "2026-01-01T00:00:00Z",
            "bulkReceiveAction": "ACCEPTED",
            "idempotencyKey": "idempotency_key-value",
        },
        {
            "inventoryShipmentReceive": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.delete_inventory_shipment",
        {"inventory_shipment_id": "7"},
        "mutation DeleteInventoryShipment",
        {"id": "gid://shopify/InventoryShipment/7"},
        {
            "inventoryShipmentDelete": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.list_bulk_operations",
        {
            "query": "query-value",
            "sort_key": "COMPLETED_AT",
            "reverse": True,
            "limit": 5,
            "page_info": "c0",
        },
        "query ListBulkOperations",
        {
            "query": "query-value",
            "sortKey": "COMPLETED_AT",
            "reverse": True,
            "first": 5,
            "after": "c0",
        },
        {
            "bulkOperations": {
                "nodes": [{"id": "gid://shopify/Thing/1"}],
                "pageInfo": {"hasNextPage": False, "endCursor": "c1"},
            }
        },
        {"bulk_operations": [{"id": "gid://shopify/Thing/1"}], "next_page_info": None},
    ),
    _gql_case(
        "shopify.get_bulk_operation",
        {"bulk_operation_id": "7"},
        "query GetBulkOperation",
        {"id": "gid://shopify/BulkOperation/7"},
        {"bulkOperation": {"id": "gid://shopify/Thing/1"}},
        {"bulk_operation": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.cancel_bulk_operation",
        {"bulk_operation_id": "7"},
        "mutation CancelBulkOperation",
        {"id": "gid://shopify/BulkOperation/7"},
        {
            "bulkOperationCancel": {
                "result": {"id": "gid://shopify/Thing/1"},
                "userErrors": [],
            }
        },
        {"result": {"id": "gid://shopify/Thing/1"}},
    ),
    _gql_case(
        "shopify.mark_order_as_paid",
        {"order_id": "7"},
        "mutation MarkOrderAsPaid",
        {"id": "gid://shopify/Order/7"},
        {
            "orderMarkAsPaid": {
                "order": {
                    "id": "gid://shopify/Order/7",
                    "displayFinancialStatus": "PAID",
                },
                "userErrors": [],
            }
        },
        {"order": {"id": "gid://shopify/Order/7", "displayFinancialStatus": "PAID"}},
    ),
]


@pytest.mark.parametrize("cap,params,operation,variables,data,result", GQL_CASES)
def test_graphql_request_and_response(cap, params, operation, variables, data, result):
    session = fake_session([FakeResponse(200, json_body={"data": data})])
    out = _adapter_with(session).execute(cap, params, CREDS)
    method, url, kwargs = _last_call(session)
    assert method == "POST"
    assert url == GQL_URL
    assert kwargs["json"]["query"].startswith(operation + " ") or kwargs["json"][
        "query"
    ].startswith(operation + "(")
    assert kwargs["json"]["variables"] == variables
    assert kwargs["headers"]["X-Shopify-Access-Token"] == "shpat_test_token"
    assert out == result


class TestGraphQL:
    def test_every_capability_has_a_case(self):
        tested = {p.values[0] for p in GQL_CASES}
        assert tested == set(GQL_ROUTES)

    def test_routes_match_schema(self):
        caps = {c["capability_id"]: c for c in CAPABILITIES}
        for cap_id, route in GQL_ROUTES.items():
            schema = caps[cap_id]["parameter_schema"]
            props = set(schema["properties"])
            required = set(schema.get("required", []))
            gids = {g[0] for g in (*route.gids, *route.optional_gids)}
            used = set(route.args) | set(route.inputs) | gids
            if route.kind == "connection":
                used |= {"limit", "page_info"}
            assert props == used, (cap_id, props ^ used)
            assert {g[0] for g in route.gids} | set(route.required) <= required, cap_id
            for name in [*route.args, *route.inputs]:
                variable = route.input_var if name in route.inputs else _camel(name)
                assert f"${variable}" in route.document, (cap_id, variable)
            for _, _, variable in (*route.gids, *route.optional_gids):
                assert f"${variable}" in route.document, (cap_id, variable)

    def test_only_mutations_change_anything(self):
        caps = {c["capability_id"]: c for c in CAPABILITIES}
        for cap_id, route in GQL_ROUTES.items():
            assert (caps[cap_id]["effect"] != "read") == (
                route.kind == "mutation"
            ), cap_id

    def test_user_errors_raise_bad_request(self):
        body = {
            "data": {
                "metaobjectCreate": {
                    "metaobject": None,
                    "userErrors": [{"field": ["metaobject", "type"], "message": "bad"}],
                }
            }
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "shopify.create_metaobject",
                {"type": "x", "fields": [{"key": "a", "value": "b"}]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert exc.value.message == "metaobject.type: bad"

    def test_throttled_raises_retryable_rate_limit(self):
        body = {
            "errors": [{"message": "Throttled", "extensions": {"code": "THROTTLED"}}]
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("shopify.list_publications", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_access_denied_raises_invalid_token(self):
        body = {
            "errors": [
                {"message": "Access denied", "extensions": {"code": "ACCESS_DENIED"}}
            ]
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("shopify.list_files", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_query_error_raises_bad_request(self):
        body = {"errors": [{"message": "Field 'x' doesn't exist"}]}
        session = fake_session([FakeResponse(200, json_body=body)])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("shopify.list_available_locales", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_node_raises_not_found(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"metaobject": None}})]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "shopify.get_metaobject", {"metaobject_id": "5"}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    def test_invalid_gid_rejected_before_request(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "shopify.delete_files", {"file_ids": ["9"]}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_gid_of_other_shape_rejected(self):
        session = fake_session([])
        with pytest.raises(ExecutionError):
            _adapter_with(session).execute(
                "shopify.get_metaobject",
                {"metaobject_id": "gid://shopify/Metaobject/5\n{ shop { name } }"},
                CREDS,
            )
        session.request.assert_not_called()

    def test_required_argument_enforced(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("shopify.list_metaobjects", {}, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_optional_gid_omitted_when_absent(self):
        data = {
            "orderEditAddVariant": {"calculatedOrder": {"id": "c"}, "userErrors": []}
        }
        session = fake_session([FakeResponse(200, json_body={"data": data})])
        _adapter_with(session).execute(
            "shopify.add_order_edit_variant",
            {"calculated_order_id": "3", "variant_id": "4", "quantity": 1},
            CREDS,
        )
        _, _, kwargs = _last_call(session)
        assert kwargs["json"]["variables"] == {
            "id": "gid://shopify/CalculatedOrder/3",
            "variantId": "gid://shopify/ProductVariant/4",
            "quantity": 1,
        }

    def test_optional_gid_validated(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "shopify.create_inventory_transfer",
                {
                    "origin_location_id": "abc",
                    "line_items": [{"inventoryItemId": "x", "quantity": 1}],
                    "idempotency_key": "k1",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_idempotent_mutations_require_key(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "shopify.adjust_inventory_quantities",
                {
                    "reason": "correction",
                    "name": "available",
                    "changes": [{"delta": 1}],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_idempotency_key_sent_through_directive(self):
        for cap_id, route in GQL_ROUTES.items():
            if "idempotency_key" in route.args:
                assert "@idempotent(key: $idempotencyKey)" in route.document, cap_id
                assert "$idempotencyKey: String!" in route.document, cap_id

    def test_return_input_converts_order_id(self):
        data = {"returnCreate": {"return": {"id": "r"}, "userErrors": []}}
        session = fake_session([FakeResponse(200, json_body={"data": data})])
        out = _adapter_with(session).execute(
            "shopify.create_return",
            {
                "order_id": "450789469",
                "return_line_items": [
                    {
                        "fulfillmentLineItemId": "gid://shopify/FulfillmentLineItem/1",
                        "quantity": 1,
                    }
                ],
            },
            CREDS,
        )
        _, _, kwargs = _last_call(session)
        assert "returnInput: {orderId: $orderId" in kwargs["json"]["query"]
        assert kwargs["json"]["variables"]["orderId"] == "gid://shopify/Order/450789469"
        assert out == {"return": {"id": "r"}}

    def test_return_user_errors_raise_bad_request(self):
        data = {
            "returnProcess": {
                "return": None,
                "userErrors": [{"field": ["input", "returnId"], "message": "closed"}],
            }
        }
        session = fake_session([FakeResponse(200, json_body={"data": data})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "shopify.process_return", {"return_id": "9"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        assert exc.value.message == "input.returnId: closed"

    def test_segment_members_read_edges(self):
        data = {
            "customerSegmentMembers": {
                "totalCount": 1,
                "edges": [{"node": {"id": "m1"}}],
                "pageInfo": {"hasNextPage": False, "endCursor": "c"},
            }
        }
        session = fake_session([FakeResponse(200, json_body={"data": data})])
        out = _adapter_with(session).execute(
            "shopify.list_segment_members", {"segment_id": "5"}, CREDS
        )
        assert out == {"members": [{"id": "m1"}], "next_page_info": None}

    def test_bulk_operation_run_not_exposed(self):
        documents = " ".join(route.document for route in GQL_ROUTES.values())
        assert "bulkOperationRunQuery" not in documents
        assert "bulkOperationRunMutation" not in documents


def _session_with(*outcomes):
    session = MagicMock(spec=["request"])
    session.request.side_effect = list(outcomes)
    return session


_TRANSACTION = {"order_id": "1", "kind": "capture", "amount": "10.00"}


class TestSingleShotWrites:
    def test_timeout_is_not_resent(self):
        session = _session_with(
            requests.Timeout("read timed out"),
            FakeResponse(201, json_body={"transaction": {"id": 9}}),
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "shopify.create_order_transaction", _TRANSACTION, CREDS
            )
        assert session.request.call_count == 1
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is False
        assert "may have been applied" in exc.value.message

    def test_5xx_is_not_resent(self):
        session = _session_with(FakeResponse(503), FakeResponse(201, json_body={}))
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "shopify.create_order_transaction", _TRANSACTION, CREDS
            )
        assert session.request.call_count == 1
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is False

    def test_429_is_retried(self):
        session = _session_with(
            FakeResponse(429, headers={"Retry-After": "0"}),
            FakeResponse(201, json_body={"transaction": {"id": 9}}),
        )
        out = _adapter_with(session).execute(
            "shopify.create_order_transaction", _TRANSACTION, CREDS
        )
        assert out == {"transaction": {"id": 9}}
        assert session.request.call_count == 2

    def test_429_exhausted_stays_rate_limited(self):
        session = _session_with(*[FakeResponse(429) for _ in range(4)])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "shopify.create_gift_card", {"initial_value": "25.00"}, CREDS
            )
        assert session.request.call_count == 4
        assert exc.value.code == RATE_LIMITED

    def test_refund_timeout_is_not_resent(self):
        session = _session_with(requests.ConnectionError("reset"), FakeResponse(201))
        with pytest.raises(ExecutionError):
            _adapter_with(session).execute(
                "shopify.refund_order", {"order_id": "1", "refund": {}}, CREDS
            )
        assert session.request.call_count == 1

    def test_graphql_debit_timeout_is_not_resent(self):
        session = _session_with(requests.Timeout("read timed out"), FakeResponse(200))
        with pytest.raises(ExecutionError):
            _adapter_with(session).execute(
                "shopify.debit_gift_card",
                {"gift_card_id": "7", "amount": {"amount": "5", "currencyCode": "USD"}},
                CREDS,
            )
        assert session.request.call_count == 1

    def test_other_calls_still_retry_timeouts(self):
        session = _session_with(
            requests.Timeout("read timed out"),
            FakeResponse(200, json_body={"products": []}),
        )
        out = _adapter_with(session).execute("shopify.list_products", {}, CREDS)
        assert out["products"] == []
        assert session.request.call_count == 2

    def test_single_shot_ids_are_not_read_only(self):
        caps = {c["capability_id"]: c for c in CAPABILITIES}
        for capability_id in SINGLE_SHOT:
            assert caps[capability_id]["effect"] != "read", capability_id


class TestQueryCost:
    def test_costly_lists_cap_page_size(self):
        caps = {c["capability_id"]: c for c in CAPABILITIES}
        expected = {
            "shopify.list_discounts": 100,
            "shopify.list_markets": 100,
            "shopify.list_returnable_fulfillments": 10,
            "shopify.list_selling_plan_groups": 50,
            "shopify.list_company_locations": 100,
        }
        for capability_id, maximum in expected.items():
            limit = caps[capability_id]["parameter_schema"]["properties"]["limit"]
            assert limit["maximum"] == maximum, capability_id
            assert limit["default"] <= maximum, capability_id

    def test_list_documents_shrink_nested_pages(self):
        assert "codes(first: 5)" in GQL_ROUTES["shopify.list_discounts"].document
        assert "codes(first: 10)" in GQL_ROUTES["shopify.get_discount"].document
        assert (
            "sellingPlans(first: 5)"
            in GQL_ROUTES["shopify.list_selling_plan_groups"].document
        )
        assert (
            "returnableFulfillmentLineItems(first: 25)"
            in GQL_ROUTES["shopify.list_returnable_fulfillments"].document
        )

    def test_order_returns_list_has_no_nested_connections(self):
        document = GQL_ROUTES["shopify.list_order_returns"].document
        assert "returnLineItems" not in document
        assert "reverseFulfillmentOrders" not in document
        assert "returnLineItems" in GQL_ROUTES["shopify.get_return"].document

    def test_default_limit_is_sent_as_first(self):
        data = {
            "sellingPlanGroups": {
                "nodes": [],
                "pageInfo": {"hasNextPage": False, "endCursor": None},
            }
        }
        session = fake_session([FakeResponse(200, json_body={"data": data})])
        _adapter_with(session).execute("shopify.list_selling_plan_groups", {}, CREDS)
        sent = session.request.call_args.kwargs["json"]["variables"]
        assert sent["first"] == 25

    def test_limit_is_clamped_to_maximum(self):
        data = {
            "returnableFulfillments": {
                "nodes": [],
                "pageInfo": {"hasNextPage": False, "endCursor": None},
            }
        }
        session = fake_session([FakeResponse(200, json_body={"data": data})])
        _adapter_with(session).execute(
            "shopify.list_returnable_fulfillments",
            {"order_id": "1", "limit": 250},
            CREDS,
        )
        sent = session.request.call_args.kwargs["json"]["variables"]
        assert sent["first"] == 10

    def test_schema_limits_match_adapter(self):
        caps = {c["capability_id"]: c for c in CAPABILITIES}
        for capability_id, route in GQL_ROUTES.items():
            if route.kind != "connection":
                continue
            limit = caps[capability_id]["parameter_schema"]["properties"]["limit"]
            assert (limit["maximum"], limit["default"]) == route.page, capability_id


class TestInputTypes:
    def _props(self, capability_id):
        caps = {c["capability_id"]: c for c in CAPABILITIES}
        return caps[capability_id]["parameter_schema"]["properties"]

    def test_automatic_bxgy_limit_is_unsigned_int64_string(self):
        for capability_id in (
            "shopify.create_bxgy_automatic_discount",
            "shopify.update_bxgy_automatic_discount",
        ):
            prop = self._props(capability_id)["uses_per_order_limit"]
            assert prop["type"] == "string", capability_id
        code = self._props("shopify.create_bxgy_code_discount")["uses_per_order_limit"]
        assert code["type"] == "integer"

    def test_translatable_resource_type_is_enum(self):
        prop = self._props("shopify.list_translatable_resources")["resource_type"]
        assert "PRODUCT" in prop["enum"]
        assert "ONLINE_STORE_THEME" in prop["enum"]

    def test_fulfillment_event_statuses_include_delay_and_pickup(self):
        prop = self._props("shopify.create_fulfillment_event")["status"]
        assert {"delayed", "carrier_picked_up"} <= set(prop["enum"])


def test_mark_order_as_paid_sends_inline_input():
    query = GQL_ROUTES["shopify.mark_order_as_paid"].document
    assert "orderMarkAsPaid(input: {id: $id})" in query


def test_mark_order_as_paid_user_error():
    data = {
        "orderMarkAsPaid": {
            "order": None,
            "userErrors": [{"field": ["id"], "message": "Order is already paid"}],
        }
    }
    session = fake_session([FakeResponse(200, json_body={"data": data})])
    with pytest.raises(ExecutionError) as exc:
        _adapter_with(session).execute(
            "shopify.mark_order_as_paid", {"order_id": "7"}, CREDS
        )
    assert exc.value.code == BAD_REQUEST
    assert exc.value.message == "id: Order is already paid"
