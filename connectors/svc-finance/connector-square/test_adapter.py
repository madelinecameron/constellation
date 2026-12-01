"""Tests for the Square adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
)
from constellation_connector.servicer import _validate_enum_from_references
from constellation_connector.testing import FakeResponse, fake_session

from capabilities import _SCOPE_OPTIONS, CAPABILITIES
from adapter import (
    DEFAULT_API_VERSION,
    PRODUCTION_BASE,
    SANDBOX_BASE,
    SquareAdapter,
    _validate_money,
)


def _adapter_with(session, base: str = PRODUCTION_BASE) -> SquareAdapter:
    adapter = SquareAdapter()
    bound = session
    adapter._http_factory = lambda base, session=None: HTTPClient(
        base_url=base, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "EAAA-test-token"}


# ---- verify -----------------------------------------------------------------


class TestVerify:
    def test_verify_issues_one_list_locations_request(self):
        session = fake_session([FakeResponse(200, json_body={"locations": []})])
        adapter = _adapter_with(session)

        result = adapter.verify(_credentials())

        assert result["verified"] is True
        assert result["verified_capability_id"] == "square.list_locations"
        assert session.request.call_count == 1
        method, url = session.request.call_args.args
        assert method == "GET"
        assert url == f"{PRODUCTION_BASE}/v2/locations"

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)

        result = adapter.verify(_credentials())

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_not_destructive(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "square.list_locations"
        )
        assert not cap.get("destructive", False)


# ---- headers + auth ---------------------------------------------------------


class TestAuthAndHeaders:
    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("square.list_locations", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_default_square_version_header(self):
        session = fake_session([FakeResponse(200, json_body={"locations": []})])
        adapter = _adapter_with(session)
        adapter.execute("square.list_locations", {}, _credentials())
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer EAAA-test-token"
        assert headers["Square-Version"] == DEFAULT_API_VERSION

    def test_per_call_api_version_override(self):
        session = fake_session([FakeResponse(200, json_body={"locations": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "square.list_locations",
            {"api_version": "2024-08-21"},
            _credentials(),
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Square-Version"] == "2024-08-21"

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("square.does_not_exist", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- locations --------------------------------------------------------------


class TestLocations:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "locations": [{"id": "L1", "name": "Main"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("square.list_locations", {}, _credentials())
        assert result["locations"][0]["id"] == "L1"


# ---- payments ---------------------------------------------------------------


class TestPayments:
    def test_list_with_filters(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "payments": [{"id": "pmt_1"}],
                        "cursor": "next-page",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "square.list_payments",
            {
                "location_id": "L1",
                "begin_time": "2024-01-01T00:00:00Z",
                "sort_order": "DESC",
                "limit": 25,
            },
            _credentials(),
        )
        assert result["payments"][0]["id"] == "pmt_1"
        assert result["cursor"] == "next-page"
        params = session.request.call_args.kwargs["params"]
        assert params["location_id"] == "L1"
        assert params["limit"] == "25"
        assert params["sort_order"] == "DESC"

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"payment": {"id": "pmt_1"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "square.get_payment", {"payment_id": "pmt_1"}, _credentials()
        )
        assert result["payment"]["id"] == "pmt_1"

    def test_get_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("square.get_payment", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- refunds ----------------------------------------------------------------


class TestRefunds:
    def test_refund_generates_idempotency_key(self):
        session = fake_session(
            [FakeResponse(200, json_body={"refund": {"id": "rf_1"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "square.refund_payment",
            {
                "payment_id": "pmt_1",
                "amount_money": {"amount": 500, "currency": "USD"},
                "reason": "customer request",
            },
            _credentials(),
        )
        assert result["refund"]["id"] == "rf_1"
        body = session.request.call_args.kwargs["json"]
        assert body["payment_id"] == "pmt_1"
        assert body["amount_money"] == {"amount": 500, "currency": "USD"}
        assert body["reason"] == "customer request"
        assert isinstance(body["idempotency_key"], str)
        assert len(body["idempotency_key"]) > 0

    def test_refund_passes_through_idempotency_key(self):
        session = fake_session(
            [FakeResponse(200, json_body={"refund": {"id": "rf_2"}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "square.refund_payment",
            {
                "payment_id": "pmt_1",
                "amount_money": {"amount": 100, "currency": "USD"},
                "idempotency_key": "caller-key-1",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["idempotency_key"] == "caller-key-1"

    def test_refund_rejects_negative_amount(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "square.refund_payment",
                {
                    "payment_id": "pmt_1",
                    "amount_money": {"amount": -1, "currency": "USD"},
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_refund_rejects_bad_currency(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "square.refund_payment",
                {
                    "payment_id": "pmt_1",
                    "amount_money": {"amount": 100, "currency": "DOLLARS"},
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_refund_rejects_oversized_idempotency_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "square.refund_payment",
                {
                    "payment_id": "pmt_1",
                    "amount_money": {"amount": 100, "currency": "USD"},
                    "idempotency_key": "x" * 46,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- orders -----------------------------------------------------------------


class TestOrders:
    def test_list_requires_location(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("square.list_orders", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list_single_location_shortcut(self):
        session = fake_session(
            [FakeResponse(200, json_body={"orders": [{"id": "ord_1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "square.list_orders", {"location_id": "L1"}, _credentials()
        )
        assert result["orders"][0]["id"] == "ord_1"
        body = session.request.call_args.kwargs["json"]
        assert body["location_ids"] == ["L1"]

    def test_list_multi_location(self):
        session = fake_session([FakeResponse(200, json_body={"orders": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "square.list_orders",
            {"location_ids": ["L1", "L2"], "limit": 50},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["location_ids"] == ["L1", "L2"]
        assert body["limit"] == 50

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"order": {"id": "ord_1"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "square.get_order", {"order_id": "ord_1"}, _credentials()
        )
        assert result["order"]["id"] == "ord_1"


# ---- customers --------------------------------------------------------------


class TestCustomers:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "customers": [{"id": "cus_1"}],
                        "cursor": "abc",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("square.list_customers", {"limit": 20}, _credentials())
        assert result["customers"][0]["id"] == "cus_1"
        assert result["cursor"] == "abc"
        assert session.request.call_args.kwargs["params"]["limit"] == "20"

    def test_create_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("square.create_customer", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create(self):
        session = fake_session(
            [FakeResponse(200, json_body={"customer": {"id": "cus_1"}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "square.create_customer",
            {"given_name": "Alice", "email_address": "a@b.com"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["given_name"] == "Alice"
        assert body["email_address"] == "a@b.com"
        assert isinstance(body["idempotency_key"], str)


# ---- catalog ----------------------------------------------------------------


class TestCatalog:
    def test_search(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [{"id": "item_1"}],
                        "cursor": "c1",
                        "matched_variation_ids": ["var_1"],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "square.search_catalog_items",
            {"text_filter": "coffee", "limit": 10},
            _credentials(),
        )
        assert result["items"][0]["id"] == "item_1"
        body = session.request.call_args.kwargs["json"]
        assert body["text_filter"] == "coffee"
        assert body["limit"] == 10


# ---- invoices ---------------------------------------------------------------


class TestInvoices:
    def test_list_requires_location(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("square.list_invoices", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"invoices": [{"id": "inv_1"}], "cursor": "n"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "square.list_invoices", {"location_id": "L1"}, _credentials()
        )
        assert result["invoices"][0]["id"] == "inv_1"
        assert session.request.call_args.kwargs["params"]["location_id"] == "L1"


# ---- env routing ------------------------------------------------------------


class TestEnvironment:
    @staticmethod
    def _adapter_capturing(captured: list[str], session_):
        adapter = SquareAdapter()

        def _factory(base, session=None):
            captured.append(base)
            return HTTPClient(
                base_url=base, session=session_, backoff_base=0, backoff_max=0
            )

        adapter._http_factory = _factory
        return adapter

    def test_sandbox_routes_to_sandbox_base(self):
        captured: list[str] = []
        session_ = fake_session([FakeResponse(200, json_body={"locations": []})])
        adapter = self._adapter_capturing(captured, session_)
        adapter.execute(
            "square.list_locations", {"environment": "sandbox"}, _credentials()
        )
        assert captured == [SANDBOX_BASE]

    def test_default_routes_to_production(self):
        captured: list[str] = []
        session_ = fake_session([FakeResponse(200, json_body={"locations": []})])
        adapter = self._adapter_capturing(captured, session_)
        adapter.execute("square.list_locations", {}, _credentials())
        assert captured == [PRODUCTION_BASE]


# ---- money validation -------------------------------------------------------


class TestMoneyValidation:
    def test_valid(self):
        _validate_money({"amount": 1, "currency": "USD"})

    def test_rejects_non_dict(self):
        with pytest.raises(ExecutionError):
            _validate_money("100 USD")  # type: ignore[arg-type]

    def test_rejects_zero(self):
        with pytest.raises(ExecutionError):
            _validate_money({"amount": 0, "currency": "USD"})

    def test_rejects_bool_amount(self):
        with pytest.raises(ExecutionError):
            _validate_money({"amount": True, "currency": "USD"})

    def test_rejects_short_currency(self):
        with pytest.raises(ExecutionError):
            _validate_money({"amount": 100, "currency": "US"})


# ---- capability declarations ------------------------------------------------


def _walk_descriptions(node):
    if isinstance(node, dict):
        if isinstance(node.get("description"), str):
            yield node["description"]
        for value in node.values():
            yield from _walk_descriptions(value)
    elif isinstance(node, list):
        for item in node:
            yield from _walk_descriptions(item)


def _capability(capability_id: str) -> dict:
    return next(c for c in CAPABILITIES if c["capability_id"] == capability_id)


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler(self):
        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in exc.message

    def test_every_capability_is_in_a_scope_option(self):
        listed = {c for option in _SCOPE_OPTIONS for c in option["capabilities"]}
        for cap in CAPABILITIES:
            assert cap["capability_id"] in listed, cap["capability_id"]

    def test_ids_are_unique(self):
        ids = [cap["capability_id"] for cap in CAPABILITIES]
        assert len(ids) == len(set(ids))

    def test_enum_from_targets_exist(self):
        _validate_enum_from_references(CAPABILITIES)

    def test_enum_sources_with_required_params_get_args(self):
        by_id = {cap["capability_id"]: cap for cap in CAPABILITIES}

        def bindings(node):
            if isinstance(node, dict):
                if "x-enum-from" in node:
                    yield node
                for value in node.values():
                    yield from bindings(value)
            elif isinstance(node, list):
                for item in node:
                    yield from bindings(item)

        for cap in CAPABILITIES:
            for prop in bindings(cap["parameter_schema"]):
                source = by_id[prop["x-enum-from"]]["parameter_schema"]
                required = set(source.get("required", []))
                args = prop.get("x-enum-from-args", {})
                assert required <= set(args), (cap["capability_id"], prop)
                for value in args.values():
                    if value.startswith("$param:"):
                        field = value.removeprefix("$param:")
                        assert field in prop["x-enum-depends-on"]

    def test_parameter_descriptions_are_short_ui_copy(self):
        for cap in CAPABILITIES:
            for text in _walk_descriptions(cap["parameter_schema"]):
                assert len(text) <= 100, (cap["capability_id"], text)
                assert "—" not in text and "–" not in text

    @pytest.mark.parametrize(
        "capability_id,scopes",
        [
            ("square.calculate_order", set()),
            ("square.delete_invoice_attachment", {"INVOICES_WRITE"}),
            (
                "square.update_payment_link",
                {"ORDERS_READ", "ORDERS_WRITE", "PAYMENTS_WRITE"},
            ),
            (
                "square.get_merchant_checkout_settings",
                {"MERCHANT_PROFILE_READ", "PAYMENT_METHODS_READ"},
            ),
            (
                "square.update_merchant_checkout_settings",
                {
                    "MERCHANT_PROFILE_READ",
                    "MERCHANT_PROFILE_WRITE",
                    "PAYMENT_METHODS_READ",
                },
            ),
            (
                "square.update_location_checkout_settings",
                {"MERCHANT_PROFILE_READ", "MERCHANT_PROFILE_WRITE"},
            ),
            *[
                (
                    f"square.{name}",
                    {
                        "CUSTOMERS_READ",
                        "PAYMENTS_WRITE",
                        "SUBSCRIPTIONS_WRITE",
                        "ITEMS_READ",
                        "ORDERS_WRITE",
                        "INVOICES_WRITE",
                    },
                )
                for name in (
                    "create_subscription",
                    "update_subscription",
                    "pause_subscription",
                    "resume_subscription",
                    "swap_subscription_plan",
                )
            ],
            *[
                (
                    f"square.{name}",
                    {"ITEMS_READ", "SUBSCRIPTIONS_READ", "SUBSCRIPTIONS_WRITE"},
                )
                for name in (
                    "change_subscription_billing_anchor",
                    "bulk_swap_subscription_plan",
                )
            ],
        ],
    )
    def test_required_scopes_match_square(self, capability_id, scopes):
        assert set(_capability(capability_id)["required_scopes"]) == scopes

    @pytest.mark.parametrize(
        "capability_id,field,value",
        [
            ("square.list_disputes", "states", "EVIDENCE_REQUIRED"),
            ("square.create_dispute_evidence_text", "evidence_type", "RECEIPT"),
            ("square.search_catalog_objects", "object_types", "SUBSCRIPTION_PLAN"),
            ("square.batch_retrieve_inventory_counts", "states", "IN_STOCK"),
            ("square.batch_retrieve_inventory_changes", "states", "WASTE"),
            ("square.list_channels", "reference_type", "ONLINE_SITE"),
            ("square.get_inventory_adjustment_reason", "reason_type", "DAMAGED"),
            ("square.search_catalog_items", "stock_levels", "LOW"),
            ("square.search_catalog_items", "product_types", "APPOINTMENTS_SERVICE"),
            ("square.search_catalog_items", "archived_state", "ARCHIVED_STATE_ALL"),
        ],
    )
    def test_closed_filters_declare_square_enums(self, capability_id, field, value):
        prop = _capability(capability_id)["parameter_schema"]["properties"][field]
        enum = prop["items"]["enum"] if prop["type"] == "array" else prop["enum"]
        assert value in enum

    def test_inventory_change_types_match_square(self):
        schema = _capability("square.batch_retrieve_inventory_changes")
        types = schema["parameter_schema"]["properties"]["types"]
        assert types["items"]["enum"] == ["PHYSICAL_COUNT", "ADJUSTMENT"]

    def test_scoped_capabilities_list_their_scope_option(self):
        by_scope = {option["scope"]: option for option in _SCOPE_OPTIONS}
        for cap in CAPABILITIES:
            for scope in cap["required_scopes"][:1]:
                assert cap["capability_id"] in by_scope[scope]["capabilities"]


# ---- path safety ------------------------------------------------------------


class TestPathSegments:
    @pytest.mark.parametrize("bad", ["../v2/payments", "a/b", "x?y=1", "..", "a#b"])
    def test_rejects_traversal(self, bad):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("square.get_location", {"location_id": bad}, _credentials())
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,param",
        [("square.get_payment", "payment_id"), ("square.get_order", "order_id")],
    )
    def test_original_reads_escape_ids(self, capability, param):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, {param: "../refunds"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_rejects_non_string(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "square.get_location", {"location_id": {"a": 1}}, _credentials()
            )


def _call(session):
    kwargs = session.request.call_args.kwargs
    args = session.request.call_args.args
    return args[0], args[1], kwargs


# ---- locations / merchants / oauth -----------------------------------------


class TestLocationsAndMerchants:
    def test_get_location(self):
        session = fake_session(
            [FakeResponse(200, json_body={"location": {"id": "L1"}})]
        )
        result = _adapter_with(session).execute(
            "square.get_location", {"location_id": "L1"}, _credentials()
        )
        method, url, _ = _call(session)
        assert method == "GET"
        assert url == f"{PRODUCTION_BASE}/v2/locations/L1"
        assert result == {"location": {"id": "L1"}}

    def test_create_location(self):
        session = fake_session(
            [FakeResponse(200, json_body={"location": {"id": "L2"}})]
        )
        result = _adapter_with(session).execute(
            "square.create_location",
            {"location": {"name": "Pop-up"}},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{PRODUCTION_BASE}/v2/locations")
        assert kwargs["json"] == {"location": {"name": "Pop-up"}}
        assert result["location"]["id"] == "L2"

    def test_create_location_requires_object(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("square.create_location", {"location": "x"}, _credentials())

    def test_update_location(self):
        session = fake_session(
            [FakeResponse(200, json_body={"location": {"id": "L1"}})]
        )
        _adapter_with(session).execute(
            "square.update_location",
            {"location_id": "L1", "location": {"name": "New"}},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{PRODUCTION_BASE}/v2/locations/L1")
        assert kwargs["json"] == {"location": {"name": "New"}}

    def test_list_merchants(self):
        session = fake_session(
            [FakeResponse(200, json_body={"merchant": [{"id": "M1"}], "cursor": 2})]
        )
        result = _adapter_with(session).execute(
            "square.list_merchants", {"cursor": 1}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{PRODUCTION_BASE}/v2/merchants")
        assert kwargs["params"] == {"cursor": "1"}
        assert result == {"merchant": [{"id": "M1"}], "cursor": 2}

    def test_get_merchant_me(self):
        session = fake_session(
            [FakeResponse(200, json_body={"merchant": {"id": "M1"}})]
        )
        result = _adapter_with(session).execute(
            "square.get_merchant", {"merchant_id": "me"}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/merchants/me"
        assert result["merchant"]["id"] == "M1"

    def test_token_status(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "scopes": ["PAYMENTS_READ"],
                        "expires_at": "2026-12-01T00:00:00Z",
                        "client_id": "sq0idp-x",
                        "merchant_id": "M1",
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "square.get_token_status", {}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{PRODUCTION_BASE}/oauth2/token/status")
        assert kwargs["headers"]["Authorization"] == "Bearer EAAA-test-token"
        assert result["scopes"] == ["PAYMENTS_READ"]
        assert result["merchant_id"] == "M1"


# ---- payment writes / refunds / cards --------------------------------------


class TestPaymentWrites:
    def test_create_payment(self):
        session = fake_session([FakeResponse(200, json_body={"payment": {"id": "p1"}})])
        result = _adapter_with(session).execute(
            "square.create_payment",
            {
                "source_id": "ccof:abc",
                "amount_money": {"amount": 1000, "currency": "USD"},
                "tip_money": {"amount": 100, "currency": "USD"},
                "autocomplete": False,
                "location_id": "L1",
                "unknown_field": "dropped",
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{PRODUCTION_BASE}/v2/payments")
        body = kwargs["json"]
        assert body["source_id"] == "ccof:abc"
        assert body["amount_money"] == {"amount": 1000, "currency": "USD"}
        assert body["autocomplete"] is False
        assert body["location_id"] == "L1"
        assert "unknown_field" not in body
        assert body["idempotency_key"]
        assert result["payment"]["id"] == "p1"

    def test_create_payment_rejects_bad_tip(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "square.create_payment",
                {
                    "source_id": "cnon:x",
                    "amount_money": {"amount": 1, "currency": "USD"},
                    "tip_money": {"amount": -5, "currency": "USD"},
                },
                _credentials(),
            )
        assert "tip_money" in exc.value.message

    def test_update_payment(self):
        session = fake_session([FakeResponse(200, json_body={"payment": {"id": "p1"}})])
        _adapter_with(session).execute(
            "square.update_payment",
            {
                "payment_id": "p1",
                "payment": {"tip_money": {"amount": 5, "currency": "USD"}},
                "idempotency_key": "k1",
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{PRODUCTION_BASE}/v2/payments/p1")
        assert kwargs["json"]["idempotency_key"] == "k1"
        assert kwargs["json"]["payment"]["tip_money"]["amount"] == 5

    def test_cancel_payment(self):
        session = fake_session(
            [FakeResponse(200, json_body={"payment": {"status": "CANCELED"}})]
        )
        result = _adapter_with(session).execute(
            "square.cancel_payment", {"payment_id": "p1"}, _credentials()
        )
        method, url, _ = _call(session)
        assert (method, url) == ("POST", f"{PRODUCTION_BASE}/v2/payments/p1/cancel")
        assert result["payment"]["status"] == "CANCELED"

    def test_complete_payment(self):
        session = fake_session([FakeResponse(200, json_body={"payment": {"id": "p1"}})])
        _adapter_with(session).execute(
            "square.complete_payment",
            {"payment_id": "p1", "version_token": "v1"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/payments/p1/complete"
        assert kwargs["json"] == {"version_token": "v1"}

    def test_cancel_by_idempotency_key(self):
        session = fake_session([FakeResponse(200, json_body={})])
        result = _adapter_with(session).execute(
            "square.cancel_payment_by_idempotency_key",
            {"idempotency_key": "orig-key"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{PRODUCTION_BASE}/v2/payments/cancel")
        assert kwargs["json"] == {"idempotency_key": "orig-key"}
        assert result["canceled"] is True

    def test_cancel_by_idempotency_key_requires_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "square.cancel_payment_by_idempotency_key", {}, _credentials()
            )


class TestRefundReads:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"refunds": [{"id": "r1"}], "cursor": "c"})]
        )
        result = _adapter_with(session).execute(
            "square.list_refunds",
            {"status": "COMPLETED", "location_id": "L1", "limit": 500},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{PRODUCTION_BASE}/v2/refunds")
        assert kwargs["params"] == {
            "status": "COMPLETED",
            "location_id": "L1",
            "limit": "100",
        }
        assert result == {"refunds": [{"id": "r1"}], "cursor": "c"}

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"refund": {"id": "r1"}})])
        result = _adapter_with(session).execute(
            "square.get_refund", {"refund_id": "r1"}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/refunds/r1"
        assert result["refund"]["id"] == "r1"


class TestCards:
    def test_list(self):
        session = fake_session([FakeResponse(200, json_body={"cards": [{"id": "c1"}]})])
        result = _adapter_with(session).execute(
            "square.list_cards",
            {"customer_id": "cus_1", "include_disabled": True},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/cards"
        assert kwargs["params"] == {"customer_id": "cus_1", "include_disabled": "true"}
        assert result == {"cards": [{"id": "c1"}], "cursor": None}

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"card": {"id": "c1"}})])
        _adapter_with(session).execute(
            "square.get_card", {"card_id": "ccof:1"}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/cards/ccof%3A1"

    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"card": {"id": "c1"}})])
        _adapter_with(session).execute(
            "square.create_card",
            {"source_id": "cnon:1", "card": {"customer_id": "cus_1"}},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{PRODUCTION_BASE}/v2/cards")
        assert kwargs["json"]["card"] == {"customer_id": "cus_1"}
        assert kwargs["json"]["source_id"] == "cnon:1"
        assert kwargs["json"]["idempotency_key"]

    def test_disable(self):
        session = fake_session(
            [FakeResponse(200, json_body={"card": {"enabled": False}})]
        )
        result = _adapter_with(session).execute(
            "square.disable_card", {"card_id": "c1"}, _credentials()
        )
        method, url, _ = _call(session)
        assert (method, url) == ("POST", f"{PRODUCTION_BASE}/v2/cards/c1/disable")
        assert result["card"]["enabled"] is False


# ---- payouts / bank accounts / disputes / cash drawers ---------------------


class TestPayoutsAndBankAccounts:
    def test_list_payouts(self):
        session = fake_session(
            [FakeResponse(200, json_body={"payouts": [{"id": "po_1"}], "cursor": "n"})]
        )
        result = _adapter_with(session).execute(
            "square.list_payouts",
            {"status": "PAID", "begin_time": "2026-01-01T00:00:00Z", "limit": 10},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{PRODUCTION_BASE}/v2/payouts")
        assert kwargs["params"] == {
            "status": "PAID",
            "begin_time": "2026-01-01T00:00:00Z",
            "limit": "10",
        }
        assert result == {"payouts": [{"id": "po_1"}], "cursor": "n"}

    def test_get_payout(self):
        session = fake_session(
            [FakeResponse(200, json_body={"payout": {"id": "po_1"}})]
        )
        result = _adapter_with(session).execute(
            "square.get_payout", {"payout_id": "po_1"}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/payouts/po_1"
        assert result["payout"]["id"] == "po_1"

    def test_list_payout_entries(self):
        session = fake_session(
            [FakeResponse(200, json_body={"payout_entries": [{"id": "pe_1"}]})]
        )
        result = _adapter_with(session).execute(
            "square.list_payout_entries",
            {"payout_id": "po_1", "sort_order": "ASC"},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/payouts/po_1/payout-entries"
        assert kwargs["params"] == {"sort_order": "ASC"}
        assert result["payout_entries"][0]["id"] == "pe_1"

    def test_list_bank_accounts(self):
        session = fake_session(
            [FakeResponse(200, json_body={"bank_accounts": [{"id": "ba_1"}]})]
        )
        result = _adapter_with(session).execute(
            "square.list_bank_accounts", {"location_id": "L1"}, _credentials()
        )
        _, url, kwargs = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/bank-accounts"
        assert kwargs["params"] == {"location_id": "L1"}
        assert result["bank_accounts"][0]["id"] == "ba_1"

    def test_get_bank_account(self):
        session = fake_session(
            [FakeResponse(200, json_body={"bank_account": {"id": "ba_1"}})]
        )
        _adapter_with(session).execute(
            "square.get_bank_account", {"bank_account_id": "ba_1"}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/bank-accounts/ba_1"

    def test_get_bank_account_by_v1_id(self):
        session = fake_session(
            [FakeResponse(200, json_body={"bank_account": {"id": "ba_1"}})]
        )
        result = _adapter_with(session).execute(
            "square.get_bank_account_by_v1_id",
            {"v1_bank_account_id": "v1abc"},
            _credentials(),
        )
        _, url, _ = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/bank-accounts/by-v1-id/v1abc"
        assert result["bank_account"]["id"] == "ba_1"


class TestDisputes:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"disputes": [{"id": "d1"}]})]
        )
        result = _adapter_with(session).execute(
            "square.list_disputes",
            {"states": ["EVIDENCE_REQUIRED", "PROCESSING"]},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/disputes"
        assert kwargs["params"] == {"states": "EVIDENCE_REQUIRED,PROCESSING"}
        assert result["disputes"][0]["id"] == "d1"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"dispute": {"id": "d1"}})])
        _adapter_with(session).execute(
            "square.get_dispute", {"dispute_id": "d1"}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/disputes/d1"

    def test_accept(self):
        session = fake_session(
            [FakeResponse(200, json_body={"dispute": {"state": "ACCEPTED"}})]
        )
        result = _adapter_with(session).execute(
            "square.accept_dispute", {"dispute_id": "d1"}, _credentials()
        )
        method, url, _ = _call(session)
        assert (method, url) == ("POST", f"{PRODUCTION_BASE}/v2/disputes/d1/accept")
        assert result["dispute"]["state"] == "ACCEPTED"

    def test_list_evidence(self):
        session = fake_session(
            [FakeResponse(200, json_body={"evidence": [{"id": "e1"}]})]
        )
        result = _adapter_with(session).execute(
            "square.list_dispute_evidence", {"dispute_id": "d1"}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/disputes/d1/evidence"
        assert result == {"evidence": [{"id": "e1"}], "cursor": None}

    def test_get_evidence(self):
        session = fake_session(
            [FakeResponse(200, json_body={"evidence": {"id": "e1"}})]
        )
        _adapter_with(session).execute(
            "square.get_dispute_evidence",
            {"dispute_id": "d1", "evidence_id": "e1"},
            _credentials(),
        )
        _, url, _ = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/disputes/d1/evidence/e1"

    def test_create_evidence_text(self):
        session = fake_session(
            [FakeResponse(200, json_body={"evidence": {"id": "e2"}})]
        )
        result = _adapter_with(session).execute(
            "square.create_dispute_evidence_text",
            {
                "dispute_id": "d1",
                "evidence_text": "1Z999",
                "evidence_type": "TRACKING_NUMBER",
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == (
            "POST",
            f"{PRODUCTION_BASE}/v2/disputes/d1/evidence-text",
        )
        assert kwargs["json"]["evidence_text"] == "1Z999"
        assert kwargs["json"]["evidence_type"] == "TRACKING_NUMBER"
        assert kwargs["json"]["idempotency_key"]
        assert result["evidence"]["id"] == "e2"

    def test_delete_evidence(self):
        session = fake_session([FakeResponse(200, json_body={})])
        result = _adapter_with(session).execute(
            "square.delete_dispute_evidence",
            {"dispute_id": "d1", "evidence_id": "e1"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == (
            "DELETE",
            f"{PRODUCTION_BASE}/v2/disputes/d1/evidence/e1",
        )
        assert "json" not in kwargs
        assert result["deleted"] is True

    def test_submit_evidence(self):
        session = fake_session(
            [FakeResponse(200, json_body={"dispute": {"state": "PROCESSING"}})]
        )
        _adapter_with(session).execute(
            "square.submit_dispute_evidence", {"dispute_id": "d1"}, _credentials()
        )
        method, url, _ = _call(session)
        assert (method, url) == (
            "POST",
            f"{PRODUCTION_BASE}/v2/disputes/d1/submit-evidence",
        )


class TestCashDrawers:
    def test_list_requires_location(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("square.list_cash_drawer_shifts", {}, _credentials())

    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"cash_drawer_shifts": [{"id": "s1"}]})]
        )
        result = _adapter_with(session).execute(
            "square.list_cash_drawer_shifts",
            {"location_id": "L1", "limit": 5000},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/cash-drawers/shifts"
        assert kwargs["params"] == {"location_id": "L1", "limit": "1000"}
        assert result["cash_drawer_shifts"][0]["id"] == "s1"

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"cash_drawer_shift": {"id": "s1"}})]
        )
        _adapter_with(session).execute(
            "square.get_cash_drawer_shift",
            {"location_id": "L1", "shift_id": "s1"},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/cash-drawers/shifts/s1"
        assert kwargs["params"] == {"location_id": "L1"}

    def test_events(self):
        session = fake_session(
            [FakeResponse(200, json_body={"cash_drawer_shift_events": [{"id": "ev"}]})]
        )
        result = _adapter_with(session).execute(
            "square.list_cash_drawer_shift_events",
            {"location_id": "L1", "shift_id": "s1"},
            _credentials(),
        )
        _, url, _ = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/cash-drawers/shifts/s1/events"
        assert result["cash_drawer_shift_events"][0]["id"] == "ev"


# ---- orders / checkout -----------------------------------------------------


class TestOrderWrites:
    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"order": {"id": "o1"}})])
        result = _adapter_with(session).execute(
            "square.create_order",
            {"order": {"location_id": "L1", "line_items": []}},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{PRODUCTION_BASE}/v2/orders")
        assert kwargs["json"]["order"]["location_id"] == "L1"
        assert kwargs["json"]["idempotency_key"]
        assert result["order"]["id"] == "o1"

    def test_batch_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"orders": [{"id": "o1"}]})]
        )
        result = _adapter_with(session).execute(
            "square.batch_get_orders",
            {"order_ids": ["o1", "o2"], "location_id": "L1"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{PRODUCTION_BASE}/v2/orders/batch-retrieve")
        assert kwargs["json"] == {"order_ids": ["o1", "o2"], "location_id": "L1"}
        assert result == {"orders": [{"id": "o1"}]}

    def test_batch_get_requires_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "square.batch_get_orders", {"order_ids": []}, _credentials()
            )

    def test_calculate(self):
        session = fake_session(
            [FakeResponse(200, json_body={"order": {"total_money": {"amount": 5}}})]
        )
        result = _adapter_with(session).execute(
            "square.calculate_order",
            {"order": {"location_id": "L1"}},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/orders/calculate"
        assert kwargs["json"] == {"order": {"location_id": "L1"}}
        assert result["order"]["total_money"]["amount"] == 5

    def test_clone(self):
        session = fake_session([FakeResponse(200, json_body={"order": {"id": "o2"}})])
        _adapter_with(session).execute(
            "square.clone_order", {"order_id": "o1", "version": 3}, _credentials()
        )
        _, url, kwargs = _call(session)
        assert url == f"{PRODUCTION_BASE}/v2/orders/clone"
        assert kwargs["json"]["order_id"] == "o1"
        assert kwargs["json"]["version"] == 3

    def test_update(self):
        session = fake_session([FakeResponse(200, json_body={"order": {"id": "o1"}})])
        _adapter_with(session).execute(
            "square.update_order",
            {
                "order_id": "o1",
                "order": {"version": 2, "note": "x"},
                "fields_to_clear": ["discounts"],
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{PRODUCTION_BASE}/v2/orders/o1")
        assert kwargs["json"]["fields_to_clear"] == ["discounts"]

    def test_pay(self):
        session = fake_session(
            [FakeResponse(200, json_body={"order": {"state": "COMPLETED"}})]
        )
        result = _adapter_with(session).execute(
            "square.pay_order",
            {"order_id": "o1", "order_version": 4, "payment_ids": ["p1"]},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{PRODUCTION_BASE}/v2/orders/o1/pay")
        assert kwargs["json"]["payment_ids"] == ["p1"]
        assert kwargs["json"]["order_version"] == 4
        assert kwargs["json"]["idempotency_key"]
        assert result["order"]["state"] == "COMPLETED"


class TestCheckout:
    BASE = f"{PRODUCTION_BASE}/v2/online-checkout"

    def test_list_links(self):
        session = fake_session(
            [FakeResponse(200, json_body={"payment_links": [{"id": "pl1"}]})]
        )
        result = _adapter_with(session).execute(
            "square.list_payment_links", {"limit": 10}, _credentials()
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/payment-links"
        assert kwargs["params"] == {"limit": "10"}
        assert result["payment_links"][0]["id"] == "pl1"

    def test_get_link(self):
        session = fake_session(
            [FakeResponse(200, json_body={"payment_link": {"id": "pl1"}})]
        )
        _adapter_with(session).execute(
            "square.get_payment_link", {"payment_link_id": "pl1"}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{self.BASE}/payment-links/pl1"

    def test_create_link_requires_order_or_quick_pay(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("square.create_payment_link", {}, _credentials())

    def test_create_link(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "payment_link": {"id": "pl1", "url": "https://square.link/u/x"},
                        "related_resources": {"orders": [{"id": "o1"}]},
                    },
                )
            ]
        )
        quick_pay = {
            "name": "Tee",
            "price_money": {"amount": 2000, "currency": "USD"},
            "location_id": "L1",
        }
        result = _adapter_with(session).execute(
            "square.create_payment_link",
            {"quick_pay": quick_pay, "payment_note": "n"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/payment-links")
        assert kwargs["json"]["quick_pay"] == quick_pay
        assert kwargs["json"]["payment_note"] == "n"
        assert kwargs["json"]["idempotency_key"]
        assert result["related_resources"]["orders"][0]["id"] == "o1"

    def test_update_link(self):
        session = fake_session(
            [FakeResponse(200, json_body={"payment_link": {"id": "pl1"}})]
        )
        _adapter_with(session).execute(
            "square.update_payment_link",
            {"payment_link_id": "pl1", "payment_link": {"version": 1}},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{self.BASE}/payment-links/pl1")
        assert kwargs["json"] == {"payment_link": {"version": 1}}

    def test_delete_link(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "pl1", "cancelled_order_id": "o1"})]
        )
        result = _adapter_with(session).execute(
            "square.delete_payment_link", {"payment_link_id": "pl1"}, _credentials()
        )
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{self.BASE}/payment-links/pl1")
        assert result == {"id": "pl1", "cancelled_order_id": "o1"}

    def test_location_settings(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"location_settings": {"location_id": "L1"}}
                ),
                FakeResponse(
                    200, json_body={"location_settings": {"location_id": "L1"}}
                ),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "square.get_location_checkout_settings",
            {"location_id": "L1"},
            _credentials(),
        )
        _, url, _ = _call(session)
        assert url == f"{self.BASE}/location-settings/L1"
        adapter.execute(
            "square.update_location_checkout_settings",
            {
                "location_id": "L1",
                "location_settings": {"customer_notes_enabled": True},
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "PUT"
        assert kwargs["json"] == {"location_settings": {"customer_notes_enabled": True}}

    def test_merchant_settings(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"merchant_settings": {"a": 1}}),
                FakeResponse(200, json_body={"merchant_settings": {"a": 2}}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "square.get_merchant_checkout_settings", {}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{self.BASE}/merchant-settings"
        assert result == {"merchant_settings": {"a": 1}}
        adapter.execute(
            "square.update_merchant_checkout_settings",
            {"merchant_settings": {"payment_methods": {}}},
            _credentials(),
        )
        method, _, kwargs = _call(session)
        assert method == "PUT"
        assert kwargs["json"] == {"merchant_settings": {"payment_methods": {}}}


# ---- invoices / subscriptions ----------------------------------------------


class TestInvoiceWrites:
    BASE = f"{PRODUCTION_BASE}/v2/invoices"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"invoice": {"id": "i1"}})])
        _adapter_with(session).execute(
            "square.get_invoice", {"invoice_id": "i1"}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{self.BASE}/i1"

    def test_search(self):
        session = fake_session(
            [FakeResponse(200, json_body={"invoices": [{"id": "i1"}], "cursor": "c"})]
        )
        result = _adapter_with(session).execute(
            "square.search_invoices",
            {
                "location_ids": ["L1"],
                "customer_ids": ["cus_1"],
                "sort_order": "DESC",
                "limit": 999,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/search")
        assert kwargs["json"] == {
            "query": {
                "filter": {"location_ids": ["L1"], "customer_ids": ["cus_1"]},
                "sort": {"field": "INVOICE_SORT_DATE", "order": "DESC"},
            },
            "limit": 200,
        }
        assert result == {"invoices": [{"id": "i1"}], "cursor": "c"}

    def test_search_requires_location(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("square.search_invoices", {}, _credentials())

    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"invoice": {"id": "i1"}})])
        _adapter_with(session).execute(
            "square.create_invoice",
            {"invoice": {"order_id": "o1", "location_id": "L1"}},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", self.BASE)
        assert kwargs["json"]["invoice"]["order_id"] == "o1"
        assert kwargs["json"]["idempotency_key"]

    def test_update(self):
        session = fake_session([FakeResponse(200, json_body={"invoice": {"id": "i1"}})])
        _adapter_with(session).execute(
            "square.update_invoice",
            {"invoice_id": "i1", "invoice": {"version": 1, "title": "T"}},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{self.BASE}/i1")
        assert kwargs["json"]["invoice"]["title"] == "T"

    def test_delete(self):
        session = fake_session([FakeResponse(200, json_body={})])
        result = _adapter_with(session).execute(
            "square.delete_invoice", {"invoice_id": "i1", "version": 0}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("DELETE", f"{self.BASE}/i1")
        assert kwargs["params"] == {"version": "0"}
        assert result["deleted"] is True

    def test_cancel(self):
        session = fake_session(
            [FakeResponse(200, json_body={"invoice": {"status": "CANCELED"}})]
        )
        result = _adapter_with(session).execute(
            "square.cancel_invoice", {"invoice_id": "i1", "version": 2}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/i1/cancel")
        assert kwargs["json"] == {"version": 2}
        assert result["invoice"]["status"] == "CANCELED"

    def test_publish(self):
        session = fake_session(
            [FakeResponse(200, json_body={"invoice": {"status": "UNPAID"}})]
        )
        _adapter_with(session).execute(
            "square.publish_invoice", {"invoice_id": "i1", "version": 0}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/i1/publish")
        assert kwargs["json"]["version"] == 0
        assert kwargs["json"]["idempotency_key"]

    def test_publish_requires_version(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "square.publish_invoice", {"invoice_id": "i1"}, _credentials()
            )

    def test_delete_attachment(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "square.delete_invoice_attachment",
            {"invoice_id": "i1", "attachment_id": "a1"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{self.BASE}/i1/attachments/a1")


class TestSubscriptions:
    BASE = f"{PRODUCTION_BASE}/v2/subscriptions"

    def test_search_with_filter_fields(self):
        session = fake_session(
            [FakeResponse(200, json_body={"subscriptions": [{"id": "s1"}]})]
        )
        result = _adapter_with(session).execute(
            "square.list_subscriptions",
            {"customer_ids": ["cus_1"], "include": ["actions"], "limit": 10},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/search")
        assert kwargs["json"] == {
            "include": ["actions"],
            "query": {"filter": {"customer_ids": ["cus_1"]}},
            "limit": 10,
        }
        assert result == {"subscriptions": [{"id": "s1"}], "cursor": None}

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"subscription": {"id": "s1"}})]
        )
        _adapter_with(session).execute(
            "square.get_subscription",
            {"subscription_id": "s1", "include": "actions"},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/s1"
        assert kwargs["params"] == {"include": "actions"}

    def test_create(self):
        session = fake_session(
            [FakeResponse(200, json_body={"subscription": {"id": "s1"}})]
        )
        _adapter_with(session).execute(
            "square.create_subscription",
            {
                "location_id": "L1",
                "customer_id": "cus_1",
                "plan_variation_id": "pv1",
                "card_id": "ccof:1",
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", self.BASE)
        body = kwargs["json"]
        assert body["plan_variation_id"] == "pv1"
        assert body["card_id"] == "ccof:1"
        assert body["idempotency_key"]

    def test_create_rejects_bad_price_override(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "square.create_subscription",
                {
                    "location_id": "L1",
                    "customer_id": "cus_1",
                    "price_override_money": {"amount": 0, "currency": "USD"},
                },
                _credentials(),
            )

    def test_update(self):
        session = fake_session(
            [FakeResponse(200, json_body={"subscription": {"id": "s1"}})]
        )
        _adapter_with(session).execute(
            "square.update_subscription",
            {"subscription_id": "s1", "subscription": {"card_id": "c2"}},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{self.BASE}/s1")
        assert kwargs["json"] == {"subscription": {"card_id": "c2"}}

    @pytest.mark.parametrize(
        "capability,path,params,body",
        [
            ("square.cancel_subscription", "cancel", {}, {}),
            (
                "square.pause_subscription",
                "pause",
                {"pause_cycle_duration": 2},
                {"pause_cycle_duration": 2},
            ),
            (
                "square.resume_subscription",
                "resume",
                {"resume_change_timing": "IMMEDIATE"},
                {"resume_change_timing": "IMMEDIATE"},
            ),
            (
                "square.swap_subscription_plan",
                "swap-plan",
                {"new_plan_variation_id": "pv2"},
                {"new_plan_variation_id": "pv2"},
            ),
            (
                "square.change_subscription_billing_anchor",
                "billing-anchor",
                {"monthly_billing_anchor_date": 15},
                {"monthly_billing_anchor_date": 15},
            ),
        ],
    )
    def test_actions(self, capability, path, params, body):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"subscription": {"id": "s1"}, "actions": [{"id": "a"}]},
                )
            ]
        )
        result = _adapter_with(session).execute(
            capability, {"subscription_id": "s1", **params}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/s1/{path}")
        assert kwargs["json"] == body
        assert result["actions"] == [{"id": "a"}]

    def test_delete_action(self):
        session = fake_session(
            [FakeResponse(200, json_body={"subscription": {"id": "s1"}})]
        )
        _adapter_with(session).execute(
            "square.delete_subscription_action",
            {"subscription_id": "s1", "action_id": "a1"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{self.BASE}/s1/actions/a1")

    def test_events(self):
        session = fake_session(
            [FakeResponse(200, json_body={"subscription_events": [{"id": "e1"}]})]
        )
        result = _adapter_with(session).execute(
            "square.list_subscription_events",
            {"subscription_id": "s1", "limit": 5},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/s1/events"
        assert kwargs["params"] == {"limit": "5"}
        assert result["subscription_events"][0]["id"] == "e1"

    def test_bulk_swap(self):
        session = fake_session(
            [FakeResponse(200, json_body={"affected_subscriptions": 3})]
        )
        result = _adapter_with(session).execute(
            "square.bulk_swap_subscription_plan",
            {
                "location_id": "L1",
                "old_plan_variation_id": "a",
                "new_plan_variation_id": "b",
            },
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/bulk-swap-plan"
        assert kwargs["json"]["old_plan_variation_id"] == "a"
        assert result == {"affected_subscriptions": 3}


# ---- customers / groups / segments -----------------------------------------


class TestCustomerExtras:
    BASE = f"{PRODUCTION_BASE}/v2/customers"

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"customer": {"id": "c1"}})]
        )
        _adapter_with(session).execute(
            "square.get_customer", {"customer_id": "c1"}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{self.BASE}/c1"

    def test_search(self):
        session = fake_session(
            [FakeResponse(200, json_body={"customers": [{"id": "c1"}], "count": 1})]
        )
        query = {"filter": {"email_address": {"exact": "a@b.com"}}}
        result = _adapter_with(session).execute(
            "square.search_customers",
            {"query": query, "count": True, "limit": 10},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/search")
        assert kwargs["json"] == {"query": query, "count": True, "limit": 10}
        assert result == {"customers": [{"id": "c1"}], "cursor": None, "count": 1}

    def test_update(self):
        session = fake_session(
            [FakeResponse(200, json_body={"customer": {"id": "c1"}})]
        )
        _adapter_with(session).execute(
            "square.update_customer",
            {"customer_id": "c1", "note": "vip", "version": 3, "bogus": 1},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{self.BASE}/c1")
        assert kwargs["json"] == {"note": "vip", "version": 3}

    def test_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "square.update_customer",
                {"customer_id": "c1", "version": 1},
                _credentials(),
            )

    def test_delete(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "square.delete_customer",
            {"customer_id": "c1", "version": 2},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("DELETE", f"{self.BASE}/c1")
        assert kwargs["params"] == {"version": "2"}

    @pytest.mark.parametrize(
        "capability,path,params",
        [
            (
                "square.bulk_create_customers",
                "bulk-create",
                {"customers": {"k1": {"given_name": "A"}}},
            ),
            (
                "square.bulk_update_customers",
                "bulk-update",
                {"customers": {"c1": {"note": "x"}}},
            ),
            ("square.bulk_delete_customers", "bulk-delete", {"customer_ids": ["c1"]}),
            ("square.bulk_get_customers", "bulk-retrieve", {"customer_ids": ["c1"]}),
        ],
    )
    def test_bulk(self, capability, path, params):
        session = fake_session(
            [FakeResponse(200, json_body={"responses": {"c1": {"customer": {}}}})]
        )
        result = _adapter_with(session).execute(capability, params, _credentials())
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/{path}")
        assert kwargs["json"] == params
        assert "c1" in result["responses"]

    def test_bulk_create_rejects_empty(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "square.bulk_create_customers", {"customers": {}}, _credentials()
            )

    def test_groups_crud(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"groups": [{"id": "g1"}]}),
                FakeResponse(200, json_body={"group": {"id": "g1"}}),
                FakeResponse(200, json_body={"group": {"id": "g2"}}),
                FakeResponse(200, json_body={"group": {"id": "g2", "name": "B"}}),
                FakeResponse(200, json_body={}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "square.list_customer_groups", {"limit": 99}, _credentials()
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/groups"
        assert kwargs["params"] == {"limit": "50"}
        assert result["groups"][0]["id"] == "g1"

        adapter.execute("square.get_customer_group", {"group_id": "g1"}, _credentials())
        assert _call(session)[1] == f"{self.BASE}/groups/g1"

        adapter.execute("square.create_customer_group", {"name": "VIP"}, _credentials())
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/groups")
        assert kwargs["json"]["group"] == {"name": "VIP"}
        assert kwargs["json"]["idempotency_key"]

        adapter.execute(
            "square.update_customer_group",
            {"group_id": "g2", "name": "B"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{self.BASE}/groups/g2")
        assert kwargs["json"] == {"group": {"name": "B"}}

        result = adapter.execute(
            "square.delete_customer_group", {"group_id": "g2"}, _credentials()
        )
        assert _call(session)[0] == "DELETE"
        assert result["deleted"] is True

    def test_group_membership(self):
        session = fake_session(
            [FakeResponse(200, json_body={}), FakeResponse(200, json_body={})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "square.add_customer_to_group",
            {"customer_id": "c1", "group_id": "g1"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{self.BASE}/c1/groups/g1")
        assert "json" not in kwargs
        assert result["added"] is True
        adapter.execute(
            "square.remove_customer_from_group",
            {"customer_id": "c1", "group_id": "g1"},
            _credentials(),
        )
        assert _call(session)[:2] == ("DELETE", f"{self.BASE}/c1/groups/g1")

    def test_segments(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"segments": [{"id": "s1"}]}),
                FakeResponse(200, json_body={"segment": {"id": "s1"}}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("square.list_customer_segments", {}, _credentials())
        assert _call(session)[1] == f"{self.BASE}/segments"
        assert result["segments"][0]["id"] == "s1"
        result = adapter.execute(
            "square.get_customer_segment", {"segment_id": "s1"}, _credentials()
        )
        assert _call(session)[1] == f"{self.BASE}/segments/s1"
        assert result == {"segment": {"id": "s1"}}


# ---- catalog / inventory ---------------------------------------------------


class TestCatalogExtras:
    BASE = f"{PRODUCTION_BASE}/v2/catalog"

    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"objects": [{"id": "o1"}], "cursor": "c"})]
        )
        result = _adapter_with(session).execute(
            "square.list_catalog", {"types": ["ITEM", "TAX"]}, _credentials()
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/list"
        assert kwargs["params"] == {"types": "ITEM,TAX"}
        assert result == {"objects": [{"id": "o1"}], "cursor": "c"}

    def test_get_object(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "object": {"id": "o1"},
                        "related_objects": [{"id": "r"}],
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "square.get_catalog_object",
            {"object_id": "o1", "include_related_objects": True},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/object/o1"
        assert kwargs["params"] == {"include_related_objects": "true"}
        assert result["related_objects"] == [{"id": "r"}]

    def test_batch_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"objects": [{"id": "o1"}]})]
        )
        _adapter_with(session).execute(
            "square.batch_get_catalog_objects",
            {"object_ids": ["o1"], "catalog_version": 7},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/batch-retrieve")
        assert kwargs["json"] == {"object_ids": ["o1"], "catalog_version": 7}

    def test_search(self):
        session = fake_session(
            [FakeResponse(200, json_body={"objects": [], "latest_time": "t"})]
        )
        result = _adapter_with(session).execute(
            "square.search_catalog_objects",
            {
                "object_types": ["SUBSCRIPTION_PLAN"],
                "query": {"text_query": {"keywords": ["gold"]}},
                "limit": 5000,
            },
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/search"
        assert kwargs["json"]["object_types"] == ["SUBSCRIPTION_PLAN"]
        assert kwargs["json"]["limit"] == 1000
        assert result["latest_time"] == "t"

    def test_info(self):
        session = fake_session(
            [FakeResponse(200, json_body={"limits": {"batch_upsert_max": 10000}})]
        )
        result = _adapter_with(session).execute(
            "square.get_catalog_info", {}, _credentials()
        )
        assert _call(session)[1] == f"{self.BASE}/info"
        assert result["limits"]["batch_upsert_max"] == 10000

    def test_upsert(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "catalog_object": {"id": "ITEM1"},
                        "id_mappings": [
                            {"client_object_id": "#tee", "object_id": "ITEM1"}
                        ],
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "square.upsert_catalog_object",
            {"object": {"id": "#tee", "type": "ITEM"}},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/object")
        assert kwargs["json"]["object"]["id"] == "#tee"
        assert kwargs["json"]["idempotency_key"]
        assert result["catalog_object"]["id"] == "ITEM1"

    def test_batch_upsert(self):
        session = fake_session(
            [FakeResponse(200, json_body={"objects": [{"id": "a"}]})]
        )
        _adapter_with(session).execute(
            "square.batch_upsert_catalog_objects",
            {"batches": [{"objects": [{"id": "#a", "type": "ITEM"}]}]},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/batch-upsert"
        assert kwargs["json"]["batches"][0]["objects"][0]["id"] == "#a"

    def test_delete(self):
        session = fake_session(
            [FakeResponse(200, json_body={"deleted_object_ids": ["o1", "v1"]})]
        )
        result = _adapter_with(session).execute(
            "square.delete_catalog_object", {"object_id": "o1"}, _credentials()
        )
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{self.BASE}/object/o1")
        assert result["deleted_object_ids"] == ["o1", "v1"]

    def test_batch_delete(self):
        session = fake_session(
            [FakeResponse(200, json_body={"deleted_object_ids": ["a"]})]
        )
        _adapter_with(session).execute(
            "square.batch_delete_catalog_objects", {"object_ids": ["a"]}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/batch-delete")
        assert kwargs["json"] == {"object_ids": ["a"]}

    def test_update_item_taxes(self):
        session = fake_session([FakeResponse(200, json_body={"updated_at": "t"})])
        result = _adapter_with(session).execute(
            "square.update_item_taxes",
            {"item_ids": ["i1"], "taxes_to_enable": ["tax1"]},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/update-item-taxes"
        assert kwargs["json"] == {"item_ids": ["i1"], "taxes_to_enable": ["tax1"]}
        assert result == {"updated_at": "t"}

    def test_update_item_taxes_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "square.update_item_taxes", {"item_ids": ["i1"]}, _credentials()
            )

    def test_update_item_modifier_lists(self):
        session = fake_session([FakeResponse(200, json_body={"updated_at": "t"})])
        _adapter_with(session).execute(
            "square.update_item_modifier_lists",
            {"item_ids": ["i1"], "modifier_lists_to_disable": ["m1"]},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/update-item-modifier-lists"
        assert kwargs["json"]["modifier_lists_to_disable"] == ["m1"]


class TestInventory:
    BASE = f"{PRODUCTION_BASE}/v2/inventory"

    def test_batch_counts(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"counts": [{"quantity": "3"}], "cursor": "c"}
                )
            ]
        )
        result = _adapter_with(session).execute(
            "square.batch_retrieve_inventory_counts",
            {"catalog_object_ids": ["v1"], "location_ids": ["L1"], "limit": 50},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/counts/batch-retrieve")
        assert kwargs["json"] == {
            "catalog_object_ids": ["v1"],
            "location_ids": ["L1"],
            "limit": 50,
        }
        assert result == {"counts": [{"quantity": "3"}], "cursor": "c"}

    def test_get_count(self):
        session = fake_session([FakeResponse(200, json_body={"counts": [{"q": 1}]})])
        _adapter_with(session).execute(
            "square.get_inventory_count",
            {"catalog_object_id": "v1", "location_ids": ["L1", "L2"]},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/v1"
        assert kwargs["params"] == {"location_ids": "L1,L2"}

    def test_batch_changes(self):
        session = fake_session(
            [FakeResponse(200, json_body={"changes": [{"type": "X"}]})]
        )
        result = _adapter_with(session).execute(
            "square.batch_retrieve_inventory_changes",
            {"types": ["ADJUSTMENT"], "updated_after": "2026-01-01T00:00:00Z"},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/changes/batch-retrieve"
        assert kwargs["json"]["types"] == ["ADJUSTMENT"]
        assert result["changes"] == [{"type": "X"}]

    def test_batch_change(self):
        session = fake_session(
            [FakeResponse(200, json_body={"counts": [{"q": "5"}], "changes": []})]
        )
        change = {"type": "PHYSICAL_COUNT", "physical_count": {"quantity": "5"}}
        _adapter_with(session).execute(
            "square.batch_change_inventory", {"changes": [change]}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/changes/batch-create")
        assert kwargs["json"]["changes"] == [change]
        assert kwargs["json"]["idempotency_key"]

    @pytest.mark.parametrize(
        "capability,param,path,key",
        [
            (
                "square.get_inventory_adjustment",
                "adjustment_id",
                "adjustments",
                "adjustment",
            ),
            (
                "square.get_inventory_physical_count",
                "physical_count_id",
                "physical-counts",
                "count",
            ),
        ],
    )
    def test_get_change(self, capability, param, path, key):
        session = fake_session([FakeResponse(200, json_body={key: {"id": "x1"}})])
        result = _adapter_with(session).execute(
            capability, {param: "x1"}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{self.BASE}/{path}/x1"
        assert result == {key: {"id": "x1"}}


# ---- terminal / devices ----------------------------------------------------


class TestTerminal:
    BASE = f"{PRODUCTION_BASE}/v2/terminals"

    def test_create_checkout(self):
        session = fake_session(
            [FakeResponse(200, json_body={"checkout": {"id": "tc1"}})]
        )
        checkout = {
            "amount_money": {"amount": 500, "currency": "USD"},
            "device_options": {"device_id": "dev1"},
        }
        result = _adapter_with(session).execute(
            "square.create_terminal_checkout", {"checkout": checkout}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/checkouts")
        assert kwargs["json"]["checkout"] == checkout
        assert kwargs["json"]["idempotency_key"]
        assert result == {"checkout": {"id": "tc1"}}

    def test_create_checkout_validates_amount(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "square.create_terminal_checkout",
                {"checkout": {"amount_money": {"amount": 0, "currency": "USD"}}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_search_checkouts_builds_filter(self):
        session = fake_session(
            [FakeResponse(200, json_body={"checkouts": [{"id": "tc1"}], "cursor": "c"})]
        )
        result = _adapter_with(session).execute(
            "square.search_terminal_checkouts",
            {
                "device_id": "dev1",
                "status": "COMPLETED",
                "begin_time": "2026-01-01T00:00:00Z",
                "sort_order": "DESC",
                "limit": 500,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/checkouts/search")
        assert kwargs["json"] == {
            "limit": 100,
            "query": {
                "filter": {
                    "device_id": "dev1",
                    "status": "COMPLETED",
                    "created_at": {"start_at": "2026-01-01T00:00:00Z"},
                },
                "sort": {"sort_order": "DESC"},
            },
        }
        assert result == {"checkouts": [{"id": "tc1"}], "cursor": "c"}

    def test_search_refunds_builds_filter(self):
        session = fake_session(
            [FakeResponse(200, json_body={"refunds": [{"id": "tr1"}], "cursor": "c"})]
        )
        result = _adapter_with(session).execute(
            "square.search_terminal_refunds",
            {
                "device_id": "dev1",
                "status": "PENDING",
                "begin_time": "2026-01-01T00:00:00Z",
                "limit": 20,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/refunds/search")
        assert kwargs["json"] == {
            "limit": 20,
            "query": {
                "filter": {
                    "device_id": "dev1",
                    "status": "PENDING",
                    "created_at": {"start_at": "2026-01-01T00:00:00Z"},
                },
            },
        }
        assert result == {"refunds": [{"id": "tr1"}], "cursor": "c"}

    def test_search_actions_renames_result_key(self):
        session = fake_session(
            [FakeResponse(200, json_body={"action": [{"id": "ta1"}]})]
        )
        result = _adapter_with(session).execute(
            "square.search_terminal_actions",
            {"query": {"filter": {"type": "SIGNATURE"}}},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/actions/search"
        assert kwargs["json"] == {"query": {"filter": {"type": "SIGNATURE"}}}
        assert result == {"actions": [{"id": "ta1"}], "cursor": None}

    def test_create_refund(self):
        session = fake_session([FakeResponse(200, json_body={"refund": {"id": "r"}})])
        refund = {
            "payment_id": "p1",
            "amount_money": {"amount": 100, "currency": "CAD"},
            "device_id": "dev1",
            "reason": "return",
        }
        _adapter_with(session).execute(
            "square.create_terminal_refund",
            {"refund": refund, "idempotency_key": "k1"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/refunds")
        assert kwargs["json"] == {"idempotency_key": "k1", "refund": refund}

    def test_create_action(self):
        session = fake_session([FakeResponse(200, json_body={"action": {"id": "a"}})])
        action = {"device_id": "dev1", "type": "PING"}
        _adapter_with(session).execute(
            "square.create_terminal_action", {"action": action}, _credentials()
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/actions"
        assert kwargs["json"]["action"] == action

    @pytest.mark.parametrize(
        "capability,param,path,key",
        [
            ("square.get_terminal_checkout", "checkout_id", "checkouts", "checkout"),
            ("square.get_terminal_refund", "terminal_refund_id", "refunds", "refund"),
            ("square.get_terminal_action", "action_id", "actions", "action"),
        ],
    )
    def test_get(self, capability, param, path, key):
        session = fake_session([FakeResponse(200, json_body={key: {"id": "x1"}})])
        result = _adapter_with(session).execute(
            capability, {param: "x1"}, _credentials()
        )
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{self.BASE}/{path}/x1")
        assert result == {key: {"id": "x1"}}

    @pytest.mark.parametrize(
        "capability,param,path,key",
        [
            (
                "square.cancel_terminal_checkout",
                "checkout_id",
                "checkouts/x1/cancel",
                "checkout",
            ),
            (
                "square.dismiss_terminal_checkout",
                "checkout_id",
                "checkouts/x1/dismiss",
                "checkout",
            ),
            (
                "square.cancel_terminal_refund",
                "terminal_refund_id",
                "refunds/x1/cancel",
                "refund",
            ),
            (
                "square.dismiss_terminal_refund",
                "terminal_refund_id",
                "refunds/x1/dismiss",
                "refund",
            ),
            (
                "square.cancel_terminal_action",
                "action_id",
                "actions/x1/cancel",
                "action",
            ),
            (
                "square.dismiss_terminal_action",
                "action_id",
                "actions/x1/dismiss",
                "action",
            ),
        ],
    )
    def test_steps(self, capability, param, path, key):
        session = fake_session([FakeResponse(200, json_body={key: {"id": "x1"}})])
        result = _adapter_with(session).execute(
            capability, {param: "x1"}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/{path}")
        assert kwargs["json"] == {}
        assert result == {key: {"id": "x1"}}


class TestDevices:
    BASE = f"{PRODUCTION_BASE}/v2/devices"

    def test_list_devices(self):
        session = fake_session(
            [FakeResponse(200, json_body={"devices": [{"id": "d1"}], "cursor": "c"})]
        )
        result = _adapter_with(session).execute(
            "square.list_devices", {"location_id": "L1", "limit": 10}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", self.BASE)
        assert kwargs["params"] == {"location_id": "L1", "limit": "10"}
        assert result == {"devices": [{"id": "d1"}], "cursor": "c"}

    def test_get_device(self):
        session = fake_session([FakeResponse(200, json_body={"device": {"id": "d1"}})])
        result = _adapter_with(session).execute(
            "square.get_device", {"device_id": "d1"}, _credentials()
        )
        assert _call(session)[1] == f"{self.BASE}/d1"
        assert result == {"device": {"id": "d1"}}

    def test_list_device_codes(self):
        session = fake_session(
            [FakeResponse(200, json_body={"device_codes": [{"id": "dc1"}]})]
        )
        result = _adapter_with(session).execute(
            "square.list_device_codes", {"status": "PAIRED"}, _credentials()
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/codes"
        assert kwargs["params"] == {"status": "PAIRED"}
        assert result["device_codes"] == [{"id": "dc1"}]

    def test_get_device_code(self):
        session = fake_session(
            [FakeResponse(200, json_body={"device_code": {"id": "dc1"}})]
        )
        _adapter_with(session).execute(
            "square.get_device_code", {"device_code_id": "dc1"}, _credentials()
        )
        assert _call(session)[1] == f"{self.BASE}/codes/dc1"

    def test_create_device_code(self):
        session = fake_session(
            [FakeResponse(200, json_body={"device_code": {"code": "EBCARJ"}})]
        )
        result = _adapter_with(session).execute(
            "square.create_device_code",
            {"location_id": "L1", "name": "Counter"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/codes")
        assert kwargs["json"]["device_code"] == {
            "product_type": "TERMINAL_API",
            "name": "Counter",
            "location_id": "L1",
        }
        assert result == {"device_code": {"code": "EBCARJ"}}


# ---- gift cards -------------------------------------------------------------


class TestGiftCards:
    BASE = f"{PRODUCTION_BASE}/v2/gift-cards"

    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"gift_cards": [{"id": "g1"}], "cursor": "c"})]
        )
        result = _adapter_with(session).execute(
            "square.list_gift_cards",
            {"state": "ACTIVE", "customer_id": "C1", "limit": 900},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", self.BASE)
        assert kwargs["params"] == {
            "state": "ACTIVE",
            "customer_id": "C1",
            "limit": "200",
        }
        assert result == {"gift_cards": [{"id": "g1"}], "cursor": "c"}

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"gift_card": {"id": "g1"}})]
        )
        result = _adapter_with(session).execute(
            "square.get_gift_card", {"gift_card_id": "g1"}, _credentials()
        )
        assert _call(session)[1] == f"{self.BASE}/g1"
        assert result == {"gift_card": {"id": "g1"}}

    @pytest.mark.parametrize(
        "capability,field,path",
        [
            ("square.get_gift_card_from_gan", "gan", "from-gan"),
            ("square.get_gift_card_from_nonce", "nonce", "from-nonce"),
        ],
    )
    def test_lookup(self, capability, field, path):
        session = fake_session(
            [FakeResponse(200, json_body={"gift_card": {"id": "g1"}})]
        )
        result = _adapter_with(session).execute(
            capability, {field: "v"}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/{path}")
        assert kwargs["json"] == {field: "v"}
        assert result == {"gift_card": {"id": "g1"}}

    def test_create(self):
        session = fake_session(
            [FakeResponse(200, json_body={"gift_card": {"id": "g1"}})]
        )
        _adapter_with(session).execute(
            "square.create_gift_card",
            {"location_id": "L1", "gift_card": {"type": "DIGITAL"}},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", self.BASE)
        assert kwargs["json"]["location_id"] == "L1"
        assert kwargs["json"]["gift_card"] == {"type": "DIGITAL"}
        assert kwargs["json"]["idempotency_key"]

    @pytest.mark.parametrize(
        "capability,path",
        [
            ("square.link_customer_to_gift_card", "link-customer"),
            ("square.unlink_customer_from_gift_card", "unlink-customer"),
        ],
    )
    def test_customer_link(self, capability, path):
        session = fake_session(
            [FakeResponse(200, json_body={"gift_card": {"id": "g1"}})]
        )
        _adapter_with(session).execute(
            capability, {"gift_card_id": "g1", "customer_id": "C1"}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/g1/{path}")
        assert kwargs["json"] == {"customer_id": "C1"}

    def test_list_activities(self):
        session = fake_session(
            [FakeResponse(200, json_body={"gift_card_activities": [{"id": "a1"}]})]
        )
        result = _adapter_with(session).execute(
            "square.list_gift_card_activities",
            {"gift_card_id": "g1", "type": "LOAD", "limit": 5},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/activities"
        assert kwargs["params"] == {"gift_card_id": "g1", "type": "LOAD", "limit": "5"}
        assert result["gift_card_activities"] == [{"id": "a1"}]

    def test_create_activity(self):
        session = fake_session(
            [FakeResponse(200, json_body={"gift_card_activity": {"id": "a1"}})]
        )
        activity = {"type": "LOAD", "gift_card_id": "g1", "location_id": "L1"}
        result = _adapter_with(session).execute(
            "square.create_gift_card_activity",
            {"gift_card_activity": activity, "idempotency_key": "k"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/activities")
        assert kwargs["json"] == {
            "idempotency_key": "k",
            "gift_card_activity": activity,
        }
        assert result == {"gift_card_activity": {"id": "a1"}}


# ---- loyalty ----------------------------------------------------------------


class TestLoyalty:
    BASE = f"{PRODUCTION_BASE}/v2/loyalty"

    def test_create_account(self):
        session = fake_session(
            [FakeResponse(200, json_body={"loyalty_account": {"id": "la1"}})]
        )
        account = {"program_id": "p1", "mapping": {"phone_number": "+15555550100"}}
        result = _adapter_with(session).execute(
            "square.create_loyalty_account",
            {"loyalty_account": account},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/accounts")
        assert kwargs["json"]["loyalty_account"] == account
        assert kwargs["json"]["idempotency_key"]
        assert result == {"loyalty_account": {"id": "la1"}}

    def test_search_accounts_by_customer(self):
        session = fake_session(
            [FakeResponse(200, json_body={"loyalty_accounts": [{"id": "la1"}]})]
        )
        result = _adapter_with(session).execute(
            "square.search_loyalty_accounts",
            {"customer_ids": ["C1"], "limit": 500},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/accounts/search"
        assert kwargs["json"] == {"limit": 200, "query": {"customer_ids": ["C1"]}}
        assert result == {"loyalty_accounts": [{"id": "la1"}], "cursor": None}

    def test_get_account(self):
        session = fake_session(
            [FakeResponse(200, json_body={"loyalty_account": {"id": "la1"}})]
        )
        _adapter_with(session).execute(
            "square.get_loyalty_account", {"account_id": "la1"}, _credentials()
        )
        assert _call(session)[:2] == ("GET", f"{self.BASE}/accounts/la1")

    def test_accumulate(self):
        session = fake_session(
            [FakeResponse(200, json_body={"events": [{"id": "e1"}]})]
        )
        result = _adapter_with(session).execute(
            "square.accumulate_loyalty_points",
            {
                "account_id": "la1",
                "location_id": "L1",
                "accumulate_points": {"order_id": "o1"},
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/accounts/la1/accumulate")
        assert kwargs["json"]["location_id"] == "L1"
        assert kwargs["json"]["accumulate_points"] == {"order_id": "o1"}
        assert result == {"event": None, "events": [{"id": "e1"}]}

    def test_adjust(self):
        session = fake_session([FakeResponse(200, json_body={"event": {"id": "e1"}})])
        _adapter_with(session).execute(
            "square.adjust_loyalty_points",
            {
                "account_id": "la1",
                "adjust_points": {"points": -5, "reason": "fix"},
                "allow_negative_balance": False,
            },
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/accounts/la1/adjust"
        assert kwargs["json"]["adjust_points"] == {"points": -5, "reason": "fix"}
        assert kwargs["json"]["allow_negative_balance"] is False

    def test_search_events(self):
        session = fake_session([FakeResponse(200, json_body={"events": [{"id": "e"}]})])
        _adapter_with(session).execute(
            "square.search_loyalty_events",
            {"query": {"filter": {}}, "limit": 99},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/events/search"
        assert kwargs["json"] == {"query": {"filter": {}}, "limit": 30}

    def test_get_program(self):
        session = fake_session([FakeResponse(200, json_body={"program": {"id": "p1"}})])
        result = _adapter_with(session).execute(
            "square.get_loyalty_program", {"program_id": "main"}, _credentials()
        )
        assert _call(session)[1] == f"{self.BASE}/programs/main"
        assert result == {"program": {"id": "p1"}}

    def test_calculate(self):
        session = fake_session(
            [FakeResponse(200, json_body={"points": 4, "promotion_points": 2})]
        )
        result = _adapter_with(session).execute(
            "square.calculate_loyalty_points",
            {
                "program_id": "p1",
                "transaction_amount_money": {"amount": 1000, "currency": "USD"},
            },
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/programs/p1/calculate"
        assert kwargs["json"] == {
            "transaction_amount_money": {"amount": 1000, "currency": "USD"}
        }
        assert result == {"points": 4, "promotion_points": 2}

    def test_calculate_requires_order_or_amount(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "square.calculate_loyalty_points", {"program_id": "p1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_promotions(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"loyalty_promotions": [{"id": "pr1"}]}),
                FakeResponse(200, json_body={"loyalty_promotion": {"id": "pr1"}}),
                FakeResponse(200, json_body={"loyalty_promotion": {"id": "pr2"}}),
                FakeResponse(200, json_body={"loyalty_promotion": {"id": "pr1"}}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "square.list_loyalty_promotions",
            {"program_id": "p1", "status": "ACTIVE"},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/programs/p1/promotions"
        assert kwargs["params"] == {"status": "ACTIVE"}
        assert result["loyalty_promotions"] == [{"id": "pr1"}]
        adapter.execute(
            "square.get_loyalty_promotion",
            {"program_id": "p1", "promotion_id": "pr1"},
            _credentials(),
        )
        assert _call(session)[:2] == ("GET", f"{self.BASE}/programs/p1/promotions/pr1")
        adapter.execute(
            "square.create_loyalty_promotion",
            {"program_id": "p1", "loyalty_promotion": {"name": "Double"}},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/programs/p1/promotions")
        assert kwargs["json"]["loyalty_promotion"] == {"name": "Double"}
        adapter.execute(
            "square.cancel_loyalty_promotion",
            {"program_id": "p1", "promotion_id": "pr1"},
            _credentials(),
        )
        assert _call(session)[:2] == (
            "POST",
            f"{self.BASE}/programs/p1/promotions/pr1/cancel",
        )

    def test_rewards(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"reward": {"id": "rw1"}}),
                FakeResponse(200, json_body={"rewards": [{"id": "rw1"}]}),
                FakeResponse(200, json_body={"reward": {"id": "rw1"}}),
                FakeResponse(200, json_body={"event": {"id": "e1"}}),
                FakeResponse(200, json_body={}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "square.create_loyalty_reward",
            {"reward": {"loyalty_account_id": "la1", "reward_tier_id": "t1"}},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.BASE}/rewards")
        assert kwargs["json"]["reward"]["reward_tier_id"] == "t1"
        result = adapter.execute(
            "square.search_loyalty_rewards",
            {"loyalty_account_id": "la1", "status": "ISSUED"},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/rewards/search"
        assert kwargs["json"] == {
            "query": {"loyalty_account_id": "la1", "status": "ISSUED"}
        }
        assert result["rewards"] == [{"id": "rw1"}]
        adapter.execute(
            "square.get_loyalty_reward", {"reward_id": "rw1"}, _credentials()
        )
        assert _call(session)[:2] == ("GET", f"{self.BASE}/rewards/rw1")
        result = adapter.execute(
            "square.redeem_loyalty_reward",
            {"reward_id": "rw1", "location_id": "L1"},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{self.BASE}/rewards/rw1/redeem"
        assert kwargs["json"]["location_id"] == "L1"
        assert result == {"event": {"id": "e1"}}
        result = adapter.execute(
            "square.delete_loyalty_reward", {"reward_id": "rw1"}, _credentials()
        )
        assert _call(session)[:2] == ("DELETE", f"{self.BASE}/rewards/rw1")
        assert result == {"deleted": True, "errors": []}


# ---- team / labor -----------------------------------------------------------


def _run(capability, params, response):
    session = fake_session([FakeResponse(200, json_body=response)])
    result = _adapter_with(session).execute(capability, params, _credentials())
    return result, _call(session)


TEAM_AND_LABOR_CALLS = [
    (
        "square.get_team_member",
        {"team_member_id": "t1"},
        "GET",
        "team-members/t1",
        None,
        "team_member",
    ),
    (
        "square.create_team_member",
        {"team_member": {"given_name": "A"}, "idempotency_key": "k"},
        "POST",
        "team-members",
        {"idempotency_key": "k", "team_member": {"given_name": "A"}},
        "team_member",
    ),
    (
        "square.update_team_member",
        {"team_member_id": "t1", "team_member": {"status": "INACTIVE"}},
        "PUT",
        "team-members/t1",
        {"team_member": {"status": "INACTIVE"}},
        "team_member",
    ),
    (
        "square.bulk_create_team_members",
        {"team_members": {"k1": {"team_member": {}}}},
        "POST",
        "team-members/bulk-create",
        {"team_members": {"k1": {"team_member": {}}}},
        "team_members",
    ),
    (
        "square.bulk_update_team_members",
        {"team_members": {"t1": {"team_member": {}}}},
        "POST",
        "team-members/bulk-update",
        {"team_members": {"t1": {"team_member": {}}}},
        "team_members",
    ),
    ("square.get_job", {"job_id": "j1"}, "GET", "team-members/jobs/j1", None, "job"),
    (
        "square.create_job",
        {"job": {"title": "Barista"}, "idempotency_key": "k"},
        "POST",
        "team-members/jobs",
        {"idempotency_key": "k", "job": {"title": "Barista"}},
        "job",
    ),
    (
        "square.update_job",
        {"job_id": "j1", "job": {"title": "Lead"}},
        "PUT",
        "team-members/jobs/j1",
        {"job": {"title": "Lead"}},
        "job",
    ),
    (
        "square.get_wage_setting",
        {"team_member_id": "t1"},
        "GET",
        "team-members/t1/wage-setting",
        None,
        "wage_setting",
    ),
    (
        "square.update_wage_setting",
        {"team_member_id": "t1", "wage_setting": {"job_assignments": []}},
        "PUT",
        "team-members/t1/wage-setting",
        {"wage_setting": {"job_assignments": []}},
        "wage_setting",
    ),
    (
        "square.get_break_type",
        {"break_type_id": "b1"},
        "GET",
        "labor/break-types/b1",
        None,
        "break_type",
    ),
    (
        "square.create_break_type",
        {"break_type": {"break_name": "Lunch"}, "idempotency_key": "k"},
        "POST",
        "labor/break-types",
        {"idempotency_key": "k", "break_type": {"break_name": "Lunch"}},
        "break_type",
    ),
    (
        "square.update_break_type",
        {"break_type_id": "b1", "break_type": {"version": 2}},
        "PUT",
        "labor/break-types/b1",
        {"break_type": {"version": 2}},
        "break_type",
    ),
    (
        "square.get_team_member_wage",
        {"wage_id": "w1"},
        "GET",
        "labor/team-member-wages/w1",
        None,
        "team_member_wage",
    ),
    (
        "square.update_workweek_config",
        {"workweek_config_id": "wc1", "workweek_config": {"start_of_week": "MON"}},
        "PUT",
        "labor/workweek-configs/wc1",
        {"workweek_config": {"start_of_week": "MON"}},
        "workweek_config",
    ),
    (
        "square.get_timecard",
        {"timecard_id": "tc1"},
        "GET",
        "labor/timecards/tc1",
        None,
        "timecard",
    ),
    (
        "square.create_timecard",
        {"timecard": {"team_member_id": "t1"}, "idempotency_key": "k"},
        "POST",
        "labor/timecards",
        {"idempotency_key": "k", "timecard": {"team_member_id": "t1"}},
        "timecard",
    ),
    (
        "square.update_timecard",
        {"timecard_id": "tc1", "timecard": {"version": 1}},
        "PUT",
        "labor/timecards/tc1",
        {"timecard": {"version": 1}},
        "timecard",
    ),
    (
        "square.get_scheduled_shift",
        {"scheduled_shift_id": "s1"},
        "GET",
        "labor/scheduled-shifts/s1",
        None,
        "scheduled_shift",
    ),
    (
        "square.create_scheduled_shift",
        {"scheduled_shift": {"draft_shift_details": {}}, "idempotency_key": "k"},
        "POST",
        "labor/scheduled-shifts",
        {"idempotency_key": "k", "scheduled_shift": {"draft_shift_details": {}}},
        "scheduled_shift",
    ),
    (
        "square.update_scheduled_shift",
        {"scheduled_shift_id": "s1", "scheduled_shift": {"version": 3}},
        "PUT",
        "labor/scheduled-shifts/s1",
        {"scheduled_shift": {"version": 3}},
        "scheduled_shift",
    ),
    (
        "square.publish_scheduled_shift",
        {
            "scheduled_shift_id": "s1",
            "version": 3,
            "scheduled_shift_notification_audience": "AFFECTED",
            "idempotency_key": "k",
        },
        "POST",
        "labor/scheduled-shifts/s1/publish",
        {
            "idempotency_key": "k",
            "version": 3,
            "scheduled_shift_notification_audience": "AFFECTED",
        },
        "scheduled_shift",
    ),
    (
        "square.bulk_publish_scheduled_shifts",
        {"scheduled_shifts": {"s1": {"version": 3}}},
        "POST",
        "labor/scheduled-shifts/bulk-publish",
        {"scheduled_shifts": {"s1": {"version": 3}}},
        "responses",
    ),
]


class TestTeamAndLabor:
    @pytest.mark.parametrize(
        "capability,params,method,path,body,key", TEAM_AND_LABOR_CALLS
    )
    def test_call(self, capability, params, method, path, body, key):
        result, (got_method, url, kwargs) = _run(capability, params, {key: {"id": "x"}})
        assert (got_method, url) == (method, f"{PRODUCTION_BASE}/v2/{path}")
        if body is None:
            assert "json" not in kwargs
        else:
            assert kwargs["json"] == body
        assert result == {key: {"id": "x"}}

    def test_search_team_members_filter(self):
        result, (method, url, kwargs) = _run(
            "square.search_team_members",
            {"location_ids": ["L1"], "status": "ACTIVE", "limit": 999},
            {"team_members": [{"id": "t1"}], "cursor": "c"},
        )
        assert (method, url) == ("POST", f"{PRODUCTION_BASE}/v2/team-members/search")
        assert kwargs["json"] == {
            "limit": 200,
            "query": {"filter": {"location_ids": ["L1"], "status": "ACTIVE"}},
        }
        assert result == {"team_members": [{"id": "t1"}], "cursor": "c"}

    @pytest.mark.parametrize(
        "capability,params,path,key",
        [
            ("square.list_jobs", {}, "team-members/jobs", "jobs"),
            (
                "square.list_break_types",
                {"location_id": "L1"},
                "labor/break-types",
                "break_types",
            ),
            (
                "square.list_team_member_wages",
                {"team_member_id": "t1"},
                "labor/team-member-wages",
                "team_member_wages",
            ),
            (
                "square.list_workweek_configs",
                {"limit": 5},
                "labor/workweek-configs",
                "workweek_configs",
            ),
        ],
    )
    def test_lists(self, capability, params, path, key):
        result, (method, url, kwargs) = _run(
            capability, params, {key: [{"id": "x"}], "cursor": "c"}
        )
        assert (method, url) == ("GET", f"{PRODUCTION_BASE}/v2/{path}")
        expected = {k: str(v) for k, v in params.items()}
        assert (kwargs.get("params") or {}) == expected
        assert result == {key: [{"id": "x"}], "cursor": "c"}

    @pytest.mark.parametrize(
        "capability,path,key,limit",
        [
            ("square.search_timecards", "labor/timecards/search", "timecards", 200),
            (
                "square.search_scheduled_shifts",
                "labor/scheduled-shifts/search",
                "scheduled_shifts",
                50,
            ),
        ],
    )
    def test_searches(self, capability, path, key, limit):
        query = {"filter": {"location_ids": ["L1"]}}
        result, (method, url, kwargs) = _run(
            capability, {"query": query, "limit": 1000}, {key: [{"id": "x"}]}
        )
        assert (method, url) == ("POST", f"{PRODUCTION_BASE}/v2/{path}")
        assert kwargs["json"] == {"query": query, "limit": limit}
        assert result == {key: [{"id": "x"}], "cursor": None}

    @pytest.mark.parametrize(
        "capability,params,path",
        [
            (
                "square.delete_break_type",
                {"break_type_id": "b1"},
                "labor/break-types/b1",
            ),
            ("square.delete_timecard", {"timecard_id": "tc1"}, "labor/timecards/tc1"),
        ],
    )
    def test_deletes(self, capability, params, path):
        result, (method, url, _) = _run(capability, params, {})
        assert (method, url) == ("DELETE", f"{PRODUCTION_BASE}/v2/{path}")
        assert result == {"deleted": True, "errors": []}

    def test_labor_raises_square_version_floor(self):
        session = fake_session([FakeResponse(200, json_body={"timecards": []})])
        _adapter_with(session).execute("square.search_timecards", {}, _credentials())
        assert session.request.call_args.kwargs["headers"]["Square-Version"] == (
            "2025-05-21"
        )

    def test_explicit_square_version_wins(self):
        session = fake_session([FakeResponse(200, json_body={"jobs": []})])
        _adapter_with(session).execute(
            "square.list_jobs", {"api_version": "2026-01-22"}, _credentials()
        )
        assert session.request.call_args.kwargs["headers"]["Square-Version"] == (
            "2026-01-22"
        )

    def test_newer_credential_version_is_kept(self):
        session = fake_session([FakeResponse(200, json_body={"jobs": []})])
        _adapter_with(session).execute(
            "square.list_jobs",
            {},
            {**_credentials(), "api_version": "2026-09-16"},
        )
        assert session.request.call_args.kwargs["headers"]["Square-Version"] == (
            "2026-09-16"
        )


# ---- bookings ---------------------------------------------------------------


BOOKING_CALLS = [
    (
        "square.get_booking",
        {"booking_id": "bk1"},
        "GET",
        "bookings/bk1",
        None,
        "booking",
    ),
    (
        "square.bulk_get_bookings",
        {"booking_ids": ["bk1"]},
        "POST",
        "bookings/bulk-retrieve",
        {"booking_ids": ["bk1"]},
        "bookings",
    ),
    (
        "square.search_booking_availability",
        {"query": {"filter": {}}},
        "POST",
        "bookings/availability/search",
        {"query": {"filter": {}}},
        "availabilities",
    ),
    (
        "square.create_booking",
        {"booking": {"location_id": "L1"}, "idempotency_key": "k"},
        "POST",
        "bookings",
        {"idempotency_key": "k", "booking": {"location_id": "L1"}},
        "booking",
    ),
    (
        "square.update_booking",
        {"booking_id": "bk1", "booking": {"version": 2}, "idempotency_key": "k"},
        "PUT",
        "bookings/bk1",
        {"idempotency_key": "k", "booking": {"version": 2}},
        "booking",
    ),
    (
        "square.cancel_booking",
        {"booking_id": "bk1", "booking_version": 2, "idempotency_key": "k"},
        "POST",
        "bookings/bk1/cancel",
        {"idempotency_key": "k", "booking_version": 2},
        "booking",
    ),
    (
        "square.get_business_booking_profile",
        {},
        "GET",
        "bookings/business-booking-profile",
        None,
        "business_booking_profile",
    ),
    (
        "square.get_location_booking_profile",
        {"location_id": "L1"},
        "GET",
        "bookings/location-booking-profiles/L1",
        None,
        "location_booking_profile",
    ),
    (
        "square.bulk_get_team_member_booking_profiles",
        {"team_member_ids": ["t1"]},
        "POST",
        "bookings/team-member-booking-profiles/bulk-retrieve",
        {"team_member_ids": ["t1"]},
        "team_member_booking_profiles",
    ),
    (
        "square.get_team_member_booking_profile",
        {"team_member_id": "t1"},
        "GET",
        "bookings/team-member-booking-profiles/t1",
        None,
        "team_member_booking_profile",
    ),
]


class TestBookings:
    @pytest.mark.parametrize("capability,params,method,path,body,key", BOOKING_CALLS)
    def test_call(self, capability, params, method, path, body, key):
        result, (got_method, url, kwargs) = _run(capability, params, {key: {"id": "x"}})
        assert (got_method, url) == (method, f"{PRODUCTION_BASE}/v2/{path}")
        if body is None:
            assert "json" not in kwargs
        else:
            assert kwargs["json"] == body
        assert result == {key: {"id": "x"}}

    def test_list_bookings(self):
        result, (method, url, kwargs) = _run(
            "square.list_bookings",
            {"location_id": "L1", "start_at_min": "2026-11-01T00:00:00Z", "limit": 500},
            {"bookings": [{"id": "bk1"}], "cursor": "c"},
        )
        assert (method, url) == ("GET", f"{PRODUCTION_BASE}/v2/bookings")
        assert kwargs["params"] == {
            "location_id": "L1",
            "start_at_min": "2026-11-01T00:00:00Z",
            "limit": "100",
        }
        assert result == {"bookings": [{"id": "bk1"}], "cursor": "c"}

    @pytest.mark.parametrize(
        "capability,params,path,key",
        [
            (
                "square.list_location_booking_profiles",
                {},
                "location-booking-profiles",
                "location_booking_profiles",
            ),
            (
                "square.list_team_member_booking_profiles",
                {"bookable_only": True},
                "team-member-booking-profiles",
                "team_member_booking_profiles",
            ),
        ],
    )
    def test_profile_lists(self, capability, params, path, key):
        result, (_, url, kwargs) = _run(capability, params, {key: [{"id": "x"}]})
        assert url == f"{PRODUCTION_BASE}/v2/bookings/{path}"
        assert (kwargs.get("params") or {}) == (
            {"bookable_only": "true"} if params else {}
        )
        assert result == {key: [{"id": "x"}], "cursor": None}

    def test_booking_scopes_include_seller_level(self):
        by_id = {cap["capability_id"]: cap for cap in CAPABILITIES}
        assert by_id["square.list_bookings"]["required_scopes"] == [
            "APPOINTMENTS_READ",
            "APPOINTMENTS_ALL_READ",
        ]
        assert by_id["square.create_booking"]["required_scopes"] == [
            "APPOINTMENTS_WRITE",
            "APPOINTMENTS_ALL_WRITE",
        ]


# ---- custom attributes ------------------------------------------------------


CUSTOM_ATTRIBUTE_OWNERS = [
    ("location", "locations", "POST"),
    ("merchant", "merchants", "POST"),
    ("order", "orders", "POST"),
    ("customer", "customers", "POST"),
    ("booking", "bookings", "PUT"),
]


@pytest.mark.parametrize("owner,base,upsert_method", CUSTOM_ATTRIBUTE_OWNERS)
class TestCustomAttributes:
    def test_definitions(self, owner, base, upsert_method):
        root = f"{PRODUCTION_BASE}/v2/{base}/custom-attribute-definitions"
        definition = {"key": "tier", "schema": {}}
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "custom_attribute_definitions": [definition],
                        "cursor": "c",
                    },
                ),
                FakeResponse(
                    200, json_body={"custom_attribute_definition": definition}
                ),
                FakeResponse(
                    200, json_body={"custom_attribute_definition": definition}
                ),
                FakeResponse(
                    200, json_body={"custom_attribute_definition": definition}
                ),
                FakeResponse(200, json_body={}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            f"square.list_{owner}_custom_attribute_definitions",
            {"limit": 500},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", root)
        assert kwargs["params"] == {"limit": "100"}
        assert result == {"custom_attribute_definitions": [definition], "cursor": "c"}

        adapter.execute(
            f"square.get_{owner}_custom_attribute_definition",
            {"key": "tier", "version": 2},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{root}/tier")
        assert kwargs["params"] == {"version": "2"}

        adapter.execute(
            f"square.create_{owner}_custom_attribute_definition",
            {"custom_attribute_definition": definition, "idempotency_key": "k"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", root)
        assert kwargs["json"] == {
            "idempotency_key": "k",
            "custom_attribute_definition": definition,
        }

        adapter.execute(
            f"square.update_{owner}_custom_attribute_definition",
            {"key": "tier", "custom_attribute_definition": {"name": "Tier"}},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{root}/tier")
        assert kwargs["json"]["custom_attribute_definition"] == {"name": "Tier"}

        result = adapter.execute(
            f"square.delete_{owner}_custom_attribute_definition",
            {"key": "tier"},
            _credentials(),
        )
        assert _call(session)[:2] == ("DELETE", f"{root}/tier")
        assert result == {"deleted": True, "errors": []}

    def test_values(self, owner, base, upsert_method):
        owner_param = f"{owner}_id"
        root = f"{PRODUCTION_BASE}/v2/{base}/X1/custom-attributes"
        attribute = {"key": "tier", "value": "gold"}
        session = fake_session(
            [
                FakeResponse(200, json_body={"custom_attributes": [attribute]}),
                FakeResponse(200, json_body={"custom_attribute": attribute}),
                FakeResponse(200, json_body={"custom_attribute": attribute}),
                FakeResponse(200, json_body={}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            f"square.list_{owner}_custom_attributes",
            {owner_param: "X1", "with_definitions": True},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", root)
        assert kwargs["params"] == {"with_definitions": "true"}
        assert result == {"custom_attributes": [attribute], "cursor": None}

        result = adapter.execute(
            f"square.get_{owner}_custom_attribute",
            {owner_param: "X1", "key": "tier", "with_definition": True},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{root}/tier")
        assert kwargs["params"] == {"with_definition": "true"}
        assert result == {"custom_attribute": attribute}

        adapter.execute(
            f"square.upsert_{owner}_custom_attribute",
            {owner_param: "X1", "key": "tier", "custom_attribute": {"value": "gold"}},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == (upsert_method, f"{root}/tier")
        assert kwargs["json"]["custom_attribute"] == {"value": "gold"}
        assert kwargs["json"]["idempotency_key"]

        result = adapter.execute(
            f"square.delete_{owner}_custom_attribute",
            {owner_param: "X1", "key": "tier"},
            _credentials(),
        )
        assert _call(session)[:2] == ("DELETE", f"{root}/tier")
        assert result == {"deleted": True, "errors": []}

    def test_bulk(self, owner, base, upsert_method):
        values = {"r1": {f"{owner}_id": "X1", "custom_attribute": {"key": "tier"}}}
        result, (method, url, kwargs) = _run(
            f"square.bulk_upsert_{owner}_custom_attributes",
            {"values": values},
            {"values": {"r1": {"custom_attribute": {"key": "tier"}}}},
        )
        assert (method, url) == (
            "POST",
            f"{PRODUCTION_BASE}/v2/{base}/custom-attributes/bulk-upsert",
        )
        assert kwargs["json"] == {"values": values}
        assert result == {"values": {"r1": {"custom_attribute": {"key": "tier"}}}}
        delete_id = f"square.bulk_delete_{owner}_custom_attributes"
        declared = {cap["capability_id"] for cap in CAPABILITIES}
        assert (delete_id in declared) == (owner != "customer")
        if owner == "customer":
            return
        _, (method, url, kwargs) = _run(
            delete_id, {"values": {"r1": {"key": "tier"}}}, {"values": {}}
        )
        assert (method, url) == (
            "POST",
            f"{PRODUCTION_BASE}/v2/{base}/custom-attributes/bulk-delete",
        )
        assert kwargs["json"] == {"values": {"r1": {"key": "tier"}}}

    def test_key_is_path_safe(self, owner, base, upsert_method):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                f"square.get_{owner}_custom_attribute_definition",
                {"key": "../x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


def test_visibility_filter_only_where_supported():
    _, (_, _, kwargs) = _run(
        "square.list_order_custom_attribute_definitions",
        {"visibility_filter": "READ"},
        {"custom_attribute_definitions": []},
    )
    assert kwargs["params"] == {"visibility_filter": "READ"}
    _, (_, _, kwargs) = _run(
        "square.list_customer_custom_attribute_definitions",
        {"visibility_filter": "READ"},
        {"custom_attribute_definitions": []},
    )
    assert not kwargs.get("params")


# ---- vendors / transfer orders / adjustment reasons -------------------------


SUPPLY_CALLS = [
    ("square.get_vendor", {"vendor_id": "v1"}, "GET", "vendors/v1", None, "vendor"),
    (
        "square.bulk_get_vendors",
        {"vendor_ids": ["v1"]},
        "POST",
        "vendors/bulk-retrieve",
        {"vendor_ids": ["v1"]},
        "responses",
    ),
    (
        "square.create_vendor",
        {"vendor": {"name": "Acme"}, "idempotency_key": "k"},
        "POST",
        "vendors/create",
        {"idempotency_key": "k", "vendor": {"name": "Acme"}},
        "vendor",
    ),
    (
        "square.update_vendor",
        {"vendor_id": "v1", "vendor": {"version": 1}, "idempotency_key": "k"},
        "PUT",
        "vendors/v1",
        {"idempotency_key": "k", "vendor": {"version": 1}},
        "vendor",
    ),
    (
        "square.bulk_create_vendors",
        {"vendors": {"k1": {"name": "A"}}},
        "POST",
        "vendors/bulk-create",
        {"vendors": {"k1": {"name": "A"}}},
        "responses",
    ),
    (
        "square.bulk_update_vendors",
        {"vendors": {"v1": {"vendor": {}}}},
        "PUT",
        "vendors/bulk-update",
        {"vendors": {"v1": {"vendor": {}}}},
        "responses",
    ),
    (
        "square.get_transfer_order",
        {"transfer_order_id": "to1"},
        "GET",
        "transfer-orders/to1",
        None,
        "transfer_order",
    ),
    (
        "square.create_transfer_order",
        {"transfer_order": {"source_location_id": "L1"}, "idempotency_key": "k"},
        "POST",
        "transfer-orders",
        {"idempotency_key": "k", "transfer_order": {"source_location_id": "L1"}},
        "transfer_order",
    ),
    (
        "square.update_transfer_order",
        {
            "transfer_order_id": "to1",
            "transfer_order": {"notes": "x"},
            "version": 4,
            "idempotency_key": "k",
        },
        "PUT",
        "transfer-orders/to1",
        {"idempotency_key": "k", "transfer_order": {"notes": "x"}, "version": 4},
        "transfer_order",
    ),
    (
        "square.start_transfer_order",
        {"transfer_order_id": "to1", "version": 4, "idempotency_key": "k"},
        "POST",
        "transfer-orders/to1/start",
        {"idempotency_key": "k", "version": 4},
        "transfer_order",
    ),
    (
        "square.receive_transfer_order",
        {
            "transfer_order_id": "to1",
            "receipt": {"line_items": []},
            "idempotency_key": "k",
        },
        "POST",
        "transfer-orders/to1/receive",
        {"idempotency_key": "k", "receipt": {"line_items": []}},
        "transfer_order",
    ),
    (
        "square.cancel_transfer_order",
        {"transfer_order_id": "to1", "idempotency_key": "k"},
        "POST",
        "transfer-orders/to1/cancel",
        {"idempotency_key": "k"},
        "transfer_order",
    ),
    (
        "square.list_inventory_adjustment_reasons",
        {"include_deleted": True},
        "GET",
        "inventory/adjustment-reasons",
        None,
        "adjustment_reasons",
    ),
    (
        "square.get_inventory_adjustment_reason",
        {"reason_type": "DAMAGED"},
        "POST",
        "inventory/adjustment-reasons/retrieve",
        {"reason_id": {"type": "DAMAGED"}},
        "adjustment_reason",
    ),
    (
        "square.create_inventory_adjustment_reason",
        {"adjustment_reason": {"name": "Gift"}, "idempotency_key": "k"},
        "POST",
        "inventory/adjustment-reasons/create",
        {"idempotency_key": "k", "adjustment_reason": {"name": "Gift"}},
        "adjustment_reason",
    ),
    (
        "square.update_inventory_adjustment_reason",
        {"custom_reason_id": "R1", "adjustment_reason": {"name": "Gifts"}},
        "PUT",
        "inventory/adjustment-reasons/update",
        {
            "reason_id": {"type": "CUSTOM", "custom_reason_id": "R1"},
            "adjustment_reason": {"name": "Gifts"},
        },
        "adjustment_reason",
    ),
    (
        "square.delete_inventory_adjustment_reason",
        {"custom_reason_id": "R1"},
        "POST",
        "inventory/adjustment-reasons/delete",
        {"reason_id": {"type": "CUSTOM", "custom_reason_id": "R1"}},
        "adjustment_reason",
    ),
    (
        "square.restore_inventory_adjustment_reason",
        {"custom_reason_id": "R1"},
        "POST",
        "inventory/adjustment-reasons/restore",
        {"reason_id": {"type": "CUSTOM", "custom_reason_id": "R1"}},
        "adjustment_reason",
    ),
    (
        "square.update_inventory_adjustment",
        {"adjustment": {"id": "a1"}, "idempotency_key": "k"},
        "PUT",
        "inventory/adjustments/update",
        {"idempotency_key": "k", "adjustment": {"id": "a1"}},
        "adjustment",
    ),
]


class TestSupplyChain:
    @pytest.mark.parametrize("capability,params,method,path,body,key", SUPPLY_CALLS)
    def test_call(self, capability, params, method, path, body, key):
        result, (got_method, url, kwargs) = _run(capability, params, {key: {"id": "x"}})
        assert (got_method, url) == (method, f"{PRODUCTION_BASE}/v2/{path}")
        if body is None:
            assert "json" not in kwargs
        else:
            assert kwargs["json"] == body
        assert result == {key: {"id": "x"}}

    def test_search_vendors(self):
        result, (method, url, kwargs) = _run(
            "square.search_vendors",
            {"name": ["Acme"], "status": ["ACTIVE"], "sort_field": "NAME"},
            {"vendors": [{"id": "v1"}], "cursor": "c"},
        )
        assert (method, url) == ("POST", f"{PRODUCTION_BASE}/v2/vendors/search")
        assert kwargs["json"] == {
            "filter": {"name": ["Acme"], "status": ["ACTIVE"]},
            "sort": {"field": "NAME"},
        }
        assert result == {"vendors": [{"id": "v1"}], "cursor": "c"}

    def test_search_transfer_orders(self):
        result, (_, url, kwargs) = _run(
            "square.search_transfer_orders",
            {"source_location_ids": ["L1"], "statuses": ["STARTED"], "limit": 500},
            {"transfer_orders": [{"id": "to1"}]},
        )
        assert url == f"{PRODUCTION_BASE}/v2/transfer-orders/search"
        assert kwargs["json"] == {
            "limit": 100,
            "query": {
                "filter": {"source_location_ids": ["L1"], "statuses": ["STARTED"]}
            },
        }
        assert result == {"transfer_orders": [{"id": "to1"}], "cursor": None}

    def test_delete_transfer_order_sends_version(self):
        result, (method, url, kwargs) = _run(
            "square.delete_transfer_order",
            {"transfer_order_id": "to1", "version": 3},
            {},
        )
        assert (method, url) == ("DELETE", f"{PRODUCTION_BASE}/v2/transfer-orders/to1")
        assert kwargs["params"] == {"version": "3"}
        assert result == {"deleted": True, "errors": []}

    def test_transfer_orders_raise_version_floor(self):
        _, (_, _, kwargs) = _run("square.search_transfer_orders", {}, {})
        assert kwargs["headers"]["Square-Version"] == "2025-10-16"

    def test_adjustment_reason_needs_an_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "square.get_inventory_adjustment_reason", {}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_transfer_order_writes_need_read_and_write(self):
        by_id = {cap["capability_id"]: cap for cap in CAPABILITIES}
        assert by_id["square.start_transfer_order"]["required_scopes"] == [
            "INVENTORY_WRITE",
            "INVENTORY_READ",
        ]


# ---- events / sites / channels / bank account writes / apple pay -----------


PLATFORM_CALLS = [
    ("square.list_sites", {}, "GET", "sites", None, "sites"),
    (
        "square.get_snippet",
        {"site_id": "s1"},
        "GET",
        "sites/s1/snippet",
        None,
        "snippet",
    ),
    (
        "square.upsert_snippet",
        {"site_id": "s1", "content": "<script></script>"},
        "POST",
        "sites/s1/snippet",
        {"snippet": {"content": "<script></script>"}},
        "snippet",
    ),
    (
        "square.get_channel",
        {"channel_id": "ch1"},
        "GET",
        "channels/ch1",
        None,
        "channel",
    ),
    (
        "square.bulk_get_channels",
        {"channel_ids": ["ch1"]},
        "POST",
        "channels/bulk-retrieve",
        {"channel_ids": ["ch1"]},
        "responses",
    ),
    (
        "square.create_bank_account",
        {"source_id": "bnon:x", "customer_id": "C1", "idempotency_key": "k"},
        "POST",
        "bank-accounts",
        {"idempotency_key": "k", "source_id": "bnon:x", "customer_id": "C1"},
        "bank_account",
    ),
    (
        "square.disable_bank_account",
        {"bank_account_id": "ba1"},
        "POST",
        "bank-accounts/ba1/disable",
        {},
        "bank_account",
    ),
    (
        "square.register_apple_pay_domain",
        {"domain_name": "shop.example.com"},
        "POST",
        "apple-pay/domains",
        {"domain_name": "shop.example.com"},
        "status",
    ),
]


class TestPlatform:
    @pytest.mark.parametrize("capability,params,method,path,body,key", PLATFORM_CALLS)
    def test_call(self, capability, params, method, path, body, key):
        result, (got_method, url, kwargs) = _run(capability, params, {key: "x"})
        assert (got_method, url) == (method, f"{PRODUCTION_BASE}/v2/{path}")
        if body is None:
            assert "json" not in kwargs
        else:
            assert kwargs["json"] == body
        assert result == {key: "x"}

    def test_search_events(self):
        result, (method, url, kwargs) = _run(
            "square.search_events",
            {
                "event_types": ["payment.created"],
                "begin_time": "2026-10-01T00:00:00Z",
                "end_time": "2026-10-02T00:00:00Z",
                "sort_order": "ASC",
                "limit": 1000,
            },
            {"events": [{"event_id": "e1"}], "metadata": [{}], "cursor": "c"},
        )
        assert (method, url) == ("POST", f"{PRODUCTION_BASE}/v2/events")
        assert kwargs["json"] == {
            "limit": 100,
            "query": {
                "filter": {
                    "event_types": ["payment.created"],
                    "created_at": {
                        "start_at": "2026-10-01T00:00:00Z",
                        "end_at": "2026-10-02T00:00:00Z",
                    },
                },
                "sort": {"field": "DEFAULT", "order": "ASC"},
            },
        }
        assert result == {
            "events": [{"event_id": "e1"}],
            "metadata": [{}],
            "cursor": "c",
        }

    def test_list_event_types_keeps_header_version_separate(self):
        result, (_, url, kwargs) = _run(
            "square.list_event_types",
            {"event_api_version": "2026-01-22"},
            {"event_types": ["payment.created"]},
        )
        assert url == f"{PRODUCTION_BASE}/v2/events/types"
        assert kwargs["params"] == {"api_version": "2026-01-22"}
        assert kwargs["headers"]["Square-Version"] == DEFAULT_API_VERSION
        assert result == {"event_types": ["payment.created"], "metadata": []}

    @pytest.mark.parametrize(
        "capability,path,flag",
        [
            ("square.enable_events", "enable", "enabled"),
            ("square.disable_events", "disable", "disabled"),
        ],
    )
    def test_toggle_events(self, capability, path, flag):
        result, (method, url, kwargs) = _run(capability, {}, {})
        assert (method, url) == ("PUT", f"{PRODUCTION_BASE}/v2/events/{path}")
        assert "json" not in kwargs
        assert result == {flag: True, "errors": []}

    def test_delete_snippet(self):
        result, (method, url, _) = _run("square.delete_snippet", {"site_id": "s1"}, {})
        assert (method, url) == ("DELETE", f"{PRODUCTION_BASE}/v2/sites/s1/snippet")
        assert result == {"deleted": True, "errors": []}

    def test_list_channels(self):
        result, (_, url, kwargs) = _run(
            "square.list_channels",
            {"reference_type": "LOCATION", "status": "ACTIVE", "limit": 7},
            {"channels": [{"id": "ch1"}]},
        )
        assert url == f"{PRODUCTION_BASE}/v2/channels"
        assert kwargs["params"] == {
            "reference_type": "LOCATION",
            "status": "ACTIVE",
            "limit": "7",
        }
        assert result == {"channels": [{"id": "ch1"}], "cursor": None}

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("square.list_channels", {}),
            ("square.get_channel", {"channel_id": "ch1"}),
            ("square.bulk_get_channels", {"channel_ids": ["ch1"]}),
        ],
    )
    def test_channels_raise_version_floor(self, capability, params):
        _, (_, _, kwargs) = _run(capability, params, {})
        assert kwargs["headers"]["Square-Version"] == "2025-10-16"

    def test_bank_account_writes_raise_version_floor(self):
        _, (_, _, kwargs) = _run(
            "square.disable_bank_account", {"bank_account_id": "ba1"}, {}
        )
        assert kwargs["headers"]["Square-Version"] == "2026-09-16"


# ---- newer filters on existing capabilities --------------------------------


class TestNewerFilters:
    def test_list_payments_card_and_update_filters(self):
        _, (_, _, kwargs) = _run(
            "square.list_payments",
            {
                "last_4": "4242",
                "card_brand": "VISA",
                "total": 1500,
                "is_offline_payment": False,
                "updated_at_begin_time": "2026-10-01T00:00:00Z",
                "sort_field": "UPDATED_AT",
            },
            {"payments": []},
        )
        assert kwargs["params"] == {
            "last_4": "4242",
            "card_brand": "VISA",
            "total": "1500",
            "is_offline_payment": "false",
            "updated_at_begin_time": "2026-10-01T00:00:00Z",
            "sort_field": "UPDATED_AT",
        }

    @pytest.mark.parametrize(
        "capability,param,version",
        [
            ("square.list_payments", "updated_at_begin_time", "2024-12-18"),
            ("square.list_payments", "sort_field", "2024-12-18"),
            ("square.list_refunds", "updated_at_end_time", "2025-02-20"),
            ("square.list_refunds", "sort_field", "2025-02-20"),
        ],
    )
    def test_updated_at_filters_raise_version_floor(self, capability, param, version):
        _, (_, _, kwargs) = _run(capability, {param: "UPDATED_AT"}, {})
        assert kwargs["headers"]["Square-Version"] == version

    @pytest.mark.parametrize(
        "capability", ["square.list_payments", "square.list_refunds"]
    )
    def test_plain_lists_keep_the_pinned_version(self, capability):
        _, (_, _, kwargs) = _run(capability, {}, {})
        assert kwargs["headers"]["Square-Version"] == DEFAULT_API_VERSION

    def test_explicit_api_version_beats_filter_floor(self):
        _, (_, _, kwargs) = _run(
            "square.list_refunds",
            {"sort_field": "UPDATED_AT", "api_version": "2026-01-22"},
            {},
        )
        assert kwargs["headers"]["Square-Version"] == "2026-01-22"

    def test_refund_payment_extra_fields(self):
        _, (_, _, kwargs) = _run(
            "square.refund_payment",
            {
                "payment_id": "p1",
                "amount_money": {"amount": 100, "currency": "USD"},
                "payment_version_token": "vt",
                "location_id": "L1",
                "cash_details": {"seller_supplied_money": {"amount": 100}},
            },
            {"refund": {"id": "r1"}},
        )
        body = kwargs["json"]
        assert body["payment_version_token"] == "vt"
        assert body["location_id"] == "L1"
        assert body["cash_details"] == {"seller_supplied_money": {"amount": 100}}

    def test_list_customers_count(self):
        result, (_, _, kwargs) = _run(
            "square.list_customers", {"count": True}, {"customers": [], "count": 42}
        )
        assert kwargs["params"] == {"count": "true"}
        assert result == {"customers": [], "cursor": None, "count": 42}

    def test_list_refunds_updated_filter(self):
        _, (_, _, kwargs) = _run(
            "square.list_refunds",
            {"updated_at_end_time": "2026-10-01T00:00:00Z", "sort_field": "UPDATED_AT"},
            {"refunds": []},
        )
        assert kwargs["params"] == {
            "updated_at_end_time": "2026-10-01T00:00:00Z",
            "sort_field": "UPDATED_AT",
        }

    def test_list_bank_accounts_by_customer(self):
        _, (_, _, kwargs) = _run(
            "square.list_bank_accounts", {"customer_id": "C1"}, {"bank_accounts": []}
        )
        assert kwargs["params"] == {"customer_id": "C1"}

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("square.search_catalog_items", {}),
            ("square.batch_get_catalog_objects", {"object_ids": ["o1"]}),
            ("square.search_catalog_objects", {}),
        ],
    )
    def test_include_options(self, capability, params):
        options = {"include": ["INCLUDE_NESTED_MODIFIERS"]}
        included = {"nested_modifiers": [{"id": "ml1", "type": "MODIFIER_LIST"}]}
        result, (_, _, kwargs) = _run(
            capability,
            {**params, "include_options": options},
            {"objects": [], "included_resources": included},
        )
        assert kwargs["json"]["include_options"] == options
        assert result["included_resources"] == included

    def test_include_options_schema_is_an_object(self):
        for capability_id in (
            "square.search_catalog_items",
            "square.batch_get_catalog_objects",
            "square.search_catalog_objects",
        ):
            schema = _capability(capability_id)["parameter_schema"]
            options = schema["properties"]["include_options"]
            assert options["type"] == "object"
            assert options["properties"]["include"]["items"]["enum"] == [
                "INCLUDE_NESTED_MODIFIERS",
                "INCLUDE_ANCESTOR_MODIFIERS",
            ]

    def test_inventory_changes_reason_filter(self):
        reason = {"type": "CUSTOM", "custom_reason_id": "R1"}
        _, (_, _, kwargs) = _run(
            "square.batch_retrieve_inventory_changes",
            {"reason_ids": [reason]},
            {"changes": []},
        )
        assert kwargs["json"] == {"reason_ids": [reason]}
