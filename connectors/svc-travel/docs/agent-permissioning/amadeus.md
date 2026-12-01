# Amadeus — Agent Permissioning Field Catalog

- **Connector path:** `svc-travel/connector-amadeus`
- **Provider docs reviewed:**
  - https://developers.amadeus.com/self-service
  - https://developers.amadeus.com/self-service/category/flights
  - https://developers.amadeus.com/self-service/category/hotels
  - https://developers.amadeus.com/self-service/apis-docs/guides/authorization-262
- **Capabilities covered:** 10

## Summary

Amadeus for Developers is a REST API gated by **OAuth 2.0 Client Credentials**
(machine-to-machine — there is no per-end-user authorization). The operator
provisions an `api_key` / `api_secret` pair on developers.amadeus.com and the
connector exchanges them for ~30-minute access tokens, cached in-memory per
`(api_key, environment)` tuple. Two environment pools exist
(`test.api.amadeus.com` is free with sandbox data and tight rate limits;
`api.amadeus.com` is real inventory billed per call) — operators choose via
the `environment` credential field (defaults to `test`).

The permissioning hinges are unusual: there are no per-user object IDs to
allowlist. The relevant constraints are **environment scoping**,
**free-text read-surfaces**, **date-range caps on shopping calls**, and
**capability-level deny** for the runtime-opaque `flight_offers` payload on
pricing.

## Credential fields

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `api_key` | Operator-issued. Cap is per-key, not per-user. Rotate via Amadeus dashboard. | none (operator-managed) |
| `api_secret` | Secret. Stored encrypted. | none |
| `environment` | `test` (sandbox, free, rate-limited, **lower data quality**) vs `production` (real inventory, **per-call billing**). | `enum: [test, production]` |

**Operator note:** in `test`, search results are a subset of real inventory
and may be stale; do not trust prices/availability outside of `production`.
In `production`, every successful call is metered against the operator's
Amadeus plan — **operators are responsible for budget caps and cost
tracking**. Constellation does not currently meter per-credential spend.

## Capabilities

### `amadeus.flight_offers_search` — Search flight offers

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `originLocationCode` / `destinationLocationCode` | Public IATA codes. Operators may want to restrict to specific origin/destination pairs (e.g. corporate travel program). | `allowlist` |
| `departureDate` / `returnDate` | Operator may want to **cap how far forward** (or back) agents can shop — useful for budget guardrails and to prevent speculative bulk shopping that burns rate-limit budget. | `date-range` |
| `max` | Bounded 1-250 by schema. Higher values cost more (per offer). | `range` |
| `includedAirlineCodes` / `excludedAirlineCodes` | Carrier policy enforcement (e.g. preferred-carrier programs). | `allowlist` / `blocklist` |
| `travelClass` | Cabin-class policy (e.g. economy-only). | `allowlist` |

---

### `amadeus.flight_offers_price` — Confirm pricing on offers

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `flight_offers` | Runtime-opaque array of offer objects passed straight through to Amadeus. Schema cannot constrain shape. Granting this capability is equivalent to allowing any priced re-check of any prior search result — relatively low risk (no booking), but counts as a billed call. | capability-level deny if not used |

---

### `amadeus.airport_search` — Free-text airport/city search

**Should-be-enum (currently free-text)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `keyword` | `string` | none — inherently free-text | — | n/a |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `keyword` | **Read-surface** — caller-supplied text reaches Amadeus verbatim. Logged provider-side. | `max-length` |
| `countryCode` | Operator may want to restrict to specific countries. | `allowlist` |

---

### `amadeus.airline_lookup` — IATA code → airline name

Lookup-only. `airlineCodes` is required, schema-pattern-constrained.
No additional permissioning concerns.

---

### `amadeus.flight_inspiration_search` — Cheapest destinations from origin

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `origin` | Public IATA. Operator may want to pin permitted origins. | `allowlist` |
| `departureDate` | Same forward-range cap as `flight_offers_search`. | `date-range` |
| `maxPrice` | Operator may want to cap to avoid abusive enumeration. | `range` |

---

### `amadeus.flight_cheapest_date_search` — Cheapest dates for O&D pair

Same permissioning shape as `flight_inspiration_search` plus `destination`.

---

### `amadeus.hotel_search` — List hotels by city

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `cityCode` | Public IATA city code. May want allowlist for corporate travel. | `allowlist` |
| `chainCodes` | Preferred-vendor enforcement. | `allowlist` |
| `radius` | Bounded 0-300 by schema. | `range` |

Source for `hotelIds` consumed by `hotel_offers_search`.

---

### `amadeus.hotel_offers_search` — Bookable hotel offers

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `hotelIds` | Amadeus hotel IDs — public, but operator may want to allowlist for vendor enforcement. | `allowlist` |
| `checkInDate` / `checkOutDate` | Same date-range cap as flight shopping. | `date-range` |
| `priceRange` | Free-text format (`100-300`). Validate adapter-side if tightening is desired. | `max-length` |

---

### `amadeus.points_of_interest` — POIs near lat/long

**Should-be-enum (inherently free-coord)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `latitude` / `longitude` | `number` | none — geographic coordinates | — | n/a |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `radius` | Bounded 0-20 km. | `range` |
| `categories` | Enum-bound by schema. Operator may want to subset. | `allowlist` |

---

### `amadeus.trip_purpose_prediction` — Business vs leisure prediction

Read-only prediction model. No permissioning hinges beyond the IATA origin/
destination pair (subject to the same allowlists as flight shopping).

## Cross-capability themes

- **No per-user object IDs to allowlist.** Amadeus is M2M — there is no
  `workspace_id` / `team_id` analog. Permissioning happens at:
  - the **credential level** (which `api_key` / `environment`),
  - the **route level** (which IATA origins/destinations/cities),
  - and the **time level** (date-range caps on shopping calls).
- **Token-refresh logic** is bounded: on a 401 the adapter evicts the
  cache entry, fetches a fresh token, and retries the call exactly once.
  A second 401 surfaces to the caller as `INVALID_TOKEN` — operators
  should not see retry loops on bad credentials.
- **`environment=test` has different data quality and rate limits than
  `production`.** Test responses may be partial, stale, or synthetic.
  Production calls are billed. The two pools also have separate API key
  scopes — a test-pool key will not work against `api.amadeus.com`.
- **Free-text search queries** (`keyword` on `airport_search`) are
  **read-surfaces**: caller-supplied strings reach Amadeus verbatim and
  are logged provider-side. Apply `max-length` and consider denylisting
  PII patterns.
- **Date ranges on shopping calls** (`flight_offers_search`,
  `flight_inspiration_search`, `flight_cheapest_date_search`,
  `hotel_offers_search`) should be operator-cappable. Without caps an
  agent can enumerate the next 365 days, burning rate-limit budget and
  (in production) operator money.
- **Per-call cost in production is operator-tracked.** Constellation does not
  currently meter per-credential spend against Amadeus; operators must
  rely on Amadeus's own usage dashboard for budget enforcement.
- **No booking surfaces are exposed.** `flight_offers_price` and
  `hotel_offers_search` are read-only price-confirmation calls. Actual
  booking endpoints (`POST /v1/booking/flight-orders`,
  `POST /v2/booking/hotel-orders`) are deferred until Constellation has a
  PCI-isolated credit-card story.
