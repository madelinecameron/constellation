# EasyPost Connector Spec

**Provider ID:** `easypost`
**Category:** `CategoryOther`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Multi-carrier shipping via EasyPost: verify addresses, describe parcels, rate shipments across enabled carriers (USPS, UPS, FedEx, DHL Express, ...), purchase labels, track packages, refund unused labels, and schedule carrier pickups. Two key tiers — `EZTK*` (test, no real money / no real labels) and `EZAK*` (production, every `buy_shipment` debits the wallet) — are not interchangeable; the credential pins the tier.

## Provider config

```go
"easypost": {
    ID:          "easypost",
    DisplayName: "EasyPost",
    Description: "Address verification, shipment rating, label purchase, and tracking",
    Category:    CategoryOther,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "api_key", HelpText: "Test and Production keys are separate and not interchangeable; pick the one matching your intent.", DocURL: "https://www.easypost.com/account/api-keys"},
    },
},
```

The adapter accepts the key as `credentials.access_token` *or* `credentials.api_key` for backward compat with shell plumbing that uses `access_token`.

## Auth setup (operator notes)

No platform setup. Each user:

1. Create an EasyPost account at https://www.easypost.com.
2. Account → API Keys. Generate either a Test key (`EZTK...`) for development or a Production key (`EZAK...`) for live labels.
3. Paste into the Connect modal.

Auth is HTTP Basic — API key as username, empty password. Wired via `requests.auth.HTTPBasicAuth(api_key, "")`.

## Capabilities

Base URL: `https://api.easypost.com/v2` (stateless rates use `https://api.easypost.com/beta`). Most write endpoints take a wrapper key (`{shipment: {...}}`, `{address: {...}}`); the adapter handles the wrapping.

### `easypost.create_address`
- **HTTP:** `POST /addresses`
- **Schema:** `{street1*, street2, city, state, zip, country, name, company, phone, email, residential, verify (bool), verify_strict (bool)}`
- Returns `adr_*` ID. Setting `verify: true` runs delivery verification (soft warnings); `verify_strict: true` makes verification failures hard-fail. Both are sent as top-level booleans next to `address`, and only when true, because EasyPost verifies whenever either key is present.

### `easypost.verify_address`
- **HTTP:** `GET /addresses/{address_id}/verify`
- **Schema:** `{address_id*}`
- Re-runs delivery verification against an existing `adr_*` record; returns the address with `verifications: {delivery, zip4}`.

### `easypost.list_addresses`
- **HTTP:** `GET /addresses`
- **Schema:** `{page_size (1-100, default 20), before_id, after_id}` — cursor pagination.

### `easypost.create_parcel`
- **HTTP:** `POST /parcels`
- **Schema:** `{length, width, height, weight*, predefined_package}` — weight is ounces. `predefined_package` (e.g. `FlatRateEnvelope`) ignores dimensions.
- Returns `prcl_*` ID.

### `easypost.create_shipment`
- **HTTP:** `POST /shipments`
- **Schema:** `{to_address*, from_address*, parcel*, customs_info, options, carrier_accounts[], reference}` — addresses and parcel accept either an ID string or an inline object (adapter normalizes via `_ref_or_inline`).
- Returns shipment with a `rates[]` array. Pick one's `id` and pass to `buy_shipment`.

### `easypost.buy_shipment`
- **HTTP:** `POST /shipments/{shipment_id}/buy`
- **Schema:** `{shipment_id*, rate_id*, insurance (USD string or number), carbon_offset, end_shipper_id}`
- **MONEY-MOVER.** Commits funds against the EasyPost wallet, prints a real label. Carrier-specific charges apply.

### `easypost.get_shipment`
- **HTTP:** `GET /shipments/{shipment_id}`

### `easypost.list_shipments`
- **HTTP:** `GET /shipments`
- **Schema:** `{page_size (1-100, default 20), before_id, after_id, start_datetime, end_datetime, purchased}` — cursor pagination.

### `easypost.refund_shipment`
- **HTTP:** `POST /shipments/{shipment_id}/refund`
- **Schema:** `{shipment_id*}`
- **Destructive:** yes (money-mover). Carrier-dependent — USPS processes within ~14 days; others vary.

### `easypost.track_shipment`
- **HTTP:** `GET /trackers/{tracker_id}` *or* `POST /trackers`
- **Schema:** `{tracker_id, tracking_code, carrier, is_return}` — `is_return` is sent as `tracker.options.is_return` on create. One of `tracker_id` or `tracking_code` required. Recommend supplying `carrier` (USPS/UPS/FedEx/DHLExpress) when creating; EasyPost auto-detect is lower accuracy.

### `easypost.list_trackers`
- **HTTP:** `GET /trackers`
- **Schema:** `{page_size (1-100, default 20), before_id, after_id, tracking_code, carrier}` — cursor pagination; optional filters narrow to a single carrier or code.

### `easypost.list_carrier_accounts`
- **HTTP:** `GET /carrier_accounts`
- Source for the `carrier_accounts[]` parameter on shipments and pickups (`ca_*` IDs).

### `easypost.create_pickup`
- **HTTP:** `POST /pickups`
- **Schema:** `{shipment_id | batch_id, address*, min_datetime*, max_datetime*, is_account_address, instructions, reference, carrier_accounts[]}`
- Returns the pickup with `pickup_rates[]`. Nothing is dispatched until `easypost.buy_pickup` buys one of those rates. Some carriers charge a pickup fee.

## Capability table

Every capability, its endpoint (relative to `https://api.easypost.com/v2`), and whether it is flagged `destructive`. Sections below the table cover the original capabilities in more detail.

### Addresses

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.create_address` | `POST /addresses` | no |
| `easypost.create_and_verify_address` | `POST /addresses/create_and_verify` | no |
| `easypost.verify_address` | `GET /addresses/{id}/verify` | no |
| `easypost.get_address` | `GET /addresses/{id}` | no |
| `easypost.list_addresses` | `GET /addresses` | no |

### Parcels

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.create_parcel` | `POST /parcels` | no |
| `easypost.get_parcel` | `GET /parcels/{id}` | no |

### Customs

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.create_customs_item` | `POST /customs_items` | no |
| `easypost.get_customs_item` | `GET /customs_items/{id}` | no |
| `easypost.create_customs_info` | `POST /customs_infos` | no |
| `easypost.get_customs_info` | `GET /customs_infos/{id}` | no |

### Shipments and rates

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.create_shipment` | `POST /shipments` | no |
| `easypost.create_and_buy_shipment` | `POST /shipments (with service)` | yes |
| `easypost.buy_shipment` | `POST /shipments/{id}/buy` | yes |
| `easypost.get_shipment` | `GET /shipments/{id}` | no |
| `easypost.list_shipments` | `GET /shipments` | no |
| `easypost.refund_shipment` | `POST /shipments/{id}/refund` | yes |
| `easypost.convert_shipment_label` | `GET /shipments/{id}/label` | no |
| `easypost.insure_shipment` | `POST /shipments/{id}/insure` | yes |
| `easypost.regenerate_rates` | `POST /shipments/{id}/rerate` | no |
| `easypost.generate_shipment_form` | `POST /shipments/{id}/forms` | no |
| `easypost.get_rate` | `GET /rates/{id}` | no |
| `easypost.get_stateless_rates` | `POST https://api.easypost.com/beta/rates` | no |

### SmartRate

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.get_smartrates` | `GET /shipments/{id}/smartrate` | no |
| `easypost.estimate_delivery_date` | `GET /shipments/{id}/smartrate/delivery_date` | no |
| `easypost.recommend_ship_date` | `GET /shipments/{id}/smartrate/precision_shipping` | no |
| `easypost.estimate_deliver_by` | `POST /smartrate/deliver_by` | no |
| `easypost.estimate_deliver_on` | `POST /smartrate/deliver_on` | no |

### Luma

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.get_luma_promise` | `POST /luma/promise` | no |
| `easypost.create_and_buy_luma_shipment` | `POST /shipments/luma` | yes |
| `easypost.buy_shipment_luma` | `POST /shipments/{id}/luma` | yes |

### Trackers

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.track_shipment` | `POST /trackers or GET /trackers/{id}` | no |
| `easypost.list_trackers` | `GET /trackers` | no |
| `easypost.get_trackers_batch` | `POST /trackers/batch` | no |
| `easypost.delete_tracker` | `DELETE /trackers/{id}` | yes |

### Batches

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.create_batch` | `POST /batches` | no |
| `easypost.list_batches` | `GET /batches` | no |
| `easypost.get_batch` | `GET /batches/{id}` | no |
| `easypost.add_batch_shipments` | `POST /batches/{id}/add_shipments` | yes |
| `easypost.remove_batch_shipments` | `POST /batches/{id}/remove_shipments` | yes |
| `easypost.buy_batch` | `POST /batches/{id}/buy` | yes |
| `easypost.generate_batch_label` | `POST /batches/{id}/label` | no |
| `easypost.create_batch_scan_form` | `POST /batches/{id}/scan_form` | no |

### Scan forms

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.create_scan_form` | `POST /scan_forms` | no |
| `easypost.list_scan_forms` | `GET /scan_forms` | no |
| `easypost.get_scan_form` | `GET /scan_forms/{id}` | no |

### Pickups

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.create_pickup` | `POST /pickups` | no |
| `easypost.buy_pickup` | `POST /pickups/{id}/buy` | yes |
| `easypost.cancel_pickup` | `POST /pickups/{id}/cancel` | yes |
| `easypost.list_pickups` | `GET /pickups` | no |
| `easypost.get_pickup` | `GET /pickups/{id}` | no |

### Orders

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.create_order` | `POST /orders` | no |
| `easypost.create_and_buy_order` | `POST /orders (with service)` | yes |
| `easypost.get_order` | `GET /orders/{id}` | no |
| `easypost.buy_order` | `POST /orders/{id}/buy` | yes |

### Refunds

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.create_refund` | `POST /refunds` | yes |
| `easypost.list_refunds` | `GET /refunds` | no |
| `easypost.get_refund` | `GET /refunds/{id}` | no |

### Insurance

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.create_insurance` | `POST /insurances` | yes |
| `easypost.list_insurances` | `GET /insurances` | no |
| `easypost.get_insurance` | `GET /insurances/{id}` | no |
| `easypost.refund_insurance` | `POST /insurances/{id}/refund` | yes |

### Claims

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.create_claim` | `POST /claims` | yes |
| `easypost.list_claims` | `GET /claims` | no |
| `easypost.get_claim` | `GET /claims/{id}` | no |
| `easypost.cancel_claim` | `POST /claims/{id}/cancel` | yes |
| `easypost.list_claim_messages` | `GET /claims/{id}/messages` | no |
| `easypost.create_claim_message` | `POST /claims/{id}/messages` | yes |
| `easypost.get_claim_payout_report` | `GET /claim_payout_reports/{month}` | no |

### USPS carrier claims

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.list_usps_claims` | `GET /carrier_claims/usps_claims` | no |
| `easypost.list_usps_claims_needing_info` | `GET /carrier_claims/usps_claims/needs_info` | no |
| `easypost.get_usps_claim` | `GET /carrier_claims/usps_claims/{id}` | no |
| `easypost.create_usps_claim` | `POST /carrier_claims/usps_claims` | yes |
| `easypost.submit_usps_claim_evidence` | `POST /carrier_claims/usps_claims/{id}/evidence` | yes |
| `easypost.submit_usps_claims_evidence_bulk` | `POST /carrier_claims/usps_claims/evidence` | yes |

### Events

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.list_events` | `GET /events` | no |
| `easypost.get_event` | `GET /events/{id}` | no |
| `easypost.list_event_payloads` | `GET /events/{id}/payloads` | no |
| `easypost.get_event_payload` | `GET /events/{id}/payloads/{payload_id}` | no |

### Webhooks

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.create_webhook` | `POST /webhooks` | yes |
| `easypost.list_webhooks` | `GET /webhooks` | no |
| `easypost.get_webhook` | `GET /webhooks/{id}` | no |
| `easypost.update_webhook` | `PATCH /webhooks/{id}` | yes |
| `easypost.delete_webhook` | `DELETE /webhooks/{id}` | yes |

### Reports

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.create_report` | `POST /reports/{type}` | no |
| `easypost.list_reports` | `GET /reports/{type}` | no |
| `easypost.get_report` | `GET /reports/{id}` | no |

### End shippers

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.create_end_shipper` | `POST /end_shippers` | no |
| `easypost.list_end_shippers` | `GET /end_shippers` | no |
| `easypost.get_end_shipper` | `GET /end_shippers/{id}` | no |
| `easypost.update_end_shipper` | `PUT /end_shippers/{id}` | yes |

### Carrier accounts and metadata

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.list_carrier_accounts` | `GET /carrier_accounts` | no |
| `easypost.get_carrier_account` | `GET /carrier_accounts/{id}` | no |
| `easypost.create_carrier_account` | `POST /carrier_accounts` (custom-workflow types rejected) | yes |
| `easypost.update_carrier_account` | `PATCH /carrier_accounts/{id}` | yes |
| `easypost.delete_carrier_account` | `DELETE /carrier_accounts/{id}` | yes |
| `easypost.list_carrier_types` | `GET /carrier_types` | no |
| `easypost.get_carrier_metadata` | `GET /metadata/carriers` | no |

### Users and API keys

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.get_user` | `GET /users or /users/{id}` | no |
| `easypost.update_user` | `PATCH /users/{id}` | yes |
| `easypost.update_brand` | `PATCH /users/{id}/brand` | yes |
| `easypost.create_child_user` | `POST /users` | yes |
| `easypost.list_child_users` | `GET /users/children` | no |
| `easypost.delete_child_user` | `DELETE /users/{id}` | yes |
| `easypost.list_api_keys` | `GET /api_keys` | no |
| `easypost.enable_api_key` | `POST /api_keys/{id}/enable` | yes |
| `easypost.disable_api_key` | `POST /api_keys/{id}/disable` | yes |
| `easypost.delete_api_key` | `DELETE /api_keys/{id}` | yes |

### Billing

| Capability | Endpoint | Destructive |
|---|---|---|
| `easypost.list_payment_methods` | `GET /payment_methods` | no |
| `easypost.fund_wallet` | `GET /payment_methods, then POST /credit_cards/{id}/charges or /bank_accounts/{id}/charges` | yes |
| `easypost.delete_payment_method` | `GET /payment_methods, then DELETE /credit_cards/{id} or /bank_accounts/{id}` | yes |

## Scope options

API-key shape, no OAuth scopes. The credential-level fence is the API key tier (test vs prod). Capability-level deny is the permissioning lever: every capability flagged `destructive` in the table above, and especially the money-movers (`buy_*`, `create_and_buy_*`, `insure_shipment`, `create_insurance`, `fund_wallet`).

Money-moving calls (`buy_*`, `create_and_buy_*`, `insure_shipment`, `create_insurance`, `fund_wallet`) are sent with automatic retries turned off. EasyPost has no idempotency key for them, so a retry after a timeout or 5xx could buy twice. A timeout or 5xx comes back as a retryable `UPSTREAM_ERROR`; check the account (for example `list_shipments`) before calling again.

Account-management capabilities (carrier accounts, users, child users, API keys, billing) only work with a production key; test keys get `INVALID_TOKEN`/`BAD_REQUEST` from EasyPost.

## Verify method

**Probe:** `easypost.list_addresses` with `page_size=1` (`GET https://api.easypost.com/v2/addresses`), called once via `probe_verify`. No other capability is tried. It works with both test and production keys; account endpoints such as `list_carrier_accounts` and `get_user` reject test keys.

**Credentials exercised:** the stored API key via HTTP Basic Auth with the key as the username and an empty password (NOT `Authorization: Bearer` — EasyPost uses Basic).

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (account suspended).
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Test vs production keys diverge in subtle ways.** Test keys (`EZTK*`) generate labels with watermarks, return stubbed rates, and never debit the wallet — but they also can't generate International labels, can't verify some carrier-account types, and certain carriers (e.g. UPS) reject tracking lookups in test. Document in Connect modal.
- **`buy_shipment` is a money-mover.** Always charges. Treat capability deny as the default for non-trusted agents.
- **`_ref_or_inline` shape.** Addresses, parcels, and pickup addresses accept either a resource ID string or an inline object; the adapter promotes strings to `{id: "..."}`. Agents can either pre-create and reuse, or send inline.
- **`weight` is ounces, not grams or pounds.** US-centric API quirk; surface in help-text.
- **Rates can vary minute-to-minute.** EasyPost rates are quoted at create-shipment time and pinned to the rate row; if you wait too long the rate may become invalid (carrier-side change). Generally fine within ~24h.
- **Carrier-account filtering.** `carrier_accounts[]` on shipments scopes rate generation; on pickups scopes carrier selection. Omit for "all enabled".
- **Tracker creation is partial idempotency.** EasyPost dedupes trackers by `(carrier, tracking_code)`; resubmitting returns the existing tracker.
- **International shipments require `customs_info`.** Free-form object (declarations, contents type, EEL/PFC, etc.). Adapter doesn't validate; carrier returns 422 on missing.
- **List endpoint returns `{shipments, has_more}` shape.** Cursor pagination via `before_id` / `after_id`.

## Response scrubbing

- Carrier accounts: `credentials` and `test_credentials` are removed; `fields` entries with `visibility` `password` or `masked` have their `value` replaced with `***`.
- Webhooks: `webhook_secret` is removed; `custom_headers[].value` is masked to its last 4 characters.
- Event payloads: every `request_headers` value except `Accept`, `Content-Length`, `Content-Type` and `User-Agent` is replaced with `***`, and `user:password@` is removed from `request_url`.
- API keys, child users, users: every `key` field is masked to its last 4 characters.

## Not covered

| Endpoint | Reason |
|---|---|
| `POST /api_keys` | Mints a new API key; the key must be scrubbed from the response, so the call is useless to an agent. |
| `POST /beta/setup_intents`, `POST /credit_cards`, `POST /beta/financial_connections_sessions`, `POST /bank_accounts` | Stripe client-side payment method flows, limited to ReferralCustomers and parent accounts; returns a `client_secret`. |
| `/referral_customers`, `/beta/referral_customers/*` | Needs a partner API key and sales approval. |
| `POST /customer_portal/account_link`, `POST /embeddables/session` | Forge platform program only. |
| `POST /alpha/readydocs/packslip` | Alpha, subscription feature enabled by EasyPost support. |
| `PATCH /users/{id}` password fields | Credential change; `update_user` only sends profile and recharge fields. |
| `GET /trackers?tracking_codes[]` | Array query encoding is undocumented; use `get_trackers_batch`. |
| `POST /batches/create_and_buy` | Undocumented and removed from the EasyPost SDKs. Use `create_batch`, wait for the batch state `created`, then `buy_batch`. |
| `POST /carrier_accounts/register`, `/register_oauth`, `/open` | Custom-workflow carrier types (FedEx, UPS, USPS Ship, Amazon, UPS DAP, wallet carriers) need carrier-specific registration or OAuth flows; connect them in the EasyPost dashboard. `create_carrier_account` rejects these types. |
