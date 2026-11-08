# Octopus Energy Connector Spec

**Provider ID:** `octopus`
**Category:** `CategoryOther` (recommended; not yet registered in `providers.go`)
**Auth flow:** `FlowAPIKey`

> **Status:** Not in catalog (intentional). Microservice ships; provider entry not registered in `providers.go`. See [`_status.md`](./_status.md) for the full availability matrix and the move-in/move-out procedure.

## Summary
Octopus Energy (UK utility) REST v1: read account + properties + meter points (electricity MPANs, gas MPRNs), pull half-hourly consumption per meter, and read the public tariff catalogue (products, standard unit rates, standing charges, grid-supply-point lookup). Account/consumption endpoints require the customer's API key; product/tariff/GSP endpoints are public and unauthenticated. Useful for energy-cost monitoring, Agile-tariff load shifting, and renewable-vs-grid mix tracking.

## Provider config

```go
"octopus": {
    ID:          "octopus",
    DisplayName: "Octopus Energy",
    Description: "Read Octopus Energy account, meter consumption, and tariff products",
    Category:    CategoryOther,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "api_key", HelpText: "Personal API key from octopus.energy → Personal details → API access. Sent as HTTP Basic username, empty password.", DocURL: "https://octopus.energy/dashboard/new/accounts/personal-details/api-access"},
    },
},
```

Not currently registered in `src/backend/internal/integrations/providers.go`. Registration is a follow-up — connector code is shipped and tested.

## Auth setup (operator notes)

No platform setup. Each Octopus customer:

1. Sign in at https://octopus.energy/dashboard/.
2. Personal details → API access. Reveal API key (`sk_live_...`).
3. Paste into the Connect modal.

The adapter sends HTTP Basic auth: API key as username, empty password (`(api_key, "")` tuple). Public endpoints (products, rates, GSP) skip auth.

## Capabilities

Base URL: `https://api.octopus.energy/v1`. Authenticated calls cover account and consumption; public calls cover products, tariffs, and GSP lookup.

### `octopus.get_account` (authed)
- **HTTP:** `GET /accounts/{account_number}/`
- **Schema:** `{account_number*: A-XXXXXXXX}`
- Returns the full account: properties, meter points, agreements.

### `octopus.list_electricity_meter_points` (authed)
- Adapter-side projection of `get_account` — flattens `properties[].electricity_meter_points[]` and annotates with `property_id`.
- Source for `mpan` resolver (`x-enum-depends-on: [account_number]`).

### `octopus.list_gas_meter_points` (authed)
- Adapter-side projection — same shape but for `gas_meter_points` / `mprn`.

### `octopus.get_electricity_consumption` (authed)
- **HTTP:** `GET /electricity-meter-points/{mpan}/meters/{serial_number}/consumption/`
- **Schema:** `{account_number, mpan*, serial_number*, period_from (date-time), period_to (date-time), group_by: enum[hour, day, week, month, quarter], order_by: enum[period, -period], page_size (1-25000), page}` — omit `group_by` for raw 30-minute readings.

### `octopus.get_gas_consumption` (authed)
- **HTTP:** `GET /gas-meter-points/{mprn}/meters/{serial_number}/consumption/` — same schema as electricity.

### `octopus.list_products` (public)
- **HTTP:** `GET /products/`
- **Schema:** `{is_variable, is_green, is_tracker, is_prepay, is_business, is_historical, brand, available_at (date-time), page}`

### `octopus.get_product` (public)
- **HTTP:** `GET /products/{product_code}/`
- **Schema:** `{product_code*, tariffs_active_at (date-time)}` — returns tariff codes per GSP region.

### `octopus.get_electricity_standard_unit_rates` (public)
- **HTTP:** `GET /products/{product_code}/electricity-tariffs/{tariff_code}/standard-unit-rates/`
- **Schema:** `{product_code*, tariff_code*, period_from, period_to, page_size, page}` — half-hourly granularity for Agile.

### `octopus.get_electricity_standing_charges` (public)
- **HTTP:** `GET /products/{product_code}/electricity-tariffs/{tariff_code}/standing-charges/`

### `octopus.get_electricity_day_unit_rates` / `octopus.get_electricity_night_unit_rates` (public)
- **HTTP:** `GET /products/{product_code}/electricity-tariffs/{tariff_code}/{day|night}-unit-rates/`
- Two-rate (Economy 7, `E-2R-...`) tariffs. Same schema as standard unit rates.

### `octopus.get_electricity_ev_device_peak_unit_rates` / `octopus.get_electricity_ev_device_off_peak_unit_rates` (public)
- **HTTP:** `GET /products/{product_code}/electricity-tariffs/{tariff_code}/ev-device-{peak|off-peak}-unit-rates/`
- Only set on four-rate EV tariffs. Intelligent Octopus and Octopus Go publish their prices on `standard-unit-rates`, so these return `count: 0` for them. Same schema as standard unit rates.

### `octopus.get_gas_standard_unit_rates` / `octopus.get_gas_standing_charges` (public)
- **HTTP:** `GET /products/{product_code}/gas-tariffs/{tariff_code}/{standard-unit-rates|standing-charges}/`
- Same schema as the electricity rate capabilities. Results under `rates` / `charges`.

Octopus serves at most 1500 rate rows per page whatever `page_size` asks for, so the rate capabilities above cap `page_size` at 1500 (the two original electricity rate reads keep a 25000 maximum and say so in the description).

### `octopus.get_electricity_meter_point` (authed)
- **HTTP:** `GET /electricity-meter-points/{mpan}/`
- **Schema:** `{account_number, mpan*}` — returns `gsp`, `mpan`, `profile_class`. Quickest way to find the region letter for a meter.

### `octopus.list_grid_supply_points` (public)
- **HTTP:** `GET /industry/grid-supply-points/`
- **Schema:** `{page}` — lists every GSP group (`_A` to `_P`).

### `octopus.get_grid_supply_point` (public)
- **HTTP:** `GET /industry/grid-supply-points/?postcode=...`
- Returns GSP region letter (the suffix on regional tariff codes, e.g. `-A`).

### Kraken GraphQL capabilities (authed)

All of these `POST /graphql/`. The adapter first calls `obtainKrakenToken(input: {APIKey})`
with the stored key, then sends the returned JWT as the raw `Authorization` header.
GraphQL errors (HTTP 200 + `errors[]`) map by `extensions.errorType`: `AUTHORIZATION` /
`AUTHENTICATION` → `INVALID_TOKEN`, `NOT_FOUND` → `NOT_FOUND`, `KT-CT-1199` → `RATE_LIMITED`,
anything else → `BAD_REQUEST`. On the token exchange, `KT-CT-1199` is `RATE_LIMITED`,
`AUTHORIZATION` / `AUTHENTICATION` / `VALIDATION` (bad key, `KT-CT-1139`) is `INVALID_TOKEN`,
and anything else is a retryable `UPSTREAM_ERROR`. The JWT is reused per API key until five
minutes before its `exp`; if a reused token is rejected the adapter mints a new one once.

Kraken's device, meter point, agreement and property operations take no account number.
Capabilities that take `device_id`, `mpan`, `mprn`, `agreement_id` or `property_id` therefore
require `account_number` and look the ID up on that account first (through the same list
capability the ID binds to). An ID that is not on the account returns `NOT_FOUND` and nothing
else is sent.
Connection results return `{<items>, count, has_next_page, next_cursor}`; pass
`next_cursor` back as `after`.

| Capability | GraphQL field | Schema |
|---|---|---|
| `octopus.get_viewer` | `viewer` | `{}` |
| `octopus.list_accounts` | `viewer.accounts` | `{}`. Source for the `account_number` binding on GraphQL capabilities. |
| `octopus.get_account_balance` | `account` | `{account_number*}`. Balances in pence. |
| `octopus.list_bills` | `account.bills` | `{account_number*, from_date, to_date, order_by, first, after}` |
| `octopus.list_transactions` | `account.transactions` | `{account_number*, from_date, to_date, order_by, first, after}` |
| `octopus.list_electricity_meters` / `octopus.list_gas_meters` | `account.properties.*MeterPoints.meters` | `{account_number*}`. Source for `meter_id`. |
| `octopus.list_electricity_meter_readings` / `octopus.list_gas_meter_readings` | `electricityMeterReadings` / `gasMeterReadings` | `{account_number*, meter_id*, event_types[], read_from, read_to, first, after}` |
| `octopus.list_smart_meter_devices` | `account.properties.smartDeviceNetworks.smartDevices` | `{account_number*}`. Source for telemetry `device_id`. |
| `octopus.get_smart_meter_telemetry` | `smartMeterTelemetry` | `{account_number*, device_id*, start, end, grouping}`. Needs an Octopus Home Mini. |
| `octopus.list_flex_devices` | `devices` | `{account_number*, property_id}` |
| `octopus.list_planned_dispatches` | `flexPlannedDispatches` | `{account_number*, device_id*}` |
| `octopus.list_completed_dispatches` | `completedDispatches` | `{account_number*}` |
| `octopus.get_octoplus_account_info` | `octoplusAccountInfo` | `{account_number*}` |
| `octopus.list_agreements` | `account.electricityAgreements` + `gasAgreements` | `{account_number*, active}`. Each row has `fuel`. Agile (`HalfHourlyTariff`) rows include `unitRates`. Source for `agreement_id`. |
| `octopus.list_agreement_rates` | `agreementRates` | `{account_number*, agreement_id*, active_at, first, after}` |
| `octopus.list_applicable_rates` | `applicableRates` | `{account_number*, mpxn*, start_at*, end_at*, first, after}` |
| `octopus.get_balance_forecast` | `balanceForecast` | `{account_number*}` |
| `octopus.list_payment_plans` | `paymentPlanDetails` | `{account_number*}` |
| `octopus.list_payment_schedules` | `account.paymentSchedules` | `{account_number*, active, first, after}` |
| `octopus.list_direct_debit_instructions` | `account.directDebitInstructions` | `{account_number*, statuses[], first, after}`. Masked fields only. |
| `octopus.list_payment_methods` | `account.paymentMethods` | `{account_number*, statuses[], first, after}`. Masked fields only. |
| `octopus.list_ledgers` | `account.ledgers` | `{account_number*}`. Source for `ledger_number`. |
| `octopus.get_refund_eligibility` | `account.requestRefundEligibility` + `maximumRefund` | `{account_number*}` |
| `octopus.list_annual_statements` | `account.annualStatements` | `{account_number*, first, after}` |
| `octopus.get_annual_electricity_consumption` | `annualElectricityConsumption` + `extendedAnnualElectricityConsumption` | `{account_number*, mpan*}` |
| `octopus.get_annual_gas_consumption` | `annualGasConsumption` | `{account_number*, mprn*}` |
| `octopus.list_properties` | `properties` | `{account_number*, active}`. Source for `property_id`. |
| `octopus.list_measurements` | `property.measurements` | `{account_number*, property_id*, start_at, end_at, timezone, fuel, reading_frequency, reading_direction, market_supply_point_id, first, after}` |
| `octopus.get_carbon_intensity_forecast` | `getProjectedRegionalCarbonIntensity` | `{postcode*}` |
| `octopus.get_solar_generation_estimate` | `getSolarGenerationEstimate` | `{postcode*, from_date*}` |
| `octopus.list_energy_products` | `energyProducts` | `{postcode*, brand, availability, direction, filter_by[], tags[], exclude_tags[], first, after}`. `brand` defaults to `OCTOPUS_ENERGY` (Kraken returns `KT-GB-9516` without one). `direction: EXPORT` lists export tariffs. |
| `octopus.get_energy_product` | `energyProduct` | `{product_code*, postcode}`. With a postcode the regional tariffs are included, with `unitRate` on gas tariffs. |
| `octopus.list_available_products` | `availableProductsForMeterPoint` | `{account_number*, mpxns*[], available_at*, include_restricted_products}`. Products each meter point could switch to. |
| `octopus.list_product_switch_dates` | `availableProductSwitchDates` | `{account_number*, agreement_id*, max_range}`. Dates the agreement can move to a new product. |
| `octopus.get_heat_pump_status` | `heatPumpStatus` | `{account_number*}` |
| `octopus.get_heat_pump_device` | `heatPumpDevice` | `{account_number*, property_id*}` |
| `octopus.list_prepay_payments` | `prepayPayments` | `{account_number*, first, after}` |
| `octopus.get_electricity_prepay_ledgers` / `octopus.get_gas_prepay_ledgers` | `electricityPrepayLedgers` / `gasPrepayLedgers` | `{account_number*, mpan*/mprn*, serial_number*}` |
| `octopus.list_product_enrolments` | `productEnrolments` | `{account_number*}` |
| `octopus.list_campaigns` | `campaigns` | `{account_number*, status, first, after}` |
| `octopus.list_active_campaign_offers` | `activeCampaignOffers` | `{account_number*}` |
| `octopus.list_vouchers` | `vouchersForAccount` | `{account_number*, redeemable_only, first, after}` |
| `octopus.get_loyalty_points_balance` | `loyaltyPointsBalance` | `{account_number*}` |
| `octopus.list_referrals` | `account.referrals` | `{account_number*, status, first, after}` |
| `octopus.get_weekly_usage_insights` | `weeklyUsageInsights` | `{account_number*}` |
| `octopus.get_winter_gas_comparison` | `getWinterGasComparison` | `{account_number*, property_id*}` |
| `octopus.list_account_events` | `account.events` | `{account_number*, event_types[], first, after}`. Event metadata only, no message bodies. |
| `octopus.get_comms_preferences` | `viewer.preferences` | `{}` |
| `octopus.get_smart_meter_data_preferences` | `smartMeterDataPreferences` | `{account_number*}` |
| `octopus.get_rate_limit_info` | `rateLimitInfo` | `{}` |
| `octopus.get_kraken_version` | `krakenVersion` | `{}` |

### Kraken GraphQL mutations (authed, destructive)

Every capability below sets `"destructive": True`. Kraken mutations take no
idempotency key, so a resent call can apply twice. Mutations are sent with no
transport retries: a 5xx or network error comes back as a non-retryable
`UPSTREAM_ERROR` (the change may or may not have been applied), and a 429 stays a
retryable `RATE_LIMITED` because Kraken applies nothing on a 429.

| Capability | GraphQL mutation | Schema |
|---|---|---|
| `octopus.submit_electricity_meter_reading` | `createElectricityMeterReading` | `{account_number*, mpan*, serial_number*, read_at* (date), readings*[{register_id*, reading*}]}`. `readingErrors` raise `BAD_REQUEST`. |
| `octopus.submit_gas_meter_reading` | `createGasMeterReading` | `{account_number*, mprn*, serial_number*, read_at*, reading*}` |
| `octopus.set_flex_device_preferences` | `setDevicePreferences` | `{account_number*, device_id*, mode*, unit*, schedules*[{day_of_week*, time*, max*, min}]}` |
| `octopus.update_boost_charge` | `updateBoostCharge` | `{account_number*, device_id*, action* (BOOST/CANCEL), end_time, target_soc_percentage}` |
| `octopus.update_flex_device_smart_control` | `updateDeviceSmartControl` | `{account_number*, device_id*, action* (SUSPEND/UNSUSPEND)}` |
| `octopus.update_flex_device_grid_export` | `updateDeviceGridExport` | `{account_number*, device_id*, enabled*}`. Allows or stops a battery or inverter exporting. |
| `octopus.join_octoplus` | `joinOctoplusCampaign` | `{account_number*}` |
| `octopus.redeem_loyalty_points` | `redeemLoyaltyPointsForAccountCredit` | `{account_number*, points*}`. Irreversible. |
| `octopus.update_billing_email` | `updateAccountBillingEmail` | `{account_number*, billing_email*}` |
| `octopus.update_billing_name` | `updateAccountBillingName` | `{account_number*, billing_name*, billing_sub_name}` |
| `octopus.update_billing_address` | `updateAccountBillingAddress` | `{account_number*, street_address, dependent_locality, locality, administrative_area, postal_code, country}`. At least one address field. |
| `octopus.update_comms_delivery_preference` | `updateCommsDeliveryPreference` | `{account_number*, preference* (EMAIL/POSTAL_MAIL)}` |
| `octopus.update_comms_preferences` | `updateCommsPreferences` | Opt-in booleans; at least one. Payload `errors` raise `BAD_REQUEST`. |
| `octopus.update_smart_meter_data_preferences` | `updateSmartMeterDataPreferences` | `{account_number*, reading_frequency*, allow_readings_analysis}` |
| `octopus.request_printed_bill` | `requestPrintedBill` | `{account_number*, bill_id*}` |
| `octopus.create_refund_request` | `createRefundRequest` | `{account_number*, amount* (pence, > 0)}`. Moves money; check `get_refund_eligibility` first. |
| `octopus.update_payment_schedule_amount` | `updatePaymentSchedulePaymentAmount` | `{account_number*, amount* (pence, > 0), ledger_number}` |
| `octopus.update_payment_schedule_day` | `updatePaymentSchedulePaymentDay` | `{account_number*, payment_day* (1-28), ledger_number}` |

Never selected: `AccountUserType.liveSecretKey` (the API key itself),
`ElectricityMeterPointType.installCode` (smart-meter pairing secret),
`iban` / `sortCode` / `bankCode` / `cardNumber` on payment instructions (only the
masked fields are read), `PrepayPaymentType.utrn` and `PrepayCreditTransferType.utrn`
(top-up codes that credit a meter when keyed in), and bill or statement PDF URLs.

## Scope options

API-key shape, no OAuth scopes. The credential gates account/consumption surface; public endpoints work with no credential at all. Permissioning lever is capability-level deny.

## Verify method

**Probe:** `octopus.get_viewer` with no params. The adapter exchanges the API key for a Kraken JWT (`obtainKrakenToken` on `POST https://api.octopus.energy/v1/graphql/`), then runs the read-only `viewer` query. Octopus has no REST endpoint that checks the key without an account number. No other capability is tried if it fails.

**Credentials exercised:** the stored API key, sent to `obtainKrakenToken`; the returned JWT goes in the raw `Authorization` header for the query.

**Status mapping:**
- 200 → `verified=true`.
- 401 / 403, or a rejected key on the token exchange → `INVALID_TOKEN`; mark the integration "needs reconnect".
- 429 or a Kraken throttling error → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **HTTP Basic with empty password.** API key as username. Easy to mis-wire as Bearer; the adapter passes `auth=(api_key, "")` tuple.
- **Octopus is UK-only.** GSP regions are UK Grid Supply Point letters; postcodes are UK format. Schema description calls this out.
- **Half-hourly is the native granularity** for both electricity and gas (smart-meter-fed). Aggregations via `group_by` happen server-side.
- **`tariff_code` is region-suffixed.** `E-1R-AGILE-24-10-01-A` (A = London region). Agents must resolve the GSP letter first via `get_grid_supply_point` to pick the right per-region tariff. Schema doesn't enforce this; documented in capability help.
- **Agile half-hourly rates** update each afternoon for the next day. Polling `get_electricity_standard_unit_rates` for `period_from=tomorrow` is the standard load-shifting pattern.
- **Public endpoints are heavily cached** and tolerate generous parallelism. Authed endpoints have softer caps (the developer docs don't enumerate; Retry-After is honored by shared `HTTPClient`).
- **Meter-point flattening.** A single account can have multiple properties (rental portfolio); each property has its own MPANs/MPRNs. The adapter's `_flatten_meter_points` lifts `property_id` so agents can disambiguate.
- **Kraken GraphQL** (`api.octopus.energy/v1/graphql/`) is reached with the same API key via `obtainKrakenToken`. Most of its fields are staff, partner or organisation-key only; the connector covers the customer-reachable reads listed above.
- **GraphQL excluded:** staff, partner, affiliate, sales, call-centre, on-site job and
  organisation-key operations (most of the 272 queries and 466 mutations); credential
  management (`regenerateSecretKey`, `obtainLongLivedRefreshToken`, `masquerade*`,
  password and MFA mutations); payment-instruction setup flows that collect bank or
  card details through a hosted vendor page (`setUpDirectDebitInstruction*`,
  `storePaymentInstruction`, `getEmbeddedSecretForNewPaymentInstruction*`); and
  SmartFlex onboarding wizards that need an OAuth hand-off to a vehicle or charger maker.
  `initiateProductSwitch` is excluded too: it needs a `quotedProductId` or `offerIdentifier`
  from Kraken's quoting mutations (`createQuoteForAccount` and friends), which are sales
  flows the connector does not cover, so the read side (`list_available_products`,
  `list_product_switch_dates`) is the supported part of tariff switching.
- **REST endpoints excluded:** `POST /accounts/`, `POST /accounts/{n}/tariff-renewal/` and `POST /quotes/...` need an organisation `Token` key, not a customer key. The `/voice/twilio/*` endpoints are internal telephony hooks.

## Open questions

- **Register the provider in `providers.go`.** Connector code is shipped and tested but the backend provider entry is missing. Follow-up.
- **Token rotation.** Octopus doesn't auto-rotate; revocation is dashboard-only. Surface in Connect modal.
- **Webhook for tariff updates.** Octopus doesn't expose one; agents must poll. Document.
- **Smart Meter In Home Display (IHD) live data.** A different API entirely (the Smart Meter Wide Area Network). Out of scope.
