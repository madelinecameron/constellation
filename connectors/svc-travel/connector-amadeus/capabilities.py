"""Amadeus connector capability declarations.

Amadeus Self-Service uses an OAuth2 client_credentials flow under the hood,
but from the user's perspective the credential is a static API key + secret
pair (FlowAPIKey in providers.go). There are no per-request OAuth scopes,
so ``required_scopes`` and ``scope_options`` are left empty everywhere.
"""

_IATA_CODE = {
    "type": "string",
    "minLength": 3,
    "maxLength": 3,
    "pattern": "^[A-Z]{3}$",
    "description": "IATA 3-letter code (airport or city)",
}

_IATA_AIRLINE_CODE = {
    "type": "string",
    "minLength": 2,
    "maxLength": 3,
    "pattern": "^[A-Z0-9]{2,3}$",
    "description": "IATA airline code (2-3 alphanumeric)",
}

_CURRENCY_CODE = {
    "type": "string",
    "minLength": 3,
    "maxLength": 3,
    "pattern": "^[A-Z]{3}$",
    "description": "ISO 4217 currency code",
}

_TRAVEL_CLASS = {
    "type": "string",
    "enum": ["ECONOMY", "PREMIUM_ECONOMY", "BUSINESS", "FIRST"],
    "description": "Travel cabin class",
}


CAPABILITIES = [
    {
        "capability_id": "amadeus.flight_offers_search",
        "provider": "amadeus",
        "description": (
            "Search bookable flight offers between two airports/cities. "
            "Read-only shopping call against Amadeus Self-Service."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "originLocationCode": _IATA_CODE,
                "destinationLocationCode": _IATA_CODE,
                "departureDate": {
                    "type": "string",
                    "format": "date",
                    "description": "Departure date (YYYY-MM-DD). Must be today or later.",
                },
                "returnDate": {
                    "type": "string",
                    "format": "date",
                    "description": "Return date (YYYY-MM-DD) for round trips.",
                },
                "adults": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 9,
                    "default": 1,
                    "description": "Number of adult travelers (12+).",
                },
                "children": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 9,
                    "description": "Number of children (2-11).",
                },
                "infants": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 9,
                    "description": "Number of infants (<2). Cannot exceed adults.",
                },
                "travelClass": _TRAVEL_CLASS,
                "currencyCode": _CURRENCY_CODE,
                "nonStop": {
                    "type": "boolean",
                    "description": "Restrict to non-stop itineraries only.",
                },
                "includedAirlineCodes": {
                    "type": "array",
                    "items": _IATA_AIRLINE_CODE,
                    "description": "Restrict carriers to this allowlist.",
                },
                "excludedAirlineCodes": {
                    "type": "array",
                    "items": _IATA_AIRLINE_CODE,
                    "description": "Exclude these carriers.",
                },
                "max": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 50,
                    "description": "Maximum offers to return (Amadeus caps at 250).",
                },
            },
            "required": [
                "originLocationCode",
                "destinationLocationCode",
                "departureDate",
            ],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "amadeus.flight_offers_price",
        "provider": "amadeus",
        "description": (
            "Confirm price and availability for one or more flight offers "
            "returned by flight_offers_search. Does NOT book."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "flight_offers": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "object"},
                    "description": (
                        "Raw flight-offer objects from a prior "
                        "amadeus.flight_offers_search result."
                    ),
                },
                "travelers": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Optional traveler objects for the pricing call.",
                },
                "payments": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Optional payment objects for the pricing call.",
                },
                "include": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "credit-card-fees",
                            "bags",
                            "other-services",
                            "detailed-fare-rules",
                        ],
                    },
                    "description": "Optional response expansions.",
                },
                "forceClass": {
                    "type": "boolean",
                    "description": "Force the requested travel class even if not bookable.",
                },
            },
            "required": ["flight_offers"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "amadeus.airport_search",
        "provider": "amadeus",
        "description": (
            "Search airports and cities by free-text keyword. "
            "Source for IATA codes used elsewhere."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "keyword": {
                    "type": "string",
                    "minLength": 1,
                    "description": (
                        "Free-text search (airport/city name or partial code). "
                        "e.g. 'paris', 'JFK'."
                    ),
                },
                "subType": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["AIRPORT", "CITY"]},
                    "default": ["AIRPORT", "CITY"],
                    "description": "Location subtypes to include.",
                },
                "countryCode": {
                    "type": "string",
                    "minLength": 2,
                    "maxLength": 2,
                    "pattern": "^[A-Z]{2}$",
                    "description": "ISO 3166 alpha-2 country filter.",
                },
                "page_limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "page[limit]: items per page.",
                },
                "page_offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "page[offset]: pagination offset.",
                },
            },
            "required": ["keyword"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "amadeus.airline_lookup",
        "provider": "amadeus",
        "description": "Resolve IATA airline codes to airline names.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "airlineCodes": {
                    "type": "array",
                    "minItems": 1,
                    "items": _IATA_AIRLINE_CODE,
                    "description": "IATA airline codes to resolve.",
                },
            },
            "required": ["airlineCodes"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "amadeus.flight_inspiration_search",
        "provider": "amadeus",
        "description": (
            "List cheapest destinations reachable from an origin "
            "with optional date/duration constraints."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "origin": _IATA_CODE,
                "departureDate": {
                    "type": "string",
                    "description": (
                        "Departure date or YYYY-MM-DD,YYYY-MM-DD range "
                        "(max 180 days forward, range max 15 days)."
                    ),
                },
                "oneWay": {"type": "boolean"},
                "duration": {
                    "type": "string",
                    "description": "Trip duration in days or N,N range (1-15).",
                },
                "nonStop": {"type": "boolean"},
                "maxPrice": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Maximum price filter in default currency.",
                },
                "viewBy": {
                    "type": "string",
                    "enum": ["COUNTRY", "DATE", "DESTINATION", "DURATION", "WEEK"],
                },
                "currency": _CURRENCY_CODE,
            },
            "required": ["origin"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "amadeus.flight_cheapest_date_search",
        "provider": "amadeus",
        "description": "Find the cheapest dates to fly a given origin/destination pair.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "origin": _IATA_CODE,
                "destination": _IATA_CODE,
                "departureDate": {
                    "type": "string",
                    "description": "Departure date or YYYY-MM-DD,YYYY-MM-DD range.",
                },
                "oneWay": {"type": "boolean"},
                "duration": {
                    "type": "string",
                    "description": "Trip duration in days or N,N range.",
                },
                "nonStop": {"type": "boolean"},
                "maxPrice": {
                    "type": "integer",
                    "minimum": 0,
                },
                "viewBy": {
                    "type": "string",
                    "enum": ["DATE", "DURATION", "WEEK"],
                },
                "currency": _CURRENCY_CODE,
            },
            "required": ["origin", "destination"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "amadeus.hotel_search",
        "provider": "amadeus",
        "description": "List hotels in a city by IATA city code.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cityCode": _IATA_CODE,
                "radius": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 300,
                    "description": "Search radius from city center.",
                },
                "radiusUnit": {
                    "type": "string",
                    "enum": ["KM", "MILE"],
                    "default": "KM",
                },
                "chainCodes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Filter by 2-letter Amadeus hotel chain codes.",
                },
                "amenities": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Filter by amenity codes (e.g. WIFI, POOL).",
                },
                "ratings": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["1", "2", "3", "4", "5"]},
                    "description": "Star-rating filter.",
                },
                "hotelSource": {
                    "type": "string",
                    "enum": ["BEDBANK", "DIRECTCHAIN", "ALL"],
                    "default": "ALL",
                },
            },
            "required": ["cityCode"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "amadeus.hotel_offers_search",
        "provider": "amadeus",
        "description": (
            "Fetch bookable offers for a set of Amadeus hotel IDs. "
            "Use amadeus.hotel_search to resolve hotelIds first."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hotelIds": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string"},
                    "description": (
                        "Amadeus 8-character hotelIds returned by hotel_search."
                    ),
                },
                "adults": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 9,
                    "default": 1,
                },
                "checkInDate": {
                    "type": "string",
                    "format": "date",
                },
                "checkOutDate": {
                    "type": "string",
                    "format": "date",
                },
                "countryOfResidence": {
                    "type": "string",
                    "minLength": 2,
                    "maxLength": 2,
                    "pattern": "^[A-Z]{2}$",
                },
                "roomQuantity": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 9,
                },
                "priceRange": {
                    "type": "string",
                    "description": "e.g. '100-300' (in chosen currency).",
                },
                "currency": _CURRENCY_CODE,
                "paymentPolicy": {
                    "type": "string",
                    "enum": ["GUARANTEE", "DEPOSIT", "NONE"],
                },
                "boardType": {
                    "type": "string",
                    "enum": [
                        "ROOM_ONLY",
                        "BREAKFAST",
                        "HALF_BOARD",
                        "FULL_BOARD",
                        "ALL_INCLUSIVE",
                    ],
                },
                "includeClosed": {"type": "boolean"},
                "bestRateOnly": {"type": "boolean", "default": True},
                "lang": {
                    "type": "string",
                    "description": "ISO 639-1 language code for descriptions.",
                },
            },
            "required": ["hotelIds"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "amadeus.points_of_interest",
        "provider": "amadeus",
        "description": "List tours, sights, and POIs near a lat/long.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "latitude": {
                    "type": "number",
                    "minimum": -90,
                    "maximum": 90,
                },
                "longitude": {
                    "type": "number",
                    "minimum": -180,
                    "maximum": 180,
                },
                "radius": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 20,
                    "description": "Radius in km (default 1).",
                },
                "categories": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "SIGHTS",
                            "BEACH_PARK",
                            "HISTORICAL",
                            "NIGHTLIFE",
                            "RESTAURANT",
                            "SHOPPING",
                        ],
                    },
                },
                "page_limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                },
                "page_offset": {
                    "type": "integer",
                    "minimum": 0,
                },
            },
            "required": ["latitude", "longitude"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "amadeus.trip_purpose_prediction",
        "provider": "amadeus",
        "description": (
            "Predict whether a trip's intent is BUSINESS or LEISURE "
            "given origin/destination/dates."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "originLocationCode": _IATA_CODE,
                "destinationLocationCode": _IATA_CODE,
                "departureDate": {"type": "string", "format": "date"},
                "returnDate": {"type": "string", "format": "date"},
                "searchDate": {
                    "type": "string",
                    "format": "date",
                    "description": "Date the user is searching (defaults to today).",
                },
            },
            "required": [
                "originLocationCode",
                "destinationLocationCode",
                "departureDate",
            ],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "amadeus.transfer_offers_search",
        "provider": "amadeus",
        "description": (
            "Search ground-transport offers (private car, shuttle, taxi, etc.) "
            "between two locations."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "startLocationCode": _IATA_CODE,
                "endLocationCode": _IATA_CODE,
                "startGeoCode": {"type": "string"},
                "endGeoCode": {"type": "string"},
                "startAddressLine": {"type": "string"},
                "endAddressLine": {"type": "string"},
                "startCityName": {"type": "string"},
                "endCityName": {"type": "string"},
                "transferType": {
                    "type": "string",
                    "enum": [
                        "PRIVATE",
                        "SHARED",
                        "TAXI",
                        "HOURLY",
                        "AIRPORT_EXPRESS",
                        "AIRPORT_BUS",
                    ],
                },
                "startDateTime": {"type": "string", "format": "date-time"},
                "passengers": {"type": "integer", "minimum": 1},
                "language": {"type": "string"},
            },
            "required": ["startDateTime", "passengers"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "amadeus.flight_status",
        "provider": "amadeus",
        "description": (
            "Real-time flight leg status (on-time / delayed / cancelled), "
            "origin/destination, terminals, aircraft."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "carrierCode": _IATA_AIRLINE_CODE,
                "flightNumber": {"type": "string"},
                "scheduledDepartureDate": {"type": "string", "format": "date"},
            },
            "required": ["carrierCode", "flightNumber", "scheduledDepartureDate"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "amadeus.flight_delay_prediction",
        "provider": "amadeus",
        "description": (
            "Predict delay probability bucket for a given flight leg "
            "(LESS_THAN_30_MINUTES / BETWEEN_30_AND_60_MINUTES / "
            "BETWEEN_60_AND_120_MINUTES / OVER_120_MINUTES_OR_CANCELLED)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "originLocationCode": _IATA_CODE,
                "destinationLocationCode": _IATA_CODE,
                "departureDate": {"type": "string", "format": "date"},
                "departureTime": {"type": "string"},
                "arrivalDate": {"type": "string", "format": "date"},
                "arrivalTime": {"type": "string"},
                "aircraftCode": {"type": "string"},
                "carrierCode": _IATA_AIRLINE_CODE,
                "flightNumber": {"type": "string"},
                "duration": {
                    "type": "string",
                    "description": "ISO 8601 duration string (e.g. PT2H30M).",
                },
            },
            "required": [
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
            ],
        },
        "required_scopes": [],
    },
]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
