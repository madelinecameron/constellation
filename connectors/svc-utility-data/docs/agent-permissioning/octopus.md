# Octopus Energy — Agent Permissioning Field Catalog

- **Connector path:** `svc-utility-data/connector-octopus`
- **Provider docs reviewed:**
  - https://developer.octopus.energy/rest/
  - https://developer.octopus.energy/rest/reference/products
  - https://developer.octopus.energy/rest/reference/electricity-meter-points
  - https://developer.octopus.energy/rest/reference/consumption
  - https://developer.octopus.energy/rest/reference/grid-supply-points
- **Capabilities covered:** 90

## Summary

Octopus Energy is a UK domestic energy supplier with a public REST API.
Authentication is **HTTP Basic with the customer's API key as the username and
an empty password** (same shape as EasyPost / Stripe-style key-as-username
patterns). API keys are static, customer-scoped, and have no concept of OAuth
scopes — possession of the key grants full read access to that customer's
account, meter points, and consumption history. Operator-side gating must
therefore happen at the **capability + parameter allowlist** layer.

The permissioning hinges are:

- **`account_number`** (outermost, authenticated) — the keystone allowlist for
  any private data. `octopus.list_accounts` lists the accounts the key can
  reach; operators pin `account_number` from it. Capabilities that take a
  device, meter point, agreement or property ID require `account_number` and
  check the ID is on that account before calling Kraken.
- **`mpan`** (electricity Meter Point Administration Number, 13 digits) and
  **`mprn`** (gas Meter Point Reference Number, 6-10 digits) — per-property
  identifiers. UK-regulated PII; log redaction recommended.
- **`serial_number`** — per-meter device identifier; not pre-bound because
  meter swap-outs over time make pinning fragile.

The keystone leakage surface is **`period_from` / `period_to` on the two
consumption capabilities**: Octopus serves half-hourly intraday data for
smart-metered customers (Agile Octopus and similar tariffs), which means a
naive "last year" query can pull ~17,500 rows per meter. Operators should
enforce a maximum date-range span at the resolver layer.

The product / tariff / GSP capabilities are **public** (no API key required).
There is no `public` scope: every capability has `required_scopes: []`, so
capability-level deny is the only way to separate them from account data.

## Capabilities

### `octopus.get_account` — Fetch the full account record

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `account_number` | Keystone allowlist root. Granting this exposes property addresses, meter points, agreement history, and tariff codes. | `allowlist` (single value per credential is typical) |

Source for the `mpan` and `mprn` resolver bindings (via the two list-* projections).

---

### `octopus.list_electricity_meter_points` / `octopus.list_gas_meter_points` — Extract meter points from the account

Both are pure projections of `octopus.get_account` — same `account_number` input,
no extra fields. Exist as separate capabilities so the runtime resolver can bind
`mpan` and `mprn` enums without granting the full account read. Note: granting
either one is essentially equivalent to granting `get_account` because the
adapter reuses the same underlying call.

---

### `octopus.get_electricity_consumption` — Half-hourly electricity readings

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `mpan` | `string` | per-account allowlist via `octopus.list_electricity_meter_points` | — | Octopus API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `account_number` | Required so the resolver can satisfy `mpan`'s `x-enum-depends-on`. | `allowlist` |
| `mpan` | UK-regulated meter point identifier (PII). Pin to specific MPANs. | `allowlist` (depends on `account_number`) |
| `serial_number` | Per-meter device ID. PII-adjacent. | none (runtime — meter swap-outs) |
| `period_from` / `period_to` | **Historical-data-leak surface.** 30-minute granularity means intraday history is large; consumption profiles are themselves sensitive (occupancy inference). Operators should enforce a max span. | `format: date-time`; operator-level `maxSpan` |
| `group_by` | Aggregation bucket (hour/day/week/month/quarter). Coarser aggregation reduces inference risk — recommend defaulting to `day` or coarser for agent reads. | `enum` |
| `page_size` | Bounded 1-25000. | `range` |

**Format hints needed**

- `period_from`, `period_to`: `format: date-time` (ISO 8601).

---

### `octopus.get_gas_consumption` — Half-hourly or daily gas readings

Same shape as electricity with `mprn` swapped for `mpan`. Same permissioning
gaps and same date-range / aggregation guidance.

---

### `octopus.list_products` — List public Octopus tariff products

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `is_variable`, `is_green`, `is_tracker`, `is_prepay`, `is_business` | Filters. | none |
| `available_at` | Time filter. | `format: date-time` |
| `page` | Pagination cursor. | `range` |

Public endpoint — no API key required. Source for the `product_code` resolver
binding.

---

### `octopus.get_product` — Get a single product with embedded tariff codes

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `product_code` | `string` | public allowlist via `octopus.list_products` | — | Octopus API ref |

Public endpoint. Tariffs are embedded in the response and are the only way to
discover regional `tariff_code` values.

---

### `octopus.get_electricity_standard_unit_rates` — Per-tariff p/kWh series

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `product_code` | Public allowlist. | `allowlist` |
| `tariff_code` | Operator-supplied; derived from `product_code` + GSP region letter. There is no `list_tariffs` capability — operators read tariff codes off the `get_product` payload and paste them. Documented as derived. | `allowlist` (inert, derived) |
| `period_from` / `period_to` | Public data — no PII risk, but Agile half-hourly history can be large. | `format: date-time` |
| `page_size` | Bounded 1-25000; Octopus returns at most 1500 rows per page. | `range` |

Public endpoint.

---

### `octopus.get_electricity_standing_charges` — Per-tariff p/day series

Same shape and risk profile as `get_electricity_standard_unit_rates`. Public
endpoint.

---

### `octopus.get_grid_supply_point` — Postcode -> GSP region letter

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `postcode` | UK postcode. **PII-adjacent** — even outward-only codes (e.g. `SW1A`) narrow to a few streets in dense urban areas. Public endpoint, so no API-side gating, but log redaction is recommended. | `max-length`; redact in logs |

Public endpoint. The GSP letter is the suffix on regional `tariff_code` values
(e.g. `-A`, `-B`, ... `-N`), so this is the bridge between a customer's
location and the correct tariff series.

### REST rate variants and meter point lookup

`octopus.get_electricity_day_unit_rates`, `octopus.get_electricity_night_unit_rates`,
`octopus.get_electricity_ev_device_peak_unit_rates`,
`octopus.get_electricity_ev_device_off_peak_unit_rates`,
`octopus.get_gas_standard_unit_rates`, `octopus.get_gas_standing_charges` and
`octopus.list_grid_supply_points` are public and carry the same guidance as the
existing tariff capabilities. `octopus.get_electricity_meter_point` is
authenticated and exposes the GSP region and profile class for an `mpan`.

---

### GraphQL reads (account user data)

| Capability | Permissioning note |
|---|---|
| `octopus.get_viewer` | Returns name, email and mobile of the key holder. PII. |
| `octopus.list_accounts` | Lists every account the key can reach. Pin `account_number` from it. |
| `octopus.get_account_balance`, `octopus.list_bills`, `octopus.list_transactions` | Financial history. Allowlist `account_number`; cap `from_date`/`to_date` span. |
| `octopus.list_electricity_meters`, `octopus.list_gas_meters` | Meter IDs and serials. Same exposure as `get_account`. |
| `octopus.list_*_meter_readings` | Register reads. Same occupancy-inference risk as consumption. |
| `octopus.list_smart_meter_devices`, `octopus.get_smart_meter_telemetry` | Telemetry down to 10-second buckets. Strong occupancy signal: restrict `grouping`. |
| `octopus.list_flex_devices`, `octopus.list_planned_dispatches`, `octopus.list_completed_dispatches` | EV / battery charging schedule. Reveals when a car is at home. |
| `octopus.get_octoplus_account_info` | Rewards enrolment only. Low risk. |
| `octopus.list_agreements`, `octopus.list_agreement_rates`, `octopus.list_applicable_rates` | Tariff contract history and prices. Low to medium risk. |
| `octopus.list_available_products`, `octopus.list_product_switch_dates` | Tariffs a meter could move to and when. Low risk. |
| `octopus.list_payment_schedules`, `octopus.list_payment_plans`, `octopus.list_ledgers`, `octopus.get_refund_eligibility`, `octopus.get_balance_forecast` | Financial standing and debt. Allowlist `account_number`. |
| `octopus.list_direct_debit_instructions`, `octopus.list_payment_methods` | Masked bank and card identifiers plus account holder name. PII; grant sparingly. |
| `octopus.list_properties`, `octopus.list_measurements`, `octopus.get_weekly_usage_insights`, `octopus.get_winter_gas_comparison` | Addresses and interval usage. Same occupancy-inference risk as consumption; cap `start_at`/`end_at`. |
| `octopus.list_prepay_payments`, `octopus.get_*_prepay_ledgers` | Top-up history. Top-up codes are never returned. |
| `octopus.list_account_events`, `octopus.get_comms_preferences` | Contact history metadata and opt-ins. No message bodies. |
| `octopus.get_heat_pump_status`, `octopus.get_heat_pump_device` | Live home temperatures. Occupancy signal. |
| Public-data GraphQL reads (`get_carbon_intensity_forecast`, `get_solar_generation_estimate`, `list_energy_products`, `get_energy_product`, `get_rate_limit_info`, `get_kraken_version`) | Still need the key for the token exchange. Low risk. |

### Destructive capabilities

All carry `"destructive": True`. Kraken mutations take no idempotency key, so
the adapter sends them without transport retries. Every one that takes a
device or meter point ID requires `account_number` and checks the ID is on it.

| Capability | Why it matters | Suggested constraint |
|---|---|---|
| `octopus.create_refund_request` | Moves account credit to the bank. | Deny by default; if granted, cap `amount` with a `maximum`. |
| `octopus.update_payment_schedule_amount`, `octopus.update_payment_schedule_day` | Changes what and when the bank is debited. | Deny by default; cap `amount`. |
| `octopus.redeem_loyalty_points` | Irreversibly converts points to credit. | Cap `points`. |
| `octopus.update_billing_email`, `octopus.update_billing_name`, `octopus.update_billing_address`, `octopus.update_comms_delivery_preference` | Redirects bills. Account-takeover adjacent. | Deny by default. |
| `octopus.update_comms_preferences`, `octopus.update_smart_meter_data_preferences`, `octopus.join_octoplus`, `octopus.request_printed_bill` | Preference and consent changes. | Confirm with the user. |
| `octopus.submit_electricity_meter_reading`, `octopus.submit_gas_meter_reading` | A wrong reading drives a wrong bill. | Pin `mpan`/`mprn`. |
| `octopus.set_flex_device_preferences`, `octopus.update_boost_charge`, `octopus.update_flex_device_smart_control` | Controls when an EV, battery or heat pump runs; boosting charges at peak rates. | Pin `device_id`. |
| `octopus.update_flex_device_grid_export` | Stops or allows a home battery or inverter exporting, which changes export earnings. | Pin `device_id`. |

---

## Cross-capability themes

- **No OAuth scopes.** Octopus uses a static, account-scoped API key with HTTP
  Basic auth (key as username, empty password). All gating must happen at the
  capability + parameter-allowlist layer in Constellation — there is no upstream
  scope to fall back on.
- **`account_number` is the keystone hinge.** Granting it (via any
  authenticated capability) exposes the full property / meter / consumption
  surface. GraphQL capabilities bind `account_number` to
  `octopus.list_accounts`. Kraken's device, meter point, agreement and
  property operations take no account number, so the adapter checks each of
  those IDs against the given account and returns `NOT_FOUND` for one that
  is not on it. Pinning `account_number` therefore also limits those IDs.
- **`mpan` and `mprn` are UK-regulated meter identifiers** — treat as PII.
  Both bind to per-account list capabilities with
  `x-enum-depends-on: [account_number]`.
- **`serial_number` is not pre-bound.** Meter swap-outs (smart meter rollout,
  device replacements) make pinning fragile. Runtime input, operator-pasted.
- **`period_from` / `period_to` on consumption is the historical-data-leak
  surface.** Half-hourly granularity for smart-metered customers means a year
  of intraday data is ~17,500 rows per meter, and consumption profiles enable
  occupancy / lifestyle inference. **Recommend operator-level caps on date
  range span and a default `group_by: day` or coarser for agent reads.**
- **There is no `public` scope.** Every capability has `required_scopes: []`.
  To give an agent tariff / product / GSP lookups without account data, deny
  the authenticated capabilities instead.
- **Agile and other half-hourly tariffs** — flag that intraday consumption
  history can be very large and that the same date-range cap guidance applies
  to the public `standard-unit-rates` endpoint for Agile, where rates also
  change every 30 minutes.
- **`postcode` on GSP lookup is PII-adjacent** even though the endpoint is
  public — document log-redaction expectations.
