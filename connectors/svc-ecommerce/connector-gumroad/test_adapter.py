"""Tests for the Gumroad adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    UPSTREAM_ERROR,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import GUMROAD_BASE, GumroadAdapter


CREDS = {"access_token": "gumroad_test_token"}


def _adapter_with(session) -> GumroadAdapter:
    """Build an adapter whose HTTPClient routes through ``session``."""
    adapter = GumroadAdapter()
    adapter._http_factory = lambda session=session, **kwargs: HTTPClient(
        base_url=GUMROAD_BASE,
        session=session,
        backoff_base=0,
        backoff_max=0,
        **kwargs,
    )
    return adapter


# -- Auth + plumbing ---------------------------------------------------------


class TestAuthPlumbing:
    def test_missing_access_token_raises_invalid_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gumroad.list_products", {}, {})
        assert exc.value.code == INVALID_TOKEN

    def test_unknown_capability_raises_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gumroad.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_bearer_token_sent(self):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "products": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute("gumroad.list_products", {}, CREDS)
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer gumroad_test_token"
        assert headers["Accept"] == "application/json"

    def test_401_raises_invalid_token(self):
        # Gumroad tokens are long-lived: a 401 means revoked / reconnect needed.
        # No refresh attempt — the SDK's HTTPClient maps 401 to INVALID_TOKEN.
        session = fake_session([FakeResponse(401, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gumroad.list_products", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN


# -- Identity ----------------------------------------------------------------


class TestGetMe:
    def test_get_me_returns_user(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": True,
                        "user": {
                            "id": "u1",
                            "name": "Creator",
                            "email": "c@example.com",
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.get_me", {}, CREDS)
        assert result["user"]["id"] == "u1"
        url = session.request.call_args.args[1]
        assert url.endswith("/v2/user")


class TestVerify:
    def test_verify_success_issues_one_request(self):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "user": {"id": "u1"}})]
        )
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "gumroad.get_me"
        assert session.request.call_count == 1
        method, url = session.request.call_args.args[:2]
        assert method == "GET"
        assert url == f"{GUMROAD_BASE}/v2/user"

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"success": False})])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_read_only_capability(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "gumroad.get_me")
        assert not cap.get("destructive")


class TestStorefrontProfile:
    def test_get_profile_custom_html(self):
        session = _ok_session(
            {"custom_html": "<h1>Hi</h1>", "has_landing_page": True, "extra": 1}
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.get_profile_custom_html", {}, CREDS)
        assert result["custom_html"] == "<h1>Hi</h1>"
        assert result["has_landing_page"] is True
        assert "extra" not in result
        assert session.request.call_args.args[1].endswith("/v2/user/custom_html")

    def test_update_profile_custom_html_clear(self):
        session = _ok_session({"custom_html": None, "previous_custom_html": "<p>x</p>"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.update_profile_custom_html", {"custom_html": None}, CREDS
        )
        assert result["previous_custom_html"] == "<p>x</p>"
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {"custom_html": None}

    def test_update_profile_custom_html_requires_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gumroad.update_profile_custom_html", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_preview_profile_custom_html(self):
        session = _ok_session({"custom_html": "<p>ok</p>", "sanitization_report": {}})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.preview_profile_custom_html",
            {"custom_html": "<p>ok</p><script></script>"},
            CREDS,
        )
        assert result["custom_html"] == "<p>ok</p>"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v2/user/preview_custom_html")

    def test_list_media(self):
        session = _ok_session({"media": [{"id": "m1", "name": "logo"}]})
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.list_media", {}, CREDS)
        assert result["media"][0]["id"] == "m1"
        assert session.request.call_args.args[1].endswith("/v2/media")

    def test_upload_media(self):
        session = _ok_session({"media": {"id": "m2"}})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.upload_media",
            {"url": "https://img.example/logo.png", "name": "Logo"},
            CREDS,
        )
        assert result["media"]["id"] == "m2"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "url": "https://img.example/logo.png",
            "name": "Logo",
        }

    def test_delete_media(self):
        session = _ok_session({"message": "The file was deleted."})
        adapter = _adapter_with(session)
        adapter.execute("gumroad.delete_media", {"media_id": "m1"}, CREDS)
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/v2/media/m1")


# -- Products ----------------------------------------------------------------


class TestProducts:
    def test_list_products(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": True,
                        "products": [{"id": "p1", "name": "Widget"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.list_products", {}, CREDS)
        assert result["products"][0]["id"] == "p1"
        url = session.request.call_args.args[1]
        assert url.endswith("/v2/products")

    def test_get_product_by_id(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": True,
                        "product": {"id": "p1", "name": "Widget"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.get_product", {"product_id": "p1"}, CREDS)
        assert result["product"]["id"] == "p1"

    def test_get_product_missing_raises_not_found(self):
        session = fake_session([FakeResponse(200, json_body={"success": True})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gumroad.get_product", {"product_id": "missing"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_update_product_enable(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": True,
                        "product": {"id": "p1", "published": True},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.update_product",
            {"product_id": "p1", "action": "enable"},
            CREDS,
        )
        assert result["product"]["published"] is True
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/v2/products/p1/enable")

    def test_update_product_disable(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": True,
                        "product": {"id": "p1", "published": False},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.update_product",
            {"product_id": "p1", "action": "disable"},
            CREDS,
        )
        url = session.request.call_args.args[1]
        assert url.endswith("/v2/products/p1/disable")

    def test_update_product_bad_action(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gumroad.update_product",
                {"product_id": "p1", "action": "delete"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_product(self):
        session = fake_session([FakeResponse(200, json_body={"success": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.delete_product",
            {"product_id": "p1"},
            CREDS,
        )
        assert result["success"] is True
        assert session.request.call_args.args[0] == "DELETE"


# -- Sales -------------------------------------------------------------------


class TestSales:
    def test_list_sales_passes_filters(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": True,
                        "sales": [{"id": "s1"}],
                        "next_page_key": "pk_next",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.list_sales",
            {
                "after": "2024-01-01",
                "product_id": "p1",
                "email": "buyer@example.com",
            },
            CREDS,
        )
        assert result["sales"][0]["id"] == "s1"
        assert result["next_page_key"] == "pk_next"
        params = session.request.call_args.kwargs["params"]
        assert params["after"] == "2024-01-01"
        assert params["product_id"] == "p1"
        assert params["email"] == "buyer@example.com"

    def test_list_sales_no_filters(self):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "sales": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute("gumroad.list_sales", {}, CREDS)
        # No filters → no params passed (or empty).
        params = session.request.call_args.kwargs.get("params")
        assert not params

    def test_get_sale(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": True,
                        "sale": {"id": "s1", "email": "b@example.com"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.get_sale", {"sale_id": "s1"}, CREDS)
        assert result["sale"]["id"] == "s1"

    def test_get_sale_missing_raises_not_found(self):
        session = fake_session([FakeResponse(200, json_body={"success": True})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gumroad.get_sale", {"sale_id": "missing"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_mark_sale_as_shipped_with_tracking(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"success": True, "sale": {"id": "s1"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.mark_sale_as_shipped",
            {"sale_id": "s1", "tracking_url": "https://carrier/track/x"},
            CREDS,
        )
        assert result["sale"]["id"] == "s1"
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/v2/sales/s1/mark_as_shipped")
        assert call.kwargs["json"] == {"tracking_url": "https://carrier/track/x"}

    def test_refund_sale_full(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": True,
                        "sale": {"id": "s1", "refunded": True},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.refund_sale",
            {"sale_id": "s1"},
            CREDS,
        )
        assert result["sale"]["refunded"] is True
        # Full refund → no amount_cents in body.
        body = session.request.call_args.kwargs.get("json")
        assert body is None

    def test_refund_sale_partial(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"success": True, "sale": {"id": "s1"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.refund_sale",
            {"sale_id": "s1", "amount_cents": 250},
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"amount_cents": 250}

    def test_refund_sale_rejected_raises_bad_request(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": False,
                        "message": "The sale was unable to be modified.",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gumroad.refund_sale", {"sale_id": "s1"}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert "unable to be modified" in exc.value.message


# -- Variants ----------------------------------------------------------------


class TestVariants:
    def test_list_variants(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": True,
                        "variant_categories": [
                            {"id": "vc1", "title": "Tier", "variants": []}
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.list_variants", {"product_id": "p1"}, CREDS)
        assert result["variant_categories"][0]["title"] == "Tier"
        url = session.request.call_args.args[1]
        assert url.endswith("/v2/products/p1/variant_categories")


VC_BASE = "/v2/products/p1/variant_categories/vc1"
VC_PARAMS = {"product_id": "p1", "variant_category_id": "vc1"}


class TestVariantManagement:
    def test_create_variant_category(self):
        session = _ok_session({"variant_category": {"id": "vc1", "title": "Size"}})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.create_variant_category",
            {"product_id": "p1", "title": "Size"},
            CREDS,
        )
        assert result["variant_category"]["title"] == "Size"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v2/products/p1/variant_categories")
        assert call.kwargs["json"] == {"title": "Size"}

    @pytest.mark.parametrize(
        "capability,method,extra",
        [
            ("gumroad.get_variant_category", "GET", {}),
            ("gumroad.update_variant_category", "PUT", {"title": "Tier"}),
            ("gumroad.delete_variant_category", "DELETE", {}),
        ],
    )
    def test_variant_category_routes(self, capability, method, extra):
        session = _ok_session({"variant_category": {"id": "vc1"}})
        adapter = _adapter_with(session)
        result = adapter.execute(capability, {**VC_PARAMS, **extra}, CREDS)
        assert result["success"] is True
        call = session.request.call_args
        assert call.args[0] == method
        assert call.args[1].endswith(VC_BASE)
        assert call.kwargs.get("json") == (extra or None)

    def test_list_category_variants(self):
        session = _ok_session({"variants": [{"id": "v1", "name": "Large"}]})
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.list_category_variants", VC_PARAMS, CREDS)
        assert result["variants"][0]["name"] == "Large"
        assert session.request.call_args.args[1].endswith(VC_BASE + "/variants")

    def test_create_variant(self):
        session = _ok_session({"variant": {"id": "v1"}})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.create_variant",
            {**VC_PARAMS, "name": "Large", "price_difference_cents": 250},
            CREDS,
        )
        assert result["variant"]["id"] == "v1"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith(VC_BASE + "/variants")
        assert call.kwargs["json"] == {"name": "Large", "price_difference_cents": 250}

    def test_create_variant_requires_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gumroad.create_variant", VC_PARAMS, CREDS)
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,method,extra",
        [
            ("gumroad.get_variant", "GET", {}),
            ("gumroad.update_variant", "PUT", {"max_purchase_count": 0}),
            ("gumroad.delete_variant", "DELETE", {}),
        ],
    )
    def test_variant_routes(self, capability, method, extra):
        session = _ok_session({"variant": {"id": "v1"}})
        adapter = _adapter_with(session)
        adapter.execute(capability, {**VC_PARAMS, "variant_id": "v1", **extra}, CREDS)
        call = session.request.call_args
        assert call.args[0] == method
        assert call.args[1].endswith(VC_BASE + "/variants/v1")
        assert call.kwargs.get("json") == (extra or None)

    def test_update_variant_rich_content(self):
        session = _ok_session({"variant": {"id": "v1", "rich_content": []}})
        adapter = _adapter_with(session)
        pages = [{"id": "rc1", "title": "Bonus", "description": {"type": "doc"}}]
        result = adapter.execute(
            "gumroad.update_variant",
            {**VC_PARAMS, "variant_id": "v1", "rich_content": pages},
            CREDS,
        )
        assert result["variant"]["id"] == "v1"
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/variants/v1")
        assert call.kwargs["json"] == {"rich_content": pages}

    def test_update_variant_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gumroad.update_variant", {**VC_PARAMS, "variant_id": "v1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# -- Offer codes -------------------------------------------------------------


class TestOfferCodes:
    def test_create_offer_code_percent(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "success": True,
                        "offer_code": {"id": "oc1", "name": "SALE"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.create_offer_code",
            {
                "product_id": "p1",
                "name": "SALE",
                "amount_off": 20,
                "universal": True,
                "max_purchase_count": 100,
            },
            CREDS,
        )
        assert result["offer_code"]["id"] == "oc1"
        body = session.request.call_args.kwargs["json"]
        assert body["name"] == "SALE"
        assert body["amount_off"] == 20
        # default offer_type
        assert body["offer_type"] == "percent"
        assert body["max_purchase_count"] == 100
        assert body["universal"] is True

    def test_create_offer_code_cents(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"success": True, "offer_code": {"id": "oc2"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.create_offer_code",
            {
                "product_id": "p1",
                "name": "FIVEOFF",
                "amount_off": 500,
                "offer_type": "cents",
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["offer_type"] == "cents"

    def test_create_offer_code_missing_amount(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gumroad.create_offer_code",
                {"product_id": "p1", "name": "x"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_offer_code_bad_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gumroad.create_offer_code",
                {
                    "product_id": "p1",
                    "name": "x",
                    "amount_off": 10,
                    "offer_type": "bogus",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_offer_codes(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": True,
                        "offer_codes": [{"id": "oc1", "name": "SALE"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.list_offer_codes", {"product_id": "p1"}, CREDS
        )
        assert result["offer_codes"][0]["id"] == "oc1"

    def test_delete_offer_code(self):
        session = fake_session([FakeResponse(200, json_body={"success": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.delete_offer_code",
            {"product_id": "p1", "offer_code_id": "oc1"},
            CREDS,
        )
        assert result["success"] is True
        assert session.request.call_args.args[0] == "DELETE"


class TestOfferCodeManagement:
    def test_create_offer_code_sale_fields(self):
        session = _ok_session({"offer_code": {"id": "oc1"}})
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.create_offer_code",
            {
                "product_id": "p1",
                "name": "BF30",
                "amount_off": 30,
                "universal": True,
                "auto_apply": True,
                "sale_label": "Black Friday",
                "valid_at": "2026-11-27T00:00:00-05:00",
                "minimum_amount_cents": 1000,
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["auto_apply"] is True
        assert body["sale_label"] == "Black Friday"
        assert body["valid_at"] == "2026-11-27T00:00:00-05:00"
        assert body["minimum_amount_cents"] == 1000

    def test_get_offer_code(self):
        session = _ok_session({"offer_code": {"id": "oc1"}})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.get_offer_code",
            {"product_id": "p1", "offer_code_id": "oc1"},
            CREDS,
        )
        assert result["offer_code"]["id"] == "oc1"
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/v2/products/p1/offer_codes/oc1")

    def test_update_offer_code_product_scoped(self):
        session = _ok_session({"offer_code": {"id": "oc1"}})
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.update_offer_code",
            {"product_id": "p1", "offer_code_id": "oc1", "max_purchase_count": 5},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/v2/products/p1/offer_codes/oc1")
        assert call.kwargs["json"] == {"max_purchase_count": 5}

    def test_update_offer_code_store_wide(self):
        session = _ok_session({"offer_code": {"id": "oc1"}})
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.update_offer_code",
            {"offer_code_id": "oc1", "auto_apply": False},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v2/offer_codes/oc1")
        assert call.kwargs["json"] == {"auto_apply": False}

    def test_update_offer_code_clears_validity_window(self):
        session = _ok_session({"offer_code": {"id": "oc1"}})
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.update_offer_code",
            {"offer_code_id": "oc1", "valid_at": None, "expires_at": ""},
            CREDS,
        )
        call = session.request.call_args
        assert call.kwargs["json"] == {"valid_at": None, "expires_at": None}

    def test_update_offer_code_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gumroad.update_offer_code", {"offer_code_id": "oc1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_store_offer_codes(self):
        session = _ok_session({"offer_codes": [{"id": "oc1"}], "next_page_key": "n"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.list_store_offer_codes",
            {"auto_apply": True, "page_key": "k"},
            CREDS,
        )
        assert result["offer_codes"][0]["id"] == "oc1"
        assert result["next_page_key"] == "n"
        call = session.request.call_args
        assert call.args[1].endswith("/v2/offer_codes")
        assert call.kwargs["params"] == {"page_key": "k", "auto_apply": "true"}

    def test_get_store_offer_code(self):
        session = _ok_session({"offer_code": {"id": "oc1"}})
        adapter = _adapter_with(session)
        adapter.execute("gumroad.get_store_offer_code", {"offer_code_id": "oc1"}, CREDS)
        assert session.request.call_args.args[1].endswith("/v2/offer_codes/oc1")


class TestCustomFields:
    def test_list_custom_fields(self):
        session = _ok_session({"custom_fields": [{"name": "Phone"}]})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.list_custom_fields", {"product_id": "p1"}, CREDS
        )
        assert result["custom_fields"][0]["name"] == "Phone"
        assert session.request.call_args.args[1].endswith(
            "/v2/products/p1/custom_fields"
        )

    def test_create_custom_field_sends_string_booleans(self):
        session = _ok_session({"custom_field": {"name": "Phone", "required": True}})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.create_custom_field",
            {"product_id": "p1", "name": "Phone", "required": True, "type": "text"},
            CREDS,
        )
        assert result["custom_field"]["required"] is True
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "name": "Phone",
            "required": "true",
            "type": "text",
        }

    def test_update_custom_field_escapes_name(self):
        session = _ok_session({"custom_field": {"name": "phone number"}})
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.update_custom_field",
            {"product_id": "p1", "name": "phone number", "required": False},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/v2/products/p1/custom_fields/phone%20number")
        assert call.kwargs["json"] == {"required": "false"}

    def test_update_custom_field_requires_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gumroad.update_custom_field", {"product_id": "p1", "name": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_custom_field(self):
        session = _ok_session({"message": "The custom_field was deleted successfully."})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.delete_custom_field", {"product_id": "p1", "name": "Phone"}, CREDS
        )
        assert result == {"success": True}
        assert session.request.call_args.args[0] == "DELETE"


# -- Subscribers -------------------------------------------------------------


class TestSubscribers:
    def test_list_subscribers(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": True,
                        "subscribers": [{"id": "sub1", "user_email": "u@x.com"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.list_subscribers", {"product_id": "p1"}, CREDS
        )
        assert result["subscribers"][0]["id"] == "sub1"

    def test_list_subscribers_filters_by_email(self):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "subscribers": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.list_subscribers",
            {"product_id": "p1", "email": "u@x.com"},
            CREDS,
        )
        params = session.request.call_args.kwargs["params"]
        assert params == {"email": "u@x.com"}

    def test_list_subscribers_paginated(self):
        session = _ok_session({"subscribers": [{"id": "s1"}], "next_page_key": "n"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.list_subscribers",
            {"product_id": "p1", "paginated": True, "page_key": "k"},
            CREDS,
        )
        assert result["next_page_key"] == "n"
        params = session.request.call_args.kwargs["params"]
        assert params == {"page_key": "k", "paginated": "true"}

    def test_get_subscriber(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": True,
                        "subscriber": {"id": "sub1"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.get_subscriber", {"subscriber_id": "sub1"}, CREDS
        )
        assert result["subscriber"]["id"] == "sub1"

    def test_get_subscriber_missing_raises_not_found(self):
        session = fake_session([FakeResponse(200, json_body={"success": True})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gumroad.get_subscriber", {"subscriber_id": "missing"}, CREDS
            )
        assert exc.value.code == NOT_FOUND


# -- Licenses ----------------------------------------------------------------


class TestLicenses:
    def test_verify_license(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": True,
                        "uses": 3,
                        "purchase": {"id": "pur1", "license_key": "lk1"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.verify_license",
            {"product_id": "p1", "license_key": "lk1"},
            CREDS,
        )
        assert result["uses"] == 3
        assert result["purchase"]["id"] == "pur1"
        body = session.request.call_args.kwargs["json"]
        assert body == {"product_id": "p1", "license_key": "lk1"}

    def test_verify_license_no_increment(self):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "uses": 1, "purchase": {}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.verify_license",
            {
                "product_id": "p1",
                "license_key": "lk1",
                "increment_uses_count": False,
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["increment_uses_count"] is False

    def test_imported_customer_license_passed_through(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": True,
                        "uses": 0,
                        "imported_customer": {"email": "buyer@example.com"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.enable_license",
            {"product_id": "p1", "license_key": "lk1"},
            CREDS,
        )
        assert result["purchase"] == {}
        assert result["imported_customer"] == {"email": "buyer@example.com"}

    def test_verify_license_rejected_raises(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"success": False, "message": "Bad license."},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gumroad.verify_license",
                {"product_id": "p1", "license_key": "lk1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_enable_license(self):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "purchase": {"id": "p"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.enable_license",
            {"product_id": "p1", "license_key": "lk1"},
            CREDS,
        )
        assert result["purchase"]["id"] == "p"
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/v2/licenses/enable")

    def test_disable_license(self):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "purchase": {}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.disable_license",
            {"product_id": "p1", "license_key": "lk1"},
            CREDS,
        )
        assert result["success"] is True

    def test_decrement_uses_count(self):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "uses": 2})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.decrement_uses_count",
            {"product_id": "p1", "license_key": "lk1"},
            CREDS,
        )
        assert result["uses"] == 2
        url = session.request.call_args.args[1]
        assert url.endswith("/v2/licenses/decrement_uses_count")


class TestRotateLicense:
    def test_rotate_license(self):
        session = _ok_session({"uses": 0, "purchase": {"license_key": "NEW-KEY"}})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.rotate_license",
            {"product_id": "p1", "license_key": "OLD-KEY"},
            CREDS,
        )
        assert result["purchase"]["license_key"] == "NEW-KEY"
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/v2/licenses/rotate")
        assert call.kwargs["json"] == {"product_id": "p1", "license_key": "OLD-KEY"}


# -- Webhooks ----------------------------------------------------------------


class TestResourceSubscriptions:
    def test_default_sale_resource(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": True,
                        "resource_subscriptions": [
                            {
                                "id": "rs1",
                                "resource_name": "sale",
                                "post_url": "https://x",
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.list_resource_subscriptions", {}, CREDS)
        assert result["resource_subscriptions"][0]["id"] == "rs1"
        params = session.request.call_args.kwargs["params"]
        assert params == {"resource_name": "sale"}

    def test_list_filters_to_current_application(self):
        session = _ok_session({"resource_subscriptions": []})
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.list_resource_subscriptions",
            {"resource_name": "refund", "current_oauth_application_only": True},
            CREDS,
        )
        params = session.request.call_args.kwargs["params"]
        assert params == {
            "resource_name": "refund",
            "current_oauth_application_only": "true",
        }

    def test_create_resource_subscription(self):
        session = _ok_session(
            {
                "resource_subscription": {
                    "id": "rs1",
                    "resource_name": "sale",
                    "post_url": "https://hook.example/x",
                }
            }
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.create_resource_subscription",
            {"resource_name": "sale", "post_url": "https://hook.example/x"},
            CREDS,
        )
        assert result["resource_subscription"]["id"] == "rs1"
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/v2/resource_subscriptions")
        assert call.kwargs["json"] == {
            "resource_name": "sale",
            "post_url": "https://hook.example/x",
        }

    def test_create_resource_subscription_rejected_url(self):
        session = _ok_session({"success": False, "message": "Invalid post URL"})
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gumroad.create_resource_subscription",
                {"resource_name": "sale", "post_url": "ftp://x"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_resource_subscription(self):
        session = _ok_session()
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.delete_resource_subscription",
            {"resource_subscription_id": "rs1"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/v2/resource_subscriptions/rs1")

    def test_test_resource_subscription(self):
        session = _ok_session(
            {
                "message": "queued",
                "source": "sample",
                "payload": {"test": True},
            }
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.test_resource_subscription",
            {"resource_subscription_id": "rs1"},
            CREDS,
        )
        assert result["source"] == "sample"
        assert result["payload"] == {"test": True}
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v2/resource_subscriptions/rs1/test_event")


# -- Product management ------------------------------------------------------


def _ok_session(body=None):
    return fake_session(
        [FakeResponse(200, json_body={"success": True, **(body or {})})]
    )


class TestProductManagement:
    def test_list_products_pagination(self):
        session = _ok_session({"products": [{"id": "p1"}], "next_page_key": "k2"})
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.list_products", {"page_key": "k1"}, CREDS)
        assert result["next_page_key"] == "k2"
        assert session.request.call_args.kwargs["params"] == {"page_key": "k1"}

    def test_list_categories(self):
        session = _ok_session({"categories": [{"path": "design/figma"}]})
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.list_categories", {}, CREDS)
        assert result["categories"][0]["path"] == "design/figma"
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/v2/categories")

    def test_create_product_sends_fields(self):
        session = _ok_session({"product": {"id": "p9"}, "warning": None})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.create_product",
            {
                "name": "Ebook",
                "price": 999,
                "native_type": "ebook",
                "tags": ["writing"],
                "draft": True,
                "customizable_price": False,
                "unknown": "dropped",
            },
            CREDS,
        )
        assert result["product"]["id"] == "p9"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v2/products")
        assert call.kwargs["json"] == {
            "name": "Ebook",
            "price": 999,
            "native_type": "ebook",
            "tags": ["writing"],
            "draft": True,
            "customizable_price": False,
        }

    def test_create_product_requires_price(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gumroad.create_product", {"name": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_product_free_price_allowed(self):
        session = _ok_session({"product": {"id": "p0"}})
        adapter = _adapter_with(session)
        adapter.execute("gumroad.create_product", {"name": "Free", "price": 0}, CREDS)
        assert session.request.call_args.kwargs["json"]["price"] == 0

    def test_edit_product(self):
        session = _ok_session({"product": {"id": "p1", "name": "New"}})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.edit_product",
            {"product_id": "p1", "name": "New", "is_adult": False},
            CREDS,
        )
        assert result["product"]["name"] == "New"
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/v2/products/p1")
        assert call.kwargs["json"] == {"name": "New", "is_adult": False}

    def test_edit_product_clears_custom_html(self):
        session = _ok_session({"product": {"id": "p1"}})
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.edit_product", {"product_id": "p1", "custom_html": ""}, CREDS
        )
        assert session.request.call_args.kwargs["json"] == {"custom_html": ""}

    def test_edit_product_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gumroad.edit_product", {"product_id": "p1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_product_with_files_and_rich_content(self):
        session = _ok_session({"product": {"id": "p9"}})
        adapter = _adapter_with(session)
        page = {
            "title": "Lesson 1",
            "description": {"type": "doc", "content": []},
        }
        files = [{"url": "https://s3/attachments/u/g/original/a.pdf"}]
        adapter.execute(
            "gumroad.create_product",
            {"name": "Course", "price": 500, "rich_content": [page], "files": files},
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["rich_content"] == [page]
        assert body["files"] == files

    def test_edit_product_replaces_files_and_returns_mappings(self):
        session = _ok_session(
            {"product": {"id": "p1"}, "file_id_mappings": {"new-1": "f9"}}
        )
        adapter = _adapter_with(session)
        files = [
            {"id": "f1", "url": "https://s3/attachments/u/a/original/a.pdf"},
            {
                "external_id": "new-1",
                "url": "https://s3/attachments/u/b/original/b.pdf",
            },
        ]
        result = adapter.execute(
            "gumroad.edit_product",
            {
                "product_id": "p1",
                "files": files,
                "has_same_rich_content_for_all_variants": False,
            },
            CREDS,
        )
        assert result["file_id_mappings"] == {"new-1": "f9"}
        assert session.request.call_args.kwargs["json"] == {
            "files": files,
            "has_same_rich_content_for_all_variants": False,
        }

    def test_edit_product_empty_files_list_is_sent(self):
        session = _ok_session({"product": {"id": "p1"}})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.edit_product", {"product_id": "p1", "files": []}, CREDS
        )
        assert session.request.call_args.kwargs["json"] == {"files": []}
        assert result["file_id_mappings"] == {}

    def test_set_product_thumbnail(self):
        session = _ok_session({"thumbnail": {"url": "https://cdn/x.png"}})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.set_product_thumbnail",
            {"product_id": "p1", "url": "https://img/x.png"},
            CREDS,
        )
        assert result["thumbnail"]["url"] == "https://cdn/x.png"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v2/products/p1/thumbnail")
        assert call.kwargs["json"] == {"url": "https://img/x.png"}

    def test_delete_product_thumbnail(self):
        session = _ok_session({"thumbnail": None})
        adapter = _adapter_with(session)
        adapter.execute("gumroad.delete_product_thumbnail", {"product_id": "p1"}, CREDS)
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/v2/products/p1/thumbnail")

    def test_add_and_delete_cover(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": True,
                        "covers": [{"id": "c1"}],
                        "main_cover_id": "c1",
                    },
                ),
                FakeResponse(
                    200,
                    json_body={"success": True, "covers": [], "main_cover_id": None},
                ),
            ]
        )
        adapter = _adapter_with(session)
        added = adapter.execute(
            "gumroad.add_product_cover",
            {"product_id": "p1", "url": "https://youtu.be/x"},
            CREDS,
        )
        assert added["main_cover_id"] == "c1"
        assert session.request.call_args.kwargs["json"] == {"url": "https://youtu.be/x"}
        removed = adapter.execute(
            "gumroad.delete_product_cover",
            {"product_id": "p1", "cover_id": "c1"},
            CREDS,
        )
        assert removed["covers"] == []
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/v2/products/p1/covers/c1")

    def test_list_product_reviews(self):
        session = _ok_session(
            {"product_reviews": [{"rating": 5}], "next_page_key": "n"}
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.list_product_reviews", {"product_id": "p1", "page_key": "k"}, CREDS
        )
        assert result["product_reviews"][0]["rating"] == 5
        assert result["next_page_key"] == "n"
        call = session.request.call_args
        assert call.args[1].endswith("/v2/products/p1/reviews")
        assert call.kwargs["params"] == {"page_key": "k"}

    def test_get_refund_policy(self):
        session = _ok_session({"refund_policy": {"refund_period": "30"}})
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.get_refund_policy", {}, CREDS)
        assert result["refund_policy"]["refund_period"] == "30"
        assert session.request.call_args.args[1].endswith("/v2/refund_policy")

    def test_update_refund_policy(self):
        session = _ok_session({"refund_policy": {"refund_period": "14"}})
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.update_refund_policy",
            {"refund_period": "14", "fine_print": ""},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {"refund_period": "14", "fine_print": ""}


class TestPayouts:
    def test_list_payouts(self):
        session = _ok_session({"payouts": [{"id": "po1"}], "next_page_key": "n"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.list_payouts",
            {"after": "2026-01-01", "include_upcoming": False},
            CREDS,
        )
        assert result["payouts"][0]["id"] == "po1"
        assert result["next_page_key"] == "n"
        call = session.request.call_args
        assert call.args[1].endswith("/v2/payouts")
        assert call.kwargs["params"] == {
            "after": "2026-01-01",
            "include_upcoming": "false",
        }

    def test_get_payout_with_transactions(self):
        session = _ok_session({"payout": {"id": "po1", "transactions": []}})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.get_payout",
            {"payout_id": "po1", "include_transactions": True, "include_sales": False},
            CREDS,
        )
        assert result["payout"]["id"] == "po1"
        call = session.request.call_args
        assert call.args[1].endswith("/v2/payouts/po1")
        assert call.kwargs["params"] == {
            "include_sales": "false",
            "include_transactions": "true",
        }

    def test_list_upcoming_payouts(self):
        session = _ok_session({"payouts": [{"id": None, "status": "upcoming"}]})
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.list_upcoming_payouts", {}, CREDS)
        assert result["payouts"][0]["status"] == "upcoming"
        call = session.request.call_args
        assert call.args[1].endswith("/v2/payouts/upcoming")
        assert "params" not in call.kwargs


class TestTaxCenter:
    def test_list_tax_forms_for_year(self):
        session = _ok_session({"tax_forms": [{"tax_year": 2025}]})
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.list_tax_forms", {"year": 2025}, CREDS)
        assert result["tax_forms"][0]["tax_year"] == 2025
        call = session.request.call_args
        assert call.args[1].endswith("/v2/tax_forms")
        assert call.kwargs["params"] == {"year": "2025"}

    def test_list_tax_forms_all_years(self):
        session = _ok_session({"tax_forms": []})
        adapter = _adapter_with(session)
        adapter.execute("gumroad.list_tax_forms", {}, CREDS)
        assert "params" not in session.request.call_args.kwargs

    def test_get_earnings(self):
        session = _ok_session(
            {"year": 2025, "currency": "usd", "gross_cents": 1000, "net_cents": 850}
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.get_earnings", {"year": 2025}, CREDS)
        assert result["gross_cents"] == 1000
        assert result["net_cents"] == 850
        call = session.request.call_args
        assert call.args[1].endswith("/v2/earnings")
        assert call.kwargs["params"] == {"year": "2025"}

    def test_get_earnings_year_out_of_range(self):
        session = fake_session([FakeResponse(404, json_body={"success": False})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gumroad.get_earnings", {"year": 1999}, CREDS)
        assert exc.value.code == NOT_FOUND


class TestEmails:
    def test_list_emails(self):
        session = _ok_session({"emails": [{"id": "e1"}], "next_page_key": "n"})
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.list_emails", {"type": "draft"}, CREDS)
        assert result["emails"][0]["id"] == "e1"
        assert result["next_page_key"] == "n"
        call = session.request.call_args
        assert call.args[1].endswith("/v2/emails")
        assert call.kwargs["params"] == {"type": "draft"}

    def test_get_email(self):
        session = _ok_session({"email": {"id": "e1"}})
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.get_email", {"email_id": "e1"}, CREDS)
        assert result["email"]["id"] == "e1"
        assert session.request.call_args.args[1].endswith("/v2/emails/e1")

    def test_create_email_product_audience(self):
        session = _ok_session({"email": {"id": "e2"}})
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.create_email",
            {
                "subject": "Update",
                "body": "<p>Hi</p>",
                "audience": "product",
                "product_id": "p1",
                "publish": False,
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {
            "subject": "Update",
            "body": "<p>Hi</p>",
            "audience": "product",
            "product_id": "p1",
            "publish": "false",
        }

    def test_create_email_product_audience_needs_product(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gumroad.create_email",
                {"subject": "s", "body": "b", "audience": "product"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,suffix",
        [
            ("gumroad.preview_email", "/v2/emails/e1/preview"),
            ("gumroad.send_email", "/v2/emails/e1/send"),
            ("gumroad.unschedule_email", "/v2/emails/e1/unschedule"),
        ],
    )
    def test_email_actions(self, capability, suffix):
        session = _ok_session({"email": {"id": "e1"}})
        adapter = _adapter_with(session)
        result = adapter.execute(capability, {"email_id": "e1"}, CREDS)
        assert result["email"]["id"] == "e1"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith(suffix)

    def test_preview_email_returns_preview_url(self):
        session = _ok_session(
            {
                "email": {"id": "e1"},
                "preview_url": "https://gumroad.com/p/e1",
                "message": "A preview has been sent to your email.",
            }
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.preview_email", {"email_id": "e1"}, CREDS)
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v2/emails/e1/preview")
        assert result["email"] == {"id": "e1"}
        assert result["preview_url"] == "https://gumroad.com/p/e1"
        assert result["message"] == "A preview has been sent to your email."

    def test_schedule_email(self):
        session = _ok_session({"email": {"id": "e1"}})
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.schedule_email",
            {"email_id": "e1", "to_be_published_at": "2026-07-01 14:00"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1].endswith("/v2/emails/e1/schedule")
        assert call.kwargs["json"] == {"to_be_published_at": "2026-07-01 14:00"}

    def test_send_email_already_sent(self):
        session = _ok_session(
            {"success": False, "message": "The email has already been sent."}
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gumroad.send_email", {"email_id": "e1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_delete_email(self):
        session = _ok_session()
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.delete_email", {"email_id": "e1"}, CREDS)
        assert result == {"success": True}
        assert session.request.call_args.args[0] == "DELETE"


class TestWorkflows:
    def test_list_workflows(self):
        session = _ok_session({"workflows": [{"id": "w1", "name": "Welcome"}]})
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.list_workflows", {}, CREDS)
        assert result["workflows"][0]["name"] == "Welcome"
        assert session.request.call_args.args[1].endswith("/v2/workflows")

    def test_get_workflow(self):
        session = _ok_session({"workflow": {"id": "w1", "emails": []}})
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.get_workflow", {"workflow_id": "w1"}, CREDS)
        assert result["workflow"]["id"] == "w1"
        assert session.request.call_args.args[1].endswith("/v2/workflows/w1")

    def test_create_workflow_email(self):
        session = _ok_session({"email": {"id": "we1"}})
        adapter = _adapter_with(session)
        params = {
            "workflow_id": "w1",
            "subject": "Day 2",
            "body": "<p>Tips</p>",
            "delay_amount": 0,
            "delay_unit": "day",
        }
        result = adapter.execute("gumroad.create_workflow_email", params, CREDS)
        assert result["email"]["id"] == "we1"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v2/workflows/w1/emails")
        assert call.kwargs["json"] == {
            "subject": "Day 2",
            "body": "<p>Tips</p>",
            "delay_amount": 0,
            "delay_unit": "day",
        }

    def test_update_workflow_email(self):
        session = _ok_session({"email": {"id": "we1"}})
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.update_workflow_email",
            {"workflow_id": "w1", "email_id": "we1", "subject": "New"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/v2/workflows/w1/emails/we1")
        assert call.kwargs["json"] == {"subject": "New"}

    def test_update_workflow_email_delay_pair_enforced(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gumroad.update_workflow_email",
                {"workflow_id": "w1", "email_id": "we1", "delay_amount": 2},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# -- Sale actions ------------------------------------------------------------


class TestSaleActions:
    @pytest.mark.parametrize(
        "capability,method,suffix",
        [
            ("gumroad.revoke_sale_access", "PUT", "/v2/sales/s1/revoke_access"),
            (
                "gumroad.restore_sale_access",
                "PUT",
                "/v2/sales/s1/undo_revoke_access",
            ),
            ("gumroad.resend_sale_receipt", "POST", "/v2/sales/s1/resend_receipt"),
        ],
    )
    def test_sale_action_routes(self, capability, method, suffix):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "sale": {"id": "s1"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(capability, {"sale_id": "s1"}, CREDS)
        assert result["success"] is True
        assert result["sale"]["id"] == "s1"
        call = session.request.call_args
        assert call.args[0] == method
        assert call.args[1].endswith(suffix)

    def test_resend_receipt_without_sale_body(self):
        session = fake_session([FakeResponse(200, json_body={"success": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.resend_sale_receipt", {"sale_id": "s1"}, CREDS
        )
        assert result == {"success": True, "sale": {}}

    def test_success_false_raises_bad_request(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "success": False,
                        "message": "Access cannot be revoked for this sale.",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gumroad.revoke_sale_access", {"sale_id": "s1"}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert "cannot be revoked" in exc.value.message

    def test_success_false_not_found_maps_to_not_found(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"success": False, "message": "The sale was not found."},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gumroad.restore_sale_access", {"sale_id": "s1"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_sale_id_is_path_escaped(self):
        session = fake_session([FakeResponse(200, json_body={"success": True})])
        adapter = _adapter_with(session)
        adapter.execute("gumroad.resend_sale_receipt", {"sale_id": "a/../b=="}, CREDS)
        url = session.request.call_args.args[1]
        assert url == f"{GUMROAD_BASE}/v2/sales/a%2F..%2Fb%3D%3D/resend_receipt"

    def test_dot_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gumroad.revoke_sale_access", {"sale_id": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_list_sales_name_and_license_filters(self):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "sales": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "gumroad.list_sales", {"name": "Ada", "license_key": "LK-1"}, CREDS
        )
        params = session.request.call_args.kwargs["params"]
        assert params == {"name": "Ada", "license_key": "LK-1"}


# -- Capabilities export -----------------------------------------------------


UPLOAD_KEY = "attachments/u1/abc/original/course.pdf"


class TestFileUploads:
    def test_presign_file_upload(self):
        session = _ok_session(
            {
                "upload_id": "up1",
                "key": UPLOAD_KEY,
                "file_url": "https://s3/" + UPLOAD_KEY,
                "parts": [{"part_number": 1, "presigned_url": "https://s3/put?p=1"}],
            }
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.presign_file_upload",
            {"filename": "course.pdf", "file_size": 1048576},
            CREDS,
        )
        assert result == {
            "success": True,
            "upload_id": "up1",
            "key": UPLOAD_KEY,
            "file_url": "https://s3/" + UPLOAD_KEY,
            "parts": [{"part_number": 1, "presigned_url": "https://s3/put?p=1"}],
        }
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v2/files/presign")
        assert call.kwargs["json"] == {"filename": "course.pdf", "file_size": 1048576}

    def test_presign_requires_file_size(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gumroad.presign_file_upload", {"filename": "a.pdf"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_presign_400_maps_to_bad_request(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={"success": False, "message": "file_size exceeds max"},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gumroad.presign_file_upload",
                {"filename": "a.pdf", "file_size": 1},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_complete_file_upload(self):
        session = _ok_session({"file_url": "https://s3/" + UPLOAD_KEY})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.complete_file_upload",
            {
                "upload_id": "up1",
                "key": UPLOAD_KEY,
                "parts": [{"part_number": 1, "etag": '"9b2c"', "extra": "x"}],
            },
            CREDS,
        )
        assert result == {"success": True, "file_url": "https://s3/" + UPLOAD_KEY}
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v2/files/complete")
        assert call.kwargs["json"] == {
            "upload_id": "up1",
            "key": UPLOAD_KEY,
            "parts": [{"part_number": 1, "etag": '"9b2c"'}],
        }

    def test_complete_rejects_part_without_etag(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gumroad.complete_file_upload",
                {"upload_id": "up1", "key": UPLOAD_KEY, "parts": [{"part_number": 1}]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_complete_rejects_foreign_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gumroad.complete_file_upload",
                {
                    "upload_id": "up1",
                    "key": "other/obj",
                    "parts": [{"part_number": 1, "etag": "e"}],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_abort_file_upload(self):
        session = _ok_session({"status": "already_gone"})
        adapter = _adapter_with(session)
        result = adapter.execute(
            "gumroad.abort_file_upload",
            {"upload_id": "up1", "key": UPLOAD_KEY},
            CREDS,
        )
        assert result == {"success": True, "status": "already_gone"}
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v2/files/abort")
        assert call.kwargs["json"] == {"upload_id": "up1", "key": UPLOAD_KEY}


class TestCapabilitiesExport:
    def test_all_handler_ids_match_capabilities(self):
        from capabilities import CAPABILITIES

        declared = {cap["capability_id"] for cap in CAPABILITIES}
        adapter = GumroadAdapter()
        for cap_id in declared:
            with pytest.raises(ExecutionError) as exc:
                # No credentials → INVALID_TOKEN / BAD_REQUEST, but never
                # "unknown capability". Confirms each declared id is wired.
                adapter.execute(cap_id, {}, {})
            assert "unknown capability" not in exc.value.message, (
                f"capability {cap_id} declared but not wired in adapter"
            )

    def test_every_capability_listed_under_its_scope_option(self):
        from capabilities import CAPABILITIES, SCOPE_OPTIONS

        by_scope = {opt["scope"]: set(opt["capabilities"]) for opt in SCOPE_OPTIONS}
        listed = set().union(*by_scope.values())
        for cap in CAPABILITIES:
            cap_id = cap["capability_id"]
            assert cap_id in listed, f"{cap_id} missing from SCOPE_OPTIONS"
            for scope in cap["required_scopes"]:
                assert cap_id in by_scope[scope], f"{cap_id} not under {scope}"

    def test_changing_capabilities_are_not_read(self):
        from capabilities import CAPABILITIES

        read_prefixes = ("gumroad.list_", "gumroad.get_")
        for cap in CAPABILITIES:
            cap_id = cap["capability_id"]
            if cap_id.startswith(read_prefixes) or cap_id.startswith(
                "gumroad.preview_profile"
            ):
                continue
            assert cap["effect"] in ("write", "destructive"), (
                f"{cap_id} changes something but is marked read"
            )

    def test_parameter_descriptions_follow_ui_copy_rules(self):
        from capabilities import CAPABILITIES

        def texts(props, path):
            for name, prop in props.items():
                yield f"{path}.{name}", prop.get("description", "")
                yield from texts(prop.get("properties", {}), f"{path}.{name}")
                items = prop.get("items")
                if isinstance(items, dict):
                    yield from texts(items.get("properties", {}), f"{path}.{name}[]")

        for cap in CAPABILITIES:
            cap_id = cap["capability_id"]
            props = cap["parameter_schema"].get("properties", {})
            for path, text in [(cap_id, cap["description"]), *texts(props, cap_id)]:
                assert "\u2014" not in text and "\u2013" not in text, (
                    f"{path} uses a dash"
                )
                assert len(text) <= 100, f"{path} too long"


class TestRetries:
    @pytest.mark.parametrize(
        "capability,params,suffix",
        [
            (
                "gumroad.create_email",
                {"subject": "Hi", "body": "<p>x</p>", "publish": True},
                "/v2/emails",
            ),
            ("gumroad.refund_sale", {"sale_id": "s1"}, "/v2/sales/s1/refund"),
            (
                "gumroad.complete_file_upload",
                {
                    "upload_id": "up1",
                    "key": "attachments/k/original/a.pdf",
                    "parts": [{"part_number": 1, "etag": "e"}],
                },
                "/v2/files/complete",
            ),
        ],
    )
    def test_writes_are_not_retried(self, capability, params, suffix):
        session = fake_session(
            [
                FakeResponse(502, text="bad gateway"),
                FakeResponse(200, json_body={"success": True}),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True
        assert session.request.call_count == 1
        assert session.request.call_args.args[1].endswith(suffix)

    def test_reads_are_retried(self):
        session = fake_session(
            [
                FakeResponse(502, text="bad gateway"),
                FakeResponse(200, json_body={"success": True, "sales": []}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("gumroad.list_sales", {}, CREDS)
        assert result["sales"] == []
        assert session.request.call_count == 2
