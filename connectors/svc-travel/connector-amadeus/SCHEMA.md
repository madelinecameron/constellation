# Amadeus Connector — Target Schema Spec

Target `parameter_schema` for every Amadeus capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/amadeus.md`](../docs/agent-permissioning/amadeus.md)
- Provider docs: <https://developers.amadeus.com/self-service>

## Design decisions (settled)

1. **OAuth 2.0 Client Credentials grant.** Machine-to-machine — there is no
   per-user authorization. Operator provisions an API key/secret pair on
   developers.amadeus.com and ClawBand stores both as credentials.
2. **`environment` is a credential, not a parameter.** Operators pick `test`
   (free, sandbox data, lower rate limits) or `production` (billed per call,
   real inventory). Default `test`. The two pools have different data quality
   — flagged in the permissioning doc.
3. **Tokens are cached in-memory per (api_key, environment) tuple** with a
   60-second refresh skew. On 401, evict and retry exactly once; further 401s
   surface to the caller. Per-pid cache only — there is no cross-replica
   sharing (acceptable: Amadeus allows multiple concurrent tokens).
4. **No resolver bindings.** Amadeus identifiers are stable, public, and IATA-
   standardised (airport/city codes, airline codes, hotel IDs). `cityCode`,
   `originLocationCode`, etc. are inert — operators paste codes or look them
   up via `airport_search`. Hotel IDs come from `hotel_search`.
5. **`flight_offers` payload on `flight_offers_price` is runtime opaque.** It
   is the raw flight-offer object returned by `flight_offers_search`. Schema
   cannot encode its shape (the Amadeus contract is itself ~30 nested fields
   per offer with carrier-dependent variation). The adapter requires it as a
   non-empty array; granting `flight_offers_price` is equivalent to allowing
   any priced re-check of any search result.
6. **IATA codes carry `pattern: ^[A-Z]{3}$`.** Airline codes
   `^[A-Z0-9]{2,3}$`. Country codes `^[A-Z]{2}$`. Currencies `^[A-Z]{3}$`.
   Travel class is enum-bound.
7. **`max` on `flight_offers_search` clamped 1-250** (Amadeus's API max).
8. **Pagination on `airport_search` and `points_of_interest`** uses
   `page[limit]` / `page[offset]` — exposed as `page_limit` / `page_offset`
   for schema friendliness; adapter translates.
9. **Free-text fields (`keyword` on `airport_search`)** are read-surfaces —
   they reach Amadeus verbatim. Documented at the field level and in the
   permissioning doc.

## Per-capability target schemas

### `amadeus.flight_offers_search`

```python
{
    "type": "object",
    "properties": {
        "originLocationCode": _IATA_CODE,
        "destinationLocationCode": _IATA_CODE,
        "departureDate": {"type": "string", "format": "date"},
        "returnDate": {"type": "string", "format": "date"},
        "adults": {"type": "integer", "minimum": 1, "maximum": 9, "default": 1},
        "children": {"type": "integer", "minimum": 0, "maximum": 9},
        "infants": {"type": "integer", "minimum": 0, "maximum": 9},
        "travelClass": _TRAVEL_CLASS,
        "currencyCode": _CURRENCY_CODE,
        "nonStop": {"type": "boolean"},
        "includedAirlineCodes": {"type": "array", "items": _IATA_AIRLINE_CODE},
        "excludedAirlineCodes": {"type": "array", "items": _IATA_AIRLINE_CODE},
        "max": {"type": "integer", "minimum": 1, "maximum": 250, "default": 50},
    },
    "required": ["originLocationCode", "destinationLocationCode", "departureDate"],
}
```

Source for `flight_offers` consumed by `flight_offers_price`.

---

### `amadeus.flight_offers_price`

```python
{
    "type": "object",
    "properties": {
        "flight_offers": {"type": "array", "minItems": 1, "items": {"type": "object"}},
        "travelers": {"type": "array", "items": {"type": "object"}},
        "payments": {"type": "array", "items": {"type": "object"}},
        "include": {"type": "array", "items": {"type": "string", "enum": [...]}},
        "forceClass": {"type": "boolean"},
    },
    "required": ["flight_offers"],
}
```

`flight_offers` is runtime opaque — passed through to Amadeus as-is.

---

### `amadeus.airport_search`

```python
{
    "type": "object",
    "properties": {
        "keyword": {"type": "string", "minLength": 1},
        "subType": {
            "type": "array",
            "items": {"type": "string", "enum": ["AIRPORT", "CITY"]},
        },
        "countryCode": {"type": "string", "pattern": "^[A-Z]{2}$"},
        "page_limit": {"type": "integer", "minimum": 1, "maximum": 100},
        "page_offset": {"type": "integer", "minimum": 0},
    },
    "required": ["keyword"],
}
```

`keyword` is a read-surface — passed verbatim to Amadeus.

---

### `amadeus.airline_lookup`

```python
{
    "type": "object",
    "properties": {
        "airlineCodes": {"type": "array", "minItems": 1, "items": _IATA_AIRLINE_CODE},
    },
    "required": ["airlineCodes"],
}
```

---

### `amadeus.flight_inspiration_search`

```python
{
    "type": "object",
    "properties": {
        "origin": _IATA_CODE,
        "departureDate": {"type": "string"},
        "oneWay": {"type": "boolean"},
        "duration": {"type": "string"},
        "nonStop": {"type": "boolean"},
        "maxPrice": {"type": "integer", "minimum": 0},
        "viewBy": {
            "type": "string",
            "enum": ["COUNTRY", "DATE", "DESTINATION", "DURATION", "WEEK"],
        },
        "currency": _CURRENCY_CODE,
    },
    "required": ["origin"],
}
```

---

### `amadeus.flight_cheapest_date_search`

```python
{
    "type": "object",
    "properties": {
        "origin": _IATA_CODE,
        "destination": _IATA_CODE,
        "departureDate": {"type": "string"},
        "oneWay": {"type": "boolean"},
        "duration": {"type": "string"},
        "nonStop": {"type": "boolean"},
        "maxPrice": {"type": "integer", "minimum": 0},
        "viewBy": {"type": "string", "enum": ["DATE", "DURATION", "WEEK"]},
        "currency": _CURRENCY_CODE,
    },
    "required": ["origin", "destination"],
}
```

---

### `amadeus.hotel_search`

```python
{
    "type": "object",
    "properties": {
        "cityCode": _IATA_CODE,
        "radius": {"type": "integer", "minimum": 0, "maximum": 300},
        "radiusUnit": {"type": "string", "enum": ["KM", "MILE"], "default": "KM"},
        "chainCodes": {"type": "array", "items": {"type": "string"}},
        "amenities": {"type": "array", "items": {"type": "string"}},
        "ratings": {
            "type": "array",
            "items": {"type": "string", "enum": ["1", "2", "3", "4", "5"]},
        },
        "hotelSource": {"type": "string", "enum": ["BEDBANK", "DIRECTCHAIN", "ALL"]},
    },
    "required": ["cityCode"],
}
```

Source for `hotelIds` consumed by `hotel_offers_search`.

---

### `amadeus.hotel_offers_search`

```python
{
    "type": "object",
    "properties": {
        "hotelIds": {"type": "array", "minItems": 1, "items": {"type": "string"}},
        "adults": {"type": "integer", "minimum": 1, "maximum": 9, "default": 1},
        "checkInDate": {"type": "string", "format": "date"},
        "checkOutDate": {"type": "string", "format": "date"},
        "countryOfResidence": {"type": "string", "pattern": "^[A-Z]{2}$"},
        "roomQuantity": {"type": "integer", "minimum": 1, "maximum": 9},
        "priceRange": {"type": "string"},
        "currency": _CURRENCY_CODE,
        "paymentPolicy": {"type": "string", "enum": ["GUARANTEE", "DEPOSIT", "NONE"]},
        "boardType": {"type": "string", "enum": [...]},
        "includeClosed": {"type": "boolean"},
        "bestRateOnly": {"type": "boolean", "default": True},
        "lang": {"type": "string"},
    },
    "required": ["hotelIds"],
}
```

---

### `amadeus.points_of_interest`

```python
{
    "type": "object",
    "properties": {
        "latitude": {"type": "number", "minimum": -90, "maximum": 90},
        "longitude": {"type": "number", "minimum": -180, "maximum": 180},
        "radius": {"type": "integer", "minimum": 0, "maximum": 20},
        "categories": {"type": "array", "items": {"type": "string", "enum": [...]}},
        "page_limit": {"type": "integer", "minimum": 1, "maximum": 100},
        "page_offset": {"type": "integer", "minimum": 0},
    },
    "required": ["latitude", "longitude"],
}
```

---

### `amadeus.trip_purpose_prediction`

```python
{
    "type": "object",
    "properties": {
        "originLocationCode": _IATA_CODE,
        "destinationLocationCode": _IATA_CODE,
        "departureDate": {"type": "string", "format": "date"},
        "returnDate": {"type": "string", "format": "date"},
        "searchDate": {"type": "string", "format": "date"},
    },
    "required": ["originLocationCode", "destinationLocationCode", "departureDate"],
}
```

## Validation checklist

- [ ] All IATA fields carry the appropriate `pattern`.
- [ ] No resolver bindings (`x-enum-from`) — Amadeus IDs are public/IATA.
- [ ] Date fields carry `format: date`.
- [ ] `max` on `flight_offers_search` clamped to Amadeus's 250 ceiling.
- [ ] `flight_offers` on pricing call documented as runtime-opaque.
- [ ] `pytest -x` clean.

## Known follow-ups

1. **Flight booking** (`POST /v1/booking/flight-orders`) — write-surface; deferred
   until ClawBand has a credit-card / PCI-isolation story.
2. **Hotel booking** (`POST /v2/booking/hotel-orders`) — same gating as above.
3. **Seat maps** (`GET /v1/shopping/seatmaps`) — read-only, easy add later.
4. **Flight delay / on-time prediction endpoints** — read-only, deferred until
   demand surfaces.
5. **Per-credential cost reporting hooks** — production calls are billed; emit
   metering events so operators can budget.
