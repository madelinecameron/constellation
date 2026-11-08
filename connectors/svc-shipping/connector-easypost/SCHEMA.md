# EasyPost Connector — Target Schema Spec

Target `parameter_schema` for every EasyPost capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Permissioning notes: [`../docs/agent-permissioning/easypost.md`](../docs/agent-permissioning/easypost.md)
- Provider docs: <https://docs.easypost.com/docs/addresses>, <https://docs.easypost.com/docs/shipments>

## Design decisions (settled)

1. **Resolver bindings where a list capability exists.** ID params carry
   `x-enum-from` pointing at the matching `easypost.list_*` capability
   (`list_shipments`, `list_addresses`, `list_trackers`, `list_batches`,
   `list_pickups`, `list_scan_forms`, `list_refunds`, `list_insurances`,
   `list_claims`, `list_usps_claims`, `list_events`, `list_webhooks`,
   `list_end_shippers`, `list_carrier_accounts`, `list_carrier_types`,
   `list_child_users`, `list_api_keys`). IDs with no list endpoint
   (`prcl_*`, `rate_*`, `cstinfo_*`, `cstitem_*`, `order_*`, `payload_*`,
   report IDs) stay free-form strings.
2. **No OAuth scopes.** Auth is a single static API key (HTTP Basic, key as
   username). The capability declarations expose a synthetic `api` scope so
   the shell's `required_scopes` plumbing is satisfied; it is not a real
   per-capability fence.
3. **`address` / `parcel` accept ID-or-inline (`oneOf`).** EasyPost accepts
   both forms in shipment/pickup creation; the schema reflects that.
4. **`options` (shipment) and `predefined_package` (parcel) stay free-form.**
   Each carrier's set is different (USPS, UPS, FedEx, DHL); schema cannot
   encode the union. Documented inline.
5. **Money-movers are `destructive`.** `buy_shipment`, `create_and_buy_*`,
   `buy_batch`, `buy_order`, `buy_pickup`, `insure_shipment`,
   `create_insurance`, Luma buys and `fund_wallet` all carry
   `destructive: True`. The permissioning doc recommends capability-level
   deny by default for them.

## Per-capability target schemas

### `easypost.create_address`

Required: `street1`. All other fields optional. `verify` triggers EasyPost's
delivery-confidence verification; `verify_strict` makes verification failure a
hard error.

### `easypost.create_parcel`

Required: `weight` (ounces). `predefined_package` is carrier-specific free-text
(e.g. `FlatRateEnvelope`); when set, dimensions are ignored.

### `easypost.create_shipment`

Required: `to_address`, `from_address`, `parcel` — each as either an ID
(`adr_*` / `prcl_*`) or an inline object (`oneOf`). `options` and
`customs_info` are free-form pass-through. `carrier_accounts` is a list of
`ca_*` IDs to fence rate generation.

### `easypost.buy_shipment` — MONEY-MOVER

Required: `shipment_id` (`shp_*`), `rate_id` (`rate_*`). Commits real funds
and prints a real label. See permissioning doc.

### `easypost.get_shipment`

Required: `shipment_id`.

### `easypost.list_shipments`

All optional. Cursor pagination via `before_id` / `after_id`. `purchased`
filter flips between purchased and unpurchased.

### `easypost.refund_shipment`

Required: `shipment_id`. Carrier-dependent processing time.

### `easypost.track_shipment`

Either `tracker_id` OR `tracking_code` (+ optional `carrier`). Validated at
the adapter level — schema can't express `oneOf required-by-presence`.

### `easypost.list_carrier_accounts`

No parameters. Source of `ca_*` IDs for the `carrier_accounts` allowlist.

### `easypost.create_pickup` — Carrier commitment

Required: `shipment_id`, `address`, `min_datetime`, `max_datetime`. Some
carriers charge a pickup fee. See permissioning doc.

### Capabilities added for full API coverage

The schemas live in `capabilities.py`; `docs/easypost.md` has the endpoint
table. Notable shapes:

- `create_and_buy_shipment`, `create_and_buy_order`: same inputs as the
  create call plus required `carrier_accounts` and `service`.
- `create_pickup`: `shipment_id` or `batch_id` (adapter enforces one).
  Buying the pickup is a separate `buy_pickup` call.
- `create_report` / `list_reports`: `type` is an enum of the seven EasyPost
  report types and is validated before it becomes a path segment.
- `get_claim_payout_report`: `month` must match `YYYY-MM`.
- `create_claim_message`: requires `idempotency_key` so retries do not post
  twice. EasyPost treats it as optional; the connector requires it on purpose.
- `create_carrier_account`: rejects custom-workflow types (FedEx, UPS, USPS
  Ship, Amazon, UPS DAP, wallet carriers) with `BAD_REQUEST`.
- `track_shipment`: optional `is_return` is sent as
  `tracker.options.is_return` when creating a tracker.
- `insurance` on `buy_shipment` and the `create_and_buy_*` shipment calls
  accepts a USD string or number.
- `fund_wallet` / `delete_payment_method`: take `priority`
  (`primary`/`secondary`); the adapter reads `/payment_methods` to resolve
  the card or bank account ID. `amount` is a string of USD cents.
- `get_carrier_metadata`: `carriers` and `types` arrays are sent
  comma-joined.

All path segments built from params are URL-escaped and reject `/`, `\`,
`?`, `#`, `.` and `..`.

## Cross-capability themes

- `carrier_accounts` array items carry
  `x-enum-from: easypost.list_carrier_accounts`.
- `options` (on shipments) and `predefined_package` (on parcels) are
  carrier-specific unions the schema cannot encode — same situation as
  Monday's `column_values`.
- API-key tier (`EZTK` test vs `EZAK` prod) is the only credential-level
  fence. Detect via prefix at credential-storage time, not in the connector.
