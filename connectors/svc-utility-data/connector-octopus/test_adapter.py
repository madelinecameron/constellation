"""Tests for the Octopus Energy adapter."""

import time

import pytest
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from clawband_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, OctopusAdapter


def _adapter_with(session) -> OctopusAdapter:
    adapter = OctopusAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"api_key": "sk_live_xxx"}


_ACCOUNT_PAYLOAD = {
    "number": "A-AAAA1111",
    "properties": [
        {
            "id": 1234,
            "address_line_1": "1 Test St",
            "electricity_meter_points": [
                {
                    "mpan": "1200000000001",
                    "profile_class": 1,
                    "meters": [{"serial_number": "E-SERIAL-1"}],
                }
            ],
            "gas_meter_points": [
                {
                    "mprn": "9999991",
                    "meters": [{"serial_number": "G-SERIAL-1"}],
                }
            ],
        }
    ],
}


class TestAuth:
    def test_missing_api_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("octopus.get_account", {"account_number": "A-1"}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("octopus.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"detail": "bad"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.get_account",
                {"account_number": "A-1"},
                _credentials(),
            )
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"detail": "missing"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.get_account",
                {"account_number": "A-NOPE"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("octopus.list_products", {}, _credentials())
        assert exc.value.code == RATE_LIMITED


class TestAccount:
    def test_get_account_sends_basic_auth(self):
        session = fake_session([FakeResponse(200, json_body=_ACCOUNT_PAYLOAD)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.get_account",
            {"account_number": "A-AAAA1111"},
            _credentials(),
        )
        assert result["account"]["number"] == "A-AAAA1111"
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/accounts/A-AAAA1111/")
        assert call.kwargs["auth"] == ("sk_live_xxx", "")

    def test_get_account_requires_account_number(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("octopus.get_account", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestMeterPoints:
    def test_list_electricity_meter_points(self):
        session = fake_session([FakeResponse(200, json_body=_ACCOUNT_PAYLOAD)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.list_electricity_meter_points",
            {"account_number": "A-AAAA1111"},
            _credentials(),
        )
        mps = result["electricity_meter_points"]
        assert len(mps) == 1
        assert mps[0]["mpan"] == "1200000000001"
        assert mps[0]["property_id"] == 1234

    def test_list_gas_meter_points(self):
        session = fake_session([FakeResponse(200, json_body=_ACCOUNT_PAYLOAD)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.list_gas_meter_points",
            {"account_number": "A-AAAA1111"},
            _credentials(),
        )
        assert result["gas_meter_points"][0]["mprn"] == "9999991"


class TestConsumption:
    def test_electricity_requires_mpan_and_serial(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.get_electricity_consumption",
                {"mpan": "1200000000001"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_electricity_passes_query_params(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "count": 2,
                        "next": None,
                        "previous": None,
                        "results": [
                            {
                                "consumption": 0.123,
                                "interval_start": "2026-01-01T00:00:00Z",
                                "interval_end": "2026-01-01T00:30:00Z",
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.get_electricity_consumption",
            {
                "mpan": "1200000000001",
                "serial_number": "E-SERIAL-1",
                "period_from": "2026-01-01T00:00:00Z",
                "period_to": "2026-01-02T00:00:00Z",
                "group_by": "day",
                "page_size": 1000,
            },
            _credentials(),
        )
        assert result["consumption"][0]["consumption"] == 0.123
        call = session.request.call_args
        assert call.args[1].endswith(
            "/electricity-meter-points/1200000000001/meters/E-SERIAL-1/consumption/"
        )
        assert call.kwargs["params"] == {
            "period_from": "2026-01-01T00:00:00Z",
            "period_to": "2026-01-02T00:00:00Z",
            "page_size": "1000",
            "group_by": "day",
        }
        assert call.kwargs["auth"] == ("sk_live_xxx", "")

    def test_gas_requires_mprn(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.get_gas_consumption",
                {"serial_number": "G-SERIAL-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_gas_consumption_call(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "count": 0,
                        "results": [],
                        "next": None,
                        "previous": None,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.get_gas_consumption",
            {"mprn": "9999991", "serial_number": "G-SERIAL-1"},
            _credentials(),
        )
        assert result["consumption"] == []
        call = session.request.call_args
        assert call.args[1].endswith(
            "/gas-meter-points/9999991/meters/G-SERIAL-1/consumption/"
        )


class TestProducts:
    def test_list_products_public_no_auth(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "count": 1,
                        "next": None,
                        "previous": None,
                        "results": [
                            {
                                "code": "AGILE-24-10-01",
                                "display_name": "Agile Octopus",
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.list_products",
            {"is_variable": True, "is_green": False},
            {},  # public endpoint — no credentials required
        )
        assert result["products"][0]["code"] == "AGILE-24-10-01"
        call = session.request.call_args
        assert call.kwargs["params"] == {
            "is_variable": "true",
            "is_green": "false",
        }
        assert "auth" not in call.kwargs or call.kwargs.get("auth") is None

    def test_get_product_requires_code(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("octopus.get_product", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_get_product(self):
        session = fake_session(
            [FakeResponse(200, json_body={"code": "AGILE-24-10-01"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.get_product",
            {"product_code": "AGILE-24-10-01"},
            {},
        )
        assert result["product"]["code"] == "AGILE-24-10-01"


class TestTariffs:
    def test_standard_unit_rates(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "count": 1,
                        "next": None,
                        "results": [
                            {
                                "value_exc_vat": 22.5,
                                "value_inc_vat": 23.625,
                                "valid_from": "2026-01-01T00:00:00Z",
                                "valid_to": "2026-01-01T00:30:00Z",
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.get_electricity_standard_unit_rates",
            {
                "product_code": "AGILE-24-10-01",
                "tariff_code": "E-1R-AGILE-24-10-01-A",
                "period_from": "2026-01-01T00:00:00Z",
            },
            {},
        )
        assert result["rates"][0]["value_inc_vat"] == 23.625
        call = session.request.call_args
        assert call.args[1].endswith(
            "/products/AGILE-24-10-01/electricity-tariffs/E-1R-AGILE-24-10-01-A/standard-unit-rates/"
        )

    def test_standing_charges(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"count": 1, "results": [{"value_inc_vat": 47.85}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.get_electricity_standing_charges",
            {
                "product_code": "AGILE-24-10-01",
                "tariff_code": "E-1R-AGILE-24-10-01-A",
            },
            {},
        )
        assert result["charges"][0]["value_inc_vat"] == 47.85


class TestGridSupplyPoint:
    def test_requires_postcode(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("octopus.get_grid_supply_point", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_lookup(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "count": 1,
                        "results": [{"group_id": "_A"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.get_grid_supply_point",
            {"postcode": "SW1A 1AA"},
            {},
        )
        assert result["grid_supply_points"][0]["group_id"] == "_A"
        call = session.request.call_args
        assert call.kwargs["params"] == {"postcode": "SW1A 1AA"}


class TestExtraTariffs:
    @pytest.mark.parametrize(
        "capability,path,key",
        [
            (
                "octopus.get_electricity_day_unit_rates",
                "/products/VAR-22-11-01/electricity-tariffs/E-2R-VAR-22-11-01-A/day-unit-rates/",
                "rates",
            ),
            (
                "octopus.get_electricity_night_unit_rates",
                "/products/VAR-22-11-01/electricity-tariffs/E-2R-VAR-22-11-01-A/night-unit-rates/",
                "rates",
            ),
            (
                "octopus.get_electricity_ev_device_peak_unit_rates",
                "/products/VAR-22-11-01/electricity-tariffs/E-2R-VAR-22-11-01-A/ev-device-peak-unit-rates/",
                "rates",
            ),
            (
                "octopus.get_electricity_ev_device_off_peak_unit_rates",
                "/products/VAR-22-11-01/electricity-tariffs/E-2R-VAR-22-11-01-A/ev-device-off-peak-unit-rates/",
                "rates",
            ),
            (
                "octopus.get_gas_standard_unit_rates",
                "/products/VAR-22-11-01/gas-tariffs/E-2R-VAR-22-11-01-A/standard-unit-rates/",
                "rates",
            ),
            (
                "octopus.get_gas_standing_charges",
                "/products/VAR-22-11-01/gas-tariffs/E-2R-VAR-22-11-01-A/standing-charges/",
                "charges",
            ),
        ],
    )
    def test_rate_endpoints(self, capability, path, key):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "count": 1,
                        "next": "https://api.octopus.energy/v1/x?page=2",
                        "results": [{"value_inc_vat": 12.3}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            capability,
            {
                "product_code": "VAR-22-11-01",
                "tariff_code": "E-2R-VAR-22-11-01-A",
                "period_from": "2026-01-01T00:00:00Z",
                "page_size": 50,
            },
            {},
        )
        assert result[key][0]["value_inc_vat"] == 12.3
        assert result["count"] == 1
        assert result["next"].endswith("page=2")
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == API_BASE + path
        assert call.kwargs["params"] == {
            "period_from": "2026-01-01T00:00:00Z",
            "page_size": "50",
        }
        assert call.kwargs.get("auth") is None

    def test_rejects_path_traversal_in_tariff_code(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.get_gas_standard_unit_rates",
                {"product_code": "VAR-22-11-01", "tariff_code": "../../accounts"},
                {},
            )
        assert exc.value.code == BAD_REQUEST

    def test_encodes_reserved_characters(self):
        session = fake_session([FakeResponse(200, json_body={"results": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "octopus.get_gas_standing_charges",
            {"product_code": "VAR?x=1", "tariff_code": "G-1R#A"},
            {},
        )
        assert session.request.call_args.args[1] == (
            API_BASE + "/products/VAR%3Fx%3D1/gas-tariffs/G-1R%23A/standing-charges/"
        )


class TestProductFilters:
    def test_list_products_historical_and_brand(self):
        session = fake_session([FakeResponse(200, json_body={"results": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "octopus.list_products",
            {"is_historical": True, "brand": "OCTOPUS_ENERGY", "page": 2},
            {},
        )
        assert session.request.call_args.kwargs["params"] == {
            "is_historical": "true",
            "brand": "OCTOPUS_ENERGY",
            "page": "2",
        }


class TestElectricityMeterPoint:
    def test_get_meter_point(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "gsp": "_A",
                        "mpan": "1200000000001",
                        "profile_class": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.get_electricity_meter_point",
            {"mpan": "1200000000001"},
            _credentials(),
        )
        assert result["meter_point"]["gsp"] == "_A"
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == API_BASE + "/electricity-meter-points/1200000000001/"
        assert call.kwargs["auth"] == ("sk_live_xxx", "")

    def test_requires_api_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.get_electricity_meter_point", {"mpan": "1200000000001"}, {}
            )
        assert exc.value.code == BAD_REQUEST


class TestListGridSupplyPoints:
    def test_list_all(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "count": 14,
                        "next": None,
                        "results": [{"group_id": "_A"}, {"group_id": "_B"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("octopus.list_grid_supply_points", {}, {})
        assert [g["group_id"] for g in result["grid_supply_points"]] == ["_A", "_B"]
        assert result["count"] == 14
        call = session.request.call_args
        assert call.args[1] == API_BASE + "/industry/grid-supply-points/"
        assert call.kwargs["params"] is None


def _token_response() -> FakeResponse:
    return FakeResponse(
        200, json_body={"data": {"obtainKrakenToken": {"token": "jwt-abc"}}}
    )


def _expiring_token_response() -> FakeResponse:
    return FakeResponse(
        200,
        json_body={
            "data": {
                "obtainKrakenToken": {
                    "token": "jwt-abc",
                    "payload": {"exp": int(time.time()) + 3600},
                }
            }
        },
    )


def _gql(data: dict) -> FakeResponse:
    return FakeResponse(200, json_body={"data": data})


def _gql_error(extensions: dict) -> FakeResponse:
    return FakeResponse(
        200,
        json_body={"errors": [{"message": "nope", "extensions": extensions}]},
    )


def _gql_call(session, index: int = 1):
    call = session.request.call_args_list[index]
    return call, call.kwargs["json"]


def _connection(nodes: list, has_next: bool = False, cursor: str = "c1") -> dict:
    return {
        "totalCount": len(nodes),
        "pageInfo": {"hasNextPage": has_next, "endCursor": cursor},
        "edges": [{"node": n, "cursor": cursor} for n in nodes],
    }


class TestGraphQLTransport:
    def test_non_numeric_first_is_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.list_bills",
                {"account_number": "A-1", "first": "ten"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_token_exchange_then_query(self):
        session = fake_session([_token_response(), _gql({"viewer": {"id": "1"}})])
        adapter = _adapter_with(session)
        result = adapter.execute("octopus.get_viewer", {}, _credentials())
        assert result == {"viewer": {"id": "1"}}
        token_call = session.request.call_args_list[0]
        assert token_call.args[0] == "POST"
        assert token_call.args[1] == API_BASE + "/graphql/"
        assert "obtainKrakenToken" in token_call.kwargs["json"]["query"]
        assert token_call.kwargs["json"]["variables"] == {
            "input": {"APIKey": "sk_live_xxx"}
        }
        call, body = _gql_call(session)
        assert call.args[0] == "POST"
        assert call.kwargs["headers"]["Authorization"] == "jwt-abc"
        assert "viewer" in body["query"]
        assert "liveSecretKey" not in body["query"]

    def test_bad_api_key_maps_to_invalid_token(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "errors": [
                            {
                                "message": "Invalid data.",
                                "extensions": {
                                    "errorType": "VALIDATION",
                                    "errorCode": "KT-CT-1139",
                                },
                            }
                        ],
                        "data": {"obtainKrakenToken": None},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("octopus.get_viewer", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN
        assert "KT-CT-1139" in str(exc.value)

    def test_missing_api_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("octopus.list_accounts", {}, {})
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "extensions,code",
        [
            ({"errorType": "AUTHORIZATION", "errorCode": "KT-CT-4177"}, INVALID_TOKEN),
            ({"errorType": "NOT_FOUND", "errorCode": "KT-CT-4123"}, NOT_FOUND),
            ({"errorType": "THROTTLING", "errorCode": "KT-CT-1199"}, RATE_LIMITED),
            ({"errorType": "VALIDATION", "errorCode": "KT-CT-1111"}, BAD_REQUEST),
            ({}, BAD_REQUEST),
        ],
    )
    def test_query_error_mapping(self, extensions, code):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={
                        "errors": [{"message": "nope", "extensions": extensions}],
                        "data": None,
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.get_account_balance", {"account_number": "A-1"}, _credentials()
            )
        assert exc.value.code == code

    def test_null_account_is_not_found(self):
        session = fake_session([_token_response(), _gql({"account": None})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.get_account_balance", {"account_number": "A-1"}, _credentials()
            )
        assert exc.value.code == NOT_FOUND

    @pytest.mark.parametrize(
        "extensions,code,retryable",
        [
            (
                {"errorType": "THROTTLING", "errorCode": "KT-CT-1199"},
                RATE_LIMITED,
                True,
            ),
            (
                {"errorType": "VALIDATION", "errorCode": "KT-CT-1139"},
                INVALID_TOKEN,
                False,
            ),
            (
                {"errorType": "AUTHORIZATION", "errorCode": "KT-CT-1112"},
                INVALID_TOKEN,
                False,
            ),
            (
                {"errorType": "INTERNAL", "errorCode": "KT-CT-9999"},
                UPSTREAM_ERROR,
                True,
            ),
        ],
    )
    def test_token_error_mapping(self, extensions, code, retryable):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "errors": [{"message": "nope", "extensions": extensions}],
                        "data": {"obtainKrakenToken": None},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("octopus.get_viewer", {}, _credentials())
        assert exc.value.code == code
        assert exc.value.retryable is retryable

    def test_token_reused_until_expiry(self):
        session = fake_session(
            [
                _expiring_token_response(),
                _gql({"viewer": {"id": "1"}}),
                _gql({"viewer": {"id": "1"}}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("octopus.get_viewer", {}, _credentials())
        adapter.execute("octopus.get_viewer", {}, _credentials())
        queries = [c.kwargs["json"]["query"] for c in session.request.call_args_list]
        assert sum("obtainKrakenToken" in q for q in queries) == 1
        assert session.request.call_args_list[2].kwargs["headers"] == {
            "Authorization": "jwt-abc"
        }

    def test_token_without_expiry_is_not_reused(self):
        session = fake_session(
            [
                _token_response(),
                _gql({"viewer": {"id": "1"}}),
                _token_response(),
                _gql({"viewer": {"id": "1"}}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("octopus.get_viewer", {}, _credentials())
        adapter.execute("octopus.get_viewer", {}, _credentials())
        assert session.request.call_count == 4

    def test_rejected_cached_token_is_refreshed_once(self):
        session = fake_session(
            [
                _expiring_token_response(),
                _gql({"viewer": {"id": "1"}}),
                _gql_error({"errorType": "AUTHORIZATION", "errorCode": "KT-CT-1124"}),
                _token_response(),
                _gql({"viewer": {"id": "2"}}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("octopus.get_viewer", {}, _credentials())
        result = adapter.execute("octopus.get_viewer", {}, _credentials())
        assert result == {"viewer": {"id": "2"}}
        assert session.request.call_count == 5

    def test_mutation_is_not_resent_after_5xx(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(502, text="bad gateway"),
                _gql({"createRefundRequest": {"refundRequest": {}}}),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.create_refund_request",
                {"account_number": "A-1", "amount": 2500},
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is False
        assert session.request.call_count == 2

    def test_mutation_429_stays_retryable(self):
        session = fake_session([_token_response(), FakeResponse(429)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.create_refund_request",
                {"account_number": "A-1", "amount": 2500},
                _credentials(),
            )
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True
        assert session.request.call_count == 2

    def test_query_is_retried_after_5xx(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(502, text="bad gateway"),
                _gql({"viewer": {"id": "1"}}),
            ]
        )
        adapter = _adapter_with(session)
        assert adapter.execute("octopus.get_viewer", {}, _credentials()) == {
            "viewer": {"id": "1"}
        }


class TestViewerAndAccounts:
    def test_list_accounts(self):
        session = fake_session(
            [
                _token_response(),
                _gql(
                    {
                        "viewer": {
                            "accounts": [
                                {"number": "A-AAAA1111", "status": "ACTIVE"},
                                {"number": "A-BBBB2222", "status": "DORMANT"},
                            ]
                        }
                    }
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("octopus.list_accounts", {}, _credentials())
        assert [a["number"] for a in result["accounts"]] == ["A-AAAA1111", "A-BBBB2222"]
        _, body = _gql_call(session)
        assert "accounts" in body["query"]
        assert body["variables"] == {}

    def test_get_account_balance(self):
        session = fake_session(
            [
                _token_response(),
                _gql({"account": {"number": "A-1", "balance": -1234}}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.get_account_balance", {"account_number": "A-1"}, _credentials()
        )
        assert result["balance"]["balance"] == -1234
        _, body = _gql_call(session)
        assert body["variables"] == {"accountNumber": "A-1"}
        assert "AccountBalance" in body["query"]

    def test_get_account_balance_requires_account_number(self):
        session = fake_session([_token_response()])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("octopus.get_account_balance", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestBilling:
    def test_list_bills_paginates(self):
        session = fake_session(
            [
                _token_response(),
                _gql(
                    {
                        "account": {
                            "bills": _connection(
                                [{"id": "1", "billType": "STATEMENT"}],
                                has_next=True,
                                cursor="YXJyYXk6MA==",
                            )
                        }
                    }
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.list_bills",
            {
                "account_number": "A-1",
                "from_date": "2026-01-01",
                "to_date": "2026-06-30",
                "order_by": "ISSUED_DATE_DESC",
                "first": 10,
                "after": "abc",
            },
            _credentials(),
        )
        assert result["bills"] == [{"id": "1", "billType": "STATEMENT"}]
        assert result["count"] == 1
        assert result["has_next_page"] is True
        assert result["next_cursor"] == "YXJyYXk6MA=="
        _, body = _gql_call(session)
        assert "AccountBills" in body["query"]
        assert body["variables"] == {
            "accountNumber": "A-1",
            "first": 10,
            "after": "abc",
            "fromDate": "2026-01-01",
            "toDate": "2026-06-30",
            "orderBy": "ISSUED_DATE_DESC",
        }

    def test_list_transactions_last_page(self):
        session = fake_session(
            [
                _token_response(),
                _gql(
                    {
                        "account": {
                            "transactions": _connection(
                                [
                                    {
                                        "__typename": "Charge",
                                        "id": "t1",
                                        "amounts": {"gross": 4200},
                                    }
                                ]
                            )
                        }
                    }
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.list_transactions",
            {"account_number": "A-1", "order_by": "POSTED_DATE_DESC"},
            _credentials(),
        )
        assert result["transactions"][0]["amounts"]["gross"] == 4200
        assert result["has_next_page"] is False
        assert result["next_cursor"] is None
        _, body = _gql_call(session)
        assert "AccountTransactions" in body["query"]
        assert body["variables"] == {
            "accountNumber": "A-1",
            "orderBy": "POSTED_DATE_DESC",
        }


_METERS_PAYLOAD = {
    "account": {
        "properties": [
            {
                "id": "1234",
                "electricityMeterPoints": [
                    {
                        "mpan": "1200000000001",
                        "meters": [{"id": "111", "serialNumber": "E-SERIAL-1"}],
                    }
                ],
                "gasMeterPoints": [
                    {
                        "mprn": "9999991",
                        "meters": [{"id": "222", "serialNumber": "G-SERIAL-1"}],
                    }
                ],
            }
        ]
    }
}


class TestMetersAndReadings:
    def test_list_electricity_meters(self):
        session = fake_session([_token_response(), _gql(_METERS_PAYLOAD)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.list_electricity_meters", {"account_number": "A-1"}, _credentials()
        )
        assert result["meters"] == [
            {
                "id": "111",
                "serialNumber": "E-SERIAL-1",
                "mpan": "1200000000001",
                "property_id": "1234",
            }
        ]
        _, body = _gql_call(session)
        assert "installCode" not in body["query"]

    def test_list_gas_meters(self):
        session = fake_session([_token_response(), _gql(_METERS_PAYLOAD)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.list_gas_meters", {"account_number": "A-1"}, _credentials()
        )
        assert result["meters"][0]["mprn"] == "9999991"
        assert result["meters"][0]["id"] == "222"

    @pytest.mark.parametrize(
        "capability,field,op",
        [
            (
                "octopus.list_electricity_meter_readings",
                "electricityMeterReadings",
                "ElectricityMeterReadings",
            ),
            ("octopus.list_gas_meter_readings", "gasMeterReadings", "GasMeterReadings"),
        ],
    )
    def test_meter_readings(self, capability, field, op):
        session = fake_session(
            [
                _token_response(),
                _gql(
                    {
                        field: _connection(
                            [{"id": "r1", "registers": [{"value": "01234"}]}]
                        )
                    }
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            capability,
            {
                "account_number": "A-1",
                "meter_id": "111",
                "event_types": ["SMART_METER"],
                "read_from": "2026-01-01T00:00:00Z",
                "read_to": "2026-02-01T00:00:00Z",
                "first": 50,
            },
            _credentials(),
        )
        assert result["readings"][0]["registers"][0]["value"] == "01234"
        _, body = _gql_call(session)
        assert op in body["query"]
        assert body["variables"] == {
            "accountNumber": "A-1",
            "meterId": "111",
            "first": 50,
            "eventTypes": ["SMART_METER"],
            "readFrom": "2026-01-01T00:00:00Z",
            "readTo": "2026-02-01T00:00:00Z",
        }

    def test_meter_readings_require_meter_id(self):
        session = fake_session([_token_response()])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.list_gas_meter_readings",
                {"account_number": "A-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestSmartMeterDevices:
    def test_list_devices_flattens(self):
        session = fake_session(
            [
                _token_response(),
                _gql(
                    {
                        "account": {
                            "properties": [
                                {
                                    "id": "1234",
                                    "smartDeviceNetworks": [
                                        {
                                            "id": "n1",
                                            "smartDevices": [
                                                {"deviceId": "00-11", "type": "ESME"},
                                                {"deviceId": "00-22", "type": "GSME"},
                                            ],
                                        }
                                    ],
                                }
                            ]
                        }
                    }
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.list_smart_meter_devices",
            {"account_number": "A-1"},
            _credentials(),
        )
        assert [d["deviceId"] for d in result["devices"]] == ["00-11", "00-22"]
        assert result["devices"][0]["property_id"] == "1234"
        assert result["devices"][0]["network_id"] == "n1"

    def test_telemetry(self):
        session = fake_session(
            [
                *_smart_meter_owner(),
                _token_response(),
                _gql({"smartMeterTelemetry": [{"readAt": "t", "demand": "350.0"}]}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.get_smart_meter_telemetry",
            {
                "account_number": "A-1",
                "device_id": "00-11",
                "start": "2026-01-01T00:00:00Z",
                "end": "2026-01-01T01:00:00Z",
                "grouping": "FIVE_MINUTES",
            },
            _credentials(),
        )
        assert result["telemetry"][0]["demand"] == "350.0"
        _, owner_body = _gql_call(session)
        assert "SmartMeterDevices" in owner_body["query"]
        assert owner_body["variables"] == {"accountNumber": "A-1"}
        _, body = _gql_call(session, 3)
        assert "smartMeterTelemetry" in body["query"]
        assert body["variables"] == {
            "deviceId": "00-11",
            "start": "2026-01-01T00:00:00Z",
            "end": "2026-01-01T01:00:00Z",
            "grouping": "FIVE_MINUTES",
        }


class TestSmartFlex:
    def test_list_flex_devices(self):
        session = fake_session(
            [
                _token_response(),
                _gql({"devices": [{"id": "dev-1", "deviceType": "ELECTRIC_VEHICLES"}]}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.list_flex_devices",
            {"account_number": "A-1", "property_id": "1234"},
            _credentials(),
        )
        assert result["devices"][0]["id"] == "dev-1"
        _, body = _gql_call(session)
        assert body["variables"] == {"accountNumber": "A-1", "propertyId": "1234"}

    def test_planned_dispatches(self):
        session = fake_session(
            [
                *_flex_owner(),
                _token_response(),
                _gql(
                    {
                        "flexPlannedDispatches": [
                            {"start": "s", "end": "e", "type": "SMART"}
                        ]
                    }
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.list_planned_dispatches",
            {"account_number": "A-1", "device_id": "dev-1"},
            _credentials(),
        )
        assert result["dispatches"][0]["type"] == "SMART"
        _, body = _gql_call(session, 3)
        assert "flexPlannedDispatches" in body["query"]
        assert body["variables"] == {"deviceId": "dev-1"}

    def test_completed_dispatches(self):
        session = fake_session(
            [
                _token_response(),
                _gql({"completedDispatches": [{"start": "s", "delta": "-2.5"}]}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.list_completed_dispatches",
            {"account_number": "A-1"},
            _credentials(),
        )
        assert result["dispatches"][0]["delta"] == "-2.5"
        _, body = _gql_call(session)
        assert "completedDispatches" in body["query"]
        assert body["variables"] == {"accountNumber": "A-1"}


class TestOctoplus:
    def test_account_info(self):
        session = fake_session(
            [
                _token_response(),
                _gql({"octoplusAccountInfo": {"enrollmentStatus": "ENROLLED"}}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "octopus.get_octoplus_account_info",
            {"account_number": "A-1"},
            _credentials(),
        )
        assert result["octoplus"]["enrollmentStatus"] == "ENROLLED"
        _, body = _gql_call(session)
        assert body["variables"] == {"accountNumber": "A-1"}


def _flex_owner() -> list:
    return [_token_response(), _gql({"devices": [{"id": "dev-1"}]})]


def _smart_meter_owner() -> list:
    network = {"id": "n1", "smartDevices": [{"deviceId": "00-11"}]}
    account = {"properties": [{"id": "1234", "smartDeviceNetworks": [network]}]}
    return [_token_response(), _gql({"account": account})]


def _agreement_owner() -> list:
    account = {"electricityAgreements": [{"id": 11}], "gasAgreements": []}
    return [_token_response(), _gql({"account": account})]


def _property_owner() -> list:
    return [_token_response(), _gql({"properties": [{"id": "77"}]})]


def _meter_point_owner() -> list:
    return [FakeResponse(200, json_body=_ACCOUNT_PAYLOAD)]


def _run(capability: str, params: dict, data: dict, owner: list | None = None):
    before = owner or []
    session = fake_session([*before, _token_response(), _gql(data)])
    adapter = _adapter_with(session)
    result = adapter.execute(capability, params, _credentials())
    call, body = _gql_call(session, len(before) + 1)
    assert call.args[0] == "POST"
    assert call.args[1] == API_BASE + "/graphql/"
    assert call.kwargs["headers"]["Authorization"] == "jwt-abc"
    return result, body


class TestAgreementsAndRates:
    def test_list_agreements_merges_fuels(self):
        result, body = _run(
            "octopus.list_agreements",
            {"account_number": "A-1", "active": True},
            {
                "account": {
                    "electricityAgreements": [
                        {"id": 11, "tariff": {"tariffCode": "E-1R-X-A"}}
                    ],
                    "gasAgreements": [{"id": 22, "tariff": {"tariffCode": "G-1R-X-A"}}],
                }
            },
        )
        assert [(a["id"], a["fuel"]) for a in result["agreements"]] == [
            (11, "electricity"),
            (22, "gas"),
        ]
        assert "AccountAgreements" in body["query"]
        assert body["variables"] == {"accountNumber": "A-1", "active": True}

    def test_list_agreements_selects_half_hourly_rates(self):
        rates = [{"validFrom": "f", "validTo": "t", "value": 21.5}]
        result, body = _run(
            "octopus.list_agreements",
            {"account_number": "A-1"},
            {
                "account": {
                    "electricityAgreements": [
                        {
                            "id": 11,
                            "tariff": {
                                "__typename": "HalfHourlyTariff",
                                "tariffCode": "E-1R-AGILE-24-10-01-A",
                                "unitRates": rates,
                            },
                        }
                    ],
                    "gasAgreements": [],
                }
            },
        )
        assert result["agreements"][0]["tariff"]["unitRates"] == rates
        assert "... on HalfHourlyTariff" in body["query"]

    def test_list_agreement_rates(self):
        result, body = _run(
            "octopus.list_agreement_rates",
            {
                "account_number": "A-1",
                "agreement_id": 11,
                "active_at": "2026-01-01T00:00:00Z",
                "first": 5,
            },
            {"agreementRates": _connection([{"pricePerUnit": "24.5"}], True, "c9")},
            _agreement_owner(),
        )
        assert result["rates"] == [{"pricePerUnit": "24.5"}]
        assert result["next_cursor"] == "c9"
        assert "agreementRates" in body["query"]
        assert body["variables"] == {
            "agreementId": "11",
            "activeAt": "2026-01-01T00:00:00Z",
            "first": 5,
        }

    def test_list_applicable_rates(self):
        result, body = _run(
            "octopus.list_applicable_rates",
            {
                "account_number": "A-1",
                "mpxn": "1200000000001",
                "start_at": "2026-01-01T00:00:00Z",
                "end_at": "2026-01-02T00:00:00Z",
            },
            {"applicableRates": _connection([{"value": "15.2"}])},
        )
        assert result["rates"][0]["value"] == "15.2"
        assert result["has_next_page"] is False
        assert body["variables"] == {
            "accountNumber": "A-1",
            "mpxn": "1200000000001",
            "startAt": "2026-01-01T00:00:00Z",
            "endAt": "2026-01-02T00:00:00Z",
        }

    def test_list_applicable_rates_requires_window(self):
        adapter = _adapter_with(fake_session([_token_response()]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.list_applicable_rates",
                {"account_number": "A-1", "mpxn": "1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestPayments:
    @pytest.mark.parametrize(
        "capability,field,key,op",
        [
            (
                "octopus.list_payment_schedules",
                "paymentSchedules",
                "payment_schedules",
                "PaymentSchedules",
            ),
            (
                "octopus.list_direct_debit_instructions",
                "directDebitInstructions",
                "instructions",
                "DirectDebitInstructions",
            ),
            (
                "octopus.list_payment_methods",
                "paymentMethods",
                "payment_methods",
                "PaymentMethods",
            ),
            (
                "octopus.list_annual_statements",
                "annualStatements",
                "statements",
                "AnnualStatements",
            ),
            ("octopus.list_referrals", "referrals", "referrals", "AccountReferrals"),
            ("octopus.list_account_events", "events", "events", "AccountEvents"),
        ],
    )
    def test_account_connections(self, capability, field, key, op):
        result, body = _run(
            capability,
            {"account_number": "A-1", "first": 2, "after": "c0"},
            {"account": {field: _connection([{"id": "1"}], True, "c1")}},
        )
        assert result[key] == [{"id": "1"}]
        assert result["has_next_page"] is True
        assert result["next_cursor"] == "c1"
        assert op in body["query"]
        assert body["variables"] == {"accountNumber": "A-1", "first": 2, "after": "c0"}

    def test_payment_details_are_masked(self):
        _, dd_body = _run(
            "octopus.list_direct_debit_instructions",
            {"account_number": "A-1", "statuses": ["ACTIVE"]},
            {"account": {"directDebitInstructions": _connection([])}},
        )
        assert dd_body["variables"]["statuses"] == ["ACTIVE"]
        _, pm_body = _run(
            "octopus.list_payment_methods",
            {"account_number": "A-1"},
            {"account": {"paymentMethods": _connection([])}},
        )
        for body in (dd_body, pm_body):
            assert "maskedAccountIdentifier" in body["query"]
            for field in ("iban ", "sortCode", "cardNumber", "bankCode"):
                assert field not in body["query"]

    def test_payment_schedules_active_filter(self):
        _, body = _run(
            "octopus.list_payment_schedules",
            {"account_number": "A-1", "active": False},
            {"account": {"paymentSchedules": _connection([])}},
        )
        assert body["variables"] == {"accountNumber": "A-1", "active": False}

    def test_list_ledgers(self):
        result, body = _run(
            "octopus.list_ledgers",
            {"account_number": "A-1"},
            {"account": {"ledgers": [{"number": "L-1", "balance": 500}]}},
        )
        assert result["ledgers"][0]["number"] == "L-1"
        assert "AccountLedgers" in body["query"]

    def test_refund_eligibility(self):
        result, _ = _run(
            "octopus.get_refund_eligibility",
            {"account_number": "A-1"},
            {"account": {"canRequestRefund": True, "maximumRefund": {"amount": 4200}}},
        )
        assert result["refund_eligibility"]["maximumRefund"]["amount"] == 4200


class TestSimpleQueries:
    @pytest.mark.parametrize(
        "capability,params,data,key,expected,variables",
        [
            (
                "octopus.get_balance_forecast",
                {"account_number": "A-1"},
                {"balanceForecast": {"availability": {"isAvailable": True}}},
                "forecast",
                {"availability": {"isAvailable": True}},
                {"accountNumber": "A-1"},
            ),
            (
                "octopus.list_payment_plans",
                {"account_number": "A-1"},
                {"paymentPlanDetails": [{"paymentPlanId": "p1"}]},
                "payment_plans",
                [{"paymentPlanId": "p1"}],
                {"accountNumber": "A-1"},
            ),
            (
                "octopus.list_properties",
                {"account_number": "A-1", "active": True},
                {"properties": [{"id": "77", "postcode": "SW1A 1AA"}]},
                "properties",
                [{"id": "77", "postcode": "SW1A 1AA"}],
                {"accountNumber": "A-1", "active": True},
            ),
            (
                "octopus.get_carbon_intensity_forecast",
                {"postcode": "SW1A"},
                {
                    "getProjectedRegionalCarbonIntensity": {
                        "projectedRegionalCarbonIntensity": [{"value": 120.5}]
                    }
                },
                "forecast",
                [{"value": 120.5}],
                {"postcode": "SW1A"},
            ),
            (
                "octopus.get_solar_generation_estimate",
                {"postcode": "SW1A", "from_date": "2026-06-01"},
                {
                    "getSolarGenerationEstimate": {
                        "solarGenerationEstimates": [{"hour": 12, "value": 2.1}]
                    }
                },
                "estimates",
                [{"hour": 12, "value": 2.1}],
                {"postcode": "SW1A", "fromDate": "2026-06-01"},
            ),
            (
                "octopus.get_heat_pump_status",
                {"account_number": "A-1"},
                {"heatPumpStatus": {"isConnected": True}},
                "status",
                {"isConnected": True},
                {"accountNumber": "A-1"},
            ),
            (
                "octopus.get_heat_pump_device",
                {"account_number": "A-1", "property_id": "77"},
                {"heatPumpDevice": {"provider": "DAIKIN"}},
                "device",
                {"provider": "DAIKIN"},
                {"accountNumber": "A-1", "propertyId": 77},
            ),
            (
                "octopus.get_electricity_prepay_ledgers",
                {"account_number": "A-1", "mpan": "1200", "serial_number": "S1"},
                {"electricityPrepayLedgers": {"creditLedger": {"currentBalance": 5}}},
                "ledgers",
                {"creditLedger": {"currentBalance": 5}},
                {"accountNumber": "A-1", "mpan": "1200", "serialNumber": "S1"},
            ),
            (
                "octopus.get_gas_prepay_ledgers",
                {"account_number": "A-1", "mprn": "9999", "serial_number": "G1"},
                {"gasPrepayLedgers": {"debtLedger": {"currentBalance": -3}}},
                "ledgers",
                {"debtLedger": {"currentBalance": -3}},
                {"accountNumber": "A-1", "mprn": "9999", "serialNumber": "G1"},
            ),
            (
                "octopus.list_product_enrolments",
                {"account_number": "A-1"},
                {"productEnrolments": [{"id": "e1", "status": "COMPLETED"}]},
                "enrolments",
                [{"id": "e1", "status": "COMPLETED"}],
                {"accountNumber": "A-1"},
            ),
            (
                "octopus.list_active_campaign_offers",
                {"account_number": "A-1"},
                {"activeCampaignOffers": [{"slug": "saving-sessions"}]},
                "offers",
                [{"slug": "saving-sessions"}],
                {"accountNumber": "A-1"},
            ),
            (
                "octopus.get_loyalty_points_balance",
                {"account_number": "A-1"},
                {"loyaltyPointsBalance": {"loyaltyPoints": 800}},
                "loyalty_points",
                {"loyaltyPoints": 800},
                {"input": {"accountNumber": "A-1"}},
            ),
            (
                "octopus.get_weekly_usage_insights",
                {"account_number": "A-1"},
                {"weeklyUsageInsights": {"consumptionKwh": "54.2"}},
                "insights",
                {"consumptionKwh": "54.2"},
                {"accountNumber": "A-1"},
            ),
            (
                "octopus.get_winter_gas_comparison",
                {"account_number": "A-1", "property_id": 77},
                {
                    "getWinterGasComparison": {
                        "winterGasComparison": [{"percentageAboveGroupAvg": 4.0}]
                    }
                },
                "comparisons",
                [{"percentageAboveGroupAvg": 4.0}],
                {"accountNumber": "A-1", "propertyId": 77},
            ),
            (
                "octopus.get_comms_preferences",
                {},
                {"viewer": {"preferences": {"isOptedInToSmsMessages": False}}},
                "preferences",
                {"isOptedInToSmsMessages": False},
                {},
            ),
            (
                "octopus.get_smart_meter_data_preferences",
                {"account_number": "A-1"},
                {"smartMeterDataPreferences": {"readingFrequency": "HALF_HOURLY"}},
                "preferences",
                {"readingFrequency": "HALF_HOURLY"},
                {"accountNumber": "A-1"},
            ),
            (
                "octopus.get_rate_limit_info",
                {},
                {"rateLimitInfo": {"pointsAllowanceRateLimit": {"limit": 50000}}},
                "rate_limit",
                {"limit": 50000},
                {},
            ),
            (
                "octopus.get_kraken_version",
                {},
                {"krakenVersion": {"number": "273128"}},
                "version",
                {"number": "273128"},
                {},
            ),
        ],
    )
    def test_query(self, capability, params, data, key, expected, variables):
        result, body = _run(capability, params, data)
        assert result[key] == expected
        assert next(iter(data)) in body["query"]
        assert body["variables"] == variables

    def test_annual_gas_consumption(self):
        result, body = _run(
            "octopus.get_annual_gas_consumption",
            {"account_number": "A-AAAA1111", "mprn": "9999991"},
            {"annualGasConsumption": {"aq": 12000}},
            _meter_point_owner(),
        )
        assert result == {"annual_consumption": {"aq": 12000}}
        assert "annualGasConsumption" in body["query"]
        assert body["variables"] == {"mprn": "9999991"}

    def test_annual_electricity_includes_extended(self):
        result, body = _run(
            "octopus.get_annual_electricity_consumption",
            {"account_number": "A-AAAA1111", "mpan": "1200000000001"},
            {
                "annualElectricityConsumption": {"eac": 2900.0},
                "extendedAnnualElectricityConsumption": {"eacDay": 2000.0},
            },
            _meter_point_owner(),
        )
        assert result["annual_consumption"] == {"eac": 2900.0}
        assert result["extended_annual_consumption"] == {"eacDay": 2000.0}
        assert body["variables"] == {"mpan": "1200000000001"}

    def test_heat_pump_device_rejects_non_integer_property(self):
        adapter = _adapter_with(fake_session([_token_response()]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.get_heat_pump_device",
                {"account_number": "A-1", "property_id": "abc"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_prepay_queries_never_select_top_up_codes(self):
        _, body = _run(
            "octopus.list_prepay_payments",
            {"account_number": "A-1", "first": 10},
            {"prepayPayments": _connection([{"id": "p1", "amount": 1000}])},
        )
        assert "utrn" not in body["query"]
        assert body["variables"] == {"accountNumber": "A-1", "first": 10}
        _, ledger_body = _run(
            "octopus.get_electricity_prepay_ledgers",
            {"account_number": "A-1", "mpan": "1", "serial_number": "S"},
            {"electricityPrepayLedgers": {}},
        )
        assert "utrn" not in ledger_body["query"]


class TestMeasurements:
    def test_electricity_filters(self):
        result, body = _run(
            "octopus.list_measurements",
            {
                "account_number": "A-1",
                "property_id": "77",
                "start_at": "2026-01-01T00:00:00Z",
                "end_at": "2026-01-02T00:00:00Z",
                "timezone": "Europe/London",
                "reading_frequency": "DAY_INTERVAL",
                "reading_direction": "GENERATION",
                "first": 50,
            },
            {"property": {"measurements": _connection([{"value": "3.2"}])}},
            _property_owner(),
        )
        assert result["measurements"] == [{"value": "3.2"}]
        assert body["variables"] == {
            "propertyId": "77",
            "startAt": "2026-01-01T00:00:00Z",
            "endAt": "2026-01-02T00:00:00Z",
            "timezone": "Europe/London",
            "first": 50,
            "utilityFilters": [
                {
                    "electricityFilters": {
                        "readingFrequencyType": "DAY_INTERVAL",
                        "readingDirection": "GENERATION",
                    }
                }
            ],
        }

    def test_gas_filters(self):
        _, body = _run(
            "octopus.list_measurements",
            {
                "account_number": "A-1",
                "property_id": "77",
                "fuel": "gas",
                "market_supply_point_id": "9999",
            },
            {"property": {"measurements": _connection([])}},
            _property_owner(),
        )
        assert body["variables"]["utilityFilters"] == [
            {"gasFilters": {"marketSupplyPointId": "9999"}}
        ]

    def test_no_filters(self):
        _, body = _run(
            "octopus.list_measurements",
            {"account_number": "A-1", "property_id": "77"},
            {"property": {"measurements": _connection([])}},
            _property_owner(),
        )
        assert "utilityFilters" not in body["variables"]

    def test_gas_rejects_reading_direction(self):
        adapter = _adapter_with(fake_session([_token_response()]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.list_measurements",
                {
                    "account_number": "A-1",
                    "property_id": "77",
                    "fuel": "gas",
                    "reading_direction": "GENERATION",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_property_is_not_found(self):
        session = fake_session(
            [*_property_owner(), _token_response(), _gql({"property": None})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.list_measurements",
                {"account_number": "A-1", "property_id": "77"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


class TestEnergyProducts:
    def test_list_energy_products(self):
        result, body = _run(
            "octopus.list_energy_products",
            {
                "postcode": "SW1A 1AA",
                "availability": "AVAILABLE",
                "direction": "EXPORT",
                "filter_by": ["GREEN", "SMART"],
                "exclude_tags": ["BUSINESS"],
                "first": 20,
            },
            {"energyProducts": _connection([{"code": "OUTGOING-1"}])},
        )
        assert result["products"] == [{"code": "OUTGOING-1"}]
        assert body["variables"] == {
            "postcode": "SW1A 1AA",
            "brand": "OCTOPUS_ENERGY",
            "availability": "AVAILABLE",
            "direction": "EXPORT",
            "filterBy": ["GREEN", "SMART"],
            "excludeTags": ["BUSINESS"],
            "first": 20,
        }

    def test_list_energy_products_passes_brand(self):
        _, body = _run(
            "octopus.list_energy_products",
            {"postcode": "SW1A 1AA", "brand": "EBIT"},
            {"energyProducts": _connection([])},
        )
        assert body["variables"] == {"postcode": "SW1A 1AA", "brand": "EBIT"}

    def test_get_energy_product_without_tariffs(self):
        result, body = _run(
            "octopus.get_energy_product",
            {"product_code": "AGILE-24-10-01"},
            {"energyProduct": {"code": "AGILE-24-10-01"}},
        )
        assert result["product"] == {"code": "AGILE-24-10-01"}
        assert "tariffs" not in body["query"]
        assert body["variables"] == {"code": "AGILE-24-10-01"}

    def test_get_energy_product_with_tariffs(self):
        result, body = _run(
            "octopus.get_energy_product",
            {"product_code": "AGILE-24-10-01", "postcode": "SW1A"},
            {
                "energyProduct": {
                    "code": "AGILE-24-10-01",
                    "tariffs": {"edges": [{"node": {"tariffCode": "E-1R-A"}}]},
                }
            },
        )
        assert result["product"]["tariffs"] == [{"tariffCode": "E-1R-A"}]
        assert "tariffs(postcode: $postcode" in body["query"]
        assert body["variables"] == {"code": "AGILE-24-10-01", "postcode": "SW1A"}

    def test_get_energy_product_selects_gas_unit_rate(self):
        gas = {
            "__typename": "GasTariffType",
            "tariffCode": "G-1R-VAR-22-11-01-C",
            "standingCharge": 29.24,
            "unitRate": 5.9,
        }
        result, body = _run(
            "octopus.get_energy_product",
            {"product_code": "VAR-22-11-01", "postcode": "SW1A 1AA"},
            {"energyProduct": {"code": "VAR-22-11-01", "tariffs": _connection([gas])}},
        )
        assert result["product"]["tariffs"] == [gas]
        assert "... on GasTariffType { unitRate }" in body["query"]

    def test_get_energy_product_not_found(self):
        session = fake_session([_token_response(), _gql({"energyProduct": None})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.get_energy_product", {"product_code": "X"}, _credentials()
            )
        assert exc.value.code == NOT_FOUND


class TestCampaignsAndVouchers:
    def test_list_campaigns(self):
        result, body = _run(
            "octopus.list_campaigns",
            {"account_number": "A-1", "status": "ACTIVE"},
            {"campaigns": _connection([{"slug": "octoplus"}])},
        )
        assert result["campaigns"] == [{"slug": "octoplus"}]
        assert body["variables"] == {"accountNumber": "A-1", "status": "ACTIVE"}

    def test_list_vouchers_defaults_redeemable_only_false(self):
        result, body = _run(
            "octopus.list_vouchers",
            {"account_number": "A-1"},
            {"vouchersForAccount": _connection([{"id": "v1", "balance": 500}])},
        )
        assert result["vouchers"][0]["balance"] == 500
        assert body["variables"] == {"accountNumber": "A-1", "redeemableOnly": False}


class TestMeterReadingSubmission:
    def test_submit_electricity_reading(self):
        result, body = _run(
            "octopus.submit_electricity_meter_reading",
            {
                "account_number": "A-AAAA1111",
                "mpan": "1200000000001",
                "serial_number": "E-SERIAL-1",
                "read_at": "2026-10-01",
                "readings": [
                    {"register_id": "1", "reading": 12345},
                    {"register_id": "2", "reading": "678"},
                ],
            },
            {"createElectricityMeterReading": {"readingErrors": []}},
            [FakeResponse(200, json_body=_ACCOUNT_PAYLOAD)],
        )
        assert result == {"submitted": True}
        assert (
            body["query"].lstrip().startswith("mutation CreateElectricityMeterReading")
        )
        assert body["variables"] == {
            "mpan": "1200000000001",
            "serialNumber": "E-SERIAL-1",
            "readAt": "2026-10-01",
            "readings": [
                {"registerId": "1", "reading": 12345},
                {"registerId": "2", "reading": 678},
            ],
        }

    def test_submit_gas_reading(self):
        result, body = _run(
            "octopus.submit_gas_meter_reading",
            {
                "account_number": "A-AAAA1111",
                "mprn": "9999991",
                "serial_number": "G-SERIAL-1",
                "read_at": "2026-10-01",
                "reading": 4321,
            },
            {"createGasMeterReading": {"readingErrors": None}},
            _meter_point_owner(),
        )
        assert result == {"submitted": True}
        assert body["variables"] == {
            "mprn": "9999991",
            "serialNumber": "G-SERIAL-1",
            "readAt": "2026-10-01",
            "reading": 4321,
        }

    def test_reading_errors_raise_bad_request(self):
        session = fake_session(
            [
                *_meter_point_owner(),
                _token_response(),
                _gql(
                    {
                        "createGasMeterReading": {
                            "readingErrors": [
                                {
                                    "field": "reading",
                                    "errors": [
                                        {"message": "Reading is lower than the last"}
                                    ],
                                }
                            ]
                        }
                    }
                ),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.submit_gas_meter_reading",
                {
                    "account_number": "A-AAAA1111",
                    "mprn": "9999991",
                    "serial_number": "G",
                    "read_at": "2026-10-01",
                    "reading": 1,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "lower than the last" in str(exc.value)

    @pytest.mark.parametrize("readings", [[], ["register_id"], "1"])
    def test_electricity_reading_requires_register_objects(self, readings):
        adapter = _adapter_with(fake_session([_token_response()]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.submit_electricity_meter_reading",
                {
                    "account_number": "A-1",
                    "mpan": "1",
                    "serial_number": "E",
                    "read_at": "d",
                    "readings": readings,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestSmartFlexControl:
    def test_set_device_preferences_rejects_non_object_schedule(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.set_flex_device_preferences",
                {
                    "account_number": "A-1",
                    "device_id": "dev-1",
                    "mode": "CHARGE",
                    "unit": "PERCENTAGE",
                    "schedules": ["MONDAY"],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_device_preferences(self):
        result, body = _run(
            "octopus.set_flex_device_preferences",
            {
                "account_number": "A-1",
                "device_id": "dev-1",
                "mode": "CHARGE",
                "unit": "PERCENTAGE",
                "schedules": [
                    {"day_of_week": "MONDAY", "time": "07:30", "max": 80},
                    {"day_of_week": "TUESDAY", "time": "08:00", "max": 90, "min": 20},
                ],
            },
            {"setDevicePreferences": {"id": "dev-1"}},
            _flex_owner(),
        )
        assert result["device"] == {"id": "dev-1"}
        assert "mutation SetDevicePreferences" in body["query"]
        assert body["variables"] == {
            "input": {
                "deviceId": "dev-1",
                "mode": "CHARGE",
                "unit": "PERCENTAGE",
                "schedules": [
                    {"dayOfWeek": "MONDAY", "time": "07:30", "max": 80},
                    {"dayOfWeek": "TUESDAY", "time": "08:00", "max": 90, "min": 20},
                ],
            }
        }

    def test_update_boost_charge(self):
        result, body = _run(
            "octopus.update_boost_charge",
            {
                "account_number": "A-1",
                "device_id": "dev-1",
                "action": "BOOST",
                "end_time": "2026-10-29T18:00:00Z",
                "target_soc_percentage": 60,
            },
            {"updateBoostCharge": {"id": "dev-1"}},
            _flex_owner(),
        )
        assert result["device"]["id"] == "dev-1"
        assert body["variables"] == {
            "input": {
                "deviceId": "dev-1",
                "action": "BOOST",
                "endTime": "2026-10-29T18:00:00Z",
                "targetSocPercentage": 60,
            }
        }

    def test_update_smart_control(self):
        result, body = _run(
            "octopus.update_flex_device_smart_control",
            {"account_number": "A-1", "device_id": "dev-1", "action": "SUSPEND"},
            {"updateDeviceSmartControl": {"status": {"isSuspended": True}}},
            _flex_owner(),
        )
        assert result["device"]["status"]["isSuspended"] is True
        assert body["variables"] == {
            "input": {"deviceId": "dev-1", "action": "SUSPEND"}
        }


class TestGridExport:
    def test_update_grid_export(self):
        result, body = _run(
            "octopus.update_flex_device_grid_export",
            {"account_number": "A-1", "device_id": "dev-1", "enabled": False},
            {"updateDeviceGridExport": {"id": "dev-1", "status": {"current": "LIVE"}}},
            _flex_owner(),
        )
        assert result["device"]["id"] == "dev-1"
        assert body["query"].lstrip().startswith("mutation UpdateDeviceGridExport")
        assert body["variables"] == {"input": {"deviceId": "dev-1", "enabled": False}}

    def test_grid_export_requires_boolean(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.update_flex_device_grid_export",
                {"account_number": "A-1", "device_id": "dev-1", "enabled": "yes"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestTariffSwitching:
    def test_list_available_products(self):
        meter_points = [{"mpxn": "1200000000001", "products": [{"code": "AGILE-1"}]}]
        result, body = _run(
            "octopus.list_available_products",
            {
                "account_number": "A-1",
                "mpxns": ["1200000000001"],
                "available_at": "2026-11-01T00:00:00Z",
                "include_restricted_products": True,
            },
            {"availableProductsForMeterPoint": meter_points},
        )
        assert result == {"meter_points": meter_points}
        assert "availableProductsForMeterPoint" in body["query"]
        assert body["variables"] == {
            "accountNumber": "A-1",
            "mpxns": ["1200000000001"],
            "availableAt": "2026-11-01T00:00:00Z",
            "includeRestrictedProducts": True,
        }

    def test_available_products_requires_mpxns(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.list_available_products",
                {"account_number": "A-1", "mpxns": [], "available_at": "t"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_product_switch_dates(self):
        result, body = _run(
            "octopus.list_product_switch_dates",
            {"account_number": "A-1", "agreement_id": "11", "max_range": 30},
            {"availableProductSwitchDates": ["2026-11-05", "2026-11-06"]},
            _agreement_owner(),
        )
        assert result == {"switch_dates": ["2026-11-05", "2026-11-06"]}
        assert "availableProductSwitchDates" in body["query"]
        assert body["variables"] == {"agreementId": 11, "maxRange": 30}

    def test_switch_dates_rejects_foreign_agreement(self):
        session = fake_session(_agreement_owner())
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.list_product_switch_dates",
                {"account_number": "A-1", "agreement_id": "99"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


class TestOwnershipChecks:
    @pytest.mark.parametrize(
        "capability,params,owner",
        [
            (
                "octopus.update_boost_charge",
                {"device_id": "dev-other", "action": "BOOST"},
                _flex_owner,
            ),
            (
                "octopus.update_flex_device_smart_control",
                {"device_id": "dev-other", "action": "SUSPEND"},
                _flex_owner,
            ),
            (
                "octopus.list_planned_dispatches",
                {"device_id": "dev-other"},
                _flex_owner,
            ),
            (
                "octopus.get_smart_meter_telemetry",
                {"device_id": "99-99"},
                _smart_meter_owner,
            ),
            (
                "octopus.list_agreement_rates",
                {"agreement_id": "99"},
                _agreement_owner,
            ),
            (
                "octopus.list_measurements",
                {"property_id": "99"},
                _property_owner,
            ),
            (
                "octopus.get_annual_electricity_consumption",
                {"mpan": "1900000000009"},
                _meter_point_owner,
            ),
            (
                "octopus.submit_gas_meter_reading",
                {
                    "mprn": "1234567",
                    "serial_number": "G",
                    "read_at": "2026-10-01",
                    "reading": 1,
                },
                _meter_point_owner,
            ),
        ],
    )
    def test_resource_from_another_account_is_rejected(self, capability, params, owner):
        session = fake_session(owner())
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                capability, {"account_number": "A-1", **params}, _credentials()
            )
        assert exc.value.code == NOT_FOUND
        assert "not found on account A-1" in str(exc.value)
        assert session.request.call_count == len(owner())

    def test_account_number_is_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.update_boost_charge",
                {"device_id": "dev-1", "action": "BOOST"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "account_number" in str(exc.value)


class TestRewardsMutations:
    def test_join_octoplus(self):
        result, body = _run(
            "octopus.join_octoplus",
            {"account_number": "A-1"},
            {"joinOctoplusCampaign": {"outcome": {"octoplus": {"hasEnrolled": True}}}},
        )
        assert result == {"enrolled": True}
        assert body["variables"] == {"accountNumber": "A-1"}

    def test_redeem_loyalty_points(self):
        result, body = _run(
            "octopus.redeem_loyalty_points",
            {"account_number": "A-1", "points": 400},
            {"redeemLoyaltyPointsForAccountCredit": {"pointsRedeemed": 400}},
        )
        assert result == {"points_redeemed": 400}
        assert body["variables"] == {"input": {"accountNumber": "A-1", "points": 400}}


class TestAccountSettingsMutations:
    def test_update_billing_email(self):
        result, body = _run(
            "octopus.update_billing_email",
            {"account_number": "A-1", "billing_email": "bills@example.com"},
            {
                "updateAccountBillingEmail": {
                    "account": {"billingEmail": "bills@example.com"}
                }
            },
        )
        assert result["account"]["billingEmail"] == "bills@example.com"
        assert body["variables"] == {
            "input": {"accountNumber": "A-1", "billingEmail": "bills@example.com"}
        }

    def test_update_billing_name(self):
        _, body = _run(
            "octopus.update_billing_name",
            {"account_number": "A-1", "billing_name": "J Doe", "billing_sub_name": ""},
            {"updateAccountBillingName": {"account": {"billingName": "J Doe"}}},
        )
        assert body["variables"] == {
            "input": {
                "accountNumber": "A-1",
                "billingName": "J Doe",
                "billingSubName": "",
            }
        }

    def test_update_billing_address(self):
        result, body = _run(
            "octopus.update_billing_address",
            {
                "account_number": "A-1",
                "street_address": "1 Test St",
                "locality": "London",
                "postal_code": "SW1A 1AA",
                "country": "GB",
            },
            {"updateAccountBillingAddress": {"account": {"number": "A-1"}}},
        )
        assert result["account"] == {"number": "A-1"}
        assert body["variables"] == {
            "input": {
                "accountNumber": "A-1",
                "billingAddress": {
                    "streetAddress": "1 Test St",
                    "locality": "London",
                    "postalCode": "SW1A 1AA",
                    "country": "GB",
                },
            }
        }

    def test_update_billing_address_requires_a_field(self):
        adapter = _adapter_with(fake_session([_token_response()]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.update_billing_address",
                {"account_number": "A-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_comms_delivery_preference(self):
        _, body = _run(
            "octopus.update_comms_delivery_preference",
            {"account_number": "A-1", "preference": "EMAIL"},
            {"updateCommsDeliveryPreference": {"account": {"number": "A-1"}}},
        )
        assert body["variables"] == {
            "input": {"accountNumber": "A-1", "commsDeliveryPreference": "EMAIL"}
        }

    def test_update_comms_preferences(self):
        result, body = _run(
            "octopus.update_comms_preferences",
            {"opted_in_to_offer_messages": False, "opted_in_to_sms_messages": True},
            {
                "updateCommsPreferences": {
                    "errors": [],
                    "commsPreferences": {"isOptedInToSmsMessages": True},
                }
            },
        )
        assert result["preferences"] == {"isOptedInToSmsMessages": True}
        assert body["variables"] == {
            "input": {
                "isOptedInToOfferMessages": False,
                "isOptedInToSmsMessages": True,
            }
        }

    def test_update_comms_preferences_surfaces_errors(self):
        session = fake_session(
            [
                _token_response(),
                _gql(
                    {
                        "updateCommsPreferences": {
                            "errors": [
                                {"field": "isOptedInToSmsMessages", "messages": ["no"]}
                            ]
                        }
                    }
                ),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.update_comms_preferences",
                {"opted_in_to_sms_messages": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "isOptedInToSmsMessages: no" in str(exc.value)

    def test_update_smart_meter_data_preferences(self):
        result, body = _run(
            "octopus.update_smart_meter_data_preferences",
            {
                "account_number": "A-1",
                "reading_frequency": "DAILY",
                "allow_readings_analysis": False,
            },
            {
                "updateSmartMeterDataPreferences": {
                    "preferencesUpdated": True,
                    "smartMeterDataPreferences": {"readingFrequency": "DAILY"},
                }
            },
        )
        assert result == {
            "updated": True,
            "preferences": {"readingFrequency": "DAILY"},
        }
        assert body["variables"] == {
            "input": {
                "accountNumber": "A-1",
                "readingFrequency": "DAILY",
                "allowReadingsAnalysis": False,
            }
        }

    def test_request_printed_bill(self):
        result, body = _run(
            "octopus.request_printed_bill",
            {"account_number": "A-1", "bill_id": "123"},
            {"requestPrintedBill": {"success": True}},
        )
        assert result == {"requested": True}
        assert body["variables"] == {
            "input": {"accountNumber": "A-1", "billingDocumentId": "123"}
        }


class TestMoneyMutations:
    def test_create_refund_request(self):
        result, body = _run(
            "octopus.create_refund_request",
            {"account_number": "A-1", "amount": 2500},
            {
                "createRefundRequest": {
                    "refundRequest": {"requestedAmountToReturn": 2500}
                }
            },
        )
        assert result["refund_request"]["requestedAmountToReturn"] == 2500
        assert "mutation CreateRefundRequest" in body["query"]
        assert body["variables"] == {
            "input": {"accountNumber": "A-1", "requestedAmount": 2500}
        }

    @pytest.mark.parametrize("amount", [0, -5, "ten", True])
    def test_refund_rejects_bad_amount(self, amount):
        adapter = _adapter_with(fake_session([_token_response()]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.create_refund_request",
                {"account_number": "A-1", "amount": amount},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_payment_schedule_amount(self):
        result, body = _run(
            "octopus.update_payment_schedule_amount",
            {"account_number": "A-1", "amount": 9000, "ledger_number": "L-1"},
            {
                "updatePaymentSchedulePaymentAmount": {
                    "paymentSchedule": {"paymentAmount": 9000}
                }
            },
        )
        assert result["payment_schedule"]["paymentAmount"] == 9000
        assert body["variables"] == {
            "input": {"accountNumber": "A-1", "amount": 9000, "ledgerNumber": "L-1"}
        }

    def test_update_payment_schedule_day(self):
        result, body = _run(
            "octopus.update_payment_schedule_day",
            {"account_number": "A-1", "payment_day": 15},
            {
                "updatePaymentSchedulePaymentDay": {
                    "paymentSchedule": {"paymentDay": 15}
                }
            },
        )
        assert result["payment_schedule"]["paymentDay"] == 15
        assert body["variables"] == {
            "input": {"accountNumber": "A-1", "paymentDay": 15}
        }

    @pytest.mark.parametrize("day", [0, 29, 31, "x"])
    def test_payment_day_out_of_range(self, day):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "octopus.update_payment_schedule_day",
                {"account_number": "A-1", "payment_day": day},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0


def _capability(capability_id: str) -> dict:
    from capabilities import CAPABILITIES

    return next(c for c in CAPABILITIES if c["capability_id"] == capability_id)


class TestCapabilitySchemas:
    @pytest.mark.parametrize(
        "capability_id",
        [
            "octopus.get_electricity_day_unit_rates",
            "octopus.get_electricity_night_unit_rates",
            "octopus.get_electricity_ev_device_peak_unit_rates",
            "octopus.get_electricity_ev_device_off_peak_unit_rates",
            "octopus.get_gas_standard_unit_rates",
            "octopus.get_gas_standing_charges",
        ],
    )
    def test_tariff_rate_page_size_matches_upstream_cap(self, capability_id):
        props = _capability(capability_id)["parameter_schema"]["properties"]
        assert props["page_size"]["maximum"] == 1500

    def test_measurement_frequencies_include_sub_half_hour(self):
        props = _capability("octopus.list_measurements")["parameter_schema"][
            "properties"
        ]
        enum = props["reading_frequency"]["enum"]
        assert {"FIVE_MIN_INTERVAL", "FIFTEEN_MIN_INTERVAL"} <= set(enum)

    def test_meter_readings_description_reads_naturally(self):
        cap = _capability("octopus.list_electricity_meter_readings")
        assert cap["description"].startswith("Register readings for the electricity")


class TestDestructiveFlags:
    def test_mutations_are_destructive_and_reads_are_not(self):
        from capabilities import CAPABILITIES

        mutating = {
            "submit_",
            "set_",
            "update_",
            "join_",
            "redeem_",
            "request_",
            "create_",
        }
        for cap in CAPABILITIES:
            name = cap["capability_id"].split(".", 1)[1]
            expected = any(name.startswith(p) for p in mutating)
            assert bool(cap.get("destructive")) is expected, cap["capability_id"]


class TestCapabilityRegistry:
    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in str(exc)
            except AssertionError:
                pass


class TestVerify:
    def test_verify_success_runs_viewer_query_once(self):
        session = fake_session([_token_response(), _gql({"viewer": {"id": "1"}})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "octopus.get_viewer"
        assert session.request.call_count == 2
        call, body = _gql_call(session)
        assert call.args[:2] == ("POST", API_BASE + "/graphql/")
        assert "viewer" in body["query"]

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"detail": "bad key"})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_read_only_capability(self):
        assert not _capability("octopus.get_viewer").get("destructive")
