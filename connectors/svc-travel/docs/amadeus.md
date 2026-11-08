# Amadeus Connector Spec

**Provider ID:** `amadeus`
**Category:** `CategoryOther`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Amadeus Self-Service: flight shopping (offer search, pricing, inspiration, cheapest dates), hotel shopping (search + offers), reference data (airports/cities, airlines, POIs), and a trip-purpose predictor. Read-only — no booking surface; agents can quote and price but can't issue PNRs. From the operator's perspective the credential is a static `api_key` + `api_secret` pair; under the hood the adapter runs a client-credentials OAuth flow and caches the resulting bearer token (~30 min TTL).

## Provider config

```go
"amadeus": {
    ID:          "amadeus",
    DisplayName: "Amadeus",
    Description: "Search flights, hotels, airports, and points of interest via Amadeus Self-Service",
    Category:    CategoryOther,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "api_key", HelpText: "Use Test or Production app credentials matching the environment your queries target; they're separate.", DocURL: "https://developers.amadeus.com/my-apps"},
        {Name: "api_secret", DocURL: "https://developers.amadeus.com/my-apps"},
    },
},
```

## Auth setup (operator notes)

No platform setup. Each operator:

1. Register at https://developers.amadeus.com.
2. Create an app under My Self-Service Workspace. Amadeus issues **two pairs**: a Test pair (sandbox data) and a Production pair (live, paid). They are not interchangeable.
3. Paste the `api_key` and `api_secret` matching the environment you intend to query. Default environment is `test` (set `credentials.environment: "production"` to switch).

The adapter exchanges credentials for a bearer token via `POST /v1/security/oauth2/token` and caches per `(api_key, environment)` for `expires_in` seconds minus a 60s skew. On 401, the cached token is evicted and one refresh is attempted automatically.

## Capabilities

Hosts: `https://test.api.amadeus.com` (default) and `https://api.amadeus.com` (production). 10 capabilities, all read.

### `amadeus.flight_offers_search`
- **HTTP:** `GET /v2/shopping/flight-offers`
- **Schema:** `{originLocationCode*: IATA, destinationLocationCode*: IATA, departureDate*: date, returnDate, adults (1-9, default 1), children (0-9), infants (0-9), travelClass: enum[ECONOMY, PREMIUM_ECONOMY, BUSINESS, FIRST], currencyCode: ISO4217, nonStop, includedAirlineCodes[], excludedAirlineCodes[], max (1-250, default 50)}`
- Returns `{flight_offers, dictionaries, meta}`. Offers feed `flight_offers_price`.

### `amadeus.flight_offers_price`
- **HTTP:** `POST /v1/shopping/flight-offers/pricing`
- **Schema:** `{flight_offers* (raw objects from search), travelers[], payments[], include: array<enum[credit-card-fees, bags, other-services, detailed-fare-rules]>, forceClass}`
- Confirms current price/availability. Does **not** book.

### `amadeus.airport_search`
- **HTTP:** `GET /v1/reference-data/locations`
- **Schema:** `{keyword*, subType: array<enum[AIRPORT, CITY]> default both, countryCode (ISO3166), page_limit (1-100), page_offset}`

### `amadeus.airline_lookup`
- **HTTP:** `GET /v1/reference-data/airlines`
- **Schema:** `{airlineCodes*: array<IATA>}`

### `amadeus.flight_inspiration_search`
- **HTTP:** `GET /v1/shopping/flight-destinations`
- **Schema:** `{origin*: IATA, departureDate (date or date-range, max 180d forward), oneWay, duration (days or N,N range 1-15), nonStop, maxPrice, viewBy: enum[COUNTRY, DATE, DESTINATION, DURATION, WEEK], currency}`

### `amadeus.flight_cheapest_date_search`
- **HTTP:** `GET /v1/shopping/flight-dates`
- **Schema:** `{origin*, destination*, departureDate, oneWay, duration, nonStop, maxPrice, viewBy: enum[DATE, DURATION, WEEK], currency}`

### `amadeus.hotel_search`
- **HTTP:** `GET /v1/reference-data/locations/hotels/by-city`
- **Schema:** `{cityCode*: IATA, radius (0-300), radiusUnit: enum[KM, MILE] default KM, chainCodes[], amenities[], ratings: array<enum[1..5]>, hotelSource: enum[BEDBANK, DIRECTCHAIN, ALL] default ALL}`

### `amadeus.hotel_offers_search`
- **HTTP:** `GET /v3/shopping/hotel-offers`
- **Schema:** `{hotelIds*: array (8-char Amadeus IDs from hotel_search), adults (1-9, default 1), checkInDate, checkOutDate, countryOfResidence (ISO3166), roomQuantity (1-9), priceRange (e.g. "100-300"), currency, paymentPolicy: enum[GUARANTEE, DEPOSIT, NONE], boardType: enum[ROOM_ONLY, BREAKFAST, HALF_BOARD, FULL_BOARD, ALL_INCLUSIVE], includeClosed, bestRateOnly (default true), lang (ISO639-1)}`

### `amadeus.points_of_interest`
- **HTTP:** `GET /v1/reference-data/locations/pois`
- **Schema:** `{latitude*, longitude*, radius (km, 0-20), categories: array<enum[SIGHTS, BEACH_PARK, HISTORICAL, NIGHTLIFE, RESTAURANT, SHOPPING]>, page_limit, page_offset}`

### `amadeus.transfer_offers_search`
- **HTTP:** `POST /v1/shopping/transfer-offers`
- **Schema:** `{startLocationCode (IATA), endLocationCode (IATA), startGeoCode, endGeoCode, startAddressLine, endAddressLine, startCityName, endCityName, transferType: enum[PRIVATE, SHARED, TAXI, HOURLY, AIRPORT_EXPRESS, AIRPORT_BUS], startDateTime*, passengers*: integer, language}` — ground-transport quote (private car, shuttle, taxi). Returns offers with `id`, `transferType`, `vehicle`, `serviceProvider`, `quotation` (price per offer).

### `amadeus.flight_status`
- **HTTP:** `GET /v2/schedule/flights`
- **Schema:** `{carrierCode*: IATA, flightNumber*, scheduledDepartureDate*}` — real-time leg status (on-time / delayed / cancelled), origin/destination, terminals, aircraft.

### `amadeus.flight_delay_prediction`
- **HTTP:** `GET /v1/travel/predictions/flight-delay`
- **Schema:** `{originLocationCode*, destinationLocationCode*, departureDate*, departureTime*, arrivalDate*, arrivalTime*, aircraftCode*, carrierCode*, flightNumber*, duration*}` — returns delay-probability bucket (`LESS_THAN_30_MINUTES`, `BETWEEN_30_AND_60_MINUTES`, `BETWEEN_60_AND_120_MINUTES`, `OVER_120_MINUTES_OR_CANCELLED`).

### `amadeus.trip_purpose_prediction`
- **HTTP:** `GET /v1/travel/predictions/trip-purpose`
- **Schema:** `{originLocationCode*, destinationLocationCode*, departureDate*, returnDate, searchDate}` — returns `BUSINESS` or `LEISURE` with confidence.

## Scope options

API-key shape; Amadeus has no per-call scopes. Permissioning lever is capability-level deny. Common operator pattern: deny `flight_offers_price` if you only want shopping (price calls are rate-limited harder).

## Verify method

**Probe:** `amadeus.airline_lookup` with `airlineCodes=["AA"]`, run once. The capability mints a client-credentials bearer when none is cached (`POST /v1/security/oauth2/token`), then calls `GET /v1/reference-data/airlines?airlineCodes=AA`, the cheapest authenticated read. A failed probe is the verify result; nothing else is tried.

**Credentials exercised:** the stored `api_key` (as `client_id`) AND `api_secret` (as `client_secret`). The cached bearer is an *output* of verify, not an input.

**Status mapping:**
- 200 from both → `verified=true`.
- 401 on the token call (`invalid_client`) → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 401 on the reference-data call → `INVALID_TOKEN` (rare; usually means scope downgrade).
- 429 → `RATE_LIMITED` (transient; Amadeus enforces per-minute and per-month quotas).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** every public capability requires query parameters, so the probe pins a constant airline code.

## Provider notes

- **Test vs production are entirely separate worlds.** Different hosts, different credentials, different data quality, different rate limits. Test data is a small curated sample (not real availability); test prices are stale. Operators routinely mix up which credential matches which `environment`; the provider's help-text calls this out explicitly.
- **Token TTL ~30 min, client-credentials grant.** Adapter caches in-process per `(api_key, environment)` and refreshes preemptively at `expires_in - 60s`. Multiple replicas refresh independently — Amadeus accepts this.
- **Mid-cache server-side rotation.** On 401 the adapter evicts the cached token, fetches a fresh one, and retries once. Persistent 401s surface to the caller.
- **No booking.** Self-Service deliberately omits PNR creation; the Enterprise APIs handle it. Calling this an MVP for travel is honest framing.
- **`flight_offers_price` accepts raw offer objects.** Pass the entire object from `flight_offers_search`, not just an ID. Amadeus mutates and re-signs offers server-side; truncating fields fails opaquely.
- **Hotel offers split by `hotelIds`.** No "search by city + dates and get offers in one call" — agents must resolve hotels first.
- **Date ranges use comma syntax** (`2026-06-01,2026-06-15`) on inspiration/cheapest-date endpoints. Schema doesn't strictly validate; adapter passes through.
- **Rate limits per credential pair.** Test: ~10 req/s, daily quota varies by endpoint. Production: contract-tier dependent. Shared `HTTPClient` honors `Retry-After`.
- **`max: 250` is the hard ceiling for `flight_offers_search`.** Higher returns 400.

## Roadmap

- **Booking via Enterprise.** Separate `amadeus_enterprise` provider needed for PNR creation (contractual onboarding, different auth model). Defer until operator demand.
- **Transfer booking.** `POST /v1/ordering/transfer-orders` exists but needs PCI-grade payment plumbing; defer with hotel/flight booking.
