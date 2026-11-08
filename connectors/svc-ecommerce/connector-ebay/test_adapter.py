"""Tests for the eBay adapter."""

import pytest
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)
from clawband_connector.testing import FakeResponse, fake_session

from adapter import ROUTES, EbayAdapter, _BASE_API, _BASE_APIM, _BASE_APIZ


CREDS = {"access_token": "ebay_test_token"}


def _adapter_with(session) -> EbayAdapter:
    """Build an adapter whose HTTPClients route through ``session``."""
    adapter = EbayAdapter(client_id="cid", client_secret="csecret")
    adapter._http_factory = lambda session=session: HTTPClient(
        base_url=_BASE_API, session=session, backoff_base=0, backoff_max=0
    )
    adapter._identity_http_factory = lambda session=session: HTTPClient(
        base_url=_BASE_APIZ, session=session, backoff_base=0, backoff_max=0
    )
    adapter._media_http_factory = lambda session=session: HTTPClient(
        base_url=_BASE_APIM, session=session, backoff_base=0, backoff_max=0
    )
    return adapter


# -- Auth + plumbing ---------------------------------------------------------


class TestAuthPlumbing:
    def test_missing_access_token_raises_invalid_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ebay.list_inventory_items", {}, {})
        assert exc.value.code == INVALID_TOKEN

    def test_unknown_capability_raises_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ebay.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_default_marketplace_header(self):
        session = fake_session([FakeResponse(200, json_body={"inventoryItems": []})])
        adapter = _adapter_with(session)
        adapter.execute("ebay.list_inventory_items", {}, CREDS)
        headers = session.request.call_args.kwargs["headers"]
        assert headers["X-EBAY-C-MARKETPLACE-ID"] == "EBAY_US"
        assert headers["Authorization"] == "Bearer ebay_test_token"

    def test_marketplace_override(self):
        session = fake_session([FakeResponse(200, json_body={"inventoryItems": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "ebay.list_inventory_items", {"marketplace_id": "EBAY_GB"}, CREDS
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["X-EBAY-C-MARKETPLACE-ID"] == "EBAY_GB"

    def test_401_raises_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={})])
        adapter = _adapter_with(session)
        # Force the token's expires_at into the past so OAuth2Client tries
        # to refresh; with no refresh_token in CREDS it raises INVALID_TOKEN
        # before any HTTP call — that's the correct behaviour, but for this
        # test we want the 401 path. Cleanest path: skip refresh by ensuring
        # the access token is still considered valid.
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ebay.list_inventory_items", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_429_raises_rate_limited_after_retries(self):
        session = fake_session(
            [FakeResponse(429, headers={"Retry-After": "0"}) for _ in range(4)]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ebay.list_inventory_items", {}, CREDS)
        assert exc.value.code == RATE_LIMITED


# -- Identity ----------------------------------------------------------------


class TestGetMe:
    def test_routes_to_apiz_host(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "userId": "u1",
                        "username": "seller",
                        "accountType": "BUSINESS",
                        "registrationMarketplaceId": "EBAY_US",
                        "status": "CONFIRMED",
                        "email": "x@example.com",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("ebay.get_me", {}, CREDS)
        assert result["user"]["username"] == "seller"
        url = session.request.call_args.args[1]
        assert url.startswith(_BASE_APIZ)
        assert "/commerce/identity/v1/user/" in url


class TestVerify:
    def test_verify_runs_get_me_once(self):
        session = fake_session([FakeResponse(200, json_body={"userId": "u1"})])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "ebay.get_me"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{_BASE_APIZ}/commerce/identity/v1/user/"

    def test_verify_401_does_not_fall_back(self):
        session = fake_session([FakeResponse(401, json_body={"errors": []})])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_a_safe_capability(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "ebay.get_me")
        assert not cap.get("destructive")


# -- Inventory items ---------------------------------------------------------


class TestInventoryItems:
    def test_list_passes_limit_and_offset(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"inventoryItems": [{"sku": "A"}], "total": 1}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ebay.list_inventory_items", {"limit": 25, "offset": 100}, CREDS
        )
        assert result["inventoryItems"][0]["sku"] == "A"
        params = session.request.call_args.kwargs["params"]
        assert params["limit"] == 25
        assert params["offset"] == 100

    def test_list_clamps_limit_to_max(self):
        session = fake_session([FakeResponse(200, json_body={"inventoryItems": []})])
        adapter = _adapter_with(session)
        adapter.execute("ebay.list_inventory_items", {"limit": 9999}, CREDS)
        assert session.request.call_args.kwargs["params"]["limit"] == 200

    def test_get_inventory_item_by_sku(self):
        session = fake_session([FakeResponse(200, json_body={"sku": "S1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ebay.get_inventory_item", {"inventory_item_sku": "S1"}, CREDS
        )
        assert result["inventoryItem"]["sku"] == "S1"
        url = session.request.call_args.args[1]
        assert "/inventory_item/S1" in url

    def test_get_inventory_item_404_raises_not_found(self):
        session = fake_session([FakeResponse(404, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ebay.get_inventory_item", {"inventory_item_sku": "missing"}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    def test_create_or_update_inventory_item_puts_full_body(self):
        session = fake_session([FakeResponse(204, json_body=None)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ebay.create_or_update_inventory_item",
            {
                "sku": "ABC",
                "product": {
                    "title": "Widget",
                    "imageUrls": ["https://img.example/x.jpg"],
                },
                "condition": "NEW",
                "availability": {
                    "shipToLocationAvailability": {"quantity": 10},
                },
            },
            CREDS,
        )
        assert result == {"sku": "ABC"}
        call = session.request.call_args
        assert call.args[0] == "PUT"
        body = call.kwargs["json"]
        assert body["product"]["title"] == "Widget"
        assert body["condition"] == "NEW"
        assert body["availability"]["shipToLocationAvailability"]["quantity"] == 10
        headers = call.kwargs["headers"]
        assert headers["Content-Type"] == "application/json"
        assert headers["Content-Language"] == "en-US"

    def test_create_or_update_inventory_item_requires_product_title(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ebay.create_or_update_inventory_item",
                {
                    "sku": "X",
                    "product": {"imageUrls": ["https://img"]},
                    "condition": "NEW",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_or_update_inventory_item_requires_image_urls(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ebay.create_or_update_inventory_item",
                {"sku": "X", "product": {"title": "t"}, "condition": "NEW"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_inventory_item_with_confirm(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ebay.delete_inventory_item",
            {"inventory_item_sku": "S1"},
            CREDS,
        )
        assert result == {"ok": True}
        assert session.request.call_args.args[0] == "DELETE"


# -- Offers ------------------------------------------------------------------


class TestOffers:
    def test_list_offers_passes_sku_query(self):
        session = fake_session(
            [FakeResponse(200, json_body={"offers": [], "total": 0})]
        )
        adapter = _adapter_with(session)
        adapter.execute("ebay.list_offers", {"inventory_item_sku": "SKU1"}, CREDS)
        params = session.request.call_args.kwargs["params"]
        assert params["sku"] == "SKU1"

    def test_create_offer_posts_required_body(self):
        session = fake_session([FakeResponse(201, json_body={"offerId": "off_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ebay.create_offer",
            {
                "sku": "SKU1",
                "marketplaceId": "EBAY_US",
                "format": "FIXED_PRICE",
                "availableQuantity": 5,
                "categoryId": "12345",
                "listingPolicies": {
                    "fulfillmentPolicyId": "f1",
                    "paymentPolicyId": "p1",
                    "returnPolicyId": "r1",
                },
                "pricingSummary": {"price": {"value": "9.99", "currency": "USD"}},
                "merchantLocationKey": "loc1",
            },
            CREDS,
        )
        assert result == {"offerId": "off_1"}
        body = session.request.call_args.kwargs["json"]
        assert body["sku"] == "SKU1"
        assert body["merchantLocationKey"] == "loc1"
        assert body["pricingSummary"]["price"]["value"] == "9.99"

    def test_create_offer_missing_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ebay.create_offer", {"sku": "S"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_publish_offer(self):
        session = fake_session([FakeResponse(200, json_body={"listingId": "list_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute("ebay.publish_offer", {"offer_id": "off_1"}, CREDS)
        assert result == {"listingId": "list_1"}
        url = session.request.call_args.args[1]
        assert url.endswith("/offer/off_1/publish")

    def test_withdraw_offer_with_confirm(self):
        session = fake_session([FakeResponse(200, json_body={"listingId": "list_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ebay.withdraw_offer",
            {"offer_id": "off_1"},
            CREDS,
        )
        assert result["ok"] is True
        assert result["listingId"] == "list_1"


# -- Orders ------------------------------------------------------------------


class TestOrders:
    def test_list_orders_builds_filter_string(self):
        session = fake_session(
            [FakeResponse(200, json_body={"orders": [], "total": 0})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "ebay.list_orders",
            {
                "order_status": "UNFULFILLED",
                "creation_date_from": "2024-01-01T00:00:00Z",
                "creation_date_to": "2024-02-01T00:00:00Z",
            },
            CREDS,
        )
        params = session.request.call_args.kwargs["params"]
        assert "orderfulfillmentstatus:{NOT_STARTED|IN_PROGRESS}" in params["filter"]
        assert (
            "creationdate:[2024-01-01T00:00:00Z..2024-02-01T00:00:00Z]"
            in params["filter"]
        )

    def test_list_orders_fulfilled_status(self):
        session = fake_session([FakeResponse(200, json_body={"orders": []})])
        adapter = _adapter_with(session)
        adapter.execute("ebay.list_orders", {"order_status": "FULFILLED"}, CREDS)
        params = session.request.call_args.kwargs["params"]
        assert params["filter"] == "orderfulfillmentstatus:{FULFILLED|IN_PROGRESS}"

    def test_list_orders_rejects_unsupported_status(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ebay.list_orders", {"order_status": "CANCELED"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "params",
        [
            {"creation_date_to": "2024-02-01T00:00:00Z"},
            {"last_modified_date_to": "2024-02-01T00:00:00Z"},
        ],
    )
    def test_list_orders_rejects_end_without_start(self, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ebay.list_orders", params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_list_orders_no_filter_when_unspecified(self):
        session = fake_session([FakeResponse(200, json_body={"orders": []})])
        adapter = _adapter_with(session)
        adapter.execute("ebay.list_orders", {}, CREDS)
        params = session.request.call_args.kwargs["params"]
        assert "filter" not in params

    def test_get_order(self):
        session = fake_session(
            [FakeResponse(200, json_body={"orderId": "ord_1", "lineItems": []})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("ebay.get_order", {"order_id": "ord_1"}, CREDS)
        assert result["order"]["orderId"] == "ord_1"

    def test_ship_order_returns_fulfillment_id_from_body(self):
        session = fake_session([FakeResponse(201, json_body={"fulfillmentId": "ff_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ebay.ship_order",
            {
                "order_id": "ord_1",
                "lineItems": [{"lineItemId": "li_1", "quantity": 1}],
                "shippingCarrierCode": "USPS",
                "trackingNumber": "TRACK123",
            },
            CREDS,
        )
        assert result == {"fulfillmentId": "ff_1"}

    def test_ship_order_extracts_id_from_location_header(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    headers={
                        "Location": (
                            "https://api.ebay.com/sell/fulfillment/v1/order/"
                            "ord_1/shipping_fulfillment/ff_from_loc"
                        )
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ebay.ship_order",
            {
                "order_id": "ord_1",
                "lineItems": [{"lineItemId": "li_1", "quantity": 1}],
                "shippingCarrierCode": "USPS",
                "trackingNumber": "TRACK123",
            },
            CREDS,
        )
        assert result == {"fulfillmentId": "ff_from_loc"}

    def test_issue_refund_with_confirm(self):
        session = fake_session([FakeResponse(200, json_body={"refundId": "ref_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ebay.issue_refund",
            {
                "order_id": "ord_1",
                "reasonForRefund": "BUYER_RETURN",
                "totalAmount": {"value": "5.00", "currency": "USD"},
            },
            CREDS,
        )
        assert result == {"refundId": "ref_1"}
        body = session.request.call_args.kwargs["json"]
        assert body["reasonForRefund"] == "BUYER_RETURN"
        assert body["totalAmount"]["value"] == "5.00"


# -- Browse / catalog --------------------------------------------------------


class TestBrowse:
    def test_search_passes_q_and_defaults_sort(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "total": 1,
                        "itemSummaries": [{"itemId": "v1|123", "title": "X"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("ebay.browse_search", {"q": "nintendo"}, CREDS)
        assert result["total"] == 1
        params = session.request.call_args.kwargs["params"]
        assert params["q"] == "nintendo"
        assert params["sort"] == "newlyListed"

    def test_search_joins_category_ids(self):
        session = fake_session([FakeResponse(200, json_body={"itemSummaries": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "ebay.browse_search",
            {"q": "x", "category_ids": ["1", "2"]},
            CREDS,
        )
        assert session.request.call_args.kwargs["params"]["category_ids"] == "1,2"

    def test_search_missing_q(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ebay.browse_search", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_item_by_id(self):
        session = fake_session(
            [FakeResponse(200, json_body={"itemId": "v1|999", "title": "T"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("ebay.browse_get_item", {"item_id": "v1|999"}, CREDS)
        assert result["item"]["title"] == "T"
        url = session.request.call_args.args[1]
        assert url.endswith("/buy/browse/v1/item/v1%7C999")


# -- Account policies / locations --------------------------------------------


class TestAccount:
    def test_fulfillment_policies_passes_marketplace_query(self):
        session = fake_session(
            [FakeResponse(200, json_body={"fulfillmentPolicies": [{"name": "fast"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ebay.get_fulfillment_policies", {"marketplace_id": "EBAY_GB"}, CREDS
        )
        assert result["fulfillmentPolicies"][0]["name"] == "fast"
        params = session.request.call_args.kwargs["params"]
        assert params["marketplace_id"] == "EBAY_GB"

    def test_payment_policies(self):
        session = fake_session(
            [FakeResponse(200, json_body={"paymentPolicies": [{"name": "p"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("ebay.get_payment_policies", {}, CREDS)
        assert result["paymentPolicies"][0]["name"] == "p"

    def test_return_policies(self):
        session = fake_session(
            [FakeResponse(200, json_body={"returnPolicies": [{"name": "r"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("ebay.get_return_policies", {}, CREDS)
        assert result["returnPolicies"][0]["name"] == "r"

    def test_locations(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "locations": [{"merchantLocationKey": "loc1"}],
                        "total": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("ebay.get_locations", {}, CREDS)
        assert result["locations"][0]["merchantLocationKey"] == "loc1"


# -- Taxonomy ----------------------------------------------------------------


class TestTaxonomy:
    def test_category_suggestions_defaults_tree_id_to_us(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "categorySuggestions": [
                            {
                                "category": {
                                    "categoryId": "9355",
                                    "categoryName": "Cell Phones",
                                }
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ebay.get_taxonomy_category_suggestions",
            {"q": "iphone case"},
            CREDS,
        )
        assert result["categorySuggestions"][0]["category"]["categoryId"] == "9355"
        url = session.request.call_args.args[1]
        assert "/category_tree/0/get_category_suggestions" in url
        params = session.request.call_args.kwargs["params"]
        assert params["q"] == "iphone case"

    def test_category_suggestions_missing_q(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ebay.get_taxonomy_category_suggestions", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# -- Capabilities export -----------------------------------------------------


class TestCapabilitiesExport:
    def test_all_handler_ids_match_capabilities(self):
        from capabilities import CAPABILITIES

        declared = {cap["capability_id"] for cap in CAPABILITIES}
        # Sanity check: every declared capability is wired in the adapter.
        adapter = EbayAdapter()
        for cap_id in declared:
            with pytest.raises(ExecutionError) as exc:
                # No credentials → INVALID_TOKEN / BAD_REQUEST, but never the
                # "unknown capability" path. That confirms the handler exists.
                adapter.execute(cap_id, {}, {})
            assert "unknown capability" not in exc.value.message, (
                f"capability {cap_id} declared but not wired in adapter"
            )


# -- Route-backed capabilities -----------------------------------------------

INV = f"{_BASE_API}/sell/inventory/v1"
ACCT = f"{_BASE_API}/sell/account/v1"
FUL = f"{_BASE_API}/sell/fulfillment/v1"
DISPUTE = f"{_BASE_APIZ}/sell/fulfillment/v1/payment_dispute"
FIN = f"{_BASE_APIZ}/sell/finances/v1"
MKT = f"{_BASE_API}/sell/marketing/v1"
CMP = f"{MKT}/ad_campaign/c1"
NO_CONTENT = {"response": FakeResponse(204), "result": {"ok": True}}
META = f"{_BASE_API}/sell/metadata/v1"
TAX = f"{_BASE_API}/commerce/taxonomy/v1"
MSG = f"{_BASE_API}/commerce/message/v1"
FB = f"{_BASE_API}/commerce/feedback/v1"
SUBS = f"{_BASE_API}/commerce/notification/v1/subscription"
STORE = f"{_BASE_API}/sell/stores/v1/store"
FEED = f"{_BASE_API}/sell/feed/v1"
ACCT2 = f"{_BASE_API}/sell/account/v2"
PO = f"{_BASE_API}/post-order/v2"
AMT = {"value": "5.00", "currency": "USD"}

READ_ONLY_POSTS = {
    "ebay.check_cancellation_eligibility",
    "ebay.get_compatibilities_by_specification",
    "ebay.get_compatibility_property_names",
    "ebay.get_compatibility_property_values",
    "ebay.get_multi_compatibility_property_values",
    "ebay.get_product_compatibilities",
    "ebay.translate",
    "ebay.browse_check_compatibility",
    "ebay.find_listing_recommendations",
    "ebay.suggest_max_cpc",
    "ebay.suggest_bids",
    "ebay.suggest_keywords",
    "ebay.bulk_get_inventory_items",
    "ebay.get_listing_fees",
}


def _case(cap, params, method, url, query=None, body=None, response=None, result=None):
    return pytest.param(
        cap,
        params,
        method,
        url,
        query,
        body,
        response or FakeResponse(200, json_body={"ok": "yes"}),
        result if result is not None else {"ok": "yes"},
        id=cap,
    )


ROUTE_CASES = [
    _case(
        "ebay.bulk_create_or_replace_inventory_items",
        {"requests": [{"sku": "A", "locale": "en_US"}]},
        "POST",
        f"{INV}/bulk_create_or_replace_inventory_item",
        body={"requests": [{"sku": "A", "locale": "en_US"}]},
        response=FakeResponse(207, json_body={"responses": [{"sku": "A"}]}),
        result={"responses": [{"sku": "A"}]},
    ),
    _case(
        "ebay.bulk_get_inventory_items",
        {"requests": [{"sku": "A"}]},
        "POST",
        f"{INV}/bulk_get_inventory_item",
        body={"requests": [{"sku": "A"}]},
    ),
    _case(
        "ebay.bulk_update_price_quantity",
        {"requests": [{"sku": "A", "shipToLocationAvailability": {"quantity": 3}}]},
        "POST",
        f"{INV}/bulk_update_price_quantity",
        body={
            "requests": [{"sku": "A", "shipToLocationAvailability": {"quantity": 3}}]
        },
    ),
    _case(
        "ebay.get_product_compatibility",
        {"inventory_item_sku": "A 1"},
        "GET",
        f"{INV}/inventory_item/A%201/product_compatibility",
    ),
    _case(
        "ebay.create_or_replace_product_compatibility",
        {"inventory_item_sku": "A", "compatibleProducts": [{"notes": "fits"}]},
        "PUT",
        f"{INV}/inventory_item/A/product_compatibility",
        body={"compatibleProducts": [{"notes": "fits"}]},
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.delete_product_compatibility",
        {"inventory_item_sku": "A"},
        "DELETE",
        f"{INV}/inventory_item/A/product_compatibility",
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.get_inventory_item_group",
        {"inventory_item_group_key": "G1"},
        "GET",
        f"{INV}/inventory_item_group/G1",
    ),
    _case(
        "ebay.create_or_replace_inventory_item_group",
        {
            "inventory_item_group_key": "G1",
            "title": "Shirt",
            "variantSKUs": ["S-RED", "S-BLUE"],
            "variesBy": {"specifications": [{"name": "Color"}]},
        },
        "PUT",
        f"{INV}/inventory_item_group/G1",
        body={
            "title": "Shirt",
            "variantSKUs": ["S-RED", "S-BLUE"],
            "variesBy": {"specifications": [{"name": "Color"}]},
        },
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.delete_inventory_item_group",
        {"inventory_item_group_key": "G1"},
        "DELETE",
        f"{INV}/inventory_item_group/G1",
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.bulk_migrate_listings",
        {"requests": [{"listingId": "123"}]},
        "POST",
        f"{INV}/bulk_migrate_listing",
        body={"requests": [{"listingId": "123"}]},
    ),
    _case(
        "ebay.get_sku_location_mapping",
        {"listing_id": "123", "inventory_item_sku": "A"},
        "GET",
        f"{INV}/listing/123/sku/A/locations",
    ),
    _case(
        "ebay.create_or_replace_sku_location_mapping",
        {
            "listing_id": "123",
            "inventory_item_sku": "A",
            "locations": [{"merchantLocationKey": "wh1"}],
        },
        "PUT",
        f"{INV}/listing/123/sku/A/locations",
        body={"locations": [{"merchantLocationKey": "wh1"}]},
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.delete_sku_location_mapping",
        {"listing_id": "123", "inventory_item_sku": "A"},
        "DELETE",
        f"{INV}/listing/123/sku/A/locations",
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.bulk_create_offers",
        {"requests": [{"sku": "A"}]},
        "POST",
        f"{INV}/bulk_create_offer",
        body={"requests": [{"sku": "A"}]},
    ),
    _case(
        "ebay.bulk_publish_offers",
        {"requests": [{"offerId": "o1"}]},
        "POST",
        f"{INV}/bulk_publish_offer",
        body={"requests": [{"offerId": "o1"}]},
    ),
    _case(
        "ebay.get_offer",
        {"offer_id": "o1"},
        "GET",
        f"{INV}/offer/o1",
        response=FakeResponse(200, json_body={"offerId": "o1"}),
        result={"offerId": "o1"},
    ),
    _case(
        "ebay.update_offer",
        {
            "offer_id": "o1",
            "availableQuantity": 2,
            "pricingSummary": {"price": {"value": "5.00", "currency": "USD"}},
        },
        "PUT",
        f"{INV}/offer/o1",
        body={
            "availableQuantity": 2,
            "pricingSummary": {"price": {"value": "5.00", "currency": "USD"}},
        },
    ),
    _case(
        "ebay.delete_offer",
        {"offer_id": "o1"},
        "DELETE",
        f"{INV}/offer/o1",
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.get_listing_fees",
        {"offers": [{"offerId": "o1"}]},
        "POST",
        f"{INV}/offer/get_listing_fees",
        body={"offers": [{"offerId": "o1"}]},
    ),
    _case(
        "ebay.publish_offer_by_inventory_item_group",
        {"inventoryItemGroupKey": "G1"},
        "POST",
        f"{INV}/offer/publish_by_inventory_item_group",
        body={"inventoryItemGroupKey": "G1", "marketplaceId": "EBAY_US"},
        response=FakeResponse(200, json_body={"listingId": "L1"}),
        result={"listingId": "L1"},
    ),
    _case(
        "ebay.withdraw_offer_by_inventory_item_group",
        {"inventoryItemGroupKey": "G1", "marketplaceId": "EBAY_GB"},
        "POST",
        f"{INV}/offer/withdraw_by_inventory_item_group",
        body={"inventoryItemGroupKey": "G1", "marketplaceId": "EBAY_GB"},
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.get_location",
        {"merchant_location_key": "wh1"},
        "GET",
        f"{INV}/location/wh1",
    ),
    _case(
        "ebay.create_location",
        {
            "merchant_location_key": "wh1",
            "location": {"address": {"postalCode": "95125", "country": "US"}},
            "locationTypes": ["WAREHOUSE"],
        },
        "POST",
        f"{INV}/location/wh1",
        body={
            "location": {"address": {"postalCode": "95125", "country": "US"}},
            "locationTypes": ["WAREHOUSE"],
        },
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.update_location",
        {"merchant_location_key": "wh1", "name": "Main"},
        "POST",
        f"{INV}/location/wh1/update_location_details",
        body={"name": "Main"},
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.delete_location",
        {"merchant_location_key": "wh1"},
        "DELETE",
        f"{INV}/location/wh1",
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.disable_location",
        {"merchant_location_key": "wh1"},
        "POST",
        f"{INV}/location/wh1/disable",
        response=FakeResponse(200, json_body={}),
        result={"ok": True},
    ),
    _case(
        "ebay.enable_location",
        {"merchant_location_key": "wh1"},
        "POST",
        f"{INV}/location/wh1/enable",
        response=FakeResponse(200, json_body={}),
        result={"ok": True},
    ),
    _case(
        "ebay.create_fulfillment_policy",
        {"name": "Fast", "categoryTypes": [{"name": "ALL_EXCLUDING_MOTORS_VEHICLES"}]},
        "POST",
        f"{ACCT}/fulfillment_policy/",
        body={
            "name": "Fast",
            "categoryTypes": [{"name": "ALL_EXCLUDING_MOTORS_VEHICLES"}],
            "marketplaceId": "EBAY_US",
        },
        response=FakeResponse(201, json_body={"fulfillmentPolicyId": "fp1"}),
        result={"fulfillmentPolicyId": "fp1"},
    ),
    _case(
        "ebay.get_fulfillment_policy",
        {"fulfillment_policy_id": "fp1"},
        "GET",
        f"{ACCT}/fulfillment_policy/fp1",
    ),
    _case(
        "ebay.get_fulfillment_policy_by_name",
        {"name": "Fast"},
        "GET",
        f"{ACCT}/fulfillment_policy/get_by_policy_name",
        query={"marketplace_id": "EBAY_US", "name": "Fast"},
    ),
    _case(
        "ebay.update_fulfillment_policy",
        {"fulfillment_policy_id": "fp1", "name": "Fast", "marketplaceId": "EBAY_GB"},
        "PUT",
        f"{ACCT}/fulfillment_policy/fp1",
        body={"name": "Fast", "marketplaceId": "EBAY_GB"},
    ),
    _case(
        "ebay.delete_fulfillment_policy",
        {"fulfillment_policy_id": "fp1"},
        "DELETE",
        f"{ACCT}/fulfillment_policy/fp1",
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.create_payment_policy",
        {"name": "Pay", "immediatePay": True},
        "POST",
        f"{ACCT}/payment_policy",
        body={"name": "Pay", "immediatePay": True, "marketplaceId": "EBAY_US"},
    ),
    _case(
        "ebay.get_payment_policy",
        {"payment_policy_id": "pp1"},
        "GET",
        f"{ACCT}/payment_policy/pp1",
    ),
    _case(
        "ebay.get_payment_policy_by_name",
        {"name": "Pay", "marketplace_id": "EBAY_DE"},
        "GET",
        f"{ACCT}/payment_policy/get_by_policy_name",
        query={"marketplace_id": "EBAY_DE", "name": "Pay"},
    ),
    _case(
        "ebay.update_payment_policy",
        {"payment_policy_id": "pp1", "name": "Pay"},
        "PUT",
        f"{ACCT}/payment_policy/pp1",
        body={"name": "Pay", "marketplaceId": "EBAY_US"},
    ),
    _case(
        "ebay.delete_payment_policy",
        {"payment_policy_id": "pp1"},
        "DELETE",
        f"{ACCT}/payment_policy/pp1",
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.create_return_policy",
        {"name": "30d", "returnsAccepted": True},
        "POST",
        f"{ACCT}/return_policy",
        body={"name": "30d", "returnsAccepted": True, "marketplaceId": "EBAY_US"},
    ),
    _case(
        "ebay.get_return_policy",
        {"return_policy_id": "rp1"},
        "GET",
        f"{ACCT}/return_policy/rp1",
    ),
    _case(
        "ebay.get_return_policy_by_name",
        {"name": "30d"},
        "GET",
        f"{ACCT}/return_policy/get_by_policy_name",
        query={"marketplace_id": "EBAY_US", "name": "30d"},
    ),
    _case(
        "ebay.update_return_policy",
        {"return_policy_id": "rp1", "name": "30d", "returnsAccepted": False},
        "PUT",
        f"{ACCT}/return_policy/rp1",
        body={"name": "30d", "returnsAccepted": False, "marketplaceId": "EBAY_US"},
    ),
    _case(
        "ebay.delete_return_policy",
        {"return_policy_id": "rp1"},
        "DELETE",
        f"{ACCT}/return_policy/rp1",
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.list_custom_policies",
        {"policy_types": ["PRODUCT_COMPLIANCE", "TAKE_BACK"]},
        "GET",
        f"{ACCT}/custom_policy/",
        query={"policy_types": "PRODUCT_COMPLIANCE,TAKE_BACK"},
    ),
    _case(
        "ebay.get_custom_policy",
        {"custom_policy_id": "cp1"},
        "GET",
        f"{ACCT}/custom_policy/cp1",
    ),
    _case(
        "ebay.create_custom_policy",
        {
            "name": "n",
            "label": "l",
            "description": "d",
            "policyType": "TAKE_BACK",
        },
        "POST",
        f"{ACCT}/custom_policy/",
        body={"description": "d", "label": "l", "name": "n", "policyType": "TAKE_BACK"},
        response=FakeResponse(201, headers={"Location": f"{ACCT}/custom_policy/cp9"}),
        result={"ok": True, "resourceId": "cp9"},
    ),
    _case(
        "ebay.update_custom_policy",
        {"custom_policy_id": "cp1", "name": "n", "label": "l", "description": "d"},
        "PUT",
        f"{ACCT}/custom_policy/cp1",
        body={"description": "d", "label": "l", "name": "n"},
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.get_payments_program",
        {},
        "GET",
        f"{ACCT}/payments_program/EBAY_US/EBAY_PAYMENTS",
    ),
    _case(
        "ebay.get_payments_program_onboarding",
        {"marketplace_id": "EBAY_GB"},
        "GET",
        f"{ACCT}/payments_program/EBAY_GB/EBAY_PAYMENTS/onboarding",
    ),
    _case("ebay.get_privileges", {}, "GET", f"{ACCT}/privilege"),
    _case(
        "ebay.get_opted_in_programs", {}, "GET", f"{ACCT}/program/get_opted_in_programs"
    ),
    _case(
        "ebay.opt_in_to_program",
        {"programType": "OUT_OF_STOCK_CONTROL"},
        "POST",
        f"{ACCT}/program/opt_in",
        body={"programType": "OUT_OF_STOCK_CONTROL"},
    ),
    _case(
        "ebay.opt_out_of_program",
        {"programType": "OUT_OF_STOCK_CONTROL"},
        "POST",
        f"{ACCT}/program/opt_out",
        body={"programType": "OUT_OF_STOCK_CONTROL"},
    ),
    _case(
        "ebay.get_rate_tables",
        {"country_code": "US"},
        "GET",
        f"{ACCT}/rate_table",
        query={"country_code": "US"},
    ),
    _case(
        "ebay.list_sales_taxes",
        {"country_code": "US"},
        "GET",
        f"{ACCT}/sales_tax",
        query={"country_code": "US"},
    ),
    _case(
        "ebay.get_sales_tax",
        {"country_code": "US", "jurisdiction_id": "CA"},
        "GET",
        f"{ACCT}/sales_tax/US/CA",
    ),
    _case(
        "ebay.create_or_replace_sales_tax",
        {"country_code": "US", "jurisdiction_id": "CA", "salesTaxPercentage": "7.75"},
        "PUT",
        f"{ACCT}/sales_tax/US/CA",
        body={"salesTaxPercentage": "7.75"},
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.delete_sales_tax",
        {"country_code": "US", "jurisdiction_id": "CA"},
        "DELETE",
        f"{ACCT}/sales_tax/US/CA",
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.bulk_create_or_replace_sales_tax",
        {"salesTaxInputList": [{"countryCode": "US", "taxJurisdictionId": "NY"}]},
        "POST",
        f"{ACCT}/bulk_create_or_replace_sales_tax",
        body={"salesTaxInputList": [{"countryCode": "US", "taxJurisdictionId": "NY"}]},
    ),
    _case(
        "ebay.get_selling_subscriptions",
        {"limit": 500, "continuation_token": "t1"},
        "GET",
        f"{ACCT}/subscription",
        query={"limit": 100, "continuation_token": "t1"},
    ),
    _case(
        "ebay.get_kyc",
        {},
        "GET",
        f"{ACCT}/kyc",
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.get_advertising_eligibility",
        {"program_types": ["PROMOTED_LISTINGS_STANDARD"]},
        "GET",
        f"{ACCT}/advertising_eligibility",
        query={"program_types": "PROMOTED_LISTINGS_STANDARD"},
    ),
    _case(
        "ebay.list_shipping_fulfillments",
        {"order_id": "o-1"},
        "GET",
        f"{FUL}/order/o-1/shipping_fulfillment",
    ),
    _case(
        "ebay.get_shipping_fulfillment",
        {"order_id": "o-1", "fulfillment_id": "f1"},
        "GET",
        f"{FUL}/order/o-1/shipping_fulfillment/f1",
    ),
    _case(
        "ebay.list_payment_disputes",
        {"payment_dispute_status": ["OPEN", "ACTION_NEEDED"], "limit": 999},
        "GET",
        f"{_BASE_APIZ}/sell/fulfillment/v1/payment_dispute_summary",
        query={"payment_dispute_status": "OPEN,ACTION_NEEDED", "limit": 200},
    ),
    _case(
        "ebay.get_payment_dispute",
        {"payment_dispute_id": "d1"},
        "GET",
        f"{DISPUTE}/d1",
    ),
    _case(
        "ebay.get_payment_dispute_activities",
        {"payment_dispute_id": "d1"},
        "GET",
        f"{DISPUTE}/d1/activity",
    ),
    _case(
        "ebay.accept_payment_dispute",
        {"payment_dispute_id": "d1", "revision": 2},
        "POST",
        f"{DISPUTE}/d1/accept",
        body={"revision": 2},
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.contest_payment_dispute",
        {"payment_dispute_id": "d1", "revision": 0, "note": "shipped"},
        "POST",
        f"{DISPUTE}/d1/contest",
        body={"note": "shipped", "revision": 0},
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.add_payment_dispute_evidence",
        {
            "payment_dispute_id": "d1",
            "evidenceType": "PROOF_OF_DELIVERY",
            "files": [{"fileId": "f1"}],
            "lineItems": [{"itemId": "1", "lineItemId": "2"}],
        },
        "POST",
        f"{DISPUTE}/d1/add_evidence",
        body={
            "evidenceType": "PROOF_OF_DELIVERY",
            "files": [{"fileId": "f1"}],
            "lineItems": [{"itemId": "1", "lineItemId": "2"}],
        },
        response=FakeResponse(200, json_body={"evidenceId": "e1"}),
        result={"evidenceId": "e1"},
    ),
    _case(
        "ebay.update_payment_dispute_evidence",
        {
            "payment_dispute_id": "d1",
            "evidenceId": "e1",
            "evidenceType": "PROOF_OF_DELIVERY",
            "files": [{"fileId": "f2"}],
            "lineItems": [{"itemId": "1", "lineItemId": "2"}],
        },
        "POST",
        f"{DISPUTE}/d1/update_evidence",
        body={
            "evidenceId": "e1",
            "evidenceType": "PROOF_OF_DELIVERY",
            "files": [{"fileId": "f2"}],
            "lineItems": [{"itemId": "1", "lineItemId": "2"}],
        },
        response=FakeResponse(204),
        result={"ok": True},
    ),
    _case(
        "ebay.list_transactions",
        {"filter": "transactionType:{SALE}", "limit": 5000, "offset": 20},
        "GET",
        f"{FIN}/transaction",
        query={"filter": "transactionType:{SALE}", "limit": 1000, "offset": 20},
    ),
    _case(
        "ebay.get_transaction_summary",
        {"filter": "transactionStatus:{PAYOUT}"},
        "GET",
        f"{FIN}/transaction_summary",
        query={"filter": "transactionStatus:{PAYOUT}"},
    ),
    _case(
        "ebay.list_payouts",
        {"sort": "-payoutDate"},
        "GET",
        f"{FIN}/payout",
        query={"sort": "-payoutDate"},
    ),
    _case("ebay.get_payout", {"payout_id": "p1"}, "GET", f"{FIN}/payout/p1"),
    _case("ebay.get_payout_summary", {}, "GET", f"{FIN}/payout_summary"),
    _case("ebay.get_seller_funds_summary", {}, "GET", f"{FIN}/seller_funds_summary"),
    _case("ebay.get_transfer", {"transfer_id": "t1"}, "GET", f"{FIN}/transfer/t1"),
    _case(
        "ebay.list_billing_activities",
        {"limit": 10},
        "GET",
        f"{FIN}/billing_activity",
        query={"limit": 10},
    ),
    _case(
        "ebay.list_order_earnings",
        {"filter": "orderCreationDate:[2024-01-01T00:00:00.000Z..]"},
        "GET",
        f"{FIN}/order_earnings",
        query={"filter": "orderCreationDate:[2024-01-01T00:00:00.000Z..]"},
    ),
    _case(
        "ebay.get_order_earnings",
        {"order_id": "o-1"},
        "GET",
        f"{FIN}/order_earnings/o-1",
    ),
    _case(
        "ebay.get_order_earnings_summary",
        {},
        "GET",
        f"{FIN}/order_earnings_summary",
    ),
    _case(
        "ebay.list_campaigns",
        {"campaign_status": ["RUNNING", "PAUSED"], "limit": 900, "offset": 10},
        "GET",
        f"{MKT}/ad_campaign",
        query={"campaign_status": "RUNNING,PAUSED", "limit": 500, "offset": 10},
    ),
    _case("ebay.get_campaign", {"campaign_id": "c1"}, "GET", CMP),
    _case(
        "ebay.get_campaign_by_name",
        {"campaign_name": "Spring"},
        "GET",
        f"{MKT}/ad_campaign/get_campaign_by_name",
        query={"campaign_name": "Spring"},
    ),
    _case(
        "ebay.find_campaign_by_ad_reference",
        {"listing_id": "123"},
        "GET",
        f"{MKT}/ad_campaign/find_campaign_by_ad_reference",
        query={"listing_id": "123"},
    ),
    _case(
        "ebay.create_campaign",
        {
            "campaignName": "Spring",
            "fundingStrategy": {"fundingModel": "COST_PER_SALE", "bidPercentage": "5"},
            "startDate": "2026-01-01T00:00:00Z",
        },
        "POST",
        f"{MKT}/ad_campaign",
        body={
            "campaignName": "Spring",
            "fundingStrategy": {"fundingModel": "COST_PER_SALE", "bidPercentage": "5"},
            "startDate": "2026-01-01T00:00:00Z",
            "marketplaceId": "EBAY_US",
        },
        response=FakeResponse(201, headers={"Location": f"{MKT}/ad_campaign/c7"}),
        result={"ok": True, "resourceId": "c7"},
    ),
    _case(
        "ebay.clone_campaign",
        {"campaign_id": "c1", "campaignName": "Copy", "startDate": "2026-02-01"},
        "POST",
        f"{CMP}/clone",
        body={"campaignName": "Copy", "startDate": "2026-02-01"},
    ),
    _case("ebay.delete_campaign", {"campaign_id": "c1"}, "DELETE", CMP, **NO_CONTENT),
    _case(
        "ebay.end_campaign", {"campaign_id": "c1"}, "POST", f"{CMP}/end", **NO_CONTENT
    ),
    _case(
        "ebay.pause_campaign",
        {"campaign_id": "c1"},
        "POST",
        f"{CMP}/pause",
        **NO_CONTENT,
    ),
    _case(
        "ebay.resume_campaign",
        {"campaign_id": "c1"},
        "POST",
        f"{CMP}/resume",
        **NO_CONTENT,
    ),
    _case(
        "ebay.update_campaign_identification",
        {"campaign_id": "c1", "campaignName": "New"},
        "POST",
        f"{CMP}/update_campaign_identification",
        body={"campaignName": "New"},
        **NO_CONTENT,
    ),
    _case(
        "ebay.update_campaign_budget",
        {"campaign_id": "c1", "daily": {"amount": {"value": "20", "currency": "USD"}}},
        "POST",
        f"{CMP}/update_campaign_budget",
        body={"daily": {"amount": {"value": "20", "currency": "USD"}}},
        **NO_CONTENT,
    ),
    _case(
        "ebay.update_ad_rate_strategy",
        {"campaign_id": "c1", "adRateStrategy": "FIXED", "bidPercentage": "4"},
        "POST",
        f"{CMP}/update_ad_rate_strategy",
        body={"adRateStrategy": "FIXED", "bidPercentage": "4"},
        **NO_CONTENT,
    ),
    _case(
        "ebay.update_bidding_strategy",
        {"campaign_id": "c1", "biddingStrategy": "DYNAMIC"},
        "POST",
        f"{CMP}/update_bidding_strategy",
        body={"biddingStrategy": "DYNAMIC"},
        **NO_CONTENT,
    ),
    _case("ebay.suggest_budget", {}, "GET", f"{MKT}/ad_campaign/suggest_budget"),
    _case(
        "ebay.suggest_items",
        {"campaign_id": "c1", "category_ids": ["1", "2"]},
        "GET",
        f"{CMP}/suggest_items",
        query={"category_ids": "1,2"},
    ),
    _case(
        "ebay.suggest_max_cpc",
        {"listingIds": ["123"]},
        "POST",
        f"{MKT}/ad_campaign/suggest_max_cpc",
        body={"listingIds": ["123"], "marketplaceId": "EBAY_US"},
    ),
    _case(
        "ebay.list_ads",
        {"campaign_id": "c1", "listing_ids": ["1", "2"]},
        "GET",
        f"{CMP}/ad",
        query={"listing_ids": "1,2"},
    ),
    _case("ebay.get_ad", {"campaign_id": "c1", "ad_id": "a1"}, "GET", f"{CMP}/ad/a1"),
    _case(
        "ebay.create_ad",
        {"campaign_id": "c1", "listingId": "123", "bidPercentage": "5.0"},
        "POST",
        f"{CMP}/ad",
        body={"listingId": "123", "bidPercentage": "5.0"},
        response=FakeResponse(201, headers={"Location": f"{CMP}/ad/a5"}),
        result={"ok": True, "resourceId": "a5"},
    ),
    _case(
        "ebay.create_ads_by_inventory_reference",
        {
            "campaign_id": "c1",
            "inventoryReferenceId": "SKU1",
            "inventoryReferenceType": "INVENTORY_ITEM",
        },
        "POST",
        f"{CMP}/create_ads_by_inventory_reference",
        body={
            "inventoryReferenceId": "SKU1",
            "inventoryReferenceType": "INVENTORY_ITEM",
        },
    ),
    _case(
        "ebay.delete_ad",
        {"campaign_id": "c1", "ad_id": "a1"},
        "DELETE",
        f"{CMP}/ad/a1",
        **NO_CONTENT,
    ),
    _case(
        "ebay.delete_ads_by_inventory_reference",
        {
            "campaign_id": "c1",
            "inventoryReferenceId": "SKU1",
            "inventoryReferenceType": "INVENTORY_ITEM",
        },
        "POST",
        f"{CMP}/delete_ads_by_inventory_reference",
        body={
            "inventoryReferenceId": "SKU1",
            "inventoryReferenceType": "INVENTORY_ITEM",
        },
    ),
    _case(
        "ebay.get_ads_by_inventory_reference",
        {
            "campaign_id": "c1",
            "inventory_reference_id": "SKU1",
            "inventory_reference_type": "INVENTORY_ITEM",
        },
        "GET",
        f"{CMP}/get_ads_by_inventory_reference",
        query={
            "inventory_reference_id": "SKU1",
            "inventory_reference_type": "INVENTORY_ITEM",
        },
    ),
    _case(
        "ebay.update_ad_bid",
        {"campaign_id": "c1", "ad_id": "a1", "bidPercentage": "7"},
        "POST",
        f"{CMP}/ad/a1/update_bid",
        body={"bidPercentage": "7"},
        **NO_CONTENT,
    ),
    *[
        _case(
            f"ebay.{name}",
            {"campaign_id": "c1", "requests": [{"listingId": "1"}]},
            "POST",
            f"{CMP}/{path}",
            body={"requests": [{"listingId": "1"}]},
        )
        for name, path in [
            (
                "bulk_create_ads_by_inventory_reference",
                "bulk_create_ads_by_inventory_reference",
            ),
            ("bulk_create_ads_by_listing_id", "bulk_create_ads_by_listing_id"),
            (
                "bulk_delete_ads_by_inventory_reference",
                "bulk_delete_ads_by_inventory_reference",
            ),
            ("bulk_delete_ads_by_listing_id", "bulk_delete_ads_by_listing_id"),
            (
                "bulk_update_ads_bid_by_inventory_reference",
                "bulk_update_ads_bid_by_inventory_reference",
            ),
            ("bulk_update_ads_bid_by_listing_id", "bulk_update_ads_bid_by_listing_id"),
            ("bulk_update_ads_status", "bulk_update_ads_status"),
            (
                "bulk_update_ads_status_by_listing_id",
                "bulk_update_ads_status_by_listing_id",
            ),
            ("bulk_create_keywords", "bulk_create_keyword"),
            ("bulk_update_keywords", "bulk_update_keyword"),
        ]
    ],
    _case(
        "ebay.list_ad_groups",
        {"campaign_id": "c1", "ad_group_status": ["ACTIVE"]},
        "GET",
        f"{CMP}/ad_group",
        query={"ad_group_status": "ACTIVE"},
    ),
    _case(
        "ebay.get_ad_group",
        {"campaign_id": "c1", "ad_group_id": "g1"},
        "GET",
        f"{CMP}/ad_group/g1",
    ),
    _case(
        "ebay.create_ad_group",
        {"campaign_id": "c1", "name": "Shoes"},
        "POST",
        f"{CMP}/ad_group",
        body={"name": "Shoes"},
    ),
    _case(
        "ebay.update_ad_group",
        {"campaign_id": "c1", "ad_group_id": "g1", "adGroupStatus": "PAUSED"},
        "PUT",
        f"{CMP}/ad_group/g1",
        body={"adGroupStatus": "PAUSED"},
        **NO_CONTENT,
    ),
    _case(
        "ebay.suggest_bids",
        {
            "campaign_id": "c1",
            "ad_group_id": "g1",
            "keywords": [{"keywordText": "shoe", "matchType": "BROAD"}],
        },
        "POST",
        f"{CMP}/ad_group/g1/suggest_bids",
        body={"keywords": [{"keywordText": "shoe", "matchType": "BROAD"}]},
    ),
    _case(
        "ebay.suggest_keywords",
        {"campaign_id": "c1", "ad_group_id": "g1", "listingIds": ["123"]},
        "POST",
        f"{CMP}/ad_group/g1/suggest_keywords",
        body={"listingIds": ["123"]},
    ),
    _case(
        "ebay.list_keywords",
        {"campaign_id": "c1", "keyword_status": ["ACTIVE"]},
        "GET",
        f"{CMP}/keyword",
        query={"keyword_status": "ACTIVE"},
    ),
    _case(
        "ebay.get_keyword",
        {"campaign_id": "c1", "keyword_id": "k1"},
        "GET",
        f"{CMP}/keyword/k1",
    ),
    _case(
        "ebay.create_keyword",
        {
            "campaign_id": "c1",
            "adGroupId": "g1",
            "keywordText": "shoe",
            "matchType": "EXACT",
        },
        "POST",
        f"{CMP}/keyword",
        body={"adGroupId": "g1", "keywordText": "shoe", "matchType": "EXACT"},
    ),
    _case(
        "ebay.update_keyword",
        {"campaign_id": "c1", "keyword_id": "k1", "keywordStatus": "PAUSED"},
        "PUT",
        f"{CMP}/keyword/k1",
        body={"keywordStatus": "PAUSED"},
        **NO_CONTENT,
    ),
    _case(
        "ebay.list_negative_keywords",
        {"campaign_ids": ["c1"]},
        "GET",
        f"{MKT}/negative_keyword",
        query={"campaign_ids": "c1"},
    ),
    _case(
        "ebay.get_negative_keyword",
        {"negative_keyword_id": "n1"},
        "GET",
        f"{MKT}/negative_keyword/n1",
    ),
    _case(
        "ebay.create_negative_keyword",
        {
            "campaignId": "c1",
            "negativeKeywordText": "used",
            "negativeKeywordMatchType": "EXACT",
        },
        "POST",
        f"{MKT}/negative_keyword",
        body={
            "campaignId": "c1",
            "negativeKeywordMatchType": "EXACT",
            "negativeKeywordText": "used",
        },
    ),
    _case(
        "ebay.update_negative_keyword",
        {"negative_keyword_id": "n1", "negativeKeywordStatus": "ARCHIVED"},
        "PUT",
        f"{MKT}/negative_keyword/n1",
        body={"negativeKeywordStatus": "ARCHIVED"},
        **NO_CONTENT,
    ),
    _case(
        "ebay.bulk_create_negative_keywords",
        {"requests": [{"campaignId": "c1"}]},
        "POST",
        f"{MKT}/bulk_create_negative_keyword",
        body={"requests": [{"campaignId": "c1"}]},
    ),
    _case(
        "ebay.bulk_update_negative_keywords",
        {"requests": [{"negativeKeywordId": "n1"}]},
        "POST",
        f"{MKT}/bulk_update_negative_keyword",
        body={"requests": [{"negativeKeywordId": "n1"}]},
    ),
    _case(
        "ebay.get_ad_report_metadata",
        {"funding_model": "COST_PER_SALE"},
        "GET",
        f"{MKT}/ad_report_metadata",
        query={"funding_model": "COST_PER_SALE"},
    ),
    _case(
        "ebay.get_ad_report_metadata_for_type",
        {"report_type": "CAMPAIGN_PERFORMANCE_REPORT"},
        "GET",
        f"{MKT}/ad_report_metadata/CAMPAIGN_PERFORMANCE_REPORT",
    ),
    _case(
        "ebay.list_ad_report_tasks",
        {"report_task_statuses": ["SUCCESS"]},
        "GET",
        f"{MKT}/ad_report_task",
        query={"report_task_statuses": "SUCCESS"},
    ),
    _case(
        "ebay.create_ad_report_task",
        {
            "reportType": "CAMPAIGN_PERFORMANCE_REPORT",
            "dateFrom": "2026-01-01T00:00:00Z",
            "dateTo": "2026-01-31T00:00:00Z",
            "metricKeys": ["CLICKS"],
        },
        "POST",
        f"{MKT}/ad_report_task",
        body={
            "dateFrom": "2026-01-01T00:00:00Z",
            "dateTo": "2026-01-31T00:00:00Z",
            "marketplaceId": "EBAY_US",
            "metricKeys": ["CLICKS"],
            "reportFormat": "TSV_GZIP",
            "reportType": "CAMPAIGN_PERFORMANCE_REPORT",
        },
        response=FakeResponse(202, headers={"Location": f"{MKT}/ad_report_task/r1"}),
        result={"ok": True, "resourceId": "r1"},
    ),
    _case(
        "ebay.get_ad_report_task",
        {"report_task_id": "r1"},
        "GET",
        f"{MKT}/ad_report_task/r1",
    ),
    _case(
        "ebay.delete_ad_report_task",
        {"report_task_id": "r1"},
        "DELETE",
        f"{MKT}/ad_report_task/r1",
        **NO_CONTENT,
    ),
    _case(
        "ebay.list_promotions",
        {"promotion_status": "RUNNING"},
        "GET",
        f"{MKT}/promotion",
        query={"marketplace_id": "EBAY_US", "promotion_status": "RUNNING"},
    ),
    _case(
        "ebay.get_promotion_listing_set",
        {"promotion_id": "p1", "status": "ACTIVE"},
        "GET",
        f"{MKT}/promotion/p1/get_listing_set",
        query={"status": "ACTIVE"},
    ),
    _case(
        "ebay.pause_promotion",
        {"promotion_id": "p1"},
        "POST",
        f"{MKT}/promotion/p1/pause",
        **NO_CONTENT,
    ),
    _case(
        "ebay.resume_promotion",
        {"promotion_id": "p1"},
        "POST",
        f"{MKT}/promotion/p1/resume",
        **NO_CONTENT,
    ),
    _case(
        "ebay.list_promotion_reports",
        {"marketplace_id": "EBAY_GB"},
        "GET",
        f"{MKT}/promotion_report",
        query={"marketplace_id": "EBAY_GB"},
    ),
    _case(
        "ebay.get_promotion_summary_report",
        {},
        "GET",
        f"{MKT}/promotion_summary_report",
        query={"marketplace_id": "EBAY_US"},
    ),
    _case(
        "ebay.create_item_promotion",
        {
            "name": "10% off",
            "promotionType": "ORDER_DISCOUNT",
            "startDate": "2026-01-01T00:00:00Z",
            "endDate": "2026-02-01T00:00:00Z",
        },
        "POST",
        f"{MKT}/item_promotion",
        body={
            "endDate": "2026-02-01T00:00:00Z",
            "marketplaceId": "EBAY_US",
            "name": "10% off",
            "promotionType": "ORDER_DISCOUNT",
            "startDate": "2026-01-01T00:00:00Z",
        },
    ),
    _case(
        "ebay.get_item_promotion",
        {"promotion_id": "p1"},
        "GET",
        f"{MKT}/item_promotion/p1",
    ),
    _case(
        "ebay.update_item_promotion",
        {"promotion_id": "p1", "name": "15% off"},
        "PUT",
        f"{MKT}/item_promotion/p1",
        body={"name": "15% off", "marketplaceId": "EBAY_US"},
    ),
    _case(
        "ebay.delete_item_promotion",
        {"promotion_id": "p1"},
        "DELETE",
        f"{MKT}/item_promotion/p1",
        **NO_CONTENT,
    ),
    _case(
        "ebay.create_item_price_markdown_promotion",
        {
            "name": "Sale",
            "startDate": "2026-01-01T00:00:00Z",
            "endDate": "2026-02-01T00:00:00Z",
            "selectedInventoryDiscounts": [
                {"discountBenefit": {"percentageOffItem": "10"}}
            ],
        },
        "POST",
        f"{MKT}/item_price_markdown",
        body={
            "endDate": "2026-02-01T00:00:00Z",
            "marketplaceId": "EBAY_US",
            "name": "Sale",
            "selectedInventoryDiscounts": [
                {"discountBenefit": {"percentageOffItem": "10"}}
            ],
            "startDate": "2026-01-01T00:00:00Z",
        },
    ),
    _case(
        "ebay.get_item_price_markdown_promotion",
        {"promotion_id": "p1"},
        "GET",
        f"{MKT}/item_price_markdown/p1",
    ),
    _case(
        "ebay.update_item_price_markdown_promotion",
        {"promotion_id": "p1", "applyFreeShipping": True},
        "PUT",
        f"{MKT}/item_price_markdown/p1",
        body={"applyFreeShipping": True, "marketplaceId": "EBAY_US"},
    ),
    _case(
        "ebay.delete_item_price_markdown_promotion",
        {"promotion_id": "p1"},
        "DELETE",
        f"{MKT}/item_price_markdown/p1",
        **NO_CONTENT,
    ),
    _case(
        "ebay.list_email_campaigns",
        {"q": "emailCampaignStatus:SENT"},
        "GET",
        f"{MKT}/email_campaign",
        query={"q": "emailCampaignStatus:SENT"},
    ),
    _case(
        "ebay.get_email_campaign",
        {"email_campaign_id": "e1"},
        "GET",
        f"{MKT}/email_campaign/e1",
    ),
    _case(
        "ebay.create_email_campaign",
        {
            "emailCampaignType": "COUPON",
            "audienceCodes": ["A1"],
            "subject": "Save",
        },
        "POST",
        f"{MKT}/email_campaign",
        body={
            "emailCampaignType": "COUPON",
            "audienceCodes": ["A1"],
            "subject": "Save",
        },
    ),
    _case(
        "ebay.update_email_campaign",
        {"email_campaign_id": "e1", "subject": "Save more"},
        "PUT",
        f"{MKT}/email_campaign/e1",
        body={"subject": "Save more"},
    ),
    _case(
        "ebay.delete_email_campaign",
        {"email_campaign_id": "e1"},
        "DELETE",
        f"{MKT}/email_campaign/e1",
    ),
    _case(
        "ebay.get_email_campaign_audiences",
        {"emailCampaignType": "COUPON"},
        "GET",
        f"{MKT}/email_campaign/audience",
        query={"emailCampaignType": "COUPON"},
    ),
    _case(
        "ebay.get_email_preview",
        {"email_campaign_id": "e1"},
        "GET",
        f"{MKT}/email_campaign/e1/email_preview",
    ),
    _case(
        "ebay.get_email_report",
        {"startDate": "2026-01-01T00:00:00Z", "endDate": "2026-02-01T00:00:00Z"},
        "GET",
        f"{MKT}/email_campaign/report",
        query={"startDate": "2026-01-01T00:00:00Z", "endDate": "2026-02-01T00:00:00Z"},
    ),
    _case(
        "ebay.get_customer_service_metric",
        {
            "customer_service_metric_type": "ITEM_NOT_RECEIVED",
            "evaluation_type": "CURRENT",
        },
        "GET",
        f"{_BASE_API}/sell/analytics/v1/customer_service_metric/ITEM_NOT_RECEIVED/CURRENT",
        query={"evaluation_marketplace_id": "EBAY_US"},
    ),
    _case(
        "ebay.list_seller_standards_profiles",
        {},
        "GET",
        f"{_BASE_API}/sell/analytics/v1/seller_standards_profile",
    ),
    _case(
        "ebay.get_seller_standards_profile",
        {"program": "PROGRAM_US", "cycle": "CURRENT"},
        "GET",
        f"{_BASE_API}/sell/analytics/v1/seller_standards_profile/PROGRAM_US/CURRENT",
    ),
    _case(
        "ebay.get_traffic_report",
        {
            "dimension": "DAY",
            "filter": "marketplace_ids:{EBAY_US},date_range:[20260101..20260131]",
            "metric": ["LISTING_IMPRESSION_TOTAL", "CLICK_THROUGH_RATE"],
        },
        "GET",
        f"{_BASE_API}/sell/analytics/v1/traffic_report",
        query={
            "dimension": "DAY",
            "filter": "marketplace_ids:{EBAY_US},date_range:[20260101..20260131]",
            "metric": "LISTING_IMPRESSION_TOTAL,CLICK_THROUGH_RATE",
        },
    ),
    _case(
        "ebay.find_listing_recommendations",
        {"listingIds": ["123"], "limit": 10},
        "POST",
        f"{_BASE_API}/sell/recommendation/v1/find",
        query={"limit": 10},
        body={"listingIds": ["123"]},
    ),
    _case(
        "ebay.find_eligible_items",
        {"limit": 50},
        "GET",
        f"{_BASE_API}/sell/negotiation/v1/find_eligible_items",
        query={"limit": 50},
    ),
    _case(
        "ebay.send_offer_to_interested_buyers",
        {
            "offeredItems": [{"listingId": "123", "discountPercentage": "10"}],
            "allowCounterOffer": False,
        },
        "POST",
        f"{_BASE_API}/sell/negotiation/v1/send_offer_to_interested_buyers",
        body={
            "allowCounterOffer": False,
            "offeredItems": [{"listingId": "123", "discountPercentage": "10"}],
        },
    ),
    *[
        _case(
            f"ebay.get_marketplace_{name}",
            {
                "marketplace_id": "EBAY_GB",
                **({"filter": "categoryIds:{1}"} if f else {}),
            },
            "GET",
            f"{META}/marketplace/EBAY_GB/get_{name}",
            query={"filter": "categoryIds:{1}"} if f else None,
        )
        for name, f in [
            ("automotive_parts_compatibility_policies", True),
            ("category_policies", True),
            ("classified_ad_policies", True),
            ("currencies", False),
            ("extended_producer_responsibility_policies", True),
            ("hazardous_materials_labels", False),
            ("item_condition_policies", True),
            ("listing_structure_policies", True),
            ("listing_type_policies", True),
            ("motors_listing_policies", True),
            ("negotiated_price_policies", True),
            ("product_safety_labels", False),
            ("regulatory_policies", True),
            ("return_policies", True),
            ("shipping_policies", True),
            ("site_visibility_policies", True),
        ]
    ],
    *[
        _case(
            f"ebay.get_{name}",
            {},
            "GET",
            f"{META}/shipping/marketplace/EBAY_US/get_{name}",
        )
        for name in [
            "exclude_shipping_locations",
            "handling_times",
            "shipping_carriers",
            "shipping_locations",
            "shipping_services",
        ]
    ],
    _case(
        "ebay.get_sales_tax_jurisdictions",
        {"country_code": "US"},
        "GET",
        f"{META}/country/US/sales_tax_jurisdiction",
    ),
    _case(
        "ebay.get_compatibilities_by_specification",
        {"categoryId": "33559", "specifications": [{"propertyName": "Diameter"}]},
        "POST",
        f"{META}/compatibilities/get_compatibilities_by_specification",
        body={"categoryId": "33559", "specifications": [{"propertyName": "Diameter"}]},
    ),
    _case(
        "ebay.get_compatibility_property_names",
        {"categoryId": "33559"},
        "POST",
        f"{META}/compatibilities/get_compatibility_property_names",
        body={"categoryId": "33559"},
    ),
    _case(
        "ebay.get_compatibility_property_values",
        {"categoryId": "33559", "propertyName": "Make"},
        "POST",
        f"{META}/compatibilities/get_compatibility_property_values",
        body={"categoryId": "33559", "propertyName": "Make"},
    ),
    _case(
        "ebay.get_multi_compatibility_property_values",
        {"categoryId": "33559", "propertyNames": ["Make", "Model"]},
        "POST",
        f"{META}/compatibilities/get_multi_compatibility_property_values",
        body={"categoryId": "33559", "propertyNames": ["Make", "Model"]},
    ),
    _case(
        "ebay.get_product_compatibilities",
        {"productIdentifier": {"epid": "123"}},
        "POST",
        f"{META}/compatibilities/get_product_compatibilities",
        body={"productIdentifier": {"epid": "123"}},
    ),
    _case(
        "ebay.get_default_category_tree_id",
        {"marketplace_id": "EBAY_DE"},
        "GET",
        f"{TAX}/get_default_category_tree_id",
        query={"marketplace_id": "EBAY_DE"},
    ),
    _case(
        "ebay.get_taxonomy_category_subtree",
        {"category_id": "11450"},
        "GET",
        f"{TAX}/category_tree/0/get_category_subtree",
        query={"category_id": "11450"},
    ),
    _case(
        "ebay.get_taxonomy_item_aspects",
        {"category_tree_id": "3", "category_id": "9355"},
        "GET",
        f"{TAX}/category_tree/3/get_item_aspects_for_category",
        query={"category_id": "9355"},
    ),
    _case(
        "ebay.get_taxonomy_compatibility_properties",
        {"category_tree_id": "100", "category_id": "33559"},
        "GET",
        f"{TAX}/category_tree/100/get_compatibility_properties",
        query={"category_id": "33559"},
    ),
    _case(
        "ebay.get_taxonomy_compatibility_property_values",
        {
            "category_tree_id": "100",
            "category_id": "33559",
            "compatibility_property": "Model",
            "filter": "Make:Honda",
        },
        "GET",
        f"{TAX}/category_tree/100/get_compatibility_property_values",
        query={
            "category_id": "33559",
            "compatibility_property": "Model",
            "filter": "Make:Honda",
        },
    ),
    _case(
        "ebay.get_taxonomy_expired_categories",
        {},
        "GET",
        f"{TAX}/category_tree/0/get_expired_categories",
    ),
    _case(
        "ebay.list_charity_orgs",
        {"q": "red cross", "limit": 500},
        "GET",
        f"{_BASE_API}/commerce/charity/v1/charity_org",
        query={"q": "red cross", "limit": 100},
    ),
    _case(
        "ebay.get_charity_org",
        {"charity_org_id": "1234"},
        "GET",
        f"{_BASE_API}/commerce/charity/v1/charity_org/1234",
    ),
    _case(
        "ebay.translate",
        {
            "from": "en",
            "to": "de",
            "text": ["Red shoes"],
            "translationContext": "ITEM_TITLE",
        },
        "POST",
        f"{_BASE_API}/commerce/translation/v1_beta/translate",
        body={
            "from": "en",
            "to": "de",
            "text": ["Red shoes"],
            "translationContext": "ITEM_TITLE",
        },
    ),
    _case(
        "ebay.search_catalog_products",
        {"gtin": "0190198457", "category_ids": ["9355"]},
        "GET",
        f"{_BASE_API}/commerce/catalog/v1_beta/product_summary/search",
        query={"gtin": "0190198457", "category_ids": "9355"},
    ),
    _case(
        "ebay.get_catalog_product",
        {"epid": "249325755"},
        "GET",
        f"{_BASE_API}/commerce/catalog/v1_beta/product/249325755",
    ),
    _case(
        "ebay.browse_get_item_by_legacy_id",
        {"legacy_item_id": "110039490209"},
        "GET",
        f"{_BASE_API}/buy/browse/v1/item/get_item_by_legacy_id",
        query={"legacy_item_id": "110039490209"},
    ),
    _case(
        "ebay.browse_get_items_by_item_group",
        {"item_group_id": "351"},
        "GET",
        f"{_BASE_API}/buy/browse/v1/item/get_items_by_item_group",
        query={"item_group_id": "351"},
    ),
    _case(
        "ebay.browse_check_compatibility",
        {
            "item_id": "v1|1|0",
            "compatibilityProperties": [{"name": "Make", "value": "Honda"}],
        },
        "POST",
        f"{_BASE_API}/buy/browse/v1/item/v1%7C1%7C0/check_compatibility",
        body={"compatibilityProperties": [{"name": "Make", "value": "Honda"}]},
    ),
    _case(
        "ebay.list_conversations",
        {"conversation_type": "FROM_MEMBERS", "limit": 99},
        "GET",
        f"{MSG}/conversation",
        query={"conversation_type": "FROM_MEMBERS", "limit": 50},
    ),
    _case(
        "ebay.get_conversation",
        {"conversation_id": "cv1", "conversation_type": "FROM_EBAY"},
        "GET",
        f"{MSG}/conversation/cv1",
        query={"conversation_type": "FROM_EBAY"},
    ),
    _case(
        "ebay.send_message",
        {"conversationId": "cv1", "messageText": "Shipped today"},
        "POST",
        f"{MSG}/send_message",
        body={"conversationId": "cv1", "messageText": "Shipped today"},
        response=FakeResponse(201, json_body={"messageId": "m1"}),
        result={"messageId": "m1"},
    ),
    _case(
        "ebay.update_conversation",
        {"conversationId": "cv1", "conversationType": "FROM_MEMBERS", "read": True},
        "POST",
        f"{MSG}/update_conversation",
        body={
            "conversationId": "cv1",
            "conversationType": "FROM_MEMBERS",
            "read": True,
        },
        **NO_CONTENT,
    ),
    _case(
        "ebay.bulk_update_conversations",
        {"conversations": [{"conversationId": "cv1"}]},
        "POST",
        f"{MSG}/bulk_update_conversation",
        body={"conversations": [{"conversationId": "cv1"}]},
    ),
    _case(
        "ebay.get_items_awaiting_feedback",
        {"filter": "role:SELLER"},
        "GET",
        f"{FB}/awaiting_feedback",
        query={"filter": "role:SELLER"},
    ),
    _case(
        "ebay.get_feedback",
        {"user_id": "seller1", "feedback_type": "FEEDBACK_RECEIVED"},
        "GET",
        f"{FB}/feedback",
        query={"user_id": "seller1", "feedback_type": "FEEDBACK_RECEIVED"},
    ),
    _case(
        "ebay.get_feedback_rating_summary",
        {"user_id": "seller1", "filter": "ratingType:{OVERALL_EXPERIENCE}"},
        "GET",
        f"{FB}/feedback_rating_summary",
        query={"user_id": "seller1", "filter": "ratingType:{OVERALL_EXPERIENCE}"},
    ),
    _case(
        "ebay.leave_feedback",
        {"listingId": "123", "orderLineItemId": "li1", "commentType": "POSITIVE"},
        "POST",
        f"{FB}/feedback",
        body={"commentType": "POSITIVE", "listingId": "123", "orderLineItemId": "li1"},
    ),
    _case(
        "ebay.respond_to_feedback",
        {
            "feedbackId": "f1",
            "recipientUserId": "buyer1",
            "responseText": "Thanks",
            "responseType": "REPLY",
        },
        "POST",
        f"{FB}/respond_to_feedback",
        body={
            "feedbackId": "f1",
            "recipientUserId": "buyer1",
            "responseText": "Thanks",
            "responseType": "REPLY",
        },
    ),
    _case(
        "ebay.list_notification_subscriptions",
        {"limit": 10},
        "GET",
        SUBS,
        query={"limit": 10},
    ),
    _case(
        "ebay.get_notification_subscription",
        {"subscription_id": "s1"},
        "GET",
        f"{SUBS}/s1",
    ),
    _case(
        "ebay.create_notification_subscription",
        {
            "topicId": "ITEM_SOLD",
            "destinationId": "d1",
            "payload": {"format": "JSON", "schemaVersion": "1.0"},
        },
        "POST",
        SUBS,
        body={
            "destinationId": "d1",
            "payload": {"format": "JSON", "schemaVersion": "1.0"},
            "topicId": "ITEM_SOLD",
        },
        response=FakeResponse(201, headers={"Location": f"{SUBS}/s9"}),
        result={"ok": True, "resourceId": "s9"},
    ),
    _case(
        "ebay.update_notification_subscription",
        {
            "subscription_id": "s1",
            "destinationId": "d1",
            "payload": {"format": "JSON"},
            "status": "DISABLED",
        },
        "PUT",
        f"{SUBS}/s1",
        body={
            "destinationId": "d1",
            "payload": {"format": "JSON"},
            "status": "DISABLED",
        },
        **NO_CONTENT,
    ),
    _case(
        "ebay.delete_notification_subscription",
        {"subscription_id": "s1"},
        "DELETE",
        f"{SUBS}/s1",
        **NO_CONTENT,
    ),
    _case(
        "ebay.enable_notification_subscription",
        {"subscription_id": "s1"},
        "POST",
        f"{SUBS}/s1/enable",
        **NO_CONTENT,
    ),
    _case(
        "ebay.disable_notification_subscription",
        {"subscription_id": "s1"},
        "POST",
        f"{SUBS}/s1/disable",
        **NO_CONTENT,
    ),
    _case(
        "ebay.test_notification_subscription",
        {"subscription_id": "s1"},
        "POST",
        f"{SUBS}/s1/test",
        response=FakeResponse(202),
        result={"ok": True},
    ),
    _case(
        "ebay.create_notification_subscription_filter",
        {"subscription_id": "s1", "filterSchema": {"type": "object"}},
        "POST",
        f"{SUBS}/s1/filter",
        body={"filterSchema": {"type": "object"}},
        response=FakeResponse(201, headers={"Location": f"{SUBS}/s1/filter/f2"}),
        result={"ok": True, "resourceId": "f2"},
    ),
    _case(
        "ebay.get_notification_subscription_filter",
        {"subscription_id": "s1", "filter_id": "f2"},
        "GET",
        f"{SUBS}/s1/filter/f2",
    ),
    _case(
        "ebay.delete_notification_subscription_filter",
        {"subscription_id": "s1", "filter_id": "f2"},
        "DELETE",
        f"{SUBS}/s1/filter/f2",
        **NO_CONTENT,
    ),
    _case("ebay.get_store", {}, "GET", STORE),
    _case("ebay.get_store_categories", {}, "GET", f"{STORE}/categories"),
    _case(
        "ebay.add_store_category",
        {"categoryName": "Shoes", "destinationParentCategoryId": "1"},
        "POST",
        f"{STORE}/categories",
        body={"categoryName": "Shoes", "destinationParentCategoryId": "1"},
        response=FakeResponse(202, headers={"Location": f"{STORE}/tasks/t1"}),
        result={"ok": True, "resourceId": "t1"},
    ),
    _case(
        "ebay.rename_store_category",
        {"category_id": "5", "categoryName": "Boots"},
        "PUT",
        f"{STORE}/categories/5",
        body={"categoryName": "Boots"},
        **NO_CONTENT,
    ),
    _case(
        "ebay.delete_store_category",
        {"category_id": "5", "listingDestinationCategoryId": "1"},
        "DELETE",
        f"{STORE}/categories/5",
        body={"listingDestinationCategoryId": "1"},
        response=FakeResponse(202),
        result={"ok": True},
    ),
    _case(
        "ebay.move_store_category",
        {"categoryId": "5", "destinationParentCategoryId": "2"},
        "POST",
        f"{STORE}/categories/move_category",
        body={"categoryId": "5", "destinationParentCategoryId": "2"},
        response=FakeResponse(202),
        result={"ok": True},
    ),
    _case("ebay.list_store_tasks", {}, "GET", f"{STORE}/tasks"),
    _case("ebay.get_store_task", {"task_id": "t1"}, "GET", f"{STORE}/tasks/t1"),
    _case(
        "ebay.create_image_from_url",
        {"imageUrl": "https://img.example/x.jpg"},
        "POST",
        f"{_BASE_APIM}/commerce/media/v1_beta/image/create_image_from_url",
        body={"imageUrl": "https://img.example/x.jpg"},
        response=FakeResponse(
            201,
            json_body={"imageUrl": "https://i.ebayimg.com/x"},
            headers={"Location": f"{_BASE_APIM}/commerce/media/v1_beta/image/img1"},
        ),
        result={"imageUrl": "https://i.ebayimg.com/x", "resourceId": "img1"},
    ),
    _case(
        "ebay.get_image",
        {"image_id": "img1"},
        "GET",
        f"{_BASE_APIM}/commerce/media/v1_beta/image/img1",
    ),
    _case(
        "ebay.get_video",
        {"video_id": "v1"},
        "GET",
        f"{_BASE_APIM}/commerce/media/v1_beta/video/v1",
    ),
    _case(
        "ebay.create_document_from_url",
        {
            "documentType": "USER_GUIDE_OR_MANUAL",
            "documentUrl": "https://docs.example/m.pdf",
            "languages": ["ENGLISH"],
        },
        "POST",
        f"{_BASE_APIM}/commerce/media/v1_beta/document/create_document_from_url",
        body={
            "documentType": "USER_GUIDE_OR_MANUAL",
            "documentUrl": "https://docs.example/m.pdf",
            "languages": ["ENGLISH"],
        },
    ),
    _case(
        "ebay.get_document",
        {"document_id": "doc1"},
        "GET",
        f"{_BASE_APIM}/commerce/media/v1_beta/document/doc1",
    ),
    _case(
        "ebay.list_order_tasks",
        {"look_back_days": 7},
        "GET",
        f"{FEED}/order_task",
        query={"look_back_days": 7},
    ),
    _case(
        "ebay.create_order_task",
        {"filterCriteria": {"orderStatus": "ACTIVE"}},
        "POST",
        f"{FEED}/order_task",
        body={
            "feedType": "LMS_ORDER_REPORT",
            "filterCriteria": {"orderStatus": "ACTIVE"},
            "schemaVersion": "1.0",
        },
        response=FakeResponse(202, headers={"Location": f"{FEED}/order_task/task-1"}),
        result={"ok": True, "resourceId": "task-1"},
    ),
    _case(
        "ebay.get_order_task", {"task_id": "task-1"}, "GET", f"{FEED}/order_task/task-1"
    ),
    _case(
        "ebay.list_inventory_tasks",
        {"feed_type": "LMS_ACTIVE_INVENTORY_REPORT"},
        "GET",
        f"{FEED}/inventory_task",
        query={"feed_type": "LMS_ACTIVE_INVENTORY_REPORT"},
    ),
    _case(
        "ebay.create_inventory_task",
        {},
        "POST",
        f"{FEED}/inventory_task",
        body={"feedType": "LMS_ACTIVE_INVENTORY_REPORT", "schemaVersion": "1.0"},
        response=FakeResponse(202),
        result={"ok": True},
    ),
    _case(
        "ebay.get_inventory_task",
        {"task_id": "task-2"},
        "GET",
        f"{FEED}/inventory_task/task-2",
    ),
    _case(
        "ebay.list_customer_service_metric_tasks",
        {"limit": 1000},
        "GET",
        f"{FEED}/customer_service_metric_task",
        query={"limit": 500},
    ),
    _case(
        "ebay.create_customer_service_metric_task",
        {"filterCriteria": {"customerServiceMetricType": "ITEM_NOT_RECEIVED"}},
        "POST",
        f"{FEED}/customer_service_metric_task",
        body={
            "feedType": "CUSTOMER_SERVICE_METRICS_REPORT",
            "filterCriteria": {"customerServiceMetricType": "ITEM_NOT_RECEIVED"},
            "schemaVersion": "1.0",
        },
        response=FakeResponse(202),
        result={"ok": True},
    ),
    _case(
        "ebay.get_customer_service_metric_task",
        {"task_id": "task-3"},
        "GET",
        f"{FEED}/customer_service_metric_task/task-3",
    ),
    _case(
        "ebay.get_rate_table",
        {"rate_table_id": "rt 1"},
        "GET",
        f"{ACCT2}/rate_table/rt%201",
        response=FakeResponse(200, json_body={"rateTableId": "rt 1", "rates": []}),
        result={"rateTableId": "rt 1", "rates": []},
    ),
    _case(
        "ebay.update_rate_table_shipping_cost",
        {"rate_table_id": "rt1", "rates": [{"rateId": "r1", "shippingCost": AMT}]},
        "POST",
        f"{ACCT2}/rate_table/rt1/update_shipping_cost",
        body={"rates": [{"rateId": "r1", "shippingCost": AMT}]},
        **NO_CONTENT,
    ),
    _case(
        "ebay.get_payout_settings",
        {},
        "GET",
        f"{ACCT2}/payout_settings",
        response=FakeResponse(200, json_body={"payoutInstruments": []}),
        result={"payoutInstruments": []},
    ),
    _case(
        "ebay.update_payout_percentage",
        {"payoutInstruments": [{"instrumentId": "i1", "payoutPercentage": "50"}]},
        "POST",
        f"{ACCT2}/payout_settings/update_percentage",
        body={"payoutInstruments": [{"instrumentId": "i1", "payoutPercentage": "50"}]},
        **NO_CONTENT,
    ),
    _case(
        "ebay.get_combined_shipping_rules",
        {},
        "GET",
        f"{ACCT2}/combined_shipping_rules",
    ),
    _case(
        "ebay.create_calculated_shipping_rules",
        {"calculatedShippingRule": {"combinedShippingRuleType": "WEIGHT"}},
        "POST",
        f"{ACCT2}/combined_shipping_rules/create_calculated_shipping_rules",
        body={"calculatedShippingRule": {"combinedShippingRuleType": "WEIGHT"}},
        **NO_CONTENT,
    ),
    _case(
        "ebay.update_calculated_shipping_rules",
        {"combinedDuration": "DAYS_7", "calculatedHandlingRule": {"x": 1}},
        "POST",
        f"{ACCT2}/combined_shipping_rules/update_calculated_shipping_rules",
        body={"calculatedHandlingRule": {"x": 1}, "combinedDuration": "DAYS_7"},
        **NO_CONTENT,
    ),
    _case(
        "ebay.create_flat_shipping_rules",
        {"flatShippingRule": {"combinedShippingRuleType": "FLAT"}},
        "POST",
        f"{ACCT2}/combined_shipping_rules/create_flat_shipping_rules",
        body={"flatShippingRule": {"combinedShippingRuleType": "FLAT"}},
        **NO_CONTENT,
    ),
    _case(
        "ebay.update_flat_shipping_rules",
        {"flatShippingRule": {"combinedShippingRuleType": "FLAT"}},
        "POST",
        f"{ACCT2}/combined_shipping_rules/update_flat_shipping_rules",
        body={"flatShippingRule": {"combinedShippingRuleType": "FLAT"}},
        **NO_CONTENT,
    ),
    _case(
        "ebay.create_promotional_shipping_rule",
        {"promotionalShippingRule": {"itemCount": 3}, "combinedDuration": "DAYS_3"},
        "POST",
        f"{ACCT2}/combined_shipping_rules/create_promotional_shipping_rule",
        body={
            "combinedDuration": "DAYS_3",
            "promotionalShippingRule": {"itemCount": 3},
        },
        **NO_CONTENT,
    ),
    _case(
        "ebay.update_promotional_shipping_rule",
        {"promotionalShippingRule": {"itemCount": 2}},
        "POST",
        f"{ACCT2}/combined_shipping_rules/update_promotional_shipping_rule",
        body={"promotionalShippingRule": {"itemCount": 2}},
        **NO_CONTENT,
    ),
    _case(
        "ebay.update_combined_payments",
        {"combinedDuration": "DAYS_14"},
        "POST",
        f"{ACCT2}/combined_shipping_rules/update_combined_payments",
        body={"combinedDuration": "DAYS_14"},
        **NO_CONTENT,
    ),
    _case(
        "ebay.get_user_preferences",
        {"fieldgroups": "COMBINED_PAYMENT"},
        "GET",
        f"{ACCT2}/user_preferences",
        query={"fieldgroups": "COMBINED_PAYMENT"},
    ),
    _case(
        "ebay.set_user_preferences",
        {"outOfStockControlPreference": True, "marketplace_id": "EBAY_GB"},
        "PATCH",
        f"{ACCT2}/user_preferences",
        body={"outOfStockControlPreference": True},
        **NO_CONTENT,
    ),
    _case(
        "ebay.list_feed_tasks",
        {"feed_type": "LMS_ADD_FIXED_PRICE_ITEM", "limit": 900, "look_back_days": 3},
        "GET",
        f"{FEED}/task",
        query={
            "feed_type": "LMS_ADD_FIXED_PRICE_ITEM",
            "look_back_days": 3,
            "limit": 500,
        },
        response=FakeResponse(200, json_body={"tasks": [], "total": 0}),
        result={"tasks": [], "total": 0},
    ),
    _case("ebay.get_feed_task", {"task_id": "task-9"}, "GET", f"{FEED}/task/task-9"),
    _case(
        "ebay.list_feed_schedule_templates",
        {},
        "GET",
        f"{FEED}/schedule_template",
        query={"feed_type": "LMS_ORDER_REPORT"},
    ),
    _case(
        "ebay.get_feed_schedule_template",
        {"schedule_template_id": "tpl1"},
        "GET",
        f"{FEED}/schedule_template/tpl1",
    ),
    _case(
        "ebay.list_feed_schedules",
        {"limit": 20, "offset": 40},
        "GET",
        f"{FEED}/schedule",
        query={"feed_type": "LMS_ORDER_REPORT", "limit": 20, "offset": 40},
    ),
    _case(
        "ebay.get_feed_schedule", {"schedule_id": "s1"}, "GET", f"{FEED}/schedule/s1"
    ),
    _case(
        "ebay.create_feed_schedule",
        {"scheduleTemplateId": "tpl1", "scheduleName": "Daily orders"},
        "POST",
        f"{FEED}/schedule",
        body={
            "feedType": "LMS_ORDER_REPORT",
            "scheduleTemplateId": "tpl1",
            "scheduleName": "Daily orders",
            "schemaVersion": "1.0",
        },
        response=FakeResponse(201, headers={"Location": f"{FEED}/schedule/s7"}),
        result={"ok": True, "resourceId": "s7"},
    ),
    _case(
        "ebay.update_feed_schedule",
        {"schedule_id": "s1", "preferredTriggerHour": "08Z"},
        "PUT",
        f"{FEED}/schedule/s1",
        body={"preferredTriggerHour": "08Z", "schemaVersion": "1.0"},
        **NO_CONTENT,
    ),
    _case(
        "ebay.delete_feed_schedule",
        {"schedule_id": "s1"},
        "DELETE",
        f"{FEED}/schedule/s1",
        **NO_CONTENT,
    ),
    _case(
        "ebay.check_cancellation_eligibility",
        {"legacyOrderId": "1-2"},
        "POST",
        f"{PO}/cancellation/check_eligibility",
        body={"legacyOrderId": "1-2"},
        response=FakeResponse(200, json_body={"eligible": True}),
        result={"eligible": True},
    ),
    _case(
        "ebay.create_cancellation",
        {"legacyOrderId": "1-2", "cancelReason": "OUT_OF_STOCK_OR_CANNOT_FULFILL"},
        "POST",
        f"{PO}/cancellation",
        body={"legacyOrderId": "1-2", "cancelReason": "OUT_OF_STOCK_OR_CANNOT_FULFILL"},
        response=FakeResponse(201, json_body={"cancelId": "c9"}),
        result={"cancelId": "c9"},
    ),
    _case(
        "ebay.search_cancellations",
        {"legacy_order_id": "1-2", "role": "SELLER", "limit": 9999, "offset": 0},
        "GET",
        f"{PO}/cancellation/search",
        query={"legacy_order_id": "1-2", "role": "SELLER", "limit": 500, "offset": 0},
        response=FakeResponse(200, json_body={"cancellations": [], "total": 0}),
        result={"cancellations": [], "total": 0},
    ),
    _case(
        "ebay.get_cancellation",
        {"cancel_id": "c9", "fieldgroups": "FULL"},
        "GET",
        f"{PO}/cancellation/c9",
        query={"fieldgroups": "FULL"},
    ),
    _case(
        "ebay.approve_cancellation",
        {"cancel_id": "c9"},
        "POST",
        f"{PO}/cancellation/c9/approve",
        **NO_CONTENT,
    ),
    _case(
        "ebay.reject_cancellation",
        {"cancel_id": "c9", "trackingNumber": "1Z"},
        "POST",
        f"{PO}/cancellation/c9/reject",
        body={"trackingNumber": "1Z"},
        **NO_CONTENT,
    ),
    _case(
        "ebay.search_cases",
        {"case_status_filter": "OPEN", "sort": "Descending", "limit": 500},
        "GET",
        f"{PO}/casemanagement/search",
        query={"case_status_filter": "OPEN", "limit": 200, "sort": "Descending"},
        response=FakeResponse(200, json_body={"members": [{"caseId": 5}]}),
        result={"members": [{"caseId": 5}]},
    ),
    _case("ebay.get_case", {"case_id": "5"}, "GET", f"{PO}/casemanagement/5"),
    _case(
        "ebay.appeal_case",
        {"case_id": "5", "comments": {"content": "Item was delivered."}},
        "POST",
        f"{PO}/casemanagement/5/appeal",
        body={"comments": {"content": "Item was delivered."}},
        response=FakeResponse(200, json_body={"appealRef": "a1"}),
        result={"appealRef": "a1"},
    ),
    _case(
        "ebay.search_inquiries",
        {"order_id": "1-2", "inquiry_status": "OPEN"},
        "GET",
        f"{PO}/inquiry/search",
        query={"inquiry_status": "OPEN", "order_id": "1-2"},
    ),
    _case("ebay.get_inquiry", {"inquiry_id": "q1"}, "GET", f"{PO}/inquiry/q1"),
    _case(
        "ebay.escalate_inquiry",
        {
            "inquiry_id": "q1",
            "comments": {"content": "No reply"},
            "escalateInquiryReason": "TROUBLE_COMMUNICATION_WITH_BUYER",
        },
        "POST",
        f"{PO}/inquiry/q1/escalate",
        body={
            "comments": {"content": "No reply"},
            "escalateInquiryReason": "TROUBLE_COMMUNICATION_WITH_BUYER",
        },
    ),
    _case(
        "ebay.issue_inquiry_refund",
        {"inquiry_id": "q1"},
        "POST",
        f"{PO}/inquiry/q1/issue_refund",
        body={},
        response=FakeResponse(200, json_body={"refundResult": "SUCCESS"}),
        result={"refundResult": "SUCCESS"},
    ),
    _case(
        "ebay.provide_inquiry_shipment_info",
        {"inquiry_id": "q1", "trackingNumber": "1Z", "shippingCarrierName": "UPS"},
        "POST",
        f"{PO}/inquiry/q1/provide_shipment_info",
        body={"shippingCarrierName": "UPS", "trackingNumber": "1Z"},
        **NO_CONTENT,
    ),
    _case(
        "ebay.send_inquiry_message",
        {"inquiry_id": "q1", "message": {"content": "Shipped today"}},
        "POST",
        f"{PO}/inquiry/q1/send_message",
        body={"message": {"content": "Shipped today"}},
        **NO_CONTENT,
    ),
    _case(
        "ebay.create_return",
        {"returnRequest": {"itemId": "11", "reason": "DEFECTIVE_ITEM"}},
        "POST",
        f"{PO}/return",
        body={"returnRequest": {"itemId": "11", "reason": "DEFECTIVE_ITEM"}},
        response=FakeResponse(201, json_body={"returnId": "r5"}),
        result={"returnId": "r5"},
    ),
    _case(
        "ebay.search_returns",
        {"return_state": "SELLER_RESPONSE_DUE", "limit": 50},
        "GET",
        f"{PO}/return/search",
        query={"return_state": "SELLER_RESPONSE_DUE", "limit": 50},
        response=FakeResponse(200, json_body={"members": [{"returnId": "r5"}]}),
        result={"members": [{"returnId": "r5"}]},
    ),
    _case(
        "ebay.get_return",
        {"return_id": "r5"},
        "GET",
        f"{PO}/return/r5",
    ),
    _case(
        "ebay.get_return_preferences",
        {},
        "GET",
        f"{PO}/return/preference",
        response=FakeResponse(200, json_body={"rmaRequired": False}),
        result={"rmaRequired": False},
    ),
    _case(
        "ebay.set_return_preferences",
        {"rmaRequired": True},
        "POST",
        f"{PO}/return/preference",
        body={"rmaRequired": True},
        **NO_CONTENT,
    ),
    _case(
        "ebay.decide_return",
        {
            "return_id": "r5",
            "decision": "OFFER_PARTIAL_REFUND",
            "partialRefundAmount": AMT,
        },
        "POST",
        f"{PO}/return/r5/decide",
        body={"decision": "OFFER_PARTIAL_REFUND", "partialRefundAmount": AMT},
        **NO_CONTENT,
    ),
    _case(
        "ebay.issue_return_refund",
        {"return_id": "r5", "refundDetail": {"totalAmount": AMT}, "relistItem": False},
        "POST",
        f"{PO}/return/r5/issue_refund",
        body={"refundDetail": {"totalAmount": AMT}, "relistItem": False},
        response=FakeResponse(200, json_body={"refundStatus": "SUCCESS"}),
        result={"refundStatus": "SUCCESS"},
    ),
    _case(
        "ebay.mark_return_received",
        {"return_id": "r5"},
        "POST",
        f"{PO}/return/r5/mark_as_received",
        body={},
        **NO_CONTENT,
    ),
    _case(
        "ebay.escalate_return",
        {"return_id": "r5", "reason": "OTHERS"},
        "POST",
        f"{PO}/return/r5/escalate",
        body={"reason": "OTHERS"},
        **NO_CONTENT,
    ),
    _case(
        "ebay.send_return_message",
        {"return_id": "r5", "message": {"content": "Label attached"}},
        "POST",
        f"{PO}/return/r5/send_message",
        body={"message": {"content": "Label attached"}},
        **NO_CONTENT,
    ),
    _case(
        "ebay.add_return_shipping_label",
        {"return_id": "r5", "labelAction": "NO_LABEL", "noLabelReason": "Buyer ships"},
        "POST",
        f"{PO}/return/r5/add_shipping_label",
        body={"labelAction": "NO_LABEL", "noLabelReason": "Buyer ships"},
        **NO_CONTENT,
    ),
    _case(
        "ebay.get_return_tracking",
        {"return_id": "r5", "carrier_used": "USPS", "tracking_number": "94 00"},
        "GET",
        f"{PO}/return/r5/tracking",
        query={"carrier_used": "USPS", "tracking_number": "94 00"},
    ),
    _case(
        "ebay.get_return_files",
        {"return_id": "r5"},
        "GET",
        f"{PO}/return/r5/files",
        response=FakeResponse(200, json_body={"files": [{"fileId": "f1"}]}),
        result={"files": [{"fileId": "f1"}]},
    ),
    _case(
        "ebay.upload_return_file",
        {
            "return_id": "r5",
            "data": "aGVsbG8=",
            "fileName": "label.pdf",
            "filePurpose": "LABEL_RELATED",
        },
        "POST",
        f"{PO}/return/r5/file/upload",
        body={
            "data": "aGVsbG8=",
            "fileName": "label.pdf",
            "filePurpose": "LABEL_RELATED",
        },
        response=FakeResponse(200, json_body={"fileId": "f2"}),
        result={"fileId": "f2"},
    ),
]


@pytest.mark.parametrize(
    "cap,params,method,url,query,body,response,result", ROUTE_CASES
)
def test_route_capability(cap, params, method, url, query, body, response, result):
    session = fake_session([response])
    adapter = _adapter_with(session)
    out = adapter.execute(cap, params, CREDS)
    call = session.request.call_args
    assert call.args[0] == method
    assert call.args[1] == url
    assert call.kwargs.get("params") == query
    assert call.kwargs.get("json") == body
    scheme = "IAF" if ROUTES[cap].iaf else "Bearer"
    assert call.kwargs["headers"]["Authorization"] == f"{scheme} ebay_test_token"
    assert out == result


class TestRouteBehaviour:
    def test_every_route_has_a_case(self):
        covered = {case.values[0] for case in ROUTE_CASES}
        assert set(ROUTES) - covered == set()

    def test_path_segment_is_url_encoded(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute("ebay.get_offer", {"offer_id": "../x?y=1"}, CREDS)
        assert session.request.call_args.args[1] == f"{INV}/offer/..%2Fx%3Fy%3D1"

    @pytest.mark.parametrize(
        "cap_id,params,method,url",
        [
            (
                "ebay.issue_refund",
                {"order_id": "../../x?y=", "reasonForRefund": "OTHER"},
                "POST",
                f"{FUL}/order/..%2F..%2Fx%3Fy%3D/issue_refund",
            ),
            (
                "ebay.ship_order",
                {
                    "order_id": "a/../b",
                    "lineItems": [{"lineItemId": "li_1", "quantity": 1}],
                    "shippingCarrierCode": "USPS",
                    "trackingNumber": "T1",
                },
                "POST",
                f"{FUL}/order/a%2F..%2Fb/shipping_fulfillment",
            ),
            (
                "ebay.get_order",
                {"order_id": "a/../b"},
                "GET",
                f"{FUL}/order/a%2F..%2Fb",
            ),
            (
                "ebay.get_inventory_item",
                {"inventory_item_sku": "a/b"},
                "GET",
                f"{INV}/inventory_item/a%2Fb",
            ),
            (
                "ebay.delete_inventory_item",
                {"inventory_item_sku": "a/b"},
                "DELETE",
                f"{INV}/inventory_item/a%2Fb",
            ),
            (
                "ebay.create_or_update_inventory_item",
                {
                    "sku": "a/b",
                    "product": {"title": "T", "imageUrls": ["https://i.example/1"]},
                    "condition": "NEW",
                },
                "PUT",
                f"{INV}/inventory_item/a%2Fb",
            ),
            (
                "ebay.publish_offer",
                {"offer_id": "a/b"},
                "POST",
                f"{INV}/offer/a%2Fb/publish",
            ),
            (
                "ebay.withdraw_offer",
                {"offer_id": "a/b"},
                "POST",
                f"{INV}/offer/a%2Fb/withdraw",
            ),
            (
                "ebay.browse_get_item",
                {"item_id": "v1|1/x|0"},
                "GET",
                f"{_BASE_API}/buy/browse/v1/item/v1%7C1%2Fx%7C0",
            ),
            (
                "ebay.get_taxonomy_category_suggestions",
                {"q": "shoe", "category_tree_id": "0/x"},
                "GET",
                f"{TAX}/category_tree/0%2Fx/get_category_suggestions",
            ),
        ],
    )
    def test_legacy_path_segments_are_url_encoded(self, cap_id, params, method, url):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(cap_id, params, CREDS)
        assert session.request.call_args.args[:2] == (method, url)

    @pytest.mark.parametrize(
        "cap_id,params",
        [
            ("ebay.issue_refund", {"order_id": "..", "reasonForRefund": "OTHER"}),
            (
                "ebay.ship_order",
                {
                    "order_id": ".",
                    "lineItems": [{"lineItemId": "li_1", "quantity": 1}],
                    "shippingCarrierCode": "USPS",
                    "trackingNumber": "T1",
                },
            ),
            ("ebay.delete_inventory_item", {"inventory_item_sku": ".."}),
        ],
    )
    def test_legacy_dot_only_path_segment_rejected(self, cap_id, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap_id, params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_dot_only_path_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ebay.get_offer", {"offer_id": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_path_param_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ebay.get_offer", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_required_body_field_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ebay.bulk_publish_offers", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_body_marketplace_drives_header(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "ebay.publish_offer_by_inventory_item_group",
            {"inventoryItemGroupKey": "G1", "marketplaceId": "EBAY_DE"},
            CREDS,
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["X-EBAY-C-MARKETPLACE-ID"] == "EBAY_DE"
        assert headers["Content-Language"] == "de-DE"

    def test_location_header_surfaces_resource_id(self):
        session = fake_session(
            [FakeResponse(201, headers={"Location": f"{INV}/offer/o9?x=1"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "ebay.bulk_create_offers", {"requests": [{"sku": "A"}]}, CREDS
        )
        assert out == {"ok": True, "resourceId": "o9"}

    def test_post_order_uses_iaf_token_and_marketplace(self):
        session = fake_session([FakeResponse(200, json_body={"members": []})])
        adapter = _adapter_with(session)
        adapter.execute("ebay.search_returns", {"marketplace_id": "EBAY_DE"}, CREDS)
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "IAF ebay_test_token"
        assert headers["X-EBAY-C-MARKETPLACE-ID"] == "EBAY_DE"

    def test_post_order_routes_all_use_iaf(self):
        for cap_id, route in ROUTES.items():
            assert route.iaf == route.path.startswith("/post-order/"), cap_id

    def test_patch_route_sends_json_headers(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "ebay.set_user_preferences",
            {"outOfStockControlPreference": True, "marketplace_id": "EBAY_GB"},
            CREDS,
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Content-Type"] == "application/json"
        assert headers["X-EBAY-C-MARKETPLACE-ID"] == "EBAY_GB"
        assert headers["Content-Language"] == "en-GB"

    def test_return_tracking_requires_carrier_and_number(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ebay.get_return_tracking",
                {"return_id": "r5", "carrier_used": "USPS"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_return_refund_requires_refund_detail(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ebay.issue_return_refund", {"return_id": "r5"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_post_order_dot_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ebay.get_return", {"return_id": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_route_404_maps_to_not_found(self):
        session = fake_session([FakeResponse(404, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ebay.get_offer", {"offer_id": "nope"}, CREDS)
        assert exc.value.code == NOT_FOUND


class TestCapabilityDeclarations:
    @staticmethod
    def _caps():
        from capabilities import CAPABILITIES

        return {cap["capability_id"]: cap for cap in CAPABILITIES}

    def test_capability_ids_unique(self):
        from capabilities import CAPABILITIES

        ids = [cap["capability_id"] for cap in CAPABILITIES]
        assert len(ids) == len(set(ids))

    def test_every_route_is_declared(self):
        assert set(ROUTES) - set(self._caps()) == set()

    def test_route_params_match_schema(self):
        import re

        caps = self._caps()
        for cap_id, route in ROUTES.items():
            schema = caps[cap_id]["parameter_schema"]
            props = set(schema["properties"])
            required = set(schema.get("required", []))
            defaults = {name for name, _ in route.defaults}
            path_params = set(re.findall(r"\{(\w+)\}", route.path))
            for name in path_params - defaults:
                assert name in required, f"{cap_id}: path param {name} not required"
            for name in path_params | set(route.query) | set(route.body):
                assert name in props, f"{cap_id}: {name} missing from schema"
            for name in route.required:
                assert name in required, f"{cap_id}: {name} should be required"
            used = path_params | set(route.query) | set(route.body)
            unused = props - used - {"marketplace_id"}
            assert not unused, f"{cap_id}: schema props {unused} never sent"

    def test_route_write_methods_are_destructive(self):
        caps = self._caps()
        for cap_id, route in ROUTES.items():
            if route.method == "GET":
                assert not caps[cap_id].get("destructive"), cap_id
            elif cap_id in READ_ONLY_POSTS:
                assert not caps[cap_id].get("destructive"), cap_id
            else:
                assert caps[cap_id].get("destructive"), cap_id

    def test_every_capability_has_a_scope_option(self):
        from capabilities import SCOPE_OPTIONS

        listed = {c for option in SCOPE_OPTIONS for c in option["capabilities"]}
        assert set(self._caps()) - listed == set()

    def test_capability_descriptions_are_short_ui_copy(self):
        for cap_id, cap in self._caps().items():
            desc = cap["description"]
            assert len(desc) <= 100, f"{cap_id} description too long"
            assert "—" not in desc and "–" not in desc, f"{cap_id} uses a dash"

    def test_property_descriptions_are_short_ui_copy(self):
        def walk(cap_id, props):
            for name, prop in props.items():
                desc = prop.get("description", "")
                assert len(desc) <= 100, f"{cap_id}.{name} description too long"
                assert "—" not in desc and "–" not in desc, (
                    f"{cap_id}.{name} uses a dash"
                )
                walk(cap_id, prop.get("properties", {}))

        for cap_id, cap in self._caps().items():
            walk(cap_id, cap["parameter_schema"]["properties"])


class TestLegacyCapabilityFixes:
    def test_issue_refund_sends_order_level_amount(self):
        session = fake_session([FakeResponse(200, json_body={"refundId": "ref_2"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ebay.issue_refund",
            {
                "order_id": "ord_1",
                "reasonForRefund": "BUYER_RETURN",
                "orderLevelRefundAmount": {"value": "12.00", "currency": "USD"},
            },
            CREDS,
        )
        assert result == {"refundId": "ref_2"}
        call = session.request.call_args
        assert call.args[1] == f"{FUL}/order/ord_1/issue_refund"
        assert call.kwargs["json"]["orderLevelRefundAmount"]["value"] == "12.00"

    def test_issue_refund_requires_finances_scope(self):
        from capabilities import CAPABILITIES, SCOPE_FINANCES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "ebay.issue_refund")
        assert cap["required_scopes"] == [SCOPE_FINANCES]

    def test_legacy_write_capabilities_are_destructive(self):
        from capabilities import CAPABILITIES

        caps = {c["capability_id"]: c for c in CAPABILITIES}
        for cap_id in (
            "ebay.create_or_update_inventory_item",
            "ebay.create_offer",
            "ebay.publish_offer",
            "ebay.ship_order",
            "ebay.delete_inventory_item",
            "ebay.withdraw_offer",
            "ebay.issue_refund",
        ):
            assert caps[cap_id].get("destructive") is True, cap_id


class TestOrderAndOfferFilters:
    def test_list_orders_modified_range_ids_and_field_groups(self):
        session = fake_session([FakeResponse(200, json_body={"orders": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "ebay.list_orders",
            {
                "last_modified_date_from": "2026-01-01T00:00:00Z",
                "order_ids": ["o-1", "o-2"],
                "field_groups": "TAX_BREAKDOWN",
            },
            CREDS,
        )
        params = session.request.call_args.kwargs["params"]
        assert params["filter"] == "lastmodifieddate:[2026-01-01T00:00:00Z..]"
        assert params["orderIds"] == "o-1,o-2"
        assert params["fieldGroups"] == "TAX_BREAKDOWN"

    def test_get_order_field_groups(self):
        session = fake_session([FakeResponse(200, json_body={"orderId": "o-1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "ebay.get_order",
            {"order_id": "o-1", "field_groups": "TAX_BREAKDOWN"},
            CREDS,
        )
        assert session.request.call_args.kwargs["params"] == {
            "fieldGroups": "TAX_BREAKDOWN"
        }

    def test_get_order_without_field_groups_sends_no_query(self):
        session = fake_session([FakeResponse(200, json_body={"orderId": "o-1"})])
        adapter = _adapter_with(session)
        adapter.execute("ebay.get_order", {"order_id": "o-1"}, CREDS)
        assert session.request.call_args.kwargs.get("params") is None

    def test_list_offers_format(self):
        session = fake_session([FakeResponse(200, json_body={"offers": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "ebay.list_offers", {"inventory_item_sku": "S", "format": "AUCTION"}, CREDS
        )
        assert session.request.call_args.kwargs["params"]["format"] == "AUCTION"


class TestBrowseExtras:
    def test_search_passes_optional_filters(self):
        session = fake_session([FakeResponse(200, json_body={"itemSummaries": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "ebay.browse_search",
            {
                "q": "brake pads",
                "compatibility_filter": "Year:2018;Make:Honda",
                "fieldgroups": ["MATCHING_ITEMS", "ASPECT_REFINEMENTS"],
                "gtin": "123",
            },
            CREDS,
        )
        params = session.request.call_args.kwargs["params"]
        assert params["compatibility_filter"] == "Year:2018;Make:Honda"
        assert params["fieldgroups"] == "MATCHING_ITEMS,ASPECT_REFINEMENTS"
        assert params["gtin"] == "123"
        assert "epid" not in params

    def test_get_item_passes_shipping_quantity(self):
        session = fake_session([FakeResponse(200, json_body={"itemId": "v1|1|0"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "ebay.browse_get_item",
            {"item_id": "v1|1|0", "quantity_for_shipping_estimate": 3},
            CREDS,
        )
        params = session.request.call_args.kwargs["params"]
        assert params == {"quantity_for_shipping_estimate": 3}
