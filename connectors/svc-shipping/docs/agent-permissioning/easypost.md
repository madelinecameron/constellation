# EasyPost — Agent Permissioning Field Catalog

- **Connector path:** `svc-shipping/connector-easypost`
- **Provider docs reviewed:**
  - https://docs.easypost.com/docs/addresses
  - https://docs.easypost.com/docs/parcels
  - https://docs.easypost.com/docs/shipments
  - https://docs.easypost.com/docs/trackers
  - https://docs.easypost.com/docs/carrier-accounts
  - https://docs.easypost.com/docs/pickups
- **Capabilities covered:** 112 (detailed notes below cover the original set; see `docs/easypost.md` for the full table)

## Summary

EasyPost has **no OAuth and no scope system** — auth is a single static API key
sent via HTTP Basic (key as username, empty password). The only credential-level
fence is the **API key tier**:

- `EZTK*` — test key. Generates non-functional labels at no cost. Safe default.
- `EZAK*` — production key. Real labels, real money.

Detect tier by prefix at credential-storage time; the connector does not
introspect.

Within a given key, all 10 capabilities are equally reachable. Resource IDs
(`adr_*`, `prcl_*`, `shp_*`, `rate_*`, `trk_*`, `ca_*`) are runtime opaque —
they are created mid-session and have no stable enumeration to bind a resolver
against. The only listable resource is `carrier_accounts`, which can serve as
an allowlist source for the `carrier_accounts` field on shipments and pickups
(future enhancement).

**The primary permissioning lever is capability-level deny.** Two capabilities
warrant deny-by-default:

- **`easypost.buy_shipment`** — MONEY-MOVER. Commits funds from the EasyPost
  wallet (or linked carrier postage account) and prints a real label. Cannot
  be undone except via `refund_shipment`, which is carrier-dependent and
  partial (USPS only refunds postage, not surcharges; non-USPS carriers vary).
- **`easypost.create_pickup`** — Carrier commitment. Dispatches a driver and
  may incur a pickup fee. Less catastrophic than `buy_shipment` but still a
  side-effecting external commitment.

The other 8 capabilities (`create_address`, `create_parcel`, `create_shipment`,
`get_shipment`, `list_shipments`, `refund_shipment`, `track_shipment`,
`list_carrier_accounts`) are safe by default — they either read state or
create EasyPost-internal records that have no external effect until
`buy_shipment` is called.

## Capabilities added for full API coverage

Deny by default (money or irreversible carrier action):
`create_and_buy_shipment`, `insure_shipment`, `buy_batch`,
`buy_order`, `create_and_buy_order`, `buy_pickup`,
`create_insurance`, `buy_shipment_luma`, `create_and_buy_luma_shipment`,
`fund_wallet`.

Deny unless the agent manages the account (production key only):
`create_carrier_account`, `update_carrier_account`, `delete_carrier_account`,
`update_user`, `update_brand`, `create_child_user`, `delete_child_user`,
`enable_api_key`, `disable_api_key`, `delete_api_key`,
`delete_payment_method`, `create_webhook`, `update_webhook`,
`delete_webhook`.

Other destructive calls (`create_refund`, `refund_insurance`,
`create_claim`, `cancel_claim`, `create_claim_message`, USPS claim
evidence, `cancel_pickup`, `delete_tracker`, batch membership changes,
`update_end_shipper`) change records but do not charge money.

Everything else is a read or creates an EasyPost-internal record with no
external effect. Responses from carrier account, webhook, event payload, API key
and user calls are scrubbed of credentials (see `docs/easypost.md`).

## Capabilities

### `easypost.create_address` — Create / verify an address

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `verify_strict` | Boolean toggle. When true, EasyPost rejects unverifiable addresses; when false, soft-warns. Affects downstream success rate, not security. | none |
| `country` | ISO-3166 alpha-2. International addresses unlock customs-info requirements on shipments. | `allowlist` if operator wants to restrict to domestic |

No money moves. Safe.

---

### `easypost.create_parcel` — Create a parcel record

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `predefined_package` | Carrier-specific free-text (e.g. `FlatRateEnvelope`, `LargeFlatRateBox`). Schema cannot encode the per-carrier union. | none — accept pass-through |
| `weight` / dimensions | Drive rate calculation. Bad values produce bad rates, not security issues. | range (optional) |

No money moves. Safe.

---

### `easypost.create_shipment` — Build a shipment + get rates

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `to_address` / `from_address` / `parcel` | Either an ID or inline object. Inline addresses bypass any address-creation allowlist. | none directly |
| `carrier_accounts` | List of `ca_*` IDs. If omitted, EasyPost generates rates from ALL enabled carriers. Useful for cost discipline. | `allowlist` via `easypost.list_carrier_accounts` |
| `options` | Carrier-specific dict (signature, saturday_delivery, label_format, etc.). Some options trigger surcharges. Schema cannot encode the union. | capability-level deny on surcharge-bearing options (operator-defined) |

Creating a shipment is free — only `buy_shipment` commits funds. Safe.

---

### `easypost.buy_shipment` — 🚨 MONEY-MOVER 🚨

**Should-be-deny-by-default.**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `shipment_id` | Runtime opaque. | none |
| `rate_id` | Runtime opaque. Selects WHICH rate (carrier + service) to commit to. Highest-cost rate is sometimes 10× the cheapest. | none — agent decides |
| `insurance` | USD value. Adds an insurance line item charge proportional to declared value. | range (e.g. max 100) |
| `carbon_offset` | Boolean. Adds a fixed surcharge. | none |

**Permissioning recommendation:** capability-level deny by default. Operators
who want labels purchased should additionally consider:

- Rate-limiting the number of `buy_shipment` calls per agent-session.
- Per-session spend ceiling tracked outside the connector (EasyPost does not
  enforce one).
- Manually approving `rate_id` before the call (out-of-band confirmation).

---

### `easypost.get_shipment` — Read shipment by ID

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `shipment_id` | Runtime opaque. Reads any shipment owned by the API-key tenant. | none |

Read-only. Safe.

---

### `easypost.list_shipments` — Paginate shipments

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `page_size` | Bounded (1-100). | range |
| `purchased` | Filter purchased vs unpurchased. | none |

Read-only. Safe.

---

### `easypost.refund_shipment` — Request a refund

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `shipment_id` | Runtime opaque. Refund processing is carrier-dependent: USPS ~14 days, partial; non-USPS varies; some carriers (FedEx, UPS) do not refund unused labels at all via this endpoint. | none |

Refunds are a partial counter-lever to `buy_shipment` but not a full undo.
Operator may want to allowlist by `shipment_id` (runtime) or rate-limit per
session.

---

### `easypost.track_shipment` — Look up / create a tracker

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `tracker_id` | Runtime opaque. | none |
| `tracking_code` | Carrier tracking number. Free-text. | none |
| `carrier` | EasyPost carrier name (e.g. `USPS`, `UPS`, `FedEx`, `DHLExpress`). Recommended for accuracy. | `allowlist` |

Read-only (no money). Creating a tracker for a code already in flight is free;
EasyPost may subscribe to webhook events but that's an account-level
configuration, not a per-call effect. Safe.

---

### `easypost.list_carrier_accounts` — Enumerate carrier accounts

**Should-be-enum source**

Source for `carrier_accounts` allowlist on `create_shipment` and
`create_pickup`. Read-only. Safe.

Returns a bare JSON array (not wrapped) — adapter normalizes.

---

### `easypost.create_pickup` — Schedule a carrier pickup

**Should-be-deny-by-default (lighter than `buy_shipment` but still committing).**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `shipment_id` | Runtime opaque. Must already be purchased. | none |
| `address` | Pickup location. Either ID or inline. | none |
| `min_datetime` / `max_datetime` | ISO-8601 window. | none |
| `carrier_accounts` | Same as on shipments — fences which carrier handles the pickup. | `allowlist` via `easypost.list_carrier_accounts` |

Some carriers charge a per-pickup fee (UPS Smart Pickup, FedEx Ground
on-demand, etc.). The driver dispatch is a real-world side effect that cannot
be quietly cancelled.

---

## Cross-capability themes

- **No OAuth scopes.** API key tier (`EZTK` test vs `EZAK` prod) is the only
  credential-level fence. Detect at credential-storage time, not in the
  connector.
- **All resource IDs are runtime opaque** except `carrier_accounts.id`
  (`ca_*`), which is the only field with a meaningful resolver source.
- **Two money-/commitment-bearing capabilities:** `buy_shipment` (funds) and
  `create_pickup` (carrier dispatch). Both should be deny-by-default.
- **`options` (shipments) and `predefined_package` (parcels) are carrier-specific
  unions** that schema cannot constrain — same shape as Monday's `column_values`.
  Operators should deny shipment creation entirely if they want to prevent
  surcharge-bearing options from being requested.
- **`refund_shipment` is a partial undo of `buy_shipment` but not a complete
  one** — carrier policies vary, and label-only refunds don't reverse insurance
  or surcharges in all cases.
