"""Tests for the Instacart Developer Platform adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
)
from constellation_connector.testing import FakeResponse, fake_session, load_fixture

from adapter import DEV_HOST, PROD_HOST, InstacartAdapter


def _adapter_with(session) -> InstacartAdapter:
    adapter = InstacartAdapter()
    adapter._http_factory = lambda base_url, session=None: HTTPClient(
        base_url=base_url, session=session, backoff_base=0, backoff_max=0
    )
    # Bind the fake session by closing over it
    bound = session
    adapter._http_factory = lambda base_url, session=None: HTTPClient(
        base_url=base_url, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(environment: str = "production") -> dict:
    return {"api_key": "keys.test", "environment": environment}


# ---- create_recipe_page -----------------------------------------------------


class TestCreateRecipePage:
    def test_minimal_payload(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "products_link_url": "https://www.instacart.com/store/recipes/abc123"
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "instacart.create_recipe_page",
            {
                "title": "Weeknight Pasta",
                "ingredients": ["spaghetti", "garlic", "olive oil"],
            },
            _credentials(),
        )
        assert result == {
            "products_link_url": "https://www.instacart.com/store/recipes/abc123"
        }
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/idp/v1/products/recipe")
        body = call.kwargs["json"]
        assert body["title"] == "Weeknight Pasta"
        assert body["ingredients"] == [
            {"name": "spaghetti"},
            {"name": "garlic"},
            {"name": "olive oil"},
        ]

    def test_rich_payload(self):
        session = fake_session(
            [FakeResponse(200, json_body={"products_link_url": "https://x.test"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "instacart.create_recipe_page",
            {
                "title": "Carrot Soup",
                "image_url": "https://img.example/carrot.jpg",
                "author": "Mads",
                "servings": 4,
                "cooking_time": 35,
                "instructions": ["Chop carrots", "Simmer 30 min", "Blend"],
                "ingredients": [
                    {
                        "name": "carrots",
                        "display_text": "2 lb carrots, peeled",
                        "measurements": [{"quantity": 2, "unit": "lb"}],
                        "filters": {
                            "brand_filters": ["Bolthouse"],
                            "health_filters": ["ORGANIC"],
                        },
                        "upcs": ["0000000004562"],
                    },
                    "vegetable broth",
                ],
                "expires_in": 3600,
                "partner_linkback_url": "https://mealplanner.test/recipe/42",
                "landing_page_configuration": {
                    "partner_linkback_url": "https://mealplanner.test/done",
                    "enable_pantry_items": True,
                    "ignored_field": "dropped",
                    "store_in_app_pickup_disabled": True,
                },
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["servings"] == 4
        assert body["cooking_time"] == 35
        assert body["instructions"][0] == "Chop carrots"
        assert body["ingredients"][0]["measurements"] == [{"quantity": 2, "unit": "lb"}]
        assert body["ingredients"][0]["filters"] == {
            "brand_filters": ["Bolthouse"],
            "health_filters": ["ORGANIC"],
        }
        assert body["ingredients"][0]["upcs"] == ["0000000004562"]
        assert body["landing_page_configuration"] == {
            "partner_linkback_url": "https://mealplanner.test/done",
            "enable_pantry_items": True,
        }
        assert "partner_linkback_url" not in body

    def test_top_level_linkback_moves_into_landing_page(self):
        session = fake_session(
            [FakeResponse(200, json_body={"products_link_url": "https://x.test"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "instacart.create_recipe_page",
            {
                "title": "T",
                "ingredients": ["x"],
                "link_type": "shopping_list",
                "partner_linkback_url": "https://mealplanner.test/recipe/42",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["landing_page_configuration"] == {
            "partner_linkback_url": "https://mealplanner.test/recipe/42"
        }
        assert "partner_linkback_url" not in body
        assert "link_type" not in body

    def test_product_ids_sent_as_integers(self):
        session = fake_session(
            [FakeResponse(200, json_body={"products_link_url": "https://x.test"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "instacart.create_recipe_page",
            {
                "title": "T",
                "ingredients": [{"name": "milk", "product_ids": [123, "456"]}],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["ingredients"][0]["product_ids"] == [123, 456]

    def test_non_numeric_product_id_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "instacart.create_recipe_page",
                {
                    "title": "T",
                    "ingredients": [{"name": "milk", "product_ids": ["abc"]}],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_upcs_and_product_ids_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "instacart.create_recipe_page",
                {
                    "title": "T",
                    "ingredients": [
                        {"name": "milk", "upcs": ["012345678905"], "product_ids": [1]}
                    ],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_measurement_fields_optional(self):
        session = fake_session(
            [FakeResponse(200, json_body={"products_link_url": "https://x.test"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "instacart.create_recipe_page",
            {
                "title": "T",
                "ingredients": [
                    {
                        "name": "flour",
                        "measurements": [{"unit": "cup"}, {"quantity": 2}],
                    }
                ],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["ingredients"][0]["measurements"] == [
            {"unit": "cup"},
            {"quantity": 2},
        ]

    def test_bearer_auth_header(self):
        session = fake_session(
            [FakeResponse(200, json_body={"products_link_url": "https://x.test"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "instacart.create_recipe_page",
            {"title": "T", "ingredients": ["x"]},
            _credentials(),
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer keys.test"
        assert headers["Content-Type"] == "application/json"

    def test_production_host(self):
        session = fake_session(
            [FakeResponse(200, json_body={"products_link_url": "https://x.test"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "instacart.create_recipe_page",
            {"title": "T", "ingredients": ["x"]},
            _credentials("production"),
        )
        assert session.request.call_args.args[1].startswith(PROD_HOST)

    def test_development_host(self):
        session = fake_session(
            [FakeResponse(200, json_body={"products_link_url": "https://x.test"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "instacart.create_recipe_page",
            {"title": "T", "ingredients": ["x"]},
            _credentials("development"),
        )
        assert session.request.call_args.args[1].startswith(DEV_HOST)

    def test_missing_title(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "instacart.create_recipe_page",
                {"ingredients": ["x"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_empty_ingredients(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "instacart.create_recipe_page",
                {"title": "T", "ingredients": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_ingredient_missing_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "instacart.create_recipe_page",
                {"title": "T", "ingredients": [{"display_text": "no name"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_invalid_environment(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "instacart.create_recipe_page",
                {"title": "T", "ingredients": ["x"]},
                {"api_key": "k", "environment": "staging"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_api_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "instacart.create_recipe_page",
                {"title": "T", "ingredients": ["x"]},
                {},
            )
        assert exc.value.code == BAD_REQUEST

    def test_upstream_missing_link(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "instacart.create_recipe_page",
                {"title": "T", "ingredients": ["x"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_content_creator_credit_info(self):
        session = fake_session(
            [FakeResponse(200, json_body={"products_link_url": "https://x.test"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "instacart.create_recipe_page",
            {
                "title": "T",
                "ingredients": ["x"],
                "content_creator_credit_info": "Recipe by Chef Ana",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["content_creator_credit_info"] == "Recipe by Chef Ana"

    def test_retailer_key_appended_to_link(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "products_link_url": "https://www.instacart.com/store/recipes/396179"
                        "?aff_id=4204&retailer_key=old"
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "instacart.create_recipe_page",
            {
                "title": "T",
                "ingredients": ["x"],
                "retailer_key": "sprouts",
                "postal_code": "94103",
                "country_code": "US",
            },
            _credentials(),
        )
        assert result == {
            "products_link_url": "https://www.instacart.com/store/recipes/396179"
            "?aff_id=4204&retailer_key=sprouts"
        }
        body = session.request.call_args.kwargs["json"]
        assert "retailer_key" not in body
        assert "postal_code" not in body
        assert "country_code" not in body

    def test_retailer_key_on_url_without_query(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"products_link_url": "https://www.instacart.com/r/1"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "instacart.create_recipe_page",
            {"title": "T", "ingredients": ["x"], "retailer_key": "a&b=c"},
            _credentials(),
        )
        assert result["products_link_url"] == (
            "https://www.instacart.com/r/1?retailer_key=a%26b%3Dc"
        )

    def test_retailer_key_keeps_blank_query_params(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "products_link_url": "https://www.instacart.com/r/1"
                        "?aff_id=4204&offer_id=&affiliate_platform=idp"
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "instacart.create_recipe_page",
            {"title": "T", "ingredients": ["x"], "retailer_key": "sprouts"},
            _credentials(),
        )
        assert result["products_link_url"] == (
            "https://www.instacart.com/r/1"
            "?aff_id=4204&offer_id=&affiliate_platform=idp&retailer_key=sprouts"
        )

    def test_401_maps_to_invalid_token(self):
        session = fake_session([FakeResponse(401, text="bad key")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "instacart.create_recipe_page",
                {"title": "T", "ingredients": ["x"]},
                _credentials(),
            )
        assert exc.value.code == INVALID_TOKEN


# ---- create_products_link_page ---------------------------------------------


class TestCreateProductsLinkPage:
    def test_minimal_payload(self):
        session = fake_session(
            [FakeResponse(200, json_body={"products_link_url": "https://x.test"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "instacart.create_products_link_page",
            {
                "title": "Weekly Groceries",
                "line_items": ["milk", "eggs"],
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/idp/v1/products/products_link")
        body = call.kwargs["json"]
        assert body["line_items"] == [{"name": "milk"}, {"name": "eggs"}]

    def test_rich_line_items(self):
        session = fake_session(
            [FakeResponse(200, json_body={"products_link_url": "https://x.test"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "instacart.create_products_link_page",
            {
                "title": "Pancakes",
                "line_items": [
                    {
                        "name": "all-purpose flour",
                        "quantity": 2,
                        "unit": "cup",
                        "filters": {"health_filters": ["GLUTEN_FREE"]},
                    },
                    {
                        "name": "milk",
                        "line_item_measurements": [
                            {"quantity": 1, "unit": "cup"},
                            {"quantity": 8, "unit": "oz"},
                        ],
                    },
                ],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["line_items"][0]["quantity"] == 2
        assert body["line_items"][0]["filters"] == {"health_filters": ["GLUTEN_FREE"]}
        assert body["line_items"][1]["line_item_measurements"] == [
            {"quantity": 1, "unit": "cup"},
            {"quantity": 8, "unit": "oz"},
        ]

    def test_empty_line_items(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "instacart.create_products_link_page",
                {"title": "T", "line_items": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_measurement_without_unit(self):
        session = fake_session(
            [FakeResponse(200, json_body={"products_link_url": "https://x.test"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "instacart.create_products_link_page",
            {
                "title": "T",
                "line_items": [
                    {"name": "milk", "line_item_measurements": [{"quantity": 1}]}
                ],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["line_items"][0]["line_item_measurements"] == [{"quantity": 1}]

    def test_link_type_and_linkback(self):
        session = fake_session(
            [FakeResponse(200, json_body={"products_link_url": "https://x.test"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "instacart.create_products_link_page",
            {
                "title": "T",
                "line_items": [{"name": "milk", "product_ids": ["42"]}],
                "link_type": "recipe",
                "partner_linkback_url": "https://mealplanner.test/list/7",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["link_type"] == "recipe"
        assert body["line_items"][0]["product_ids"] == [42]
        assert body["landing_page_configuration"] == {
            "partner_linkback_url": "https://mealplanner.test/list/7"
        }
        assert "partner_linkback_url" not in body

    def test_line_item_upcs_and_product_ids_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "instacart.create_products_link_page",
                {
                    "title": "T",
                    "line_items": [
                        {"name": "milk", "upcs": ["012345678905"], "product_ids": [1]}
                    ],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- list_retailers ---------------------------------------------------------


class TestListRetailers:
    def test_returns_normalized_retailers(self):
        body = load_fixture(__file__, "list_retailers.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "instacart.list_retailers",
            {"postal_code": "30303"},
            _credentials(),
        )
        assert len(result["retailers"]) == 2
        assert result["retailers"][0] == {
            "retailer_id": "publix",
            "name": "Publix",
            "logo_url": "https://www.instacart.com/assets/retailers/publix.png",
            "distance": 1.4,
            "address": {
                "address_line_1": "200 Main St",
                "city": "Atlanta",
                "state": "GA",
                "postal_code": "30303",
                "country": "US",
            },
        }

    def test_query_params(self):
        session = fake_session([FakeResponse(200, json_body={"retailers": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "instacart.list_retailers",
            {"postal_code": "M5V 2T6", "country_code": "ca"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params == {"postal_code": "M5V 2T6", "country_code": "CA"}

    def test_default_country(self):
        session = fake_session([FakeResponse(200, json_body={"retailers": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "instacart.list_retailers",
            {"postal_code": "30303"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"]["country_code"] == "US"

    def test_missing_postal_code(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("instacart.list_retailers", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- capability declarations ----------------------------------------------


class TestVerify:
    def test_verify_lists_retailers_once(self):
        session = fake_session([FakeResponse(200, json_body={"retailers": []})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "instacart.list_retailers"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args == ("GET", f"{PROD_HOST}/idp/v1/retailers")
        assert call.kwargs["params"] == {"postal_code": "94103", "country_code": "US"}

    def test_verify_401_has_no_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"error": "unauthorized"})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_read_only(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "instacart.list_retailers"
        )
        assert not cap.get("destructive")


class TestCapabilities:
    def test_retailer_key_binding_matches_list_retailers(self):
        from capabilities import CAPABILITIES

        caps = {c["capability_id"]: c for c in CAPABILITIES}
        props = caps["instacart.create_recipe_page"]["parameter_schema"]["properties"]
        binding = props["retailer_key"]
        assert binding["x-enum-from"] == "instacart.list_retailers"
        params = {
            v.removeprefix("$param:")
            for v in binding["x-enum-from-args"].values()
            if isinstance(v, str) and v.startswith("$param:")
        }
        assert params <= set(binding["x-enum-depends-on"])
        assert params <= set(props)

        body = load_fixture(__file__, "list_retailers.json")
        adapter = _adapter_with(fake_session([FakeResponse(200, json_body=body)]))
        result = adapter.execute(
            binding["x-enum-from"],
            {"postal_code": "30303", "country_code": "US"},
            _credentials(),
        )
        list_prefix = "$.retailers[*]."
        value_key = binding["x-enum-value-path"].removeprefix(list_prefix)
        label_key = binding["x-enum-label-path"].removeprefix(list_prefix)
        assert result["retailers"]
        for retailer in result["retailers"]:
            assert retailer[value_key]
            assert retailer[label_key]

    def test_every_capability_in_a_scope_option(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            listed = {
                cid for opt in cap["scope_options"] for cid in opt["capabilities"]
            }
            assert cap["capability_id"] in listed


# ---- dispatch ---------------------------------------------------------------


class TestDispatch:
    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("instacart.place_order", {}, _credentials())
        assert exc.value.code == BAD_REQUEST
