"""Tests for the Amadeus adapter."""

import time

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_HOSTS, AmadeusAdapter


def _token_response(expires_in: int = 1799) -> FakeResponse:
    return FakeResponse(
        200,
        json_body={
            "type": "amadeusOAuth2Token",
            "access_token": "FAKE_TOKEN",
            "expires_in": expires_in,
            "token_type": "Bearer",
        },
    )


def _adapter_with(session) -> AmadeusAdapter:
    adapter = AmadeusAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url="", session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(environment: str = "test") -> dict:
    return {
        "api_key": "key1",
        "api_secret": "secret1",
        "environment": environment,
    }


class TestAuth:
    def test_missing_api_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "amadeus.airline_lookup",
                {"airlineCodes": ["BA"]},
                {"api_secret": "x"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_api_secret(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "amadeus.airline_lookup",
                {"airlineCodes": ["BA"]},
                {"api_key": "x"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_invalid_environment(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "amadeus.airline_lookup",
                {"airlineCodes": ["BA"]},
                {
                    "api_key": "k",
                    "api_secret": "s",
                    "environment": "staging",
                },
            )
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("amadeus.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_token_endpoint_no_access_token(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "amadeus.airline_lookup",
                {"airlineCodes": ["BA"]},
                _credentials(),
            )
        assert exc.value.code == INVALID_TOKEN

    def test_token_cached_per_key_env(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(200, json_body={"data": [{"iataCode": "BA"}]}),
                # No second token fetch — cached
                FakeResponse(200, json_body={"data": [{"iataCode": "AA"}]}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "amadeus.airline_lookup",
            {"airlineCodes": ["BA"]},
            _credentials(),
        )
        adapter.execute(
            "amadeus.airline_lookup",
            {"airlineCodes": ["AA"]},
            _credentials(),
        )
        # 1 token + 2 data calls = 3 requests
        assert session.request.call_count == 3

    def test_token_refresh_when_expired(self):
        session = fake_session(
            [
                _token_response(expires_in=1),  # expires immediately
                FakeResponse(200, json_body={"data": []}),
                _token_response(expires_in=1799),  # refetched
                FakeResponse(200, json_body={"data": []}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "amadeus.airline_lookup",
            {"airlineCodes": ["BA"]},
            _credentials(),
        )
        # Force cache expiry past the skew window
        time.sleep(0)
        adapter._token_cache[("key1", "test")] = ("FAKE_TOKEN", time.time() - 1)
        adapter.execute(
            "amadeus.airline_lookup",
            {"airlineCodes": ["BA"]},
            _credentials(),
        )
        assert session.request.call_count == 4

    def test_environment_routing_production(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(200, json_body={"data": []}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "amadeus.airline_lookup",
            {"airlineCodes": ["BA"]},
            _credentials(environment="production"),
        )
        token_call = session.request.call_args_list[0]
        data_call = session.request.call_args_list[1]
        assert token_call.args[1].startswith(API_HOSTS["production"])
        assert data_call.args[1].startswith(API_HOSTS["production"])

    def test_401_refreshes_token_and_retries_once(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(401, json_body={"error": "invalid_token"}),
                _token_response(),
                FakeResponse(200, json_body={"data": [{"iataCode": "BA"}]}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "amadeus.airline_lookup",
            {"airlineCodes": ["BA"]},
            _credentials(),
        )
        assert result["airlines"] == [{"iataCode": "BA"}]
        assert session.request.call_count == 4

    def test_persistent_401_after_refresh_surfaces(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(401),
                _token_response(),
                FakeResponse(401),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "amadeus.airline_lookup",
                {"airlineCodes": ["BA"]},
                _credentials(),
            )
        assert exc.value.code == INVALID_TOKEN


class TestVerify:
    def test_verify_mints_token_then_runs_airline_lookup_once(self):
        session = fake_session(
            [_token_response(), FakeResponse(200, json_body={"data": []})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "amadeus.airline_lookup"
        assert session.request.call_count == 2
        token_call, probe_call = session.request.call_args_list
        assert token_call.args[1] == f"{API_HOSTS['test']}/v1/security/oauth2/token"
        assert probe_call.args[0] == "GET"
        assert probe_call.args[1] == f"{API_HOSTS['test']}/v1/reference-data/airlines"
        assert probe_call.kwargs["params"] == {"airlineCodes": "AA"}

    def test_verify_with_cached_token_issues_one_request(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(200, json_body={"data": []}),
                FakeResponse(200, json_body={"data": []}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "amadeus.airline_lookup", {"airlineCodes": ["BA"]}, _credentials()
        )
        before = session.request.call_count
        result = adapter.verify(_credentials())
        assert result["verified"] is True
        assert session.request.call_count - before == 1
        assert session.request.call_args.args[1].endswith("/v1/reference-data/airlines")

    def test_verify_401_does_not_fall_back(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": "invalid_client"})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_a_safe_capability(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "amadeus.airline_lookup"
        )
        assert not cap.get("destructive")


class TestErrorMapping:
    def test_404(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(404, json_body={"errors": [{"detail": "missing"}]}),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "amadeus.airline_lookup",
                {"airlineCodes": ["BA"]},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


class TestFlightOffersSearch:
    def test_required_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("amadeus.flight_offers_search", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_search(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"id": "1", "price": {"total": "200.00"}}],
                        "dictionaries": {"carriers": {"BA": "British Airways"}},
                        "meta": {"count": 1},
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "amadeus.flight_offers_search",
            {
                "originLocationCode": "JFK",
                "destinationLocationCode": "LHR",
                "departureDate": "2026-12-01",
                "returnDate": "2026-12-10",
                "adults": 2,
                "travelClass": "BUSINESS",
                "currencyCode": "USD",
                "nonStop": True,
                "max": 25,
                "includedAirlineCodes": ["BA", "AA"],
            },
            _credentials(),
        )
        assert result["flight_offers"][0]["id"] == "1"
        assert result["dictionaries"]["carriers"]["BA"] == "British Airways"
        data_call = session.request.call_args_list[1]
        params = data_call.kwargs["params"]
        assert params["originLocationCode"] == "JFK"
        assert params["departureDate"] == "2026-12-01"
        assert params["returnDate"] == "2026-12-10"
        assert params["adults"] == "2"
        assert params["travelClass"] == "BUSINESS"
        assert params["nonStop"] == "true"
        assert params["max"] == "25"
        assert params["includedAirlineCodes"] == "BA,AA"
        headers = data_call.kwargs["headers"]
        assert headers["Authorization"] == "Bearer FAKE_TOKEN"


class TestFlightOffersPrice:
    def test_requires_offers(self):
        adapter = _adapter_with(fake_session([_token_response()]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "amadeus.flight_offers_price",
                {"flight_offers": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_price(self):
        offer = {"id": "1", "type": "flight-offer"}
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "flightOffers": [offer],
                            "type": "flight-offers-pricing",
                        },
                        "dictionaries": {},
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "amadeus.flight_offers_price",
            {
                "flight_offers": [offer],
                "include": ["bags", "credit-card-fees"],
            },
            _credentials(),
        )
        assert result["priced_offers"]["flightOffers"] == [offer]
        data_call = session.request.call_args_list[1]
        body = data_call.kwargs["json"]
        assert body["data"]["type"] == "flight-offers-pricing"
        assert body["data"]["flightOffers"] == [offer]
        assert data_call.kwargs["params"]["include"] == "bags,credit-card-fees"


class TestAirportSearch:
    def test_search(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"iataCode": "LHR", "name": "Heathrow"}],
                        "meta": {"count": 1},
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "amadeus.airport_search",
            {
                "keyword": "lond",
                "subType": ["AIRPORT"],
                "countryCode": "GB",
                "page_limit": 10,
                "page_offset": 5,
            },
            _credentials(),
        )
        assert result["locations"][0]["iataCode"] == "LHR"
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["keyword"] == "lond"
        assert params["subType"] == "AIRPORT"
        assert params["countryCode"] == "GB"
        assert params["page[limit]"] == "10"
        assert params["page[offset]"] == "5"


class TestAirlineLookup:
    def test_lookup(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"iataCode": "BA", "businessName": "BRITISH AIRWAYS"}]
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "amadeus.airline_lookup",
            {"airlineCodes": ["BA", "AA"]},
            _credentials(),
        )
        assert result["airlines"][0]["iataCode"] == "BA"
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["airlineCodes"] == "BA,AA"


class TestFlightInspiration:
    def test_search(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"destination": "PAR", "price": {"total": "120.00"}}],
                        "meta": {"count": 1},
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "amadeus.flight_inspiration_search",
            {"origin": "MAD", "maxPrice": 200, "nonStop": True},
            _credentials(),
        )
        assert result["destinations"][0]["destination"] == "PAR"
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["origin"] == "MAD"
        assert params["maxPrice"] == "200"
        assert params["nonStop"] == "true"


class TestFlightCheapestDates:
    def test_search(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={"data": [{"departureDate": "2026-12-15"}]},
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "amadeus.flight_cheapest_date_search",
            {"origin": "JFK", "destination": "LHR", "oneWay": False},
            _credentials(),
        )
        assert result["dates"][0]["departureDate"] == "2026-12-15"
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["origin"] == "JFK"
        assert params["destination"] == "LHR"
        assert params["oneWay"] == "false"


class TestHotelSearch:
    def test_search(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"hotelId": "ABCDE123", "name": "Grand"}],
                        "meta": {"count": 1},
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "amadeus.hotel_search",
            {
                "cityCode": "PAR",
                "radius": 5,
                "ratings": ["4", "5"],
                "amenities": ["WIFI"],
            },
            _credentials(),
        )
        assert result["hotels"][0]["hotelId"] == "ABCDE123"
        data_call = session.request.call_args_list[1]
        assert data_call.args[0] == "GET"
        assert data_call.args[1] == (
            API_HOSTS["test"] + "/v1/reference-data/locations/hotels/by-city"
        )
        params = data_call.kwargs["params"]
        assert params["cityCode"] == "PAR"
        assert params["radius"] == "5"
        assert params["ratings"] == "4,5"
        assert params["amenities"] == "WIFI"


class TestHotelOffersSearch:
    def test_search(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"hotel": {"hotelId": "ABCDE123"}, "offers": [{}]}],
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "amadeus.hotel_offers_search",
            {
                "hotelIds": ["ABCDE123", "XYZAB456"],
                "adults": 2,
                "checkInDate": "2026-12-01",
                "checkOutDate": "2026-12-05",
                "bestRateOnly": False,
            },
            _credentials(),
        )
        assert result["offers"][0]["hotel"]["hotelId"] == "ABCDE123"
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["hotelIds"] == "ABCDE123,XYZAB456"
        assert params["adults"] == "2"
        assert params["bestRateOnly"] == "false"


class TestPointsOfInterest:
    def test_query(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"name": "Eiffel Tower", "category": "SIGHTS"}],
                        "meta": {"count": 1},
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "amadeus.points_of_interest",
            {
                "latitude": 48.8584,
                "longitude": 2.2945,
                "radius": 2,
                "categories": ["SIGHTS", "HISTORICAL"],
            },
            _credentials(),
        )
        assert result["points_of_interest"][0]["name"] == "Eiffel Tower"
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["latitude"] == "48.8584"
        assert params["longitude"] == "2.2945"
        assert params["radius"] == "2"
        assert params["categories"] == "SIGHTS,HISTORICAL"


class TestTripPurposePrediction:
    def test_predict(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "result": "BUSINESS",
                            "probability": "0.92",
                        }
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "amadeus.trip_purpose_prediction",
            {
                "originLocationCode": "JFK",
                "destinationLocationCode": "LHR",
                "departureDate": "2026-12-01",
                "returnDate": "2026-12-03",
            },
            _credentials(),
        )
        assert result["prediction"]["result"] == "BUSINESS"
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["originLocationCode"] == "JFK"
        assert params["returnDate"] == "2026-12-03"


class TestTransferOffersSearch:
    def test_search(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "id": "1",
                                "transferType": "PRIVATE",
                                "quotation": {"monetaryAmount": "85.00"},
                            }
                        ]
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "amadeus.transfer_offers_search",
            {
                "startLocationCode": "CDG",
                "endAddressLine": "5 Rue de Rivoli, Paris",
                "startDateTime": "2026-12-01T10:00:00",
                "passengers": 2,
                "transferType": "PRIVATE",
            },
            _credentials(),
        )
        assert result["transfer_offers"][0]["transferType"] == "PRIVATE"
        body = session.request.call_args_list[1].kwargs["json"]
        assert body["passengers"] == 2
        assert body["startLocationCode"] == "CDG"

    def test_missing_passengers(self):
        session = fake_session([_token_response()])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "amadeus.transfer_offers_search",
                {"startDateTime": "2026-12-01T10:00:00"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestFlightStatus:
    def test_status(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "type": "DatedFlight",
                                "scheduledDepartureDate": "2026-12-01",
                                "flightDesignator": {
                                    "carrierCode": "BA",
                                    "flightNumber": "100",
                                },
                            }
                        ]
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "amadeus.flight_status",
            {
                "carrierCode": "BA",
                "flightNumber": "100",
                "scheduledDepartureDate": "2026-12-01",
            },
            _credentials(),
        )
        assert result["flights"][0]["flightDesignator"]["carrierCode"] == "BA"
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["carrierCode"] == "BA"


class TestFlightDelayPrediction:
    def test_predict(self):
        session = fake_session(
            [
                _token_response(),
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "result": "LESS_THAN_30_MINUTES",
                            "probability": "0.71",
                        }
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "amadeus.flight_delay_prediction",
            {
                "originLocationCode": "JFK",
                "destinationLocationCode": "LHR",
                "departureDate": "2026-12-01",
                "departureTime": "20:00:00",
                "arrivalDate": "2026-12-02",
                "arrivalTime": "08:00:00",
                "aircraftCode": "777",
                "carrierCode": "BA",
                "flightNumber": "178",
                "duration": "PT7H",
            },
            _credentials(),
        )
        assert result["prediction"]["result"] == "LESS_THAN_30_MINUTES"
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["aircraftCode"] == "777"

    def test_missing_field(self):
        session = fake_session([_token_response()])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "amadeus.flight_delay_prediction",
                {"originLocationCode": "JFK"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
