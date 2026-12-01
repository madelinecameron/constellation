"""Tests for the EasyPost adapter."""

import pytest
import requests
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, EasyPostAdapter
from capabilities import CAPABILITIES


CREDS = {"access_token": "EZTK_test_key"}


def _adapter_with(session) -> EasyPostAdapter:
    adapter = EasyPostAdapter()
    bound = session
    adapter._http_factory = lambda session=None, retry=True: HTTPClient(
        base_url=API_BASE, session=bound, max_retries=0, backoff_base=0, backoff_max=0
    )
    return adapter


class TestVerify:
    def test_success_makes_one_request(self):
        session = fake_session(
            [FakeResponse(200, json_body={"addresses": [], "has_more": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "easypost.list_addresses"
        session.request.assert_called_once()
        call = session.request.call_args
        assert call.args == ("GET", f"{API_BASE}/addresses")
        assert call.kwargs["params"] == {"page_size": 1}

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": {"message": "unauthorized"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        session.request.assert_called_once()

    def test_probe_is_declared_and_not_destructive(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "easypost.list_addresses"
        )
        assert not cap.get("destructive")


class TestErrorMapping:
    def test_401_raises_invalid_token(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": {"message": "unauthorized"}})]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("easypost.get_shipment", {"shipment_id": "shp_1"}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_404_raises_not_found(self):
        session = fake_session(
            [FakeResponse(404, json_body={"error": {"message": "not found"}})]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "easypost.get_shipment", {"shipment_id": "shp_missing"}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    def test_429_raises_rate_limited(self):
        session = fake_session(
            [FakeResponse(429, json_body={"error": {"message": "slow down"}})]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("easypost.get_shipment", {"shipment_id": "shp_1"}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_500_raises_upstream(self):
        session = fake_session([FakeResponse(500)])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("easypost.get_shipment", {"shipment_id": "shp_1"}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_400_raises_bad_request_with_message(self):
        session = fake_session(
            [FakeResponse(422, json_body={"error": {"message": "weight is required"}})]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("easypost.create_parcel", {"weight": 8.0}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert "weight is required" in exc.value.message

    def test_unknown_capability(self):
        adapter = EasyPostAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("easypost.nope", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_api_key(self):
        adapter = EasyPostAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("easypost.list_shipments", {}, {})
        assert exc.value.code == BAD_REQUEST


class TestCreateAddress:
    def test_creates_address(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "adr_1",
                        "street1": "1 Infinite Loop",
                        "city": "Cupertino",
                        "state": "CA",
                        "zip": "95014",
                        "country": "US",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "easypost.create_address",
            {
                "street1": "1 Infinite Loop",
                "city": "Cupertino",
                "state": "CA",
                "zip": "95014",
                "country": "US",
                "verify": True,
            },
            CREDS,
        )
        assert result["address"]["id"] == "adr_1"

        kwargs = session.request.call_args.kwargs
        assert kwargs["auth"].username == "EZTK_test_key"
        assert kwargs["auth"].password == ""
        assert kwargs["json"]["verify"] is True
        assert "verify" not in kwargs["json"]["address"]
        assert "verify_strict" not in kwargs["json"]

    def test_verify_strict_is_top_level(self):
        session = fake_session([FakeResponse(200, json_body={"id": "adr_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "easypost.create_address",
            {"street1": "1 Main St", "verify_strict": True},
            CREDS,
        )
        sent = session.request.call_args.kwargs["json"]
        assert sent == {"address": {"street1": "1 Main St"}, "verify_strict": True}

    def test_missing_street1(self):
        adapter = EasyPostAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("easypost.create_address", {"city": "X"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestVerifyAddress:
    def test_verifies_address(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "address": {
                            "id": "adr_1",
                            "verifications": {"delivery": {"success": True}},
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "easypost.verify_address", {"address_id": "adr_1"}, CREDS
        )
        assert result["address"]["id"] == "adr_1"
        url = session.request.call_args.args[1]
        assert "/addresses/adr_1/verify" in url

    def test_missing_address_id(self):
        adapter = EasyPostAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("easypost.verify_address", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListAddresses:
    def test_lists_addresses(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "addresses": [{"id": "adr_1"}, {"id": "adr_2"}],
                        "has_more": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("easypost.list_addresses", {"page_size": 10}, CREDS)
        assert len(result["addresses"]) == 2
        assert result["has_more"] is False


class TestCreateParcel:
    def test_creates_parcel(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "prcl_1", "weight": 8.0, "length": 10})]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "easypost.create_parcel",
            {"length": 10, "width": 6, "height": 4, "weight": 8.0},
            CREDS,
        )
        assert result["parcel"]["id"] == "prcl_1"

    def test_missing_weight(self):
        adapter = EasyPostAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("easypost.create_parcel", {"length": 10}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateShipment:
    def test_creates_shipment_with_ids(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "shp_1",
                        "rates": [
                            {"id": "rate_1", "carrier": "USPS", "service": "Priority"}
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "easypost.create_shipment",
            {
                "to_address": "adr_1",
                "from_address": "adr_2",
                "parcel": "prcl_1",
                "options": {"label_format": "PDF"},
            },
            CREDS,
        )
        assert result["shipment"]["id"] == "shp_1"
        assert len(result["shipment"]["rates"]) == 1

        body = session.request.call_args.kwargs["json"]["shipment"]
        assert body["to_address"] == {"id": "adr_1"}
        assert body["from_address"] == {"id": "adr_2"}
        assert body["parcel"] == {"id": "prcl_1"}
        assert body["options"] == {"label_format": "PDF"}

    def test_creates_shipment_inline(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "shp_2", "rates": []})]
        )
        adapter = _adapter_with(session)

        inline_to = {
            "street1": "1 Apple Park Way",
            "city": "Cupertino",
            "state": "CA",
            "zip": "95014",
            "country": "US",
        }
        result = adapter.execute(
            "easypost.create_shipment",
            {
                "to_address": inline_to,
                "from_address": "adr_from",
                "parcel": {"length": 10, "width": 6, "height": 4, "weight": 8.0},
            },
            CREDS,
        )
        assert result["shipment"]["id"] == "shp_2"

        body = session.request.call_args.kwargs["json"]["shipment"]
        assert body["to_address"] == inline_to  # inline preserved
        assert body["from_address"] == {"id": "adr_from"}

    def test_missing_required(self):
        adapter = EasyPostAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "easypost.create_shipment",
                {"to_address": "adr_1", "from_address": "adr_2"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestBuyShipment:
    def test_buys_shipment(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "shp_1",
                        "postage_label": {"label_url": "https://e.com/x.pdf"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "easypost.buy_shipment",
            {"shipment_id": "shp_1", "rate_id": "rate_1", "insurance": 50.0},
            CREDS,
        )
        assert result["shipment"]["postage_label"]["label_url"].endswith(".pdf")

        kwargs = session.request.call_args.kwargs
        assert kwargs["json"] == {"rate": {"id": "rate_1"}, "insurance": 50.0}

    def test_missing_rate_id(self):
        adapter = EasyPostAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("easypost.buy_shipment", {"shipment_id": "shp_1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetShipment:
    def test_gets_shipment(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "shp_1", "status": "purchased"})]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "easypost.get_shipment", {"shipment_id": "shp_1"}, CREDS
        )
        assert result["shipment"]["status"] == "purchased"


class TestListShipments:
    def test_lists_shipments(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "shipments": [{"id": "shp_1"}, {"id": "shp_2"}],
                        "has_more": True,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "easypost.list_shipments",
            {"page_size": 25, "purchased": True},
            CREDS,
        )
        assert len(result["shipments"]) == 2
        assert result["has_more"] is True

        kwargs = session.request.call_args.kwargs
        assert kwargs["params"] == {"page_size": 25, "purchased": True}


class TestRefundShipment:
    def test_refunds_shipment(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "shp_1", "refund_status": "submitted"})]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "easypost.refund_shipment", {"shipment_id": "shp_1"}, CREDS
        )
        assert result["shipment"]["refund_status"] == "submitted"


class TestTrackShipment:
    def test_track_by_tracker_id(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "trk_1", "status": "in_transit"})]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "easypost.track_shipment", {"tracker_id": "trk_1"}, CREDS
        )
        assert result["tracker"]["status"] == "in_transit"

        # Should be a GET (method is the first positional arg to session.request)
        assert session.request.call_args.args[0] == "GET"

    def test_track_by_code(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "trk_2", "status": "pre_transit"})]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "easypost.track_shipment",
            {"tracking_code": "9405511899223197428490", "carrier": "USPS"},
            CREDS,
        )
        assert result["tracker"]["id"] == "trk_2"

        body = session.request.call_args.kwargs["json"]["tracker"]
        assert body["tracking_code"] == "9405511899223197428490"
        assert body["carrier"] == "USPS"

    def test_missing_both(self):
        adapter = EasyPostAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("easypost.track_shipment", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListTrackers:
    def test_lists_trackers(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "trackers": [{"id": "trk_1"}, {"id": "trk_2"}],
                        "has_more": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "easypost.list_trackers", {"tracking_code": "1Z"}, CREDS
        )
        assert len(result["trackers"]) == 2
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["tracking_code"] == "1Z"


class TestListCarrierAccounts:
    def test_lists_bare_array(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"id": "ca_1", "type": "UpsAccount"},
                        {"id": "ca_2", "type": "FedExAccount"},
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("easypost.list_carrier_accounts", {}, CREDS)
        assert len(result["carrier_accounts"]) == 2
        assert result["carrier_accounts"][0]["id"] == "ca_1"


class TestCreatePickup:
    def test_creates_pickup(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "pickup_1", "status": "scheduled"})]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "easypost.create_pickup",
            {
                "shipment_id": "shp_1",
                "address": "adr_1",
                "min_datetime": "2026-05-20T09:00:00Z",
                "max_datetime": "2026-05-20T17:00:00Z",
                "instructions": "Leave at front desk",
            },
            CREDS,
        )
        assert result["pickup"]["status"] == "scheduled"

        body = session.request.call_args.kwargs["json"]["pickup"]
        assert body["shipment"] == {"id": "shp_1"}
        assert body["address"] == {"id": "adr_1"}
        assert body["instructions"] == "Leave at front desk"

    def test_missing_required(self):
        adapter = EasyPostAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "easypost.create_pickup",
                {"shipment_id": "shp_1", "address": "adr_1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


def _last_call(session):
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


ADDR = {"street1": "1 Main St", "city": "SF", "state": "CA", "zip": "94107"}

# (capability, params, response body, method, path, sent json, sent query, result key, expected)
ENDPOINT_CASES = [
    (
        "easypost.create_and_verify_address",
        {**ADDR, "residential": True},
        {"address": {"id": "adr_1"}},
        "POST",
        "/addresses/create_and_verify",
        {"address": {**ADDR, "residential": True}},
        None,
        "address",
        {"id": "adr_1"},
    ),
    (
        "easypost.get_address",
        {"address_id": "adr_1"},
        {"id": "adr_1"},
        "GET",
        "/addresses/adr_1",
        None,
        None,
        "address",
        {"id": "adr_1"},
    ),
    (
        "easypost.get_parcel",
        {"parcel_id": "prcl_1"},
        {"id": "prcl_1"},
        "GET",
        "/parcels/prcl_1",
        None,
        None,
        "parcel",
        {"id": "prcl_1"},
    ),
    (
        "easypost.create_customs_item",
        {"description": "Tee", "quantity": 1, "weight": 5, "value": 10, "eccn": "X"},
        {"id": "cstitem_1"},
        "POST",
        "/customs_items",
        {
            "customs_item": {
                "description": "Tee",
                "quantity": 1,
                "weight": 5,
                "value": 10,
                "eccn": "X",
            }
        },
        None,
        "customs_item",
        {"id": "cstitem_1"},
    ),
    (
        "easypost.get_customs_item",
        {"customs_item_id": "cstitem_1"},
        {"id": "cstitem_1"},
        "GET",
        "/customs_items/cstitem_1",
        None,
        None,
        "customs_item",
        {"id": "cstitem_1"},
    ),
    (
        "easypost.create_customs_info",
        {"customs_items": [{"id": "cstitem_1"}], "contents_type": "gift"},
        {"id": "cstinfo_1"},
        "POST",
        "/customs_infos",
        {
            "customs_info": {
                "customs_items": [{"id": "cstitem_1"}],
                "contents_type": "gift",
            }
        },
        None,
        "customs_info",
        {"id": "cstinfo_1"},
    ),
    (
        "easypost.get_customs_info",
        {"customs_info_id": "cstinfo_1"},
        {"id": "cstinfo_1"},
        "GET",
        "/customs_infos/cstinfo_1",
        None,
        None,
        "customs_info",
        {"id": "cstinfo_1"},
    ),
    (
        "easypost.create_and_buy_shipment",
        {
            "to_address": "adr_1",
            "from_address": "adr_2",
            "parcel": "prcl_1",
            "carrier_accounts": ["ca_1"],
            "service": "Priority",
            "insurance": "50",
        },
        {"id": "shp_1", "postage_label": {"label_url": "u"}},
        "POST",
        "/shipments",
        {
            "shipment": {
                "to_address": {"id": "adr_1"},
                "from_address": {"id": "adr_2"},
                "parcel": {"id": "prcl_1"},
                "carrier_accounts": ["ca_1"],
                "service": "Priority",
                "insurance": "50",
            }
        },
        None,
        "shipment",
        {"id": "shp_1", "postage_label": {"label_url": "u"}},
    ),
    (
        "easypost.convert_shipment_label",
        {"shipment_id": "shp_1", "file_format": "ZPL"},
        {"id": "shp_1"},
        "GET",
        "/shipments/shp_1/label",
        None,
        {"file_format": "ZPL"},
        "shipment",
        {"id": "shp_1"},
    ),
    (
        "easypost.insure_shipment",
        {"shipment_id": "shp_1", "amount": "200.00"},
        {"id": "shp_1", "insurance": "200.00"},
        "POST",
        "/shipments/shp_1/insure",
        {"amount": "200.00"},
        None,
        "shipment",
        {"id": "shp_1", "insurance": "200.00"},
    ),
    (
        "easypost.regenerate_rates",
        {"shipment_id": "shp_1"},
        {"rates": [{"id": "rate_2"}]},
        "POST",
        "/shipments/shp_1/rerate",
        None,
        None,
        "rates",
        [{"id": "rate_2"}],
    ),
    (
        "easypost.generate_shipment_form",
        {"shipment_id": "shp_1", "type": "return_packing_slip", "barcode": "RMA1"},
        {"id": "shp_1", "forms": [{"form_type": "return_packing_slip"}]},
        "POST",
        "/shipments/shp_1/forms",
        {"form": {"type": "return_packing_slip", "barcode": "RMA1"}},
        None,
        "shipment",
        {"id": "shp_1", "forms": [{"form_type": "return_packing_slip"}]},
    ),
    (
        "easypost.get_rate",
        {"rate_id": "rate_1"},
        {"id": "rate_1", "rate": "7.50"},
        "GET",
        "/rates/rate_1",
        None,
        None,
        "rate",
        {"id": "rate_1", "rate": "7.50"},
    ),
    (
        "easypost.get_stateless_rates",
        {
            "to_address": ADDR,
            "from_address": "adr_2",
            "parcel": {"weight": 4},
            "service": "Priority",
        },
        {"rates": [{"carrier": "USPS"}]},
        "POST",
        "https://api.easypost.com/beta/rates",
        {
            "shipment": {
                "to_address": ADDR,
                "from_address": {"id": "adr_2"},
                "parcel": {"weight": 4},
                "service": "Priority",
            }
        },
        None,
        "rates",
        [{"carrier": "USPS"}],
    ),
    (
        "easypost.get_smartrates",
        {"shipment_id": "shp_1"},
        {"result": [{"id": "rate_1", "time_in_transit": {"percentile_50": 2}}]},
        "GET",
        "/shipments/shp_1/smartrate",
        None,
        None,
        "rates",
        [{"id": "rate_1", "time_in_transit": {"percentile_50": 2}}],
    ),
    (
        "easypost.estimate_delivery_date",
        {"shipment_id": "shp_1", "planned_ship_date": "2026-11-02"},
        {"rates": [{"rate": {"id": "rate_1"}}]},
        "GET",
        "/shipments/shp_1/smartrate/delivery_date",
        None,
        {"planned_ship_date": "2026-11-02"},
        "rates",
        [{"rate": {"id": "rate_1"}}],
    ),
    (
        "easypost.recommend_ship_date",
        {"shipment_id": "shp_1", "desired_delivery_date": "2026-11-05"},
        {"rates": [{"rate": {"id": "rate_1"}}]},
        "GET",
        "/shipments/shp_1/smartrate/precision_shipping",
        None,
        {"desired_delivery_date": "2026-11-05"},
        "rates",
        [{"rate": {"id": "rate_1"}}],
    ),
    (
        "easypost.estimate_deliver_by",
        {
            "from_zip": "10001",
            "to_zip": "10002",
            "planned_ship_date": "2026-11-02",
            "carriers": ["UPS"],
        },
        {"results": [{"carrier": "UPS"}]},
        "POST",
        "/smartrate/deliver_by",
        {
            "from_zip": "10001",
            "to_zip": "10002",
            "planned_ship_date": "2026-11-02",
            "carriers": ["UPS"],
        },
        None,
        "estimate",
        {"results": [{"carrier": "UPS"}]},
    ),
    (
        "easypost.estimate_deliver_on",
        {
            "from_zip": "10001",
            "to_zip": "10002",
            "desired_delivery_date": "2026-11-05",
            "carriers": ["USPS"],
            "saturday_delivery": True,
        },
        {"results": []},
        "POST",
        "/smartrate/deliver_on",
        {
            "from_zip": "10001",
            "to_zip": "10002",
            "desired_delivery_date": "2026-11-05",
            "carriers": ["USPS"],
            "saturday_delivery": True,
        },
        None,
        "estimate",
        {"results": []},
    ),
    (
        "easypost.get_luma_promise",
        {
            "to_address": "adr_1",
            "from_address": "adr_2",
            "parcel": "prcl_1",
            "ruleset_name": "fast",
            "planned_ship_date": "2026-11-02",
        },
        {"luma_info": {"luma_selected_rate": {"id": "rate_1"}}},
        "POST",
        "/luma/promise",
        {
            "shipment": {
                "to_address": {"id": "adr_1"},
                "from_address": {"id": "adr_2"},
                "parcel": {"id": "prcl_1"},
                "ruleset_name": "fast",
                "planned_ship_date": "2026-11-02",
            }
        },
        None,
        "luma_info",
        {"luma_selected_rate": {"id": "rate_1"}},
    ),
    (
        "easypost.create_and_buy_luma_shipment",
        {
            "to_address": "adr_1",
            "from_address": "adr_2",
            "parcel": "prcl_1",
            "ruleset_name": "fast",
            "planned_ship_date": "2026-11-02",
            "persist_label": True,
        },
        {"id": "shp_1"},
        "POST",
        "/shipments/luma",
        {
            "shipment": {
                "to_address": {"id": "adr_1"},
                "from_address": {"id": "adr_2"},
                "parcel": {"id": "prcl_1"},
                "ruleset_name": "fast",
                "planned_ship_date": "2026-11-02",
                "persist_label": True,
            }
        },
        None,
        "shipment",
        {"id": "shp_1"},
    ),
    (
        "easypost.buy_shipment_luma",
        {
            "shipment_id": "shp_1",
            "ruleset_name": "fast",
            "planned_ship_date": "2026-11-02",
            "deliver_by_date": "2026-11-04",
        },
        {"id": "shp_1"},
        "POST",
        "/shipments/shp_1/luma",
        {
            "ruleset_name": "fast",
            "planned_ship_date": "2026-11-02",
            "deliver_by_date": "2026-11-04",
        },
        None,
        "shipment",
        {"id": "shp_1"},
    ),
    (
        "easypost.get_trackers_batch",
        {"tracking_codes": ["EZ1", "EZ2"]},
        {"trackers": [{"id": "trk_1"}, {"id": "trk_2"}], "has_more": False},
        "POST",
        "/trackers/batch",
        {"tracking_codes": ["EZ1", "EZ2"]},
        None,
        "trackers",
        [{"id": "trk_1"}, {"id": "trk_2"}],
    ),
    (
        "easypost.delete_tracker",
        {"tracker_id": "trk_1"},
        {"success": True},
        "DELETE",
        "/trackers/trk_1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "easypost.create_batch",
        {"shipments": ["shp_1", {"to_address": "adr_1"}], "reference": "b1"},
        {"id": "batch_1", "state": "creating"},
        "POST",
        "/batches",
        {
            "batch": {
                "reference": "b1",
                "shipments": [{"id": "shp_1"}, {"to_address": "adr_1"}],
            }
        },
        None,
        "batch",
        {"id": "batch_1", "state": "creating"},
    ),
    (
        "easypost.list_batches",
        {"page_size": 5, "sort": "asc"},
        {"batches": [{"id": "batch_1"}], "has_more": True},
        "GET",
        "/batches",
        None,
        {"page_size": 5, "sort": "asc"},
        "batches",
        [{"id": "batch_1"}],
    ),
    (
        "easypost.get_batch",
        {"batch_id": "batch_1"},
        {"id": "batch_1"},
        "GET",
        "/batches/batch_1",
        None,
        None,
        "batch",
        {"id": "batch_1"},
    ),
    (
        "easypost.add_batch_shipments",
        {"batch_id": "batch_1", "shipment_ids": ["shp_1", "shp_2"]},
        {"id": "batch_1", "num_shipments": 2},
        "POST",
        "/batches/batch_1/add_shipments",
        {"shipments": [{"id": "shp_1"}, {"id": "shp_2"}]},
        None,
        "batch",
        {"id": "batch_1", "num_shipments": 2},
    ),
    (
        "easypost.remove_batch_shipments",
        {"batch_id": "batch_1", "shipment_ids": ["shp_1"]},
        {"id": "batch_1", "num_shipments": 1},
        "POST",
        "/batches/batch_1/remove_shipments",
        {"shipments": [{"id": "shp_1"}]},
        None,
        "batch",
        {"id": "batch_1", "num_shipments": 1},
    ),
    (
        "easypost.buy_batch",
        {"batch_id": "batch_1"},
        {"id": "batch_1", "state": "purchasing"},
        "POST",
        "/batches/batch_1/buy",
        None,
        None,
        "batch",
        {"id": "batch_1", "state": "purchasing"},
    ),
    (
        "easypost.generate_batch_label",
        {"batch_id": "batch_1", "file_format": "PDF"},
        {"id": "batch_1", "label_url": None},
        "POST",
        "/batches/batch_1/label",
        {"file_format": "PDF"},
        None,
        "batch",
        {"id": "batch_1", "label_url": None},
    ),
    (
        "easypost.create_batch_scan_form",
        {"batch_id": "batch_1"},
        {"id": "batch_1", "scan_form": None},
        "POST",
        "/batches/batch_1/scan_form",
        None,
        None,
        "batch",
        {"id": "batch_1", "scan_form": None},
    ),
    (
        "easypost.create_scan_form",
        {"shipment_ids": ["shp_1"]},
        {"id": "sf_1"},
        "POST",
        "/scan_forms",
        {"shipments": [{"id": "shp_1"}]},
        None,
        "scan_form",
        {"id": "sf_1"},
    ),
    (
        "easypost.list_scan_forms",
        {"page_size": 10, "start_datetime": "2026-10-01T00:00:00Z"},
        {"scan_forms": [{"id": "sf_1"}], "has_more": False},
        "GET",
        "/scan_forms",
        None,
        {"page_size": 10, "start_datetime": "2026-10-01T00:00:00Z"},
        "scan_forms",
        [{"id": "sf_1"}],
    ),
    (
        "easypost.get_scan_form",
        {"scan_form_id": "sf_1"},
        {"id": "sf_1"},
        "GET",
        "/scan_forms/sf_1",
        None,
        None,
        "scan_form",
        {"id": "sf_1"},
    ),
    (
        "easypost.buy_pickup",
        {"pickup_id": "pickup_1", "carrier": "UPS", "service": "Same-day Pickup"},
        {"id": "pickup_1", "status": "scheduled"},
        "POST",
        "/pickups/pickup_1/buy",
        {"carrier": "UPS", "service": "Same-day Pickup"},
        None,
        "pickup",
        {"id": "pickup_1", "status": "scheduled"},
    ),
    (
        "easypost.cancel_pickup",
        {"pickup_id": "pickup_1"},
        {"id": "pickup_1", "status": "canceled"},
        "POST",
        "/pickups/pickup_1/cancel",
        None,
        None,
        "pickup",
        {"id": "pickup_1", "status": "canceled"},
    ),
    (
        "easypost.list_pickups",
        {"after_id": "pickup_0"},
        {"pickups": [{"id": "pickup_1"}], "has_more": False},
        "GET",
        "/pickups",
        None,
        {"after_id": "pickup_0"},
        "pickups",
        [{"id": "pickup_1"}],
    ),
    (
        "easypost.get_pickup",
        {"pickup_id": "pickup_1"},
        {"id": "pickup_1"},
        "GET",
        "/pickups/pickup_1",
        None,
        None,
        "pickup",
        {"id": "pickup_1"},
    ),
    (
        "easypost.create_order",
        {
            "to_address": "adr_1",
            "from_address": "adr_2",
            "shipments": [{"parcel": {"weight": 3}}],
            "reference": "o1",
        },
        {"id": "order_1", "rates": []},
        "POST",
        "/orders",
        {
            "order": {
                "to_address": {"id": "adr_1"},
                "from_address": {"id": "adr_2"},
                "shipments": [{"parcel": {"weight": 3}}],
                "reference": "o1",
            }
        },
        None,
        "order",
        {"id": "order_1", "rates": []},
    ),
    (
        "easypost.create_and_buy_order",
        {
            "to_address": "adr_1",
            "from_address": "adr_2",
            "shipments": [{"parcel": {"weight": 3}}],
            "carrier_accounts": ["ca_1"],
            "service": "Priority",
        },
        {"id": "order_1"},
        "POST",
        "/orders",
        {
            "order": {
                "to_address": {"id": "adr_1"},
                "from_address": {"id": "adr_2"},
                "shipments": [{"parcel": {"weight": 3}}],
                "carrier_accounts": ["ca_1"],
                "service": "Priority",
            }
        },
        None,
        "order",
        {"id": "order_1"},
    ),
    (
        "easypost.get_order",
        {"order_id": "order_1"},
        {"id": "order_1"},
        "GET",
        "/orders/order_1",
        None,
        None,
        "order",
        {"id": "order_1"},
    ),
    (
        "easypost.buy_order",
        {"order_id": "order_1", "carrier": "FedEx", "service": "FEDEX_GROUND"},
        {"id": "order_1"},
        "POST",
        "/orders/order_1/buy",
        {"carrier": "FedEx", "service": "FEDEX_GROUND"},
        None,
        "order",
        {"id": "order_1"},
    ),
    (
        "easypost.create_refund",
        {"carrier": "USPS", "tracking_codes": ["EZ1"]},
        [{"id": "rfnd_1", "status": "submitted"}],
        "POST",
        "/refunds",
        {"refund": {"carrier": "USPS", "tracking_codes": ["EZ1"]}},
        None,
        "refunds",
        [{"id": "rfnd_1", "status": "submitted"}],
    ),
    (
        "easypost.list_refunds",
        {"page_size": 20},
        {"refunds": [{"id": "rfnd_1"}], "has_more": False},
        "GET",
        "/refunds",
        None,
        {"page_size": 20},
        "refunds",
        [{"id": "rfnd_1"}],
    ),
    (
        "easypost.get_refund",
        {"refund_id": "rfnd_1"},
        {"id": "rfnd_1"},
        "GET",
        "/refunds/rfnd_1",
        None,
        None,
        "refund",
        {"id": "rfnd_1"},
    ),
    (
        "easypost.create_insurance",
        {
            "tracking_code": "EZ1",
            "carrier": "USPS",
            "amount": "100.00",
            "to_address": "adr_1",
        },
        {"id": "ins_1"},
        "POST",
        "/insurances",
        {
            "insurance": {
                "tracking_code": "EZ1",
                "carrier": "USPS",
                "amount": "100.00",
                "to_address": {"id": "adr_1"},
            }
        },
        None,
        "insurance",
        {"id": "ins_1"},
    ),
    (
        "easypost.list_insurances",
        {"before_id": "ins_9"},
        {"insurances": [{"id": "ins_1"}], "has_more": False},
        "GET",
        "/insurances",
        None,
        {"before_id": "ins_9"},
        "insurances",
        [{"id": "ins_1"}],
    ),
    (
        "easypost.get_insurance",
        {"insurance_id": "ins_1"},
        {"id": "ins_1"},
        "GET",
        "/insurances/ins_1",
        None,
        None,
        "insurance",
        {"id": "ins_1"},
    ),
    (
        "easypost.refund_insurance",
        {"insurance_id": "ins_1"},
        {"id": "ins_1", "status": "cancelled"},
        "POST",
        "/insurances/ins_1/refund",
        None,
        None,
        "insurance",
        {"id": "ins_1", "status": "cancelled"},
    ),
    (
        "easypost.create_claim",
        {
            "tracking_code": "EZ1",
            "type": "damage",
            "amount": "100.00",
            "description": "Crushed",
            "contact_email": "a@example.com",
            "supporting_documentation_attachments": ["aGk="],
        },
        {"id": "clm_1"},
        "POST",
        "/claims",
        {
            "tracking_code": "EZ1",
            "type": "damage",
            "amount": "100.00",
            "description": "Crushed",
            "contact_email": "a@example.com",
            "supporting_documentation_attachments": ["aGk="],
        },
        None,
        "claim",
        {"id": "clm_1"},
    ),
    (
        "easypost.list_claims",
        {"type": "loss", "status": "submitted"},
        {"claims": [{"id": "clm_1"}], "has_more": False},
        "GET",
        "/claims",
        None,
        {"type": "loss", "status": "submitted"},
        "claims",
        [{"id": "clm_1"}],
    ),
    (
        "easypost.get_claim",
        {"claim_id": "clm_1"},
        {"id": "clm_1"},
        "GET",
        "/claims/clm_1",
        None,
        None,
        "claim",
        {"id": "clm_1"},
    ),
    (
        "easypost.cancel_claim",
        {"claim_id": "clm_1"},
        {"id": "clm_1", "status": "cancelled"},
        "POST",
        "/claims/clm_1/cancel",
        None,
        None,
        "claim",
        {"id": "clm_1", "status": "cancelled"},
    ),
    (
        "easypost.list_claim_messages",
        {"claim_id": "clm_1", "page_size": 5, "start_datetime": "ignored"},
        {"messages": [{"body": "hi"}], "has_more": False},
        "GET",
        "/claims/clm_1/messages",
        None,
        {"page_size": 5},
        "messages",
        [{"body": "hi"}],
    ),
    (
        "easypost.create_claim_message",
        {"claim_id": "clm_1", "body": "Receipt attached", "idempotency_key": "k1"},
        {"id": "msg_1"},
        "POST",
        "/claims/clm_1/messages",
        {"body": "Receipt attached", "idempotency_key": "k1"},
        None,
        "message",
        {"id": "msg_1"},
    ),
    (
        "easypost.get_claim_payout_report",
        {"month": "2026-09"},
        {"id": "cpr_1", "claim_count": 2},
        "GET",
        "/claim_payout_reports/2026-09",
        None,
        None,
        "payout_report",
        {"id": "cpr_1", "claim_count": 2},
    ),
    (
        "easypost.list_usps_claims",
        {"claim_type": "lost", "include_children": True},
        {"usps_claims": [{"id": "usc_1"}], "has_more": False},
        "GET",
        "/carrier_claims/usps_claims",
        None,
        {"claim_type": "lost", "include_children": True},
        "usps_claims",
        [{"id": "usc_1"}],
    ),
    (
        "easypost.list_usps_claims_needing_info",
        {"page_size": 50},
        {"usps_claims": [{"id": "usc_1"}], "has_more": True},
        "GET",
        "/carrier_claims/usps_claims/needs_info",
        None,
        {"page_size": 50},
        "usps_claims",
        [{"id": "usc_1"}],
    ),
    (
        "easypost.get_usps_claim",
        {"usps_claim_id": "usc_1"},
        {"id": "usc_1"},
        "GET",
        "/carrier_claims/usps_claims/usc_1",
        None,
        {},
        "usps_claim",
        {"id": "usc_1"},
    ),
    (
        "easypost.create_usps_claim",
        {"tracking_code": "EZ1", "claim_type": "damaged"},
        {"id": "usc_1"},
        "POST",
        "/carrier_claims/usps_claims",
        {"tracking_code": "EZ1", "claim_type": "damaged"},
        None,
        "usps_claim",
        {"id": "usc_1"},
    ),
    (
        "easypost.submit_usps_claim_evidence",
        {"usps_claim_id": "usc_1", "product_value": "25.00"},
        {"id": "usc_1", "product_value": "25.00"},
        "POST",
        "/carrier_claims/usps_claims/usc_1/evidence",
        {"product_value": "25.00"},
        {},
        "usps_claim",
        {"id": "usc_1", "product_value": "25.00"},
    ),
    (
        "easypost.submit_usps_claims_evidence_bulk",
        {"claims": [{"id": "usc_1", "product_value": "25.00"}]},
        {"summary": {"updated": 1}, "usps_claims": [{"id": "usc_1"}]},
        "POST",
        "/carrier_claims/usps_claims/evidence",
        {"claims": [{"id": "usc_1", "product_value": "25.00"}]},
        {},
        "summary",
        {"updated": 1},
    ),
    (
        "easypost.list_events",
        {"page_size": 30},
        {"events": [{"id": "evt_1"}], "has_more": False},
        "GET",
        "/events",
        None,
        {"page_size": 30},
        "events",
        [{"id": "evt_1"}],
    ),
    (
        "easypost.get_event",
        {"event_id": "evt_1"},
        {"id": "evt_1", "description": "tracker.updated"},
        "GET",
        "/events/evt_1",
        None,
        None,
        "event",
        {"id": "evt_1", "description": "tracker.updated"},
    ),
    (
        "easypost.list_event_payloads",
        {"event_id": "evt_1"},
        {"payloads": [{"id": "payload_1"}]},
        "GET",
        "/events/evt_1/payloads",
        None,
        None,
        "payloads",
        [{"id": "payload_1"}],
    ),
    (
        "easypost.get_event_payload",
        {"event_id": "evt_1", "payload_id": "payload_1"},
        {"id": "payload_1", "response_code": 200},
        "GET",
        "/events/evt_1/payloads/payload_1",
        None,
        None,
        "payload",
        {"id": "payload_1", "response_code": 200},
    ),
    (
        "easypost.delete_webhook",
        {"webhook_id": "hook_1"},
        {},
        "DELETE",
        "/webhooks/hook_1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "easypost.create_report",
        {
            "type": "shipment",
            "start_date": "2026-10-01",
            "end_date": "2026-10-15",
            "additional_columns": ["usps_zone"],
        },
        {"id": "shprep_1", "status": "new"},
        "POST",
        "/reports/shipment",
        {
            "start_date": "2026-10-01",
            "end_date": "2026-10-15",
            "additional_columns": ["usps_zone"],
        },
        None,
        "report",
        {"id": "shprep_1", "status": "new"},
    ),
    (
        "easypost.list_reports",
        {"type": "tracker", "page_size": 5},
        {"reports": [{"id": "trkrep_1"}], "has_more": False},
        "GET",
        "/reports/tracker",
        None,
        {"page_size": 5},
        "reports",
        [{"id": "trkrep_1"}],
    ),
    (
        "easypost.get_report",
        {"report_id": "shprep_1"},
        {"id": "shprep_1", "url": "https://e.com/r.csv"},
        "GET",
        "/reports/shprep_1",
        None,
        None,
        "report",
        {"id": "shprep_1", "url": "https://e.com/r.csv"},
    ),
    (
        "easypost.create_end_shipper",
        {**ADDR, "country": "US", "name": "Foo", "phone": "555", "email": "f@e.com"},
        {"id": "es_1"},
        "POST",
        "/end_shippers",
        {
            "address": {
                **ADDR,
                "country": "US",
                "name": "Foo",
                "phone": "555",
                "email": "f@e.com",
            }
        },
        None,
        "end_shipper",
        {"id": "es_1"},
    ),
    (
        "easypost.list_end_shippers",
        {"page_size": 10},
        {"end_shippers": [{"id": "es_1"}], "has_more": False},
        "GET",
        "/end_shippers",
        None,
        {"page_size": 10},
        "end_shippers",
        [{"id": "es_1"}],
    ),
    (
        "easypost.get_end_shipper",
        {"end_shipper_id": "es_1"},
        {"id": "es_1"},
        "GET",
        "/end_shippers/es_1",
        None,
        None,
        "end_shipper",
        {"id": "es_1"},
    ),
    (
        "easypost.update_end_shipper",
        {
            "end_shipper_id": "es_1",
            **ADDR,
            "country": "US",
            "company": "Baz",
            "phone": "555",
            "email": "f@e.com",
        },
        {"id": "es_1"},
        "PUT",
        "/end_shippers/es_1",
        {
            "address": {
                **ADDR,
                "country": "US",
                "company": "Baz",
                "phone": "555",
                "email": "f@e.com",
            }
        },
        None,
        "end_shipper",
        {"id": "es_1"},
    ),
    (
        "easypost.delete_carrier_account",
        {"carrier_account_id": "ca_1"},
        {},
        "DELETE",
        "/carrier_accounts/ca_1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "easypost.list_carrier_types",
        {},
        [{"type": "UpsAccount", "fields": {}}],
        "GET",
        "/carrier_types",
        None,
        None,
        "carrier_types",
        [{"type": "UpsAccount", "fields": {}}],
    ),
    (
        "easypost.get_carrier_metadata",
        {"carriers": ["usps", "ups"], "types": ["service_levels"]},
        {"carriers": [{"name": "usps"}]},
        "GET",
        "/metadata/carriers",
        None,
        {"carriers": "usps,ups", "types": "service_levels"},
        "carriers",
        [{"name": "usps"}],
    ),
    (
        "easypost.get_user",
        {},
        {"id": "user_1", "name": "Me"},
        "GET",
        "/users",
        None,
        None,
        "user",
        {"id": "user_1", "name": "Me"},
    ),
    (
        "easypost.update_user",
        {"user_id": "user_2", "name": "Child", "recharge_threshold": "50.00"},
        {"id": "user_2", "name": "Child"},
        "PATCH",
        "/users/user_2",
        {"user": {"name": "Child", "recharge_threshold": "50.00"}},
        None,
        "user",
        {"id": "user_2", "name": "Child"},
    ),
    (
        "easypost.update_brand",
        {"user_id": "user_1", "color": "#303F9F", "theme": "theme1"},
        {"id": "brd_1", "color": "#303F9F"},
        "PATCH",
        "/users/user_1/brand",
        {"brand": {"color": "#303F9F", "theme": "theme1"}},
        None,
        "brand",
        {"id": "brd_1", "color": "#303F9F"},
    ),
    (
        "easypost.list_child_users",
        {"page_size": 5},
        {"children": [{"id": "user_2"}], "has_more": False},
        "GET",
        "/users/children",
        None,
        {"page_size": 5},
        "children",
        [{"id": "user_2"}],
    ),
    (
        "easypost.delete_child_user",
        {"user_id": "user_2"},
        {},
        "DELETE",
        "/users/user_2",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "easypost.delete_api_key",
        {"api_key_id": "ak_1"},
        {},
        "DELETE",
        "/api_keys/ak_1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "easypost.list_payment_methods",
        {},
        {
            "id": "cust_1",
            "primary_payment_method": {"id": "card_1", "last4": "4242"},
            "secondary_payment_method": None,
        },
        "GET",
        "/payment_methods",
        None,
        None,
        "primary_payment_method",
        {"id": "card_1", "last4": "4242"},
    ),
]


class TestEndpoints:
    @pytest.mark.parametrize(
        "cap,params,body,method,path,sent_json,sent_query,key,expected",
        ENDPOINT_CASES,
        ids=[c[0] for c in ENDPOINT_CASES],
    )
    def test_endpoint(
        self, cap, params, body, method, path, sent_json, sent_query, key, expected
    ):
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)

        result = adapter.execute(cap, params, CREDS)

        sent_method, url, kwargs = _last_call(session)
        assert sent_method == method
        assert url == (path if path.startswith("https://") else f"{API_BASE}{path}")
        assert kwargs["json"] == sent_json
        if sent_query is not None:
            assert kwargs["params"] == sent_query
        assert result[key] == expected


class TestShipmentExtensions:
    def test_create_shipment_return_fields(self):
        session = fake_session([FakeResponse(200, json_body={"id": "shp_r"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "easypost.create_shipment",
            {
                "to_address": "adr_1",
                "from_address": "adr_2",
                "return_address": "adr_3",
                "parcel": "prcl_1",
                "is_return": True,
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]["shipment"]
        assert body["return_address"] == {"id": "adr_3"}
        assert body["is_return"] is True

    def test_buy_shipment_with_end_shipper(self):
        session = fake_session([FakeResponse(200, json_body={"id": "shp_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "easypost.buy_shipment",
            {"shipment_id": "shp_1", "rate_id": "rate_1", "end_shipper_id": "es_1"},
            CREDS,
        )
        assert session.request.call_args.kwargs["json"] == {
            "rate": {"id": "rate_1"},
            "end_shipper_id": "es_1",
        }

    def test_create_and_buy_requires_service(self):
        adapter = EasyPostAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "easypost.create_and_buy_shipment",
                {
                    "to_address": "adr_1",
                    "from_address": "adr_2",
                    "parcel": "prcl_1",
                    "carrier_accounts": ["ca_1"],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_shipments_include_children(self):
        session = fake_session([FakeResponse(200, json_body={"shipments": []})])
        adapter = _adapter_with(session)
        adapter.execute("easypost.list_shipments", {"include_children": True}, CREDS)
        assert session.request.call_args.kwargs["params"] == {"include_children": True}

    def test_list_trackers_date_range(self):
        session = fake_session([FakeResponse(200, json_body={"trackers": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "easypost.list_trackers",
            {"start_datetime": "2026-10-01T00:00:00Z", "carrier": "USPS"},
            CREDS,
        )
        assert session.request.call_args.kwargs["params"] == {
            "start_datetime": "2026-10-01T00:00:00Z",
            "carrier": "USPS",
        }


class TestPathSegments:
    @pytest.mark.parametrize("bad", ["../users", "shp_1/buy", "..", "a?b=1", "a#b"])
    def test_rejects_traversal(self, bad):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("easypost.get_shipment", {"shipment_id": bad}, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_escapes_reference_ids(self):
        session = fake_session([FakeResponse(200, json_body={"id": "pickup_1"})])
        adapter = _adapter_with(session)
        adapter.execute("easypost.get_pickup", {"pickup_id": "order 12&x"}, CREDS)
        assert session.request.call_args.args[1] == f"{API_BASE}/pickups/order%2012%26x"

    def test_host_never_changes(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute("easypost.get_rate", {"rate_id": "https:evil.com"}, CREDS)
        assert session.request.call_args.args[1].startswith(f"{API_BASE}/rates/")

    def test_report_type_validated(self):
        adapter = EasyPostAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("easypost.list_reports", {"type": "../users"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_payout_month_validated(self):
        adapter = EasyPostAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "easypost.get_claim_payout_report", {"month": "2026/09"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestPickupExtensions:
    def test_pickup_for_batch(self):
        session = fake_session([FakeResponse(200, json_body={"id": "pickup_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "easypost.create_pickup",
            {
                "batch_id": "batch_1",
                "address": "adr_1",
                "min_datetime": "2026-11-02T09:00:00Z",
                "max_datetime": "2026-11-02T17:00:00Z",
                "reference": "p1",
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]["pickup"]
        assert body["batch"] == {"id": "batch_1"}
        assert "shipment" not in body
        assert body["reference"] == "p1"


class TestValidation:
    def test_claim_message_needs_body_or_attachments(self):
        adapter = EasyPostAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "easypost.create_claim_message",
                {"claim_id": "clm_1", "idempotency_key": "k"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_end_shipper_needs_name_or_company(self):
        adapter = EasyPostAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "easypost.create_end_shipper",
                {**ADDR, "country": "US", "phone": "555", "email": "f@e.com"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_refund_requires_tracking_codes(self):
        adapter = EasyPostAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "easypost.create_refund",
                {"carrier": "USPS", "tracking_codes": []},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestScrubbing:
    def _account(self):
        return {
            "id": "ca_1",
            "type": "UpsAccount",
            "credentials": {"account_number": "A1", "password": "hunter2"},
            "test_credentials": {"password": "hunter3"},
            "fields": {
                "credentials": {
                    "account_number": {"visibility": "visible", "value": "A1"},
                    "password": {"visibility": "password", "value": "hunter2"},
                    "api_key": {"visibility": "masked", "value": "sk_live"},
                }
            },
        }

    def _assert_scrubbed(self, account):
        assert "credentials" not in account
        assert "test_credentials" not in account
        creds = account["fields"]["credentials"]
        assert creds["account_number"]["value"] == "A1"
        assert creds["password"]["value"] == "***"
        assert creds["api_key"]["value"] == "***"

    def test_list_carrier_accounts_scrubs(self):
        session = fake_session([FakeResponse(200, json_body=[self._account()])])
        adapter = _adapter_with(session)
        result = adapter.execute("easypost.list_carrier_accounts", {}, CREDS)
        self._assert_scrubbed(result["carrier_accounts"][0])

    def test_get_carrier_account_scrubs(self):
        session = fake_session([FakeResponse(200, json_body=self._account())])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "easypost.get_carrier_account", {"carrier_account_id": "ca_1"}, CREDS
        )
        assert session.request.call_args.args[:2] == (
            "GET",
            f"{API_BASE}/carrier_accounts/ca_1",
        )
        self._assert_scrubbed(result["carrier_account"])

    def test_create_carrier_account(self):
        session = fake_session([FakeResponse(200, json_body=self._account())])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "easypost.create_carrier_account",
            {
                "type": "CanadaPostAccount",
                "description": "Canada Post",
                "credentials": {"account_number": "A1", "password": "hunter2"},
            },
            CREDS,
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/carrier_accounts")
        assert kwargs["json"]["carrier_account"]["type"] == "CanadaPostAccount"
        assert kwargs["json"]["carrier_account"]["credentials"]["password"] == "hunter2"
        self._assert_scrubbed(result["carrier_account"])

    @pytest.mark.parametrize(
        "carrier_type", ["UpsAccount", "FedexAccount", "UspsShipAccount"]
    )
    def test_create_carrier_account_rejects_custom_workflow(self, carrier_type):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "easypost.create_carrier_account",
                {"type": carrier_type, "credentials": {"account_number": "A1"}},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert carrier_type in exc.value.message
        session.request.assert_not_called()

    def test_update_carrier_account(self):
        session = fake_session([FakeResponse(200, json_body=self._account())])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "easypost.update_carrier_account",
            {"carrier_account_id": "ca_1", "description": "New"},
            CREDS,
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PATCH", f"{API_BASE}/carrier_accounts/ca_1")
        assert kwargs["json"] == {"carrier_account": {"description": "New"}}
        self._assert_scrubbed(result["carrier_account"])

    def _hook(self):
        return {
            "id": "hook_1",
            "url": "https://example.com/hook",
            "webhook_secret": "whsec",
            "custom_headers": [{"name": "Authorization", "value": "Bearer abcdef1234"}],
        }

    def _assert_hook_scrubbed(self, hook):
        assert "webhook_secret" not in hook
        assert hook["custom_headers"][0]["value"] == "***1234"
        assert hook["custom_headers"][0]["name"] == "Authorization"

    def test_create_webhook(self):
        session = fake_session([FakeResponse(200, json_body=self._hook())])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "easypost.create_webhook",
            {"url": "https://example.com/hook", "webhook_secret": "whsec"},
            CREDS,
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/webhooks")
        assert kwargs["json"] == {
            "webhook": {"url": "https://example.com/hook", "webhook_secret": "whsec"}
        }
        self._assert_hook_scrubbed(result["webhook"])

    def test_list_webhooks(self):
        session = fake_session(
            [FakeResponse(200, json_body={"webhooks": [self._hook()]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("easypost.list_webhooks", {}, CREDS)
        assert session.request.call_args.args[:2] == ("GET", f"{API_BASE}/webhooks")
        self._assert_hook_scrubbed(result["webhooks"][0])

    def test_get_webhook(self):
        session = fake_session([FakeResponse(200, json_body=self._hook())])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "easypost.get_webhook", {"webhook_id": "hook_1"}, CREDS
        )
        assert session.request.call_args.args[:2] == (
            "GET",
            f"{API_BASE}/webhooks/hook_1",
        )
        self._assert_hook_scrubbed(result["webhook"])

    def test_update_webhook(self):
        session = fake_session([FakeResponse(200, json_body=self._hook())])
        adapter = _adapter_with(session)
        headers = [{"name": "X-Token", "value": "t"}]
        result = adapter.execute(
            "easypost.update_webhook",
            {"webhook_id": "hook_1", "custom_headers": headers},
            CREDS,
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("PATCH", f"{API_BASE}/webhooks/hook_1")
        assert kwargs["json"] == {"custom_headers": headers}
        self._assert_hook_scrubbed(result["webhook"])

    def test_list_api_keys_masks(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "user_1",
                        "keys": [{"id": "ak_1", "key": "EZAK123456789"}],
                        "children": [
                            {
                                "id": "user_2",
                                "keys": [{"id": "ak_2", "key": "EZTKabcd9999"}],
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("easypost.list_api_keys", {}, CREDS)
        assert session.request.call_args.args[:2] == ("GET", f"{API_BASE}/api_keys")
        assert result["keys"][0]["key"] == "***6789"
        assert result["children"][0]["keys"][0]["key"] == "***9999"

    @pytest.mark.parametrize("action", ["enable", "disable"])
    def test_toggle_api_key_masks(self, action):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "ak_1", "key": "EZAK123456789"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            f"easypost.{action}_api_key", {"api_key_id": "ak_1"}, CREDS
        )
        assert session.request.call_args.args[:2] == (
            "POST",
            f"{API_BASE}/api_keys/ak_1/{action}",
        )
        assert result["api_key"]["key"] == "***6789"

    def test_create_child_user_masks_keys(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "user_2",
                        "api_keys": [
                            {"mode": "test", "key": "EZTKchild1111"},
                            {"mode": "production", "key": "EZAKchild2222"},
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("easypost.create_child_user", {"name": "Kid"}, CREDS)
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/users")
        assert kwargs["json"] == {"user": {"name": "Kid"}}
        assert [k["key"] for k in result["user"]["api_keys"]] == ["***1111", "***2222"]


class TestUsers:
    def test_update_user_resolves_self(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": "user_1"}),
                FakeResponse(200, json_body={"id": "user_1", "name": "New"}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("easypost.update_user", {"name": "New"}, CREDS)
        calls = session.request.call_args_list
        assert calls[0].args[:2] == ("GET", f"{API_BASE}/users")
        assert calls[1].args[:2] == ("PATCH", f"{API_BASE}/users/user_1")
        assert calls[1].kwargs["json"] == {"user": {"name": "New"}}
        assert result["user"]["name"] == "New"

    def test_update_user_unresolved_self_is_upstream_error(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("easypost.update_user", {"name": "New"}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1

    def test_get_child_user(self):
        session = fake_session([FakeResponse(200, json_body={"id": "user_2"})])
        adapter = _adapter_with(session)
        adapter.execute("easypost.get_user", {"user_id": "user_2"}, CREDS)
        assert session.request.call_args.args[1] == f"{API_BASE}/users/user_2"


class TestBilling:
    METHODS = {
        "id": "cust_1",
        "primary_payment_method": {"id": "card_1", "object": "CreditCard"},
        "secondary_payment_method": {"id": "bank_1", "object": "BankAccount"},
    }

    def test_fund_wallet_primary_card(self):
        session = fake_session(
            [FakeResponse(200, json_body=self.METHODS), FakeResponse(200, json_body={})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "easypost.fund_wallet", {"amount": "2000", "priority": "primary"}, CREDS
        )
        call = session.request.call_args_list[1]
        assert call.args[:2] == ("POST", f"{API_BASE}/credit_cards/card_1/charges")
        assert call.kwargs["json"] == {"amount": "2000"}
        assert result == {"funded": True, "amount": "2000", "priority": "primary"}

    def test_fund_wallet_secondary_bank(self):
        session = fake_session(
            [FakeResponse(200, json_body=self.METHODS), FakeResponse(200, json_body={})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "easypost.fund_wallet", {"amount": 500, "priority": "secondary"}, CREDS
        )
        call = session.request.call_args_list[1]
        assert call.args[:2] == ("POST", f"{API_BASE}/bank_accounts/bank_1/charges")
        assert call.kwargs["json"] == {"amount": "500"}

    def test_fund_wallet_rejects_bad_amount(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "easypost.fund_wallet",
                {"amount": "20.00", "priority": "primary"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_fund_wallet_missing_method(self):
        session = fake_session(
            [FakeResponse(200, json_body={"primary_payment_method": None})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "easypost.fund_wallet", {"amount": "100", "priority": "primary"}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    def test_delete_payment_method(self):
        session = fake_session(
            [FakeResponse(200, json_body=self.METHODS), FakeResponse(200, json_body={})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "easypost.delete_payment_method", {"priority": "secondary"}, CREDS
        )
        call = session.request.call_args_list[1]
        assert call.args[:2] == ("DELETE", f"{API_BASE}/bank_accounts/bank_1")
        assert result["deleted"] is True


def _real_factory_adapter(session) -> EasyPostAdapter:
    adapter = EasyPostAdapter()
    real = adapter._http_factory

    def factory(session=None, retry=True):
        http = real(session=bound, retry=retry)
        http.backoff_base = 0
        http.backoff_max = 0
        return http

    bound = session
    adapter._http_factory = factory
    return adapter


_SHIPMENT_BUY = {
    "to_address": "adr_1",
    "from_address": "adr_2",
    "parcel": "prcl_1",
    "carrier_accounts": ["ca_1"],
    "service": "Priority",
}

_NO_RETRY_CASES = [
    ("easypost.create_and_buy_shipment", _SHIPMENT_BUY, 1),
    (
        "easypost.create_and_buy_order",
        {
            "to_address": "adr_1",
            "from_address": "adr_2",
            "shipments": [{"parcel": {"weight": 4}}],
            "carrier_accounts": ["ca_1"],
            "service": "Priority",
        },
        1,
    ),
    (
        "easypost.create_and_buy_luma_shipment",
        {
            "to_address": "adr_1",
            "from_address": "adr_2",
            "parcel": "prcl_1",
            "ruleset_name": "r",
            "planned_ship_date": "2026-11-02",
        },
        1,
    ),
    ("easypost.create_insurance", {"tracking_code": "EZ1", "amount": "50"}, 1),
    ("easypost.buy_shipment", {"shipment_id": "shp_1", "rate_id": "rate_1"}, 1),
    ("easypost.buy_batch", {"batch_id": "batch_1"}, 1),
    ("easypost.fund_wallet", {"amount": "2000", "priority": "primary"}, 2),
]


class TestMoneyMovingRetries:
    @staticmethod
    def _session(first, calls_before):
        methods = FakeResponse(
            200, json_body={"primary_payment_method": {"id": "card_1"}}
        )
        session = fake_session([])
        session.request.side_effect = [methods] * (calls_before - 1) + [
            first,
            FakeResponse(200, json_body={"id": "x"}),
        ]
        return session

    @pytest.mark.parametrize(
        "cap,params,calls", _NO_RETRY_CASES, ids=[c[0] for c in _NO_RETRY_CASES]
    )
    def test_5xx_is_not_retried(self, cap, params, calls):
        session = self._session(FakeResponse(502), calls)
        adapter = _real_factory_adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap, params, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True
        posts = [c for c in session.request.call_args_list if c.args[0] == "POST"]
        assert len(posts) == 1

    @pytest.mark.parametrize(
        "cap,params,calls", _NO_RETRY_CASES, ids=[c[0] for c in _NO_RETRY_CASES]
    )
    def test_timeout_is_not_retried(self, cap, params, calls):
        session = self._session(requests.Timeout("read timed out"), calls)
        adapter = _real_factory_adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap, params, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        posts = [c for c in session.request.call_args_list if c.args[0] == "POST"]
        assert len(posts) == 1

    def test_reads_still_retry(self):
        session = fake_session(
            [FakeResponse(502), FakeResponse(200, json_body={"id": "shp_1"})]
        )
        adapter = _real_factory_adapter(session)
        result = adapter.execute(
            "easypost.get_shipment", {"shipment_id": "shp_1"}, CREDS
        )
        assert result["shipment"]["id"] == "shp_1"
        assert session.request.call_count == 2


class TestEventPayloadScrubbing:
    PAYLOAD = {
        "id": "payload_1",
        "request_url": "https://user:pw@hooks.example.com/ep?x=1",
        "request_headers": {
            "Authorization": "Bearer secret-token-1234",
            "X-Receiver-Token": "abc",
            "Content-Type": "application/json",
        },
        "response_code": 200,
    }

    def _assert_scrubbed(self, payload):
        assert payload["request_url"] == "https://hooks.example.com/ep?x=1"
        assert payload["request_headers"] == {
            "Authorization": "***",
            "X-Receiver-Token": "***",
            "Content-Type": "application/json",
        }
        assert payload["response_code"] == 200

    def test_get_event_payload(self):
        session = fake_session([FakeResponse(200, json_body=self.PAYLOAD)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "easypost.get_event_payload",
            {"event_id": "evt_1", "payload_id": "payload_1"},
            CREDS,
        )
        self._assert_scrubbed(result["payload"])

    def test_list_event_payloads(self):
        session = fake_session(
            [FakeResponse(200, json_body={"payloads": [self.PAYLOAD]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "easypost.list_event_payloads", {"event_id": "evt_1"}, CREDS
        )
        self._assert_scrubbed(result["payloads"][0])

    def test_url_without_userinfo_unchanged(self):
        body = {"id": "payload_1", "request_url": "https://hooks.example.com/a@b"}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "easypost.get_event_payload",
            {"event_id": "evt_1", "payload_id": "payload_1"},
            CREDS,
        )
        assert result["payload"]["request_url"] == "https://hooks.example.com/a@b"


class TestUspsBulkEvidence:
    def test_partial_success_207(self):
        body = {
            "summary": {"updated": 1, "failed": 1},
            "usps_claims": [{"id": "usc_1"}],
            "failed_claims": {"usc_2": "product_value is required"},
        }
        session = fake_session([FakeResponse(207, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "easypost.submit_usps_claims_evidence_bulk",
            {"claims": [{"id": "usc_1", "product_value": "5"}, {"id": "usc_2"}]},
            CREDS,
        )
        assert result["failed_claims"] == {"usc_2": "product_value is required"}
        assert result["usps_claims"] == [{"id": "usc_1"}]

    def test_failed_claims_defaults_to_object(self):
        session = fake_session([FakeResponse(200, json_body={"summary": {}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "easypost.submit_usps_claims_evidence_bulk",
            {"claims": [{"id": "usc_1", "product_value": "5"}]},
            CREDS,
        )
        assert result["failed_claims"] == {}


class TestTrackerReturn:
    def test_track_shipment_is_return(self):
        session = fake_session([FakeResponse(200, json_body={"id": "trk_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "easypost.track_shipment",
            {"tracking_code": "EZ1", "carrier": "USPS", "is_return": True},
            CREDS,
        )
        method, url, kwargs = _last_call(session)
        assert (method, url) == ("POST", f"{API_BASE}/trackers")
        assert kwargs["json"] == {
            "tracker": {
                "tracking_code": "EZ1",
                "carrier": "USPS",
                "options": {"is_return": True},
            }
        }


class TestCatalog:
    def test_every_capability_dispatches(self):
        from capabilities import CAPABILITIES

        adapter = EasyPostAdapter()
        for cap in CAPABILITIES:
            name = cap["capability_id"].removeprefix("easypost.")
            assert callable(getattr(adapter, f"_{name}", None)), name

    def test_enum_from_targets_exist(self):
        from capabilities import CAPABILITIES
        from constellation_connector.servicer import _validate_enum_from_references

        _validate_enum_from_references(CAPABILITIES)

    def test_param_descriptions_follow_ui_copy_rules(self):
        from capabilities import CAPABILITIES

        def walk(node, cap_id):
            if isinstance(node, dict):
                desc = node.get("description")
                if isinstance(desc, str):
                    assert len(desc) <= 100, (cap_id, desc)
                    assert "—" not in desc and "–" not in desc, (cap_id, desc)
                for value in node.values():
                    walk(value, cap_id)
            elif isinstance(node, list):
                for item in node:
                    walk(item, cap_id)

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"]["properties"], cap["capability_id"])

    def test_capability_descriptions_follow_ui_copy_rules(self):
        from capabilities import CAPABILITIES

        legacy = {
            "easypost.create_address",
            "easypost.create_parcel",
            "easypost.create_shipment",
            "easypost.buy_shipment",
            "easypost.refund_shipment",
            "easypost.track_shipment",
        }
        for cap in CAPABILITIES:
            desc = cap["description"]
            assert "—" not in desc and "–" not in desc, cap["capability_id"]
            if cap["capability_id"] not in legacy:
                assert len(desc) <= 100, (cap["capability_id"], len(desc))

    def test_money_movers_are_destructive(self):
        from capabilities import CAPABILITIES

        destructive = {c["capability_id"] for c in CAPABILITIES if c.get("destructive")}
        for cap_id in (
            "easypost.buy_shipment",
            "easypost.create_and_buy_shipment",
            "easypost.buy_batch",
            "easypost.buy_order",
            "easypost.create_and_buy_order",
            "easypost.buy_pickup",
            "easypost.insure_shipment",
            "easypost.create_insurance",
            "easypost.fund_wallet",
            "easypost.buy_shipment_luma",
            "easypost.create_and_buy_luma_shipment",
        ):
            assert cap_id in destructive, cap_id
