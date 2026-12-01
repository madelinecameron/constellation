"""Amadeus Self-Service connector adapter — pure business logic, no gRPC/proto.

Amadeus for Developers REST API. Auth: OAuth 2.0 Client Credentials grant
(machine-to-machine — not user-delegated). Tokens expire in ~30 minutes and
are cached in-memory per (api_key, environment) tuple. On 401 we evict the
cache entry, fetch a fresh token once, and retry; further 401s surface to
the caller.

Environment switch: credentials carry ``environment`` of either ``test``
(``https://test.api.amadeus.com``, default) or ``production``
(``https://api.amadeus.com``). The two pools have different data quality
and rate limits — see ``docs/agent-permissioning/amadeus.md``.

Docs: https://developers.amadeus.com/self-service
"""

import threading
import time
from typing import Any, Optional

from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

API_HOSTS = {
    "test": "https://test.api.amadeus.com",
    "production": "https://api.amadeus.com",
}
DEFAULT_ENV = "test"
TOKEN_PATH = "/v1/security/oauth2/token"
# Refresh ahead of the advertised expiry to avoid races at the edge.
TOKEN_REFRESH_SKEW_SECONDS = 60


class AmadeusAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url="", session=session
        )
        self._token_cache: dict[tuple[str, str], tuple[str, float]] = {}
        self._token_lock = threading.Lock()

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "amadeus.airline_lookup", credentials, params={"airlineCodes": ["AA"]}
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "amadeus.flight_offers_search": self._flight_offers_search,
            "amadeus.flight_offers_price": self._flight_offers_price,
            "amadeus.airport_search": self._airport_search,
            "amadeus.airline_lookup": self._airline_lookup,
            "amadeus.flight_inspiration_search": self._flight_inspiration_search,
            "amadeus.flight_cheapest_date_search": self._flight_cheapest_date_search,
            "amadeus.hotel_search": self._hotel_search,
            "amadeus.hotel_offers_search": self._hotel_offers_search,
            "amadeus.points_of_interest": self._points_of_interest,
            "amadeus.trip_purpose_prediction": self._trip_purpose_prediction,
            "amadeus.transfer_offers_search": self._transfer_offers_search,
            "amadeus.flight_status": self._flight_status,
            "amadeus.flight_delay_prediction": self._flight_delay_prediction,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- Auth & request plumbing ---------------------------------------------

    @staticmethod
    def _resolve_env(credentials: dict) -> tuple[str, str]:
        env = (credentials.get("environment") or DEFAULT_ENV).lower()
        host = API_HOSTS.get(env)
        if not host:
            raise ExecutionError(
                BAD_REQUEST,
                f"invalid environment: {env!r} (expected 'test' or 'production')",
            )
        return env, host

    def _get_token(self, credentials: dict) -> tuple[str, str]:
        api_key = credentials.get("api_key")
        api_secret = credentials.get("api_secret")
        if not api_key or not api_secret:
            raise ExecutionError(
                BAD_REQUEST, "missing api_key or api_secret in credentials"
            )
        env, host = self._resolve_env(credentials)
        cache_key = (api_key, env)

        with self._token_lock:
            cached = self._token_cache.get(cache_key)
            if cached and cached[1] > time.time() + TOKEN_REFRESH_SKEW_SECONDS:
                return cached[0], host

        token, expires_at = self._fetch_token(host, api_key, api_secret)
        with self._token_lock:
            self._token_cache[cache_key] = (token, expires_at)
        return token, host

    def _fetch_token(
        self, host: str, api_key: str, api_secret: str
    ) -> tuple[str, float]:
        http = self._http_factory()
        payload = http.post_json(
            f"{host}{TOKEN_PATH}",
            data={
                "grant_type": "client_credentials",
                "client_id": api_key,
                "client_secret": api_secret,
            },
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept": "application/json",
            },
        )
        access_token = (
            payload.get("access_token") if isinstance(payload, dict) else None
        )
        if not access_token:
            raise ExecutionError(
                INVALID_TOKEN, "amadeus token endpoint returned no access_token"
            )
        expires_in = int(payload.get("expires_in", 1799))
        return access_token, time.time() + expires_in

    def _evict_token(self, credentials: dict) -> None:
        api_key = credentials.get("api_key")
        env = (credentials.get("environment") or DEFAULT_ENV).lower()
        if api_key:
            with self._token_lock:
                self._token_cache.pop((api_key, env), None)

    def _call(
        self,
        method: str,
        path: str,
        credentials: dict,
        *,
        params: Optional[dict] = None,
        json: Any = None,
    ) -> Any:
        token, host = self._get_token(credentials)
        http = self._http_factory()
        url = f"{host}{path}"
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        if json is not None:
            headers["Content-Type"] = "application/json"

        try:
            resp = http.request(method, url, params=params, json=json, headers=headers)
        except ExecutionError as exc:
            if exc.code != INVALID_TOKEN:
                raise
            # Token may have rotated server-side mid-cache; refresh once.
            self._evict_token(credentials)
            token, host = self._get_token(credentials)
            headers["Authorization"] = f"Bearer {token}"
            resp = http.request(
                method, f"{host}{path}", params=params, json=json, headers=headers
            )
        return resp.json() if resp.content else {}

    # -- Capabilities ---------------------------------------------------------

    def _flight_offers_search(self, params: dict, credentials: dict) -> dict:
        query = {
            "originLocationCode": _required(params, "originLocationCode"),
            "destinationLocationCode": _required(params, "destinationLocationCode"),
            "departureDate": _required(params, "departureDate"),
            "adults": str(int(params.get("adults", 1))),
        }
        for src, dst in (
            ("returnDate", "returnDate"),
            ("children", "children"),
            ("infants", "infants"),
            ("travelClass", "travelClass"),
            ("currencyCode", "currencyCode"),
            ("max", "max"),
            ("nonStop", "nonStop"),
            ("includedAirlineCodes", "includedAirlineCodes"),
            ("excludedAirlineCodes", "excludedAirlineCodes"),
        ):
            value = params.get(src)
            if value is None or value == "":
                continue
            if isinstance(value, bool):
                query[dst] = "true" if value else "false"
            elif isinstance(value, list):
                query[dst] = ",".join(str(v) for v in value)
            else:
                query[dst] = str(value)
        payload = self._call(
            "GET", "/v2/shopping/flight-offers", credentials, params=query
        )
        return {
            "flight_offers": payload.get("data", []),
            "dictionaries": payload.get("dictionaries", {}),
            "meta": payload.get("meta", {}),
        }

    def _flight_offers_price(self, params: dict, credentials: dict) -> dict:
        offers = _required(params, "flight_offers")
        if not isinstance(offers, list) or not offers:
            raise ExecutionError(BAD_REQUEST, "flight_offers must be a non-empty list")
        body = {
            "data": {
                "type": "flight-offers-pricing",
                "flightOffers": offers,
            }
        }
        if params.get("payments"):
            body["data"]["payments"] = params["payments"]
        if params.get("travelers"):
            body["data"]["travelers"] = params["travelers"]
        query: dict[str, str] = {}
        if params.get("include"):
            query["include"] = _csv(params["include"])
        if params.get("forceClass") is not None:
            query["forceClass"] = "true" if params["forceClass"] else "false"

        payload = self._call(
            "POST",
            "/v1/shopping/flight-offers/pricing",
            credentials,
            params=query or None,
            json=body,
        )
        return {
            "priced_offers": payload.get("data", {}),
            "dictionaries": payload.get("dictionaries", {}),
        }

    def _airport_search(self, params: dict, credentials: dict) -> dict:
        keyword = _required(params, "keyword")
        query = {
            "keyword": str(keyword),
            "subType": _csv(params.get("subType", ["AIRPORT", "CITY"])),
        }
        if params.get("countryCode"):
            query["countryCode"] = str(params["countryCode"])
        if params.get("page_limit"):
            query["page[limit]"] = str(_clamp(params["page_limit"], 1, 100))
        if params.get("page_offset"):
            query["page[offset]"] = str(int(params["page_offset"]))
        payload = self._call(
            "GET", "/v1/reference-data/locations", credentials, params=query
        )
        return {
            "locations": payload.get("data", []),
            "meta": payload.get("meta", {}),
        }

    def _airline_lookup(self, params: dict, credentials: dict) -> dict:
        codes = _required(params, "airlineCodes")
        query = {"airlineCodes": _csv(codes)}
        payload = self._call(
            "GET", "/v1/reference-data/airlines", credentials, params=query
        )
        return {"airlines": payload.get("data", [])}

    def _flight_inspiration_search(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {"origin": _required(params, "origin")}
        for src in (
            "departureDate",
            "oneWay",
            "duration",
            "nonStop",
            "maxPrice",
            "viewBy",
            "currency",
        ):
            value = params.get(src)
            if value is None or value == "":
                continue
            if isinstance(value, bool):
                query[src] = "true" if value else "false"
            else:
                query[src] = str(value)
        payload = self._call(
            "GET", "/v1/shopping/flight-destinations", credentials, params=query
        )
        return {
            "destinations": payload.get("data", []),
            "dictionaries": payload.get("dictionaries", {}),
            "meta": payload.get("meta", {}),
        }

    def _flight_cheapest_date_search(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {
            "origin": _required(params, "origin"),
            "destination": _required(params, "destination"),
        }
        for src in (
            "departureDate",
            "oneWay",
            "duration",
            "nonStop",
            "maxPrice",
            "viewBy",
            "currency",
        ):
            value = params.get(src)
            if value is None or value == "":
                continue
            if isinstance(value, bool):
                query[src] = "true" if value else "false"
            else:
                query[src] = str(value)
        payload = self._call(
            "GET", "/v1/shopping/flight-dates", credentials, params=query
        )
        return {
            "dates": payload.get("data", []),
            "dictionaries": payload.get("dictionaries", {}),
            "meta": payload.get("meta", {}),
        }

    def _hotel_search(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {"cityCode": _required(params, "cityCode")}
        if params.get("radius"):
            query["radius"] = str(int(params["radius"]))
        if params.get("radiusUnit"):
            query["radiusUnit"] = str(params["radiusUnit"])
        if params.get("chainCodes"):
            query["chainCodes"] = _csv(params["chainCodes"])
        if params.get("amenities"):
            query["amenities"] = _csv(params["amenities"])
        if params.get("ratings"):
            query["ratings"] = _csv(params["ratings"])
        if params.get("hotelSource"):
            query["hotelSource"] = str(params["hotelSource"])
        payload = self._call(
            "GET",
            "/v1/reference-data/locations/hotels/by-city",
            credentials,
            params=query,
        )
        return {
            "hotels": payload.get("data", []),
            "meta": payload.get("meta", {}),
        }

    def _hotel_offers_search(self, params: dict, credentials: dict) -> dict:
        hotel_ids = _required(params, "hotelIds")
        query: dict[str, str] = {"hotelIds": _csv(hotel_ids)}
        for src in (
            "adults",
            "checkInDate",
            "checkOutDate",
            "countryOfResidence",
            "roomQuantity",
            "priceRange",
            "currency",
            "paymentPolicy",
            "boardType",
            "includeClosed",
            "bestRateOnly",
            "lang",
        ):
            value = params.get(src)
            if value is None or value == "":
                continue
            if isinstance(value, bool):
                query[src] = "true" if value else "false"
            else:
                query[src] = str(value)
        payload = self._call(
            "GET", "/v3/shopping/hotel-offers", credentials, params=query
        )
        return {
            "offers": payload.get("data", []),
            "dictionaries": payload.get("dictionaries", {}),
        }

    def _points_of_interest(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {
            "latitude": str(_required(params, "latitude")),
            "longitude": str(_required(params, "longitude")),
        }
        if params.get("radius"):
            query["radius"] = str(int(params["radius"]))
        if params.get("categories"):
            query["categories"] = _csv(params["categories"])
        if params.get("page_limit"):
            query["page[limit]"] = str(_clamp(params["page_limit"], 1, 100))
        if params.get("page_offset"):
            query["page[offset]"] = str(int(params["page_offset"]))
        payload = self._call(
            "GET",
            "/v1/reference-data/locations/pois",
            credentials,
            params=query,
        )
        return {
            "points_of_interest": payload.get("data", []),
            "meta": payload.get("meta", {}),
        }

    def _trip_purpose_prediction(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {
            "originLocationCode": _required(params, "originLocationCode"),
            "destinationLocationCode": _required(params, "destinationLocationCode"),
            "departureDate": _required(params, "departureDate"),
        }
        if params.get("returnDate"):
            query["returnDate"] = str(params["returnDate"])
        if params.get("searchDate"):
            query["searchDate"] = str(params["searchDate"])
        payload = self._call(
            "GET",
            "/v1/travel/predictions/trip-purpose",
            credentials,
            params=query,
        )
        return {"prediction": payload.get("data", {})}

    def _transfer_offers_search(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "startDateTime": _required(params, "startDateTime"),
            "passengers": int(_required(params, "passengers")),
        }
        for src in (
            "startLocationCode",
            "endLocationCode",
            "startGeoCode",
            "endGeoCode",
            "startAddressLine",
            "endAddressLine",
            "startCityName",
            "endCityName",
            "transferType",
            "language",
        ):
            value = params.get(src)
            if value not in (None, ""):
                body[src] = value
        payload = self._call(
            "POST", "/v1/shopping/transfer-offers", credentials, json=body
        )
        return {
            "transfer_offers": payload.get("data", []),
            "dictionaries": payload.get("dictionaries", {}),
            "meta": payload.get("meta", {}),
        }

    def _flight_status(self, params: dict, credentials: dict) -> dict:
        query = {
            "carrierCode": str(_required(params, "carrierCode")),
            "flightNumber": str(_required(params, "flightNumber")),
            "scheduledDepartureDate": str(_required(params, "scheduledDepartureDate")),
        }
        payload = self._call("GET", "/v2/schedule/flights", credentials, params=query)
        return {
            "flights": payload.get("data", []),
            "meta": payload.get("meta", {}),
        }

    def _flight_delay_prediction(self, params: dict, credentials: dict) -> dict:
        required_fields = (
            "originLocationCode",
            "destinationLocationCode",
            "departureDate",
            "departureTime",
            "arrivalDate",
            "arrivalTime",
            "aircraftCode",
            "carrierCode",
            "flightNumber",
            "duration",
        )
        query = {field: str(_required(params, field)) for field in required_fields}
        payload = self._call(
            "GET",
            "/v1/travel/predictions/flight-delay",
            credentials,
            params=query,
        )
        return {"prediction": payload.get("data", {})}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _csv(value) -> str:
    if isinstance(value, list):
        return ",".join(str(v) for v in value)
    return str(value)
