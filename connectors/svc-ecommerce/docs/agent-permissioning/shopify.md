# Shopify — Agent Permissioning Field Catalog

- **Connector path:** `svc-ecommerce/connector-shopify`
- **Provider docs reviewed:**
  - https://shopify.dev/docs/api/admin-rest
  - https://shopify.dev/docs/api/admin-rest/2026-10/resources/product
  - https://shopify.dev/docs/api/admin-rest/2026-10/resources/order
  - https://shopify.dev/docs/api/admin-rest/2026-10/resources/fulfillment
  - https://shopify.dev/docs/api/admin-rest/2026-10/resources/customer
  - https://shopify.dev/docs/api/admin-rest/2026-10/resources/inventorylevel
- **Capabilities covered:** 10

## Summary

Shopify Admin REST is per-store: every credential targets exactly one shop
(`{shop}.myshopify.com`). The connector resolves the base URL from
`credentials.shop_domain`, so the permissioning hinge is the **credential
record itself**, not a runtime field — granting an agent a Shopify credential
already pins which store it can touch. The remaining permissioning surface
inside that store is `product_id`, `order_id`, and `customer_id` (all
list-bound), plus the unconstrained-shape payloads on writes (`variants`,
`options`, `images`, `tracking_info`, `line_items_by_fulfillment_order`).
Shopify OAuth uses fine-grained scopes (`read_products`, `write_products`,
`read_orders`, `write_fulfillments`, `read_customers`, `read_inventory`); each
capability declares the minimum scope needed.

## Capabilities

### `shopify.list_products` — List products

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `limit` | Bounded (1-250). | range |
| `status` | Enum (active/archived/draft/any). | enum |
| `vendor` | Free-text filter. | none |
| `product_type` | Free-text filter. | none |
| `page_info` | Opaque cursor. | none |

Source for the `product_id` resolver binding elsewhere.

---

### `shopify.get_product` — Get a single product

**Should-be-enum (currently free-text)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `product_id` | `string` | per-credential allowlist via `shopify.list_products` | — | Shopify Admin REST |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `product_id` | Catalog read scope-down. | `allowlist` |

---

### `shopify.create_product` — Create a new product

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `title` | Free-text. | `max-length` |
| `body_html` | Free-text HTML. | `max-length` |
| `vendor` | Free-text. Branding-sensitive. | `max-length` / allowlist |
| `product_type` | Free-text. | `max-length` |
| `status` | Enum (active/archived/draft). | enum |
| `tags` | Comma-separated free-text. | `max-length` |
| `variants` | The keystone — a free-form array of `{price, sku, inventory_quantity, option1, ...}`. Schema cannot encode per-store variant shapes. | capability-level deny |
| `options` | Free-form array of option definitions. | capability-level deny |
| `images` | Free-form array of `{src, alt, ...}` — external URLs. | capability-level deny / URL allowlist |

**Format hints needed**

- `status` should render as a select.
- `body_html` should render as a multiline / rich-text field.

**Plumbing / excluded**

_None._

---

### `shopify.update_product` — Update an existing product

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `product_id` | `string` | per-credential allowlist via `shopify.list_products` | — | Shopify Admin REST |

**Permissioning-relevant**

Same risk surface as `create_product`. Notable extra hazard:

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `variants` | Sending this **replaces** the existing variant set on the product (Shopify REST semantics). Partial variant edits require a separate API surface. | capability-level deny |

---

### `shopify.list_orders` — List orders

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `status` | Enum. | enum |
| `financial_status` | Enum. | enum |
| `fulfillment_status` | Enum. | enum |
| `created_at_min` / `created_at_max` | Date-time bounds. | format `date-time` |

Source for the `order_id` resolver binding.

---

### `shopify.get_order` — Get a single order

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `order_id` | `string` | per-credential allowlist via `shopify.list_orders` | — | Shopify Admin REST |

---

### `shopify.fulfill_order` — Create a fulfillment

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `order_id` | `string` | per-credential allowlist via `shopify.list_orders` | — | Shopify Admin REST |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `order_id` | Pin which orders may be fulfilled. | `allowlist` |
| `line_items_by_fulfillment_order` | Free-form array `[{fulfillment_order_id, fulfillment_order_line_items?}]`. Fulfillment-order IDs are runtime opaque, derived from the order. Granting this is equivalent to full shipment control on selected orders. | capability-level deny |
| `tracking_info` | Free-form `{number, url, company}`. Customer-facing in notification emails. | `max-length` on `number` / URL allowlist on `url` |
| `notify_customer` | Boolean. Controls whether the customer receives an automated email. | none (but operators may want to force-false in test envs) |

**Plumbing / excluded**

When `line_items_by_fulfillment_order` is omitted, the adapter fetches open
fulfillment orders for `order_id` and fulfills them in full. This is a
permissioning consideration: a deny on `line_items_by_fulfillment_order` alone
does NOT prevent full fulfillment — operators wanting to block fulfillment must
deny the capability outright.

---

### `shopify.list_customers` — List customers

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `limit` | Bounded (1-250). | range |
| `ids` | Free-form list of customer IDs. | none |

Source for the `customer_id` resolver.

---

### `shopify.get_customer` — Get a single customer

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `customer_id` | `string` | per-credential allowlist via `shopify.list_customers` | — | Shopify Admin REST |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `customer_id` | Returns PII (name, email, addresses, order history). | `allowlist` |

---

### `shopify.list_inventory_levels` — List inventory levels

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `location_ids` | Runtime list. No resolver binding yet — location IDs come from the Shop API which this connector doesn't expose. | none |
| `inventory_item_ids` | Runtime list. Inventory item IDs come from `variant.inventory_item_id` on product payloads. | none |
| `limit` | Bounded (1-250). | range |

Adapter enforces: at least one of `location_ids` or `inventory_item_ids` must
be supplied. Shopify itself rejects calls with neither.

---

## Cross-capability themes

- **`shop_domain` is per-credential, not per-call.** The permissioning surface
  for "which store" is the credential record. This is the strongest
  permissioning hinge in the connector — a misallocated credential is a
  whole-store breach.
- **`product_id`, `order_id`, `customer_id`** all resolver-bind to their
  corresponding list capability. Per-store enums; suitable for allowlists.
- **`variants`, `options`, `images`, `line_items_by_fulfillment_order`,
  `tracking_info`** are unconstrained-shape payloads. Schema can't encode the
  unions — operators should treat the surrounding capability as
  capability-level-deny territory.
- **Fulfillment auto-discovery:** `fulfill_order` will fulfill ALL open
  fulfillment orders if `line_items_by_fulfillment_order` is omitted. This
  bypasses any naïve "deny without explicit FO list" rule — explicit deny on
  the capability is the only safe path.
- **Inventory IDs (`location_id`, `inventory_item_id`) are NOT resolver-bound
  yet.** Locations API isn't exposed by this connector; inventory item IDs
  come from variant payloads. Future iteration could surface
  `shopify.list_locations` and bind `location_ids` to it.
- **Rate limiting** is leaky-bucket (2 req/sec sustained, 40 burst). The
  adapter surfaces `Retry-After` on 429s so the backend can back off
  intelligently.
