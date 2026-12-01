# Square — Agent Permissioning

Notes for grant authors and policy authors integrating Square with Constellation.

## Surface

Square exposes a merchant account with N locations. A single OAuth bearer
token (or personal access token) typically grants access to **all** locations
the merchant owns. The connector cannot transparently reduce that surface —
the token is whatever the OAuth grant produced. Bind agent grants to specific
`location_id`s in policy.

## Resolver-bound IDs

| Field | Resolver capability | Notes |
|---|---|---|
| `location_id` | `square.list_locations` | Merchant-scope hinge. **One token can span many locations** — flag this in the consent UI and require the grant author to pick the locations the agent may act on. |
| `customer_id` | `square.list_customers` | Surfaced via cursor pagination |
| `order_id` | `square.list_orders` | Searched per-location |
| `payment_id` | `square.list_payments` | Filterable by `location_id` and time window |

## Risk tiers

| Capability | Tier | Default |
|---|---|---|
| `square.list_locations` | read | allow |
| `square.list_payments` | read | allow |
| `square.get_payment` | read | allow |
| `square.list_orders` | read | allow |
| `square.get_order` | read | allow |
| `square.list_customers` | read | allow |
| `square.search_catalog_items` | read | allow |
| `square.list_invoices` | read | allow |
| `square.create_customer` | write | allow with `square_write` scope |
| `square.refund_payment` | **money mover** | **deny by default in low-trust grants** |
| `square.create_payment` | **money mover** | **deny by default in low-trust grants** |
| `square.complete_payment` | **money mover** (captures funds on a delayed-capture payment) | **deny by default in low-trust grants** |
| `square.update_payment` | **money mover** (changes amount or tip before capture) | **deny by default in low-trust grants** |
| `square.pay_order` | **money mover** | **deny by default in low-trust grants** |
| `square.accept_dispute` | **money mover** | **deny by default in low-trust grants** |
| `square.publish_invoice` | **money mover** (charges a card on file when set) | **deny by default in low-trust grants** |
| `square.create_subscription` | **money mover** (recurring) | **deny by default in low-trust grants** |
| `square.create_terminal_checkout` | **money mover** | **deny by default in low-trust grants** |
| `square.create_terminal_refund` | **money mover** | **deny by default in low-trust grants** |
| `square.create_gift_card_activity` | **money mover** (loads, redeems, adjusts balances) | **deny by default in low-trust grants** |

All other `get_*`, `list_*`, `search_*` and `batch_get_*` / `batch_retrieve_*`
capabilities are reads. Everything else is a write and is marked destructive.

### Why `refund_payment` is the keystone

`square.refund_payment` is the only capability in this connector that moves
money out of the merchant account. It hits `POST /v2/refunds` with an
`amount_money` and a `payment_id`, and Square will execute the refund against
the original tender. There is no provider-side approval flow.

Recommended policy:

- Deny by default in any grant that wasn't explicitly opted into refunds.
- For grants that allow refunds, cap `amount_money.amount` per-call and/or
  per-day in policy.
- Require an explicit `payment_id` resolved from `square.list_payments` rather
  than caller-supplied free-form strings.
- Log every call with the resolved `idempotency_key` (auto-generated UUID4 if
  caller omits it) for replay analysis.

## Mutation safety

- All mutations accept an `idempotency_key` (max 45 chars). When the caller
  omits one, the adapter generates a UUID4. Callers seeking deterministic
  retry semantics SHOULD provide their own key derived from a stable request
  identifier.
- `amount_money` is validated at the adapter layer: `amount` must be a
  positive integer (smallest currency unit, e.g. cents) and `currency` must
  be a 3-letter ISO 4217 code. Adapter rejects invalid shapes before they
  reach Square.

## Sandbox

`environment: "sandbox"` routes to `connect.squareupsandbox.com`. Recommended
for any non-production grant. Sandbox tokens are issued from the Square
developer dashboard and are unambiguously test-only.

## API version pin

The connector sends `Square-Version: 2024-10-17` by default. Grants can
override per-call via `params.api_version` or per-credential via
`credentials.api_version`. Pinning protects against breaking Square API
deprecations; bump deliberately.
