# Shopify Connector Spec

**Provider ID:** `shopify`
**Category:** `CategoryMarketing`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Manage Shopify products, orders, customers, fulfillment, and inventory through the Shopify Admin API. The connector is API-key shaped — operators provision a custom (or private) app inside their store admin and paste the resulting `shpat_…` access token plus the `*.myshopify.com` domain. Shopify's OAuth flow exists but only matters for multi-store distribution; single-store integrations use the same token path as private apps.

## Provider config

```go
"shopify": {
    ID:          "shopify",
    DisplayName: "Shopify",
    Description: "Manage Shopify products, orders, customers, fulfillment, and inventory",
    Category:    CategoryMarketing,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "shop_domain", HelpText: "Your myshopify.com subdomain, e.g. acme.myshopify.com (not a custom storefront domain)."},
        {Name: "access_token", HelpText: "Admin API access token from a custom or private app; starts with shpat_.", DocURL: "https://shopify.dev/docs/api/admin#authentication", FormatRegex: `^shpat_[a-f0-9]{32}$`},
    },
},
```

## Auth setup (operator notes)

No platform setup required. Each store owner:

1. Shopify Admin → Settings → Apps and sales channels → Develop apps → Create an app.
2. Configure Admin API access scopes (see Scope options below) and install the app on the store.
3. Copy the Admin API access token (`shpat_…`, 32 hex chars after the prefix).
4. Paste the token plus the `*.myshopify.com` subdomain (not a custom storefront domain) into the Connect modal.

The adapter sends `X-Shopify-Access-Token: <token>` on every call against `https://{shop_domain}/admin/api/2026-10`.

## Capabilities

REST Admin API, version `2026-10` (supported until October 16, 2027). Pagination is `Link`-header based (`<...?page_info=XYZ>; rel="next"`); the adapter parses it into `next_page_info` and accepts it back via the `page_info` parameter.

### `shopify.list_products`
- **HTTP:** `GET /products.json`
- **Schema:** `{limit (1-250, default 50), page_info, status: enum[active, archived, draft, any], vendor, product_type}`
- **Required scopes:** `read_products`
- **Returns:** `{products, next_page_info}`

### `shopify.get_product`
- **HTTP:** `GET /products/{product_id}.json`
- **Schema:** `{product_id*}` — resolver-bound to `shopify.list_products`.
- **Required scopes:** `read_products`

### `shopify.create_product`
- **HTTP:** `POST /products.json`
- **Schema:** `{title*, body_html, vendor, product_type, status: enum[active, archived, draft] default draft, tags, variants[], options[], images[]}`
- **Required scopes:** `write_products`
- **Note:** Granting equals full catalog write access.

### `shopify.update_product`
- **HTTP:** `PUT /products/{product_id}.json`
- **Schema:** `{product_id*, title, body_html, vendor, product_type, status, tags, variants[]}` — sending `variants` replaces the entire variant set.
- **Required scopes:** `write_products`

### `shopify.delete_product`
- **HTTP:** `DELETE /products/{product_id}.json`
- **Schema:** `{product_id*, confirm*: boolean}` — resolver-bound to `shopify.list_products`.
- **Required scopes:** `write_products`
- **Destructive:** yes — also removes attached variants, images, and metafields. Requires `confirm: true`.

### `shopify.cancel_order`
- **HTTP:** `POST /orders/{order_id}/cancel.json`
- **Schema:** `{order_id*, confirm*: boolean, reason: enum[customer, fraud, inventory, declined, other], email, refund}` — resolver-bound to `shopify.list_orders`.
- **Required scopes:** `write_orders`
- **Destructive:** yes. Requires `confirm: true`.

### `shopify.cancel_fulfillment`
- **HTTP:** `POST /fulfillments/{fulfillment_id}/cancel.json`
- **Schema:** `{fulfillment_id*, confirm*: boolean}`
- **Required scopes:** `write_fulfillments`
- **Destructive:** yes. Requires `confirm: true`.

### `shopify.refund_order`
- **HTTP:** `POST /orders/{order_id}/refunds.json`
- **Schema:** `{order_id*, confirm*: boolean, refund: {currency, notify, note, shipping, refund_line_items[], transactions[]}}` — money-mover.
- **Required scopes:** `write_orders`
- **Destructive:** yes. Requires `confirm: true`.

### `shopify.list_variants`
- **HTTP:** `GET /products/{product_id}/variants.json`
- **Schema:** `{product_id*, limit 1-250, page_info}` — resolver-bound product_id.
- **Required scopes:** `read_products`

### `shopify.get_variant`
- **HTTP:** `GET /variants/{variant_id}.json`
- **Schema:** `{variant_id*}`
- **Required scopes:** `read_products`

### `shopify.update_variant`
- **HTTP:** `PUT /variants/{variant_id}.json`
- **Schema:** `{variant_id*, price, sku, barcode, inventory_quantity, weight, weight_unit, option1, option2, option3, taxable}` — partial update; only sent fields change.
- **Required scopes:** `write_products`

### `shopify.list_orders`
- **HTTP:** `GET /orders.json`
- **Schema:** `{limit 1-250, status: enum[open, closed, cancelled, any] default any, financial_status, fulfillment_status, created_at_min, created_at_max, page_info}`
- **Required scopes:** `read_orders`

### `shopify.get_order`
- **HTTP:** `GET /orders/{order_id}.json`
- **Schema:** `{order_id*}` — resolver-bound to `shopify.list_orders`.
- **Required scopes:** `read_orders`

### `shopify.fulfill_order`
- **HTTP:** `POST /fulfillments.json` (with auto-lookup of `/orders/{order_id}/fulfillment_orders.json` if `line_items_by_fulfillment_order` is omitted)
- **Schema:** `{order_id*, line_items_by_fulfillment_order[], tracking_info: {number, url, company}, notify_customer (default true)}`
- **Required scopes:** `write_fulfillments`

### `shopify.list_customers`
- **HTTP:** `GET /customers.json`
- **Schema:** `{limit 1-250, ids[], page_info}`
- **Required scopes:** `read_customers`

### `shopify.get_customer`
- **HTTP:** `GET /customers/{customer_id}.json`
- **Schema:** `{customer_id*}` — resolver-bound to `shopify.list_customers` (labeled by email).
- **Required scopes:** `read_customers`

### `shopify.list_inventory_levels`
- **HTTP:** `GET /inventory_levels.json`
- **Schema:** `{location_ids[], inventory_item_ids[], limit 1-250}` — at least one of `location_ids` / `inventory_item_ids` required.
- **Required scopes:** `read_inventory`

## Extended capabilities

Descriptions and parameter schemas live in `connector-shopify/capabilities.py`;
parameter lists are in `connector-shopify/SCHEMA.md`.

### Store, locations, and inventory

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `shopify.get_shop` | `GET /shop.json` | `shop_settings` | no |
| `shopify.list_currencies` | `GET /currencies.json` | `shop_settings` | no |
| `shopify.list_locations` | `GET /locations.json` | `read_locations` | no |
| `shopify.get_location` | `GET /locations/{location_id}.json` | `read_locations` | no |
| `shopify.count_locations` | `GET /locations/count.json` | `read_locations` | no |
| `shopify.list_location_inventory_levels` | `GET /locations/{location_id}/inventory_levels.json` | `read_inventory` | no |
| `shopify.list_inventory_items` | `GET /inventory_items.json` | `read_inventory` | no |
| `shopify.get_inventory_item` | `GET /inventory_items/{inventory_item_id}.json` | `read_inventory` | no |
| `shopify.update_inventory_item` | `PUT /inventory_items/{inventory_item_id}.json` | `write_inventory` | yes |
| `shopify.adjust_inventory_level` | `POST /inventory_levels/adjust.json` | `write_inventory` | yes |
| `shopify.set_inventory_level` | `POST /inventory_levels/set.json` | `write_inventory` | yes |
| `shopify.connect_inventory_level` | `POST /inventory_levels/connect.json` | `write_inventory` | yes |
| `shopify.delete_inventory_level` | `DELETE /inventory_levels.json` | `write_inventory` | yes |

### Products and collections

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `shopify.count_products` | `GET /products/count.json` | `read_products` | no |
| `shopify.list_custom_collections` | `GET /custom_collections.json` | `read_products` | no |
| `shopify.get_custom_collection` | `GET /custom_collections/{custom_collection_id}.json` | `read_products` | no |
| `shopify.count_custom_collections` | `GET /custom_collections/count.json` | `read_products` | no |
| `shopify.create_custom_collection` | `POST /custom_collections.json` | `write_products` | yes |
| `shopify.update_custom_collection` | `PUT /custom_collections/{custom_collection_id}.json` | `write_products` | yes |
| `shopify.delete_custom_collection` | `DELETE /custom_collections/{custom_collection_id}.json` | `write_products` | yes |
| `shopify.list_smart_collections` | `GET /smart_collections.json` | `read_products` | no |
| `shopify.get_smart_collection` | `GET /smart_collections/{smart_collection_id}.json` | `read_products` | no |
| `shopify.count_smart_collections` | `GET /smart_collections/count.json` | `read_products` | no |
| `shopify.create_smart_collection` | `POST /smart_collections.json` | `write_products` | yes |
| `shopify.update_smart_collection` | `PUT /smart_collections/{smart_collection_id}.json` | `write_products` | yes |
| `shopify.delete_smart_collection` | `DELETE /smart_collections/{smart_collection_id}.json` | `write_products` | yes |
| `shopify.reorder_smart_collection` | `PUT /smart_collections/{smart_collection_id}/order.json` | `write_products` | yes |
| `shopify.get_collection` | `GET /collections/{collection_id}.json` | `read_products` | no |
| `shopify.list_collection_products` | `GET /collections/{collection_id}/products.json` | `read_products` | no |
| `shopify.list_collects` | `GET /collects.json` | `read_products` | no |
| `shopify.get_collect` | `GET /collects/{collect_id}.json` | `read_products` | no |
| `shopify.count_collects` | `GET /collects/count.json` | `read_products` | no |
| `shopify.create_collect` | `POST /collects.json` | `write_products` | yes |
| `shopify.delete_collect` | `DELETE /collects/{collect_id}.json` | `write_products` | yes |

### Orders, transactions, refunds, and draft orders

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `shopify.count_orders` | `GET /orders/count.json` | `read_orders` | no |
| `shopify.create_order` | `POST /orders.json` | `write_orders` | yes |
| `shopify.update_order` | `PUT /orders/{order_id}.json` | `write_orders` | yes |
| `shopify.delete_order` | `DELETE /orders/{order_id}.json` | `write_orders` | yes |
| `shopify.close_order` | `POST /orders/{order_id}/close.json` | `write_orders` | yes |
| `shopify.reopen_order` | `POST /orders/{order_id}/open.json` | `write_orders` | yes |
| `shopify.list_order_transactions` | `GET /orders/{order_id}/transactions.json` | `read_orders` | no |
| `shopify.get_order_transaction` | `GET /orders/{order_id}/transactions/{transaction_id}.json` | `read_orders` | no |
| `shopify.count_order_transactions` | `GET /orders/{order_id}/transactions/count.json` | `read_orders` | no |
| `shopify.create_order_transaction` | `POST /orders/{order_id}/transactions.json` | `write_orders` | yes |
| `shopify.list_order_refunds` | `GET /orders/{order_id}/refunds.json` | `read_orders` | no |
| `shopify.get_order_refund` | `GET /orders/{order_id}/refunds/{refund_id}.json` | `read_orders` | no |
| `shopify.calculate_refund` | `POST /orders/{order_id}/refunds/calculate.json` | `write_orders` | no |
| `shopify.list_abandoned_checkouts` | `GET /checkouts.json` | `read_orders` | no |
| `shopify.count_abandoned_checkouts` | `GET /checkouts/count.json` | `read_orders` | no |
| `shopify.list_tender_transactions` | `GET /tender_transactions.json` | `read_orders` | no |
| `shopify.list_draft_orders` | `GET /draft_orders.json` | `read_draft_orders` | no |
| `shopify.get_draft_order` | `GET /draft_orders/{draft_order_id}.json` | `read_draft_orders` | no |
| `shopify.count_draft_orders` | `GET /draft_orders/count.json` | `read_draft_orders` | no |
| `shopify.create_draft_order` | `POST /draft_orders.json` | `write_draft_orders` | yes |
| `shopify.update_draft_order` | `PUT /draft_orders/{draft_order_id}.json` | `write_draft_orders` | yes |
| `shopify.delete_draft_order` | `DELETE /draft_orders/{draft_order_id}.json` | `write_draft_orders` | yes |
| `shopify.complete_draft_order` | `PUT /draft_orders/{draft_order_id}/complete.json` | `write_draft_orders` | yes |
| `shopify.send_draft_order_invoice` | `POST /draft_orders/{draft_order_id}/send_invoice.json` | `write_draft_orders` | yes |

### Fulfillment orders, fulfillments, and shipping services

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `shopify.list_order_fulfillment_orders` | `GET /orders/{order_id}/fulfillment_orders.json` | `read_merchant_managed_fulfillment_orders` | no |
| `shopify.get_fulfillment_order` | `GET /fulfillment_orders/{fulfillment_order_id}.json` | `read_merchant_managed_fulfillment_orders` | no |
| `shopify.cancel_fulfillment_order` | `POST /fulfillment_orders/{fulfillment_order_id}/cancel.json` | `write_merchant_managed_fulfillment_orders` | yes |
| `shopify.hold_fulfillment_order` | `POST /fulfillment_orders/{fulfillment_order_id}/hold.json` | `write_merchant_managed_fulfillment_orders` | yes |
| `shopify.release_fulfillment_order_hold` | `POST /fulfillment_orders/{fulfillment_order_id}/release_hold.json` | `write_merchant_managed_fulfillment_orders` | yes |
| `shopify.move_fulfillment_order` | `POST /fulfillment_orders/{fulfillment_order_id}/move.json` | `write_merchant_managed_fulfillment_orders` | yes |
| `shopify.list_fulfillment_order_move_locations` | `GET /fulfillment_orders/{fulfillment_order_id}/locations_for_move.json` | `read_merchant_managed_fulfillment_orders` | no |
| `shopify.open_fulfillment_order` | `POST /fulfillment_orders/{fulfillment_order_id}/open.json` | `write_merchant_managed_fulfillment_orders` | yes |
| `shopify.reschedule_fulfillment_order` | `POST /fulfillment_orders/{fulfillment_order_id}/reschedule.json` | `write_merchant_managed_fulfillment_orders` | yes |
| `shopify.set_fulfillment_orders_deadline` | `POST /fulfillment_orders/set_fulfillment_orders_deadline.json` | `write_merchant_managed_fulfillment_orders` | yes |
| `shopify.request_fulfillment` | `POST /fulfillment_orders/{fulfillment_order_id}/fulfillment_request.json` | `write_third_party_fulfillment_orders` | yes |
| `shopify.request_fulfillment_cancellation` | `POST /fulfillment_orders/{fulfillment_order_id}/cancellation_request.json` | `write_third_party_fulfillment_orders` | yes |
| `shopify.list_order_fulfillments` | `GET /orders/{order_id}/fulfillments.json` | `read_orders` | no |
| `shopify.get_order_fulfillment` | `GET /orders/{order_id}/fulfillments/{fulfillment_id}.json` | `read_orders` | no |
| `shopify.count_order_fulfillments` | `GET /orders/{order_id}/fulfillments/count.json` | `read_orders` | no |
| `shopify.list_fulfillment_order_fulfillments` | `GET /fulfillment_orders/{fulfillment_order_id}/fulfillments.json` | `read_orders` | no |
| `shopify.update_fulfillment_tracking` | `POST /fulfillments/{fulfillment_id}/update_tracking.json` | `write_merchant_managed_fulfillment_orders` | yes |
| `shopify.list_fulfillment_events` | `GET /orders/{order_id}/fulfillments/{fulfillment_id}/events.json` | `read_orders` | no |
| `shopify.get_fulfillment_event` | `GET /orders/{order_id}/fulfillments/{fulfillment_id}/events/{event_id}.json` | `read_orders` | no |
| `shopify.create_fulfillment_event` | `POST /orders/{order_id}/fulfillments/{fulfillment_id}/events.json` | `write_fulfillments` | yes |
| `shopify.delete_fulfillment_event` | `DELETE /orders/{order_id}/fulfillments/{fulfillment_id}/events/{event_id}.json` | `write_fulfillments` | yes |
| `shopify.list_fulfillment_services` | `GET /fulfillment_services.json` | `read_fulfillments` | no |
| `shopify.get_fulfillment_service` | `GET /fulfillment_services/{fulfillment_service_id}.json` | `read_fulfillments` | no |
| `shopify.create_fulfillment_service` | `POST /fulfillment_services.json` | `write_fulfillments` | yes |
| `shopify.update_fulfillment_service` | `PUT /fulfillment_services/{fulfillment_service_id}.json` | `write_fulfillments` | yes |
| `shopify.delete_fulfillment_service` | `DELETE /fulfillment_services/{fulfillment_service_id}.json` | `write_fulfillments` | yes |
| `shopify.list_carrier_services` | `GET /carrier_services.json` | `read_shipping` | no |
| `shopify.get_carrier_service` | `GET /carrier_services/{carrier_service_id}.json` | `read_shipping` | no |
| `shopify.create_carrier_service` | `POST /carrier_services.json` | `write_shipping` | yes |
| `shopify.update_carrier_service` | `PUT /carrier_services/{carrier_service_id}.json` | `write_shipping` | yes |
| `shopify.delete_carrier_service` | `DELETE /carrier_services/{carrier_service_id}.json` | `write_shipping` | yes |

### Customers and addresses

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `shopify.search_customers` | `GET /customers/search.json` | `read_customers` | no |
| `shopify.count_customers` | `GET /customers/count.json` | `read_customers` | no |
| `shopify.create_customer` | `POST /customers.json` | `write_customers` | yes |
| `shopify.update_customer` | `PUT /customers/{customer_id}.json` | `write_customers` | yes |
| `shopify.delete_customer` | `DELETE /customers/{customer_id}.json` | `write_customers` | yes |
| `shopify.list_customer_orders` | `GET /customers/{customer_id}/orders.json` | `read_customers`, `read_orders` | no |
| `shopify.send_customer_invite` | `POST /customers/{customer_id}/send_invite.json` | `write_customers` | yes |
| `shopify.list_customer_addresses` | `GET /customers/{customer_id}/addresses.json` | `read_customers` | no |
| `shopify.get_customer_address` | `GET /customers/{customer_id}/addresses/{address_id}.json` | `read_customers` | no |
| `shopify.create_customer_address` | `POST /customers/{customer_id}/addresses.json` | `write_customers` | yes |
| `shopify.update_customer_address` | `PUT /customers/{customer_id}/addresses/{address_id}.json` | `write_customers` | yes |
| `shopify.delete_customer_address` | `DELETE /customers/{customer_id}/addresses/{address_id}.json` | `write_customers` | yes |
| `shopify.bulk_delete_customer_addresses` | `PUT /customers/{customer_id}/addresses/set.json?operation=destroy` | `write_customers` | yes |
| `shopify.set_default_customer_address` | `PUT /customers/{customer_id}/addresses/{address_id}/default.json` | `write_customers` | yes |

### Discounts

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `shopify.list_price_rules` | `GET /price_rules.json` | `read_price_rules` | no |
| `shopify.get_price_rule` | `GET /price_rules/{price_rule_id}.json` | `read_price_rules` | no |
| `shopify.count_price_rules` | `GET /price_rules/count.json` | `read_price_rules` | no |
| `shopify.create_price_rule` | `POST /price_rules.json` | `write_price_rules` | yes |
| `shopify.update_price_rule` | `PUT /price_rules/{price_rule_id}.json` | `write_price_rules` | yes |
| `shopify.delete_price_rule` | `DELETE /price_rules/{price_rule_id}.json` | `write_price_rules` | yes |
| `shopify.list_discount_codes` | `GET /price_rules/{price_rule_id}/discount_codes.json` | `read_price_rules` | no |
| `shopify.get_discount_code` | `GET /price_rules/{price_rule_id}/discount_codes/{discount_code_id}.json` | `read_price_rules` | no |
| `shopify.count_discount_codes` | `GET /discount_codes/count.json` | `read_price_rules` | no |
| `shopify.create_discount_code` | `POST /price_rules/{price_rule_id}/discount_codes.json` | `write_price_rules` | yes |
| `shopify.update_discount_code` | `PUT /price_rules/{price_rule_id}/discount_codes/{discount_code_id}.json` | `write_price_rules` | yes |
| `shopify.delete_discount_code` | `DELETE /price_rules/{price_rule_id}/discount_codes/{discount_code_id}.json` | `write_price_rules` | yes |
| `shopify.create_discount_code_batch` | `POST /price_rules/{price_rule_id}/batch.json` | `write_price_rules` | yes |
| `shopify.get_discount_code_batch` | `GET /price_rules/{price_rule_id}/batch/{batch_id}.json` | `read_price_rules` | no |
| `shopify.list_discount_code_batch_codes` | `GET /price_rules/{price_rule_id}/batch/{batch_id}/discount_codes.json` | `read_price_rules` | no |

### Online store pages, blogs, and comments

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `shopify.list_pages` | `GET /pages.json` | `read_content` | no |
| `shopify.get_page` | `GET /pages/{page_id}.json` | `read_content` | no |
| `shopify.count_pages` | `GET /pages/count.json` | `read_content` | no |
| `shopify.create_page` | `POST /pages.json` | `write_content` | yes |
| `shopify.update_page` | `PUT /pages/{page_id}.json` | `write_content` | yes |
| `shopify.delete_page` | `DELETE /pages/{page_id}.json` | `write_content` | yes |
| `shopify.list_blogs` | `GET /blogs.json` | `read_content` | no |
| `shopify.get_blog` | `GET /blogs/{blog_id}.json` | `read_content` | no |
| `shopify.count_blogs` | `GET /blogs/count.json` | `read_content` | no |
| `shopify.create_blog` | `POST /blogs.json` | `write_content` | yes |
| `shopify.update_blog` | `PUT /blogs/{blog_id}.json` | `write_content` | yes |
| `shopify.delete_blog` | `DELETE /blogs/{blog_id}.json` | `write_content` | yes |
| `shopify.list_articles` | `GET /blogs/{blog_id}/articles.json` | `read_content` | no |
| `shopify.get_article` | `GET /blogs/{blog_id}/articles/{article_id}.json` | `read_content` | no |
| `shopify.count_articles` | `GET /blogs/{blog_id}/articles/count.json` | `read_content` | no |
| `shopify.create_article` | `POST /blogs/{blog_id}/articles.json` | `write_content` | yes |
| `shopify.update_article` | `PUT /blogs/{blog_id}/articles/{article_id}.json` | `write_content` | yes |
| `shopify.delete_article` | `DELETE /blogs/{blog_id}/articles/{article_id}.json` | `write_content` | yes |
| `shopify.list_article_authors` | `GET /articles/authors.json` | `read_content` | no |
| `shopify.list_article_tags` | `GET /articles/tags.json` | `read_content` | no |
| `shopify.list_comments` | `GET /comments.json` | `read_content` | no |
| `shopify.get_comment` | `GET /comments/{comment_id}.json` | `read_content` | no |
| `shopify.count_comments` | `GET /comments/count.json` | `read_content` | no |
| `shopify.create_comment` | `POST /comments.json` | `write_content` | yes |
| `shopify.update_comment` | `PUT /comments/{comment_id}.json` | `write_content` | yes |
| `shopify.spam_comment` | `POST /comments/{comment_id}/spam.json` | `write_content` | yes |
| `shopify.not_spam_comment` | `POST /comments/{comment_id}/not_spam.json` | `write_content` | yes |
| `shopify.approve_comment` | `POST /comments/{comment_id}/approve.json` | `write_content` | yes |
| `shopify.remove_comment` | `POST /comments/{comment_id}/remove.json` | `write_content` | yes |
| `shopify.restore_comment` | `POST /comments/{comment_id}/restore.json` | `write_content` | yes |

### Redirects and script tags

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `shopify.list_redirects` | `GET /redirects.json` | `read_content` | no |
| `shopify.get_redirect` | `GET /redirects/{redirect_id}.json` | `read_content` | no |
| `shopify.count_redirects` | `GET /redirects/count.json` | `read_content` | no |
| `shopify.create_redirect` | `POST /redirects.json` | `write_content` | yes |
| `shopify.update_redirect` | `PUT /redirects/{redirect_id}.json` | `write_content` | yes |
| `shopify.delete_redirect` | `DELETE /redirects/{redirect_id}.json` | `write_content` | yes |
| `shopify.list_script_tags` | `GET /script_tags.json` | `read_script_tags` | no |
| `shopify.get_script_tag` | `GET /script_tags/{script_tag_id}.json` | `read_script_tags` | no |
| `shopify.count_script_tags` | `GET /script_tags/count.json` | `read_script_tags` | no |
| `shopify.create_script_tag` | `POST /script_tags.json` | `write_script_tags` | yes |
| `shopify.update_script_tag` | `PUT /script_tags/{script_tag_id}.json` | `write_script_tags` | yes |
| `shopify.delete_script_tag` | `DELETE /script_tags/{script_tag_id}.json` | `write_script_tags` | yes |

### Themes and theme files

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `shopify.list_themes` | `GET /themes.json` | `read_themes` | no |
| `shopify.get_theme` | `GET /themes/{theme_id}.json` | `read_themes` | no |
| `shopify.create_theme` | `POST /themes.json` | `write_themes` | yes |
| `shopify.update_theme` | `PUT /themes/{theme_id}.json` | `write_themes` | yes |
| `shopify.delete_theme` | `DELETE /themes/{theme_id}.json` | `write_themes` | yes |
| `shopify.list_theme_assets` | `GET /themes/{theme_id}/assets.json` | `read_themes` | no |
| `shopify.get_theme_asset` | `GET /themes/{theme_id}/assets.json?asset[key]=` | `read_themes` | no |
| `shopify.put_theme_asset` | `PUT /themes/{theme_id}/assets.json` | `write_themes` | yes |
| `shopify.delete_theme_asset` | `DELETE /themes/{theme_id}/assets.json?asset[key]=` | `write_themes` | yes |

### Webhooks and events

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `shopify.list_webhooks` | `GET /webhooks.json` | `shop_settings` | no |
| `shopify.get_webhook` | `GET /webhooks/{webhook_id}.json` | `shop_settings` | no |
| `shopify.count_webhooks` | `GET /webhooks/count.json` | `shop_settings` | no |
| `shopify.create_webhook` | `POST /webhooks.json` | `shop_admin` | yes |
| `shopify.update_webhook` | `PUT /webhooks/{webhook_id}.json` | `shop_admin` | yes |
| `shopify.delete_webhook` | `DELETE /webhooks/{webhook_id}.json` | `shop_admin` | yes |
| `shopify.list_events` | `GET /events.json` | `shop_settings` | no |
| `shopify.get_event` | `GET /events/{event_id}.json` | `shop_settings` | no |
| `shopify.count_events` | `GET /events/count.json` | `shop_settings` | no |
| `shopify.list_order_events` | `GET /orders/{order_id}/events.json` | `read_orders` | no |
| `shopify.list_product_events` | `GET /products/{product_id}/events.json` | `read_products` | no |

### Gift cards

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `shopify.list_gift_cards` | `GET /gift_cards.json` | `read_gift_cards` | no |
| `shopify.get_gift_card` | `GET /gift_cards/{gift_card_id}.json` | `read_gift_cards` | no |
| `shopify.count_gift_cards` | `GET /gift_cards/count.json` | `read_gift_cards` | no |
| `shopify.search_gift_cards` | `GET /gift_cards/search.json` | `read_gift_cards` | no |
| `shopify.create_gift_card` | `POST /gift_cards.json` | `write_gift_cards` | yes |
| `shopify.update_gift_card` | `PUT /gift_cards/{gift_card_id}.json` | `write_gift_cards` | yes |
| `shopify.disable_gift_card` | `POST /gift_cards/{gift_card_id}/disable.json` | `write_gift_cards` | yes |
| `shopify.list_gift_card_adjustments` | `GET /gift_cards/{gift_card_id}/adjustments.json` | `read_gift_cards` | no |
| `shopify.get_gift_card_adjustment` | `GET /gift_cards/{gift_card_id}/adjustments/{adjustment_id}.json` | `read_gift_cards` | no |
| `shopify.create_gift_card_adjustment` | `POST /gift_cards/{gift_card_id}/adjustments.json` | `write_gift_cards` | yes |

### Shopify Payments

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `shopify.get_payments_balance` | `GET /shopify_payments/balance.json` | `read_shopify_payments_payouts` | no |
| `shopify.list_payouts` | `GET /shopify_payments/payouts.json` | `read_shopify_payments_payouts` | no |
| `shopify.get_payout` | `GET /shopify_payments/payouts/{payout_id}.json` | `read_shopify_payments_payouts` | no |
| `shopify.list_payment_balance_transactions` | `GET /shopify_payments/balance/transactions.json` | `read_shopify_payments_payouts` | no |
| `shopify.list_disputes` | `GET /shopify_payments/disputes.json` | `read_shopify_payments_disputes` | no |
| `shopify.get_dispute` | `GET /shopify_payments/disputes/{dispute_id}.json` | `read_shopify_payments_disputes` | no |

### Marketing events

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `shopify.list_marketing_events` | `GET /marketing_events.json` | `read_marketing_events` | no |
| `shopify.get_marketing_event` | `GET /marketing_events/{marketing_event_id}.json` | `read_marketing_events` | no |
| `shopify.count_marketing_events` | `GET /marketing_events/count.json` | `read_marketing_events` | no |
| `shopify.create_marketing_event` | `POST /marketing_events.json` | `write_marketing_events` | yes |
| `shopify.update_marketing_event` | `PUT /marketing_events/{marketing_event_id}.json` | `write_marketing_events` | yes |
| `shopify.delete_marketing_event` | `DELETE /marketing_events/{marketing_event_id}.json` | `write_marketing_events` | yes |
| `shopify.create_marketing_engagements` | `POST /marketing_events/{marketing_event_id}/engagements.json` | `write_marketing_events` | yes |

### Staff, access, and store settings

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `shopify.list_users` | `GET /users.json` | `read_users` | no |
| `shopify.get_user` | `GET /users/{user_id}.json` | `read_users` | no |
| `shopify.get_current_user` | `GET /users/current.json` | `read_users` | no |
| `shopify.list_access_scopes` | `GET /admin/oauth/access_scopes.json (unversioned)` | `shop_settings` | no |
| `shopify.list_countries` | `GET /countries.json` | `read_shipping` | no |
| `shopify.get_country` | `GET /countries/{country_id}.json` | `read_shipping` | no |
| `shopify.count_countries` | `GET /countries/count.json` | `read_shipping` | no |
| `shopify.list_provinces` | `GET /countries/{country_id}/provinces.json` | `read_shipping` | no |
| `shopify.get_province` | `GET /countries/{country_id}/provinces/{province_id}.json` | `read_shipping` | no |
| `shopify.count_provinces` | `GET /countries/{country_id}/provinces/count.json` | `read_shipping` | no |
| `shopify.list_policies` | `GET /policies.json` | `shop_settings` | no |
| `shopify.list_shipping_zones` | `GET /shipping_zones.json` | `read_shipping` | no |
| `shopify.list_deprecated_api_calls` | `GET /deprecated_api_calls.json` | `shop_settings` | no |

### Metafields

Every owner resource has the same six capabilities. The scope is the owner's own read or write scope; shop metafields use the Constellation `shop_settings` and `shop_admin` scopes.


| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `shopify.list_shop_metafields` | `GET /metafields.json` | `shop_settings` | no |
| `shopify.count_shop_metafields` | `GET /metafields/count.json` | `shop_settings` | no |
| `shopify.get_shop_metafield` | `GET /metafields/{metafield_id}.json` | `shop_settings` | no |
| `shopify.create_shop_metafield` | `POST /metafields.json` | `shop_admin` | yes |
| `shopify.update_shop_metafield` | `PUT /metafields/{metafield_id}.json` | `shop_admin` | yes |
| `shopify.delete_shop_metafield` | `DELETE /metafields/{metafield_id}.json` | `shop_admin` | yes |
| `shopify.list_product_metafields` | `GET /products/{product_id}/metafields.json` | `read_products` | no |
| `shopify.count_product_metafields` | `GET /products/{product_id}/metafields/count.json` | `read_products` | no |
| `shopify.get_product_metafield` | `GET /products/{product_id}/metafields/{metafield_id}.json` | `read_products` | no |
| `shopify.create_product_metafield` | `POST /products/{product_id}/metafields.json` | `write_products` | yes |
| `shopify.update_product_metafield` | `PUT /products/{product_id}/metafields/{metafield_id}.json` | `write_products` | yes |
| `shopify.delete_product_metafield` | `DELETE /products/{product_id}/metafields/{metafield_id}.json` | `write_products` | yes |
| `shopify.list_variant_metafields` | `GET /variants/{variant_id}/metafields.json` | `read_products` | no |
| `shopify.count_variant_metafields` | `GET /variants/{variant_id}/metafields/count.json` | `read_products` | no |
| `shopify.get_variant_metafield` | `GET /variants/{variant_id}/metafields/{metafield_id}.json` | `read_products` | no |
| `shopify.create_variant_metafield` | `POST /variants/{variant_id}/metafields.json` | `write_products` | yes |
| `shopify.update_variant_metafield` | `PUT /variants/{variant_id}/metafields/{metafield_id}.json` | `write_products` | yes |
| `shopify.delete_variant_metafield` | `DELETE /variants/{variant_id}/metafields/{metafield_id}.json` | `write_products` | yes |
| `shopify.list_product_image_metafields` | `GET /product_images/{image_id}/metafields.json` | `read_products` | no |
| `shopify.count_product_image_metafields` | `GET /product_images/{image_id}/metafields/count.json` | `read_products` | no |
| `shopify.get_product_image_metafield` | `GET /product_images/{image_id}/metafields/{metafield_id}.json` | `read_products` | no |
| `shopify.create_product_image_metafield` | `POST /product_images/{image_id}/metafields.json` | `write_products` | yes |
| `shopify.update_product_image_metafield` | `PUT /product_images/{image_id}/metafields/{metafield_id}.json` | `write_products` | yes |
| `shopify.delete_product_image_metafield` | `DELETE /product_images/{image_id}/metafields/{metafield_id}.json` | `write_products` | yes |
| `shopify.list_collection_metafields` | `GET /collections/{collection_id}/metafields.json` | `read_products` | no |
| `shopify.count_collection_metafields` | `GET /collections/{collection_id}/metafields/count.json` | `read_products` | no |
| `shopify.get_collection_metafield` | `GET /collections/{collection_id}/metafields/{metafield_id}.json` | `read_products` | no |
| `shopify.create_collection_metafield` | `POST /collections/{collection_id}/metafields.json` | `write_products` | yes |
| `shopify.update_collection_metafield` | `PUT /collections/{collection_id}/metafields/{metafield_id}.json` | `write_products` | yes |
| `shopify.delete_collection_metafield` | `DELETE /collections/{collection_id}/metafields/{metafield_id}.json` | `write_products` | yes |
| `shopify.list_customer_metafields` | `GET /customers/{customer_id}/metafields.json` | `read_customers` | no |
| `shopify.count_customer_metafields` | `GET /customers/{customer_id}/metafields/count.json` | `read_customers` | no |
| `shopify.get_customer_metafield` | `GET /customers/{customer_id}/metafields/{metafield_id}.json` | `read_customers` | no |
| `shopify.create_customer_metafield` | `POST /customers/{customer_id}/metafields.json` | `write_customers` | yes |
| `shopify.update_customer_metafield` | `PUT /customers/{customer_id}/metafields/{metafield_id}.json` | `write_customers` | yes |
| `shopify.delete_customer_metafield` | `DELETE /customers/{customer_id}/metafields/{metafield_id}.json` | `write_customers` | yes |
| `shopify.list_order_metafields` | `GET /orders/{order_id}/metafields.json` | `read_orders` | no |
| `shopify.count_order_metafields` | `GET /orders/{order_id}/metafields/count.json` | `read_orders` | no |
| `shopify.get_order_metafield` | `GET /orders/{order_id}/metafields/{metafield_id}.json` | `read_orders` | no |
| `shopify.create_order_metafield` | `POST /orders/{order_id}/metafields.json` | `write_orders` | yes |
| `shopify.update_order_metafield` | `PUT /orders/{order_id}/metafields/{metafield_id}.json` | `write_orders` | yes |
| `shopify.delete_order_metafield` | `DELETE /orders/{order_id}/metafields/{metafield_id}.json` | `write_orders` | yes |
| `shopify.list_draft_order_metafields` | `GET /draft_orders/{draft_order_id}/metafields.json` | `read_draft_orders` | no |
| `shopify.count_draft_order_metafields` | `GET /draft_orders/{draft_order_id}/metafields/count.json` | `read_draft_orders` | no |
| `shopify.get_draft_order_metafield` | `GET /draft_orders/{draft_order_id}/metafields/{metafield_id}.json` | `read_draft_orders` | no |
| `shopify.create_draft_order_metafield` | `POST /draft_orders/{draft_order_id}/metafields.json` | `write_draft_orders` | yes |
| `shopify.update_draft_order_metafield` | `PUT /draft_orders/{draft_order_id}/metafields/{metafield_id}.json` | `write_draft_orders` | yes |
| `shopify.delete_draft_order_metafield` | `DELETE /draft_orders/{draft_order_id}/metafields/{metafield_id}.json` | `write_draft_orders` | yes |
| `shopify.list_location_metafields` | `GET /locations/{location_id}/metafields.json` | `read_locations` | no |
| `shopify.count_location_metafields` | `GET /locations/{location_id}/metafields/count.json` | `read_locations` | no |
| `shopify.get_location_metafield` | `GET /locations/{location_id}/metafields/{metafield_id}.json` | `read_locations` | no |
| `shopify.create_location_metafield` | `POST /locations/{location_id}/metafields.json` | `write_locations` | yes |
| `shopify.update_location_metafield` | `PUT /locations/{location_id}/metafields/{metafield_id}.json` | `write_locations` | yes |
| `shopify.delete_location_metafield` | `DELETE /locations/{location_id}/metafields/{metafield_id}.json` | `write_locations` | yes |
| `shopify.list_page_metafields` | `GET /pages/{page_id}/metafields.json` | `read_content` | no |
| `shopify.count_page_metafields` | `GET /pages/{page_id}/metafields/count.json` | `read_content` | no |
| `shopify.get_page_metafield` | `GET /pages/{page_id}/metafields/{metafield_id}.json` | `read_content` | no |
| `shopify.create_page_metafield` | `POST /pages/{page_id}/metafields.json` | `write_content` | yes |
| `shopify.update_page_metafield` | `PUT /pages/{page_id}/metafields/{metafield_id}.json` | `write_content` | yes |
| `shopify.delete_page_metafield` | `DELETE /pages/{page_id}/metafields/{metafield_id}.json` | `write_content` | yes |
| `shopify.list_blog_metafields` | `GET /blogs/{blog_id}/metafields.json` | `read_content` | no |
| `shopify.count_blog_metafields` | `GET /blogs/{blog_id}/metafields/count.json` | `read_content` | no |
| `shopify.get_blog_metafield` | `GET /blogs/{blog_id}/metafields/{metafield_id}.json` | `read_content` | no |
| `shopify.create_blog_metafield` | `POST /blogs/{blog_id}/metafields.json` | `write_content` | yes |
| `shopify.update_blog_metafield` | `PUT /blogs/{blog_id}/metafields/{metafield_id}.json` | `write_content` | yes |
| `shopify.delete_blog_metafield` | `DELETE /blogs/{blog_id}/metafields/{metafield_id}.json` | `write_content` | yes |
| `shopify.list_article_metafields` | `GET /articles/{article_id}/metafields.json` | `read_content` | no |
| `shopify.count_article_metafields` | `GET /articles/{article_id}/metafields/count.json` | `read_content` | no |
| `shopify.get_article_metafield` | `GET /articles/{article_id}/metafields/{metafield_id}.json` | `read_content` | no |
| `shopify.create_article_metafield` | `POST /articles/{article_id}/metafields.json` | `write_content` | yes |
| `shopify.update_article_metafield` | `PUT /articles/{article_id}/metafields/{metafield_id}.json` | `write_content` | yes |
| `shopify.delete_article_metafield` | `DELETE /articles/{article_id}/metafields/{metafield_id}.json` | `write_content` | yes |

## GraphQL capabilities

These go to `POST /admin/api/2026-10/graphql.json` with a fixed document per capability. ID parameters take a Shopify GID (`gid://shopify/Product/1`); where the GID type is fixed, a numeric REST ID is converted. `userErrors` become BAD_REQUEST, `THROTTLED` becomes RATE_LIMITED, and `ACCESS_DENIED` becomes INVALID_TOKEN. Documents are checked against the `2026-10` schema.

### Metaobjects (GraphQL)

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `shopify.list_metaobject_definitions` | `query ListMetaobjectDefinitions` → `metaobjectDefinitions` | `read_metaobject_definitions` | no |
| `shopify.get_metaobject_definition` | `query GetMetaobjectDefinition` → `metaobjectDefinition` | `read_metaobject_definitions` | no |
| `shopify.get_metaobject_definition_by_type` | `query GetMetaobjectDefinitionByType` → `metaobjectDefinitionByType` | `read_metaobject_definitions` | no |
| `shopify.create_metaobject_definition` | `mutation CreateMetaobjectDefinition` → `metaobjectDefinitionCreate` | `write_metaobject_definitions` | yes |
| `shopify.update_metaobject_definition` | `mutation UpdateMetaobjectDefinition` → `metaobjectDefinitionUpdate` | `write_metaobject_definitions` | yes |
| `shopify.delete_metaobject_definition` | `mutation DeleteMetaobjectDefinition` → `metaobjectDefinitionDelete` | `write_metaobject_definitions` | yes |
| `shopify.list_metaobjects` | `query ListMetaobjects` → `metaobjects` | `read_metaobjects` | no |
| `shopify.get_metaobject` | `query GetMetaobject` → `metaobject` | `read_metaobjects` | no |
| `shopify.get_metaobject_by_handle` | `query GetMetaobjectByHandle` → `metaobjectByHandle` | `read_metaobjects` | no |
| `shopify.create_metaobject` | `mutation CreateMetaobject` → `metaobjectCreate` | `write_metaobjects` | yes |
| `shopify.update_metaobject` | `mutation UpdateMetaobject` → `metaobjectUpdate` | `write_metaobjects` | yes |
| `shopify.delete_metaobject` | `mutation DeleteMetaobject` → `metaobjectDelete` | `write_metaobjects` | yes |

### Files (GraphQL)

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `shopify.list_files` | `query ListFiles` → `files` | `read_files` | no |
| `shopify.create_files` | `mutation CreateFiles` → `fileCreate` | `write_files` | yes |
| `shopify.update_files` | `mutation UpdateFiles` → `fileUpdate` | `write_files` | yes |
| `shopify.delete_files` | `mutation DeleteFiles` → `fileDelete` | `write_files` | yes |

### Bulk variant operations (GraphQL)

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `shopify.bulk_create_variants` | `mutation BulkCreateVariants` → `productVariantsBulkCreate` | `write_products` | yes |
| `shopify.bulk_update_variants` | `mutation BulkUpdateVariants` → `productVariantsBulkUpdate` | `write_products` | yes |
| `shopify.bulk_delete_variants` | `mutation BulkDeleteVariants` → `productVariantsBulkDelete` | `write_products` | yes |
| `shopify.reorder_variants` | `mutation ReorderVariants` → `productVariantsBulkReorder` | `write_products` | yes |

### Publications (GraphQL)

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `shopify.list_publications` | `query ListPublications` → `publications` | `read_publications` | no |
| `shopify.publish_resource` | `mutation PublishResource` → `publishablePublish` | `write_publications` | yes |
| `shopify.unpublish_resource` | `mutation UnpublishResource` → `publishableUnpublish` | `write_publications` | yes |

### Languages and translations (GraphQL)

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `shopify.list_shop_locales` | `query ListShopLocales` → `shopLocales` | `read_locales` | no |
| `shopify.list_available_locales` | `query ListAvailableLocales` → `availableLocales` | `read_locales` | no |
| `shopify.enable_shop_locale` | `mutation EnableShopLocale` → `shopLocaleEnable` | `write_locales` | yes |
| `shopify.update_shop_locale` | `mutation UpdateShopLocale` → `shopLocaleUpdate` | `write_locales` | yes |
| `shopify.disable_shop_locale` | `mutation DisableShopLocale` → `shopLocaleDisable` | `write_locales` | yes |
| `shopify.list_translatable_resources` | `query ListTranslatableResources` → `translatableResources` | `read_translations` | no |
| `shopify.get_translatable_resource` | `query GetTranslatableResource` → `translatableResource` | `read_translations` | no |
| `shopify.register_translations` | `mutation RegisterTranslations` → `translationsRegister` | `write_translations` | yes |
| `shopify.remove_translations` | `mutation RemoveTranslations` → `translationsRemove` | `write_translations` | yes |

### Order editing (GraphQL)

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `shopify.begin_order_edit` | `mutation BeginOrderEdit` → `orderEditBegin` | `write_order_edits` | yes |
| `shopify.add_order_edit_variant` | `mutation AddOrderEditVariant` → `orderEditAddVariant` | `write_order_edits` | yes |
| `shopify.add_order_edit_custom_item` | `mutation AddOrderEditCustomItem` → `orderEditAddCustomItem` | `write_order_edits` | yes |
| `shopify.set_order_edit_quantity` | `mutation SetOrderEditQuantity` → `orderEditSetQuantity` | `write_order_edits` | yes |
| `shopify.add_order_edit_line_item_discount` | `mutation AddOrderEditLineItemDiscount` → `orderEditAddLineItemDiscount` | `write_order_edits` | yes |
| `shopify.update_order_edit_discount` | `mutation UpdateOrderEditDiscount` → `orderEditUpdateDiscount` | `write_order_edits` | yes |
| `shopify.remove_order_edit_discount` | `mutation RemoveOrderEditDiscount` → `orderEditRemoveDiscount` | `write_order_edits` | yes |
| `shopify.add_order_edit_shipping_line` | `mutation AddOrderEditShippingLine` → `orderEditAddShippingLine` | `write_order_edits` | yes |
| `shopify.update_order_edit_shipping_line` | `mutation UpdateOrderEditShippingLine` → `orderEditUpdateShippingLine` | `write_order_edits` | yes |
| `shopify.remove_order_edit_shipping_line` | `mutation RemoveOrderEditShippingLine` → `orderEditRemoveShippingLine` | `write_order_edits` | yes |
| `shopify.commit_order_edit` | `mutation CommitOrderEdit` → `orderEditCommit` | `write_order_edits` | yes |

### Discounts (GraphQL)

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `shopify.list_discounts` | `query ListDiscounts` → `discountNodes` | `read_discounts` | no |
| `shopify.get_discount` | `query GetDiscount` → `discountNode` | `read_discounts` | no |
| `shopify.count_discounts` | `query CountDiscounts` → `discountNodesCount` | `read_discounts` | no |
| `shopify.get_code_discount_by_code` | `query GetCodeDiscountByCode` → `codeDiscountNodeByCode` | `read_discounts` | no |
| `shopify.create_basic_code_discount` | `mutation CreateBasicCodeDiscount` → `discountCodeBasicCreate` | `write_discounts` | yes |
| `shopify.update_basic_code_discount` | `mutation UpdateBasicCodeDiscount` → `discountCodeBasicUpdate` | `write_discounts` | yes |
| `shopify.create_bxgy_code_discount` | `mutation CreateBxgyCodeDiscount` → `discountCodeBxgyCreate` | `write_discounts` | yes |
| `shopify.update_bxgy_code_discount` | `mutation UpdateBxgyCodeDiscount` → `discountCodeBxgyUpdate` | `write_discounts` | yes |
| `shopify.create_free_shipping_code_discount` | `mutation CreateFreeShippingCodeDiscount` → `discountCodeFreeShippingCreate` | `write_discounts` | yes |
| `shopify.update_free_shipping_code_discount` | `mutation UpdateFreeShippingCodeDiscount` → `discountCodeFreeShippingUpdate` | `write_discounts` | yes |
| `shopify.create_basic_automatic_discount` | `mutation CreateBasicAutomaticDiscount` → `discountAutomaticBasicCreate` | `write_discounts` | yes |
| `shopify.update_basic_automatic_discount` | `mutation UpdateBasicAutomaticDiscount` → `discountAutomaticBasicUpdate` | `write_discounts` | yes |
| `shopify.create_bxgy_automatic_discount` | `mutation CreateBxgyAutomaticDiscount` → `discountAutomaticBxgyCreate` | `write_discounts` | yes |
| `shopify.update_bxgy_automatic_discount` | `mutation UpdateBxgyAutomaticDiscount` → `discountAutomaticBxgyUpdate` | `write_discounts` | yes |
| `shopify.create_free_shipping_automatic_discount` | `mutation CreateFreeShippingAutomaticDiscount` → `discountAutomaticFreeShippingCreate` | `write_discounts` | yes |
| `shopify.update_free_shipping_automatic_discount` | `mutation UpdateFreeShippingAutomaticDiscount` → `discountAutomaticFreeShippingUpdate` | `write_discounts` | yes |
| `shopify.activate_code_discount` | `mutation ActivateCodeDiscount` → `discountCodeActivate` | `write_discounts` | yes |
| `shopify.deactivate_code_discount` | `mutation DeactivateCodeDiscount` → `discountCodeDeactivate` | `write_discounts` | yes |
| `shopify.delete_code_discount` | `mutation DeleteCodeDiscount` → `discountCodeDelete` | `write_discounts` | yes |
| `shopify.activate_automatic_discount` | `mutation ActivateAutomaticDiscount` → `discountAutomaticActivate` | `write_discounts` | yes |
| `shopify.deactivate_automatic_discount` | `mutation DeactivateAutomaticDiscount` → `discountAutomaticDeactivate` | `write_discounts` | yes |
| `shopify.delete_automatic_discount` | `mutation DeleteAutomaticDiscount` → `discountAutomaticDelete` | `write_discounts` | yes |
| `shopify.bulk_activate_code_discounts` | `mutation BulkActivateCodeDiscounts` → `discountCodeBulkActivate` | `write_discounts` | yes |
| `shopify.bulk_deactivate_code_discounts` | `mutation BulkDeactivateCodeDiscounts` → `discountCodeBulkDeactivate` | `write_discounts` | yes |
| `shopify.bulk_delete_code_discounts` | `mutation BulkDeleteCodeDiscounts` → `discountCodeBulkDelete` | `write_discounts` | yes |
| `shopify.bulk_delete_automatic_discounts` | `mutation BulkDeleteAutomaticDiscounts` → `discountAutomaticBulkDelete` | `write_discounts` | yes |
| `shopify.add_discount_redeem_codes` | `mutation AddDiscountRedeemCodes` → `discountRedeemCodeBulkAdd` | `write_discounts` | yes |
| `shopify.get_discount_redeem_code_bulk_creation` | `query GetDiscountRedeemCodeBulkCreation` → `discountRedeemCodeBulkCreation` | `read_discounts` | no |
| `shopify.bulk_delete_discount_redeem_codes` | `mutation BulkDeleteDiscountRedeemCodes` → `discountCodeRedeemCodeBulkDelete` | `write_discounts` | yes |

### Markets and web presences (GraphQL)

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `shopify.list_markets` | `query ListMarkets` → `markets` | `read_markets` | no |
| `shopify.get_market` | `query GetMarket` → `market` | `read_markets` | no |
| `shopify.create_market` | `mutation CreateMarket` → `marketCreate` | `read_markets`, `write_markets` | yes |
| `shopify.update_market` | `mutation UpdateMarket` → `marketUpdate` | `read_markets`, `write_markets` | yes |
| `shopify.delete_market` | `mutation DeleteMarket` → `marketDelete` | `read_markets`, `write_markets` | yes |
| `shopify.list_web_presences` | `query ListWebPresences` → `webPresences` | `read_markets` | no |
| `shopify.create_web_presence` | `mutation CreateWebPresence` → `webPresenceCreate` | `read_markets`, `write_markets` | yes |
| `shopify.update_web_presence` | `mutation UpdateWebPresence` → `webPresenceUpdate` | `read_markets`, `write_markets` | yes |
| `shopify.delete_web_presence` | `mutation DeleteWebPresence` → `webPresenceDelete` | `read_markets`, `write_markets` | yes |
| `shopify.list_market_localizable_resources` | `query ListMarketLocalizableResources` → `marketLocalizableResources` | `read_translations` | no |
| `shopify.get_market_localizable_resource` | `query GetMarketLocalizableResource` → `marketLocalizableResource` | `read_translations` | no |
| `shopify.register_market_localizations` | `mutation RegisterMarketLocalizations` → `marketLocalizationsRegister` | `write_translations` | yes |
| `shopify.remove_market_localizations` | `mutation RemoveMarketLocalizations` → `marketLocalizationsRemove` | `write_translations` | yes |

### Customer segments (GraphQL)

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `shopify.list_segments` | `query ListSegments` → `segments` | `read_customers` | no |
| `shopify.get_segment` | `query GetSegment` → `segment` | `read_customers` | no |
| `shopify.count_segments` | `query CountSegments` → `segmentsCount` | `read_customers` | no |
| `shopify.create_segment` | `mutation CreateSegment` → `segmentCreate` | `write_customers` | yes |
| `shopify.update_segment` | `mutation UpdateSegment` → `segmentUpdate` | `write_customers` | yes |
| `shopify.delete_segment` | `mutation DeleteSegment` → `segmentDelete` | `write_customers` | yes |
| `shopify.list_segment_members` | `query ListSegmentMembers` → `customerSegmentMembers` | `read_customers` | no |
| `shopify.list_segment_filters` | `query ListSegmentFilters` → `segmentFilters` | `read_customers` | no |
| `shopify.get_customer_segment_membership` | `query GetCustomerSegmentMembership` → `customerSegmentMembership` | `read_customers` | no |

### Returns (GraphQL)

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `shopify.list_returnable_fulfillments` | `query ListReturnableFulfillments` → `returnableFulfillments` | `read_returns` | no |
| `shopify.list_order_returns` | `query ListOrderReturns` → `order` | `read_returns` | no |
| `shopify.get_return` | `query GetReturn` → `return` | `read_returns` | no |
| `shopify.calculate_return` | `query CalculateReturn` → `returnCalculate` | `read_returns` | no |
| `shopify.create_return` | `mutation CreateReturn` → `returnCreate` | `write_returns` | yes |
| `shopify.request_return` | `mutation RequestReturn` → `returnRequest` | `write_returns` | yes |
| `shopify.approve_return_request` | `mutation ApproveReturnRequest` → `returnApproveRequest` | `write_returns` | yes |
| `shopify.decline_return_request` | `mutation DeclineReturnRequest` → `returnDeclineRequest` | `write_returns` | yes |
| `shopify.cancel_return` | `mutation CancelReturn` → `returnCancel` | `write_returns` | yes |
| `shopify.close_return` | `mutation CloseReturn` → `returnClose` | `write_returns` | yes |
| `shopify.reopen_return` | `mutation ReopenReturn` → `returnReopen` | `write_returns` | yes |
| `shopify.process_return` | `mutation ProcessReturn` → `returnProcess` | `write_returns` | yes |
| `shopify.create_reverse_delivery` | `mutation CreateReverseDelivery` → `reverseDeliveryCreateWithShipping` | `write_returns` | yes |
| `shopify.dispose_reverse_fulfillment_order_items` | `mutation DisposeReverseFulfillmentOrderItems` → `reverseFulfillmentOrderDispose` | `write_returns` | yes |

### Selling plans (GraphQL)

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `shopify.list_selling_plan_groups` | `query ListSellingPlanGroups` → `sellingPlanGroups` | `read_purchase_options` | no |
| `shopify.get_selling_plan_group` | `query GetSellingPlanGroup` → `sellingPlanGroup` | `read_purchase_options` | no |
| `shopify.create_selling_plan_group` | `mutation CreateSellingPlanGroup` → `sellingPlanGroupCreate` | `write_products`, `write_purchase_options` | yes |
| `shopify.update_selling_plan_group` | `mutation UpdateSellingPlanGroup` → `sellingPlanGroupUpdate` | `write_products`, `write_purchase_options` | yes |
| `shopify.delete_selling_plan_group` | `mutation DeleteSellingPlanGroup` → `sellingPlanGroupDelete` | `write_products`, `write_purchase_options` | yes |
| `shopify.add_selling_plan_group_products` | `mutation AddSellingPlanGroupProducts` → `sellingPlanGroupAddProducts` | `write_products`, `write_purchase_options` | yes |
| `shopify.remove_selling_plan_group_products` | `mutation RemoveSellingPlanGroupProducts` → `sellingPlanGroupRemoveProducts` | `write_products`, `write_purchase_options` | yes |
| `shopify.add_selling_plan_group_variants` | `mutation AddSellingPlanGroupVariants` → `sellingPlanGroupAddProductVariants` | `write_products`, `write_purchase_options` | yes |
| `shopify.remove_selling_plan_group_variants` | `mutation RemoveSellingPlanGroupVariants` → `sellingPlanGroupRemoveProductVariants` | `write_products`, `write_purchase_options` | yes |

### B2B companies (GraphQL)

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `shopify.list_companies` | `query ListCompanies` → `companies` | `read_companies` | no |
| `shopify.get_company` | `query GetCompany` → `company` | `read_companies` | no |
| `shopify.count_companies` | `query CountCompanies` → `companiesCount` | `read_companies` | no |
| `shopify.create_company` | `mutation CreateCompany` → `companyCreate` | `write_companies` | yes |
| `shopify.update_company` | `mutation UpdateCompany` → `companyUpdate` | `write_companies` | yes |
| `shopify.delete_company` | `mutation DeleteCompany` → `companyDelete` | `write_companies` | yes |
| `shopify.list_company_locations` | `query ListCompanyLocations` → `companyLocations` | `read_companies` | no |
| `shopify.get_company_location` | `query GetCompanyLocation` → `companyLocation` | `read_companies` | no |
| `shopify.create_company_location` | `mutation CreateCompanyLocation` → `companyLocationCreate` | `write_companies` | yes |
| `shopify.update_company_location` | `mutation UpdateCompanyLocation` → `companyLocationUpdate` | `write_companies` | yes |
| `shopify.delete_company_location` | `mutation DeleteCompanyLocation` → `companyLocationDelete` | `write_companies` | yes |
| `shopify.get_company_contact` | `query GetCompanyContact` → `companyContact` | `read_companies` | no |
| `shopify.create_company_contact` | `mutation CreateCompanyContact` → `companyContactCreate` | `write_companies` | yes |
| `shopify.update_company_contact` | `mutation UpdateCompanyContact` → `companyContactUpdate` | `write_companies` | yes |
| `shopify.delete_company_contact` | `mutation DeleteCompanyContact` → `companyContactDelete` | `write_companies` | yes |
| `shopify.assign_customer_as_company_contact` | `mutation AssignCustomerAsCompanyContact` → `companyAssignCustomerAsContact` | `write_companies` | yes |
| `shopify.assign_company_main_contact` | `mutation AssignCompanyMainContact` → `companyAssignMainContact` | `write_companies` | yes |
| `shopify.revoke_company_main_contact` | `mutation RevokeCompanyMainContact` → `companyRevokeMainContact` | `write_companies` | yes |
| `shopify.assign_company_contact_roles` | `mutation AssignCompanyContactRoles` → `companyContactAssignRoles` | `write_companies` | yes |
| `shopify.revoke_company_contact_roles` | `mutation RevokeCompanyContactRoles` → `companyContactRevokeRoles` | `write_companies` | yes |

### Store credit and gift card transactions (GraphQL)

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `shopify.get_store_credit_account` | `query GetStoreCreditAccount` → `storeCreditAccount` | `read_store_credit_accounts` | no |
| `shopify.list_customer_store_credit_accounts` | `query ListCustomerStoreCreditAccounts` → `customer` | `read_store_credit_accounts` | no |
| `shopify.credit_store_credit_account` | `mutation CreditStoreCreditAccount` → `storeCreditAccountCredit` | `write_store_credit_account_transactions` | yes |
| `shopify.debit_store_credit_account` | `mutation DebitStoreCreditAccount` → `storeCreditAccountDebit` | `write_store_credit_account_transactions` | yes |
| `shopify.credit_gift_card` | `mutation CreditGiftCard` → `giftCardCredit` | `write_gift_card_transactions` | yes |
| `shopify.debit_gift_card` | `mutation DebitGiftCard` → `giftCardDebit` | `write_gift_card_transactions` | yes |
| `shopify.send_gift_card_notification_to_customer` | `mutation SendGiftCardNotificationToCustomer` → `giftCardSendNotificationToCustomer` | `write_gift_cards` | yes |
| `shopify.send_gift_card_notification_to_recipient` | `mutation SendGiftCardNotificationToRecipient` → `giftCardSendNotificationToRecipient` | `write_gift_cards` | yes |

### Inventory transfers and shipments (GraphQL)

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `shopify.list_inventory_transfers` | `query ListInventoryTransfers` → `inventoryTransfers` | `read_inventory_transfers` | no |
| `shopify.get_inventory_transfer` | `query GetInventoryTransfer` → `inventoryTransfer` | `read_inventory_transfers` | no |
| `shopify.create_inventory_transfer` | `mutation CreateInventoryTransfer` → `inventoryTransferCreate` | `write_inventory_transfers` | yes |
| `shopify.create_ready_to_ship_inventory_transfer` | `mutation CreateReadyToShipInventoryTransfer` → `inventoryTransferCreateAsReadyToShip` | `write_inventory_transfers` | yes |
| `shopify.edit_inventory_transfer` | `mutation EditInventoryTransfer` → `inventoryTransferEdit` | `write_inventory_transfers` | yes |
| `shopify.set_inventory_transfer_items` | `mutation SetInventoryTransferItems` → `inventoryTransferSetItems` | `write_inventory_transfers` | yes |
| `shopify.remove_inventory_transfer_items` | `mutation RemoveInventoryTransferItems` → `inventoryTransferRemoveItems` | `write_inventory_transfers` | yes |
| `shopify.mark_inventory_transfer_ready_to_ship` | `mutation MarkInventoryTransferReadyToShip` → `inventoryTransferMarkAsReadyToShip` | `write_inventory_transfers` | yes |
| `shopify.cancel_inventory_transfer` | `mutation CancelInventoryTransfer` → `inventoryTransferCancel` | `write_inventory_transfers` | yes |
| `shopify.delete_inventory_transfer` | `mutation DeleteInventoryTransfer` → `inventoryTransferDelete` | `write_inventory_transfers` | yes |
| `shopify.duplicate_inventory_transfer` | `mutation DuplicateInventoryTransfer` → `inventoryTransferDuplicate` | `write_inventory_transfers` | yes |
| `shopify.get_inventory_shipment` | `query GetInventoryShipment` → `inventoryShipment` | `read_inventory_shipments` | no |
| `shopify.create_inventory_shipment` | `mutation CreateInventoryShipment` → `inventoryShipmentCreate` | `write_inventory_shipments` | yes |
| `shopify.create_in_transit_inventory_shipment` | `mutation CreateInTransitInventoryShipment` → `inventoryShipmentCreateInTransit` | `write_inventory_shipments` | yes |
| `shopify.add_inventory_shipment_items` | `mutation AddInventoryShipmentItems` → `inventoryShipmentAddItems` | `write_inventory_shipments` | yes |
| `shopify.remove_inventory_shipment_items` | `mutation RemoveInventoryShipmentItems` → `inventoryShipmentRemoveItems` | `write_inventory_shipments` | yes |
| `shopify.mark_inventory_shipment_in_transit` | `mutation MarkInventoryShipmentInTransit` → `inventoryShipmentMarkInTransit` | `write_inventory_shipments` | yes |
| `shopify.set_inventory_shipment_tracking` | `mutation SetInventoryShipmentTracking` → `inventoryShipmentSetTracking` | `write_inventory_shipments` | yes |
| `shopify.update_inventory_shipment_item_quantities` | `mutation UpdateInventoryShipmentItemQuantities` → `inventoryShipmentUpdateItemQuantities` | `write_inventory_shipments` | yes |
| `shopify.receive_inventory_shipment` | `mutation ReceiveInventoryShipment` → `inventoryShipmentReceive` | `write_inventory_shipments_received_items` | yes |
| `shopify.delete_inventory_shipment` | `mutation DeleteInventoryShipment` → `inventoryShipmentDelete` | `write_inventory_shipments` | yes |

### Inventory quantities (GraphQL)

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `shopify.get_inventory_item_levels` | `query GetInventoryItemLevels` → `inventoryItem` | `read_inventory` | no |
| `shopify.adjust_inventory_quantities` | `mutation AdjustInventoryQuantities` → `inventoryAdjustQuantities` | `write_inventory` | yes |
| `shopify.move_inventory_quantities` | `mutation MoveInventoryQuantities` → `inventoryMoveQuantities` | `write_inventory` | yes |
| `shopify.set_inventory_quantities` | `mutation SetInventoryQuantities` → `inventorySetQuantities` | `write_inventory` | yes |

### Bulk operations (GraphQL)

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `shopify.list_bulk_operations` | `query ListBulkOperations` → `bulkOperations` | `shop_settings` | no |
| `shopify.get_bulk_operation` | `query GetBulkOperation` → `bulkOperation` | `shop_settings` | no |
| `shopify.cancel_bulk_operation` | `mutation CancelBulkOperation` → `bulkOperationCancel` | `shop_admin` | yes |

### Order payments (GraphQL)

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `shopify.mark_order_as_paid` | `mutation MarkOrderAsPaid` → `orderMarkAsPaid` | `write_orders` | yes |

`mark_order_as_paid` records a sale for the full outstanding balance, or captures an existing authorization. Shopify rejects it when the order is already paid, so a repeat call fails instead of charging twice. The staff account also needs the `mark_orders_as_paid` permission.

## Scope options

| Scope | Capabilities |
|---|---|
| `read_products` | 30: `list_products`, `get_product`, `list_inventory_levels`, `list_variants`, `get_variant`, `count_products`, `list_custom_collections`, `get_custom_collection`, `count_custom_collections`, `list_smart_collections`, `get_smart_collection`, `count_smart_collections`, `get_collection`, `list_collection_products`, `list_collects`, `get_collect`, `count_collects`, `list_product_events`, `list_product_metafields`, `count_product_metafields`, `get_product_metafield`, `list_variant_metafields`, `count_variant_metafields`, `get_variant_metafield`, `list_product_image_metafields`, `count_product_image_metafields`, `get_product_image_metafield`, `list_collection_metafields`, `count_collection_metafields`, `get_collection_metafield` |
| `write_products` | 36: `create_product`, `update_product`, `delete_product`, `update_variant`, `create_custom_collection`, `update_custom_collection`, `delete_custom_collection`, `create_smart_collection`, `update_smart_collection`, `delete_smart_collection`, `reorder_smart_collection`, `create_collect`, `delete_collect`, `create_product_metafield`, `update_product_metafield`, `delete_product_metafield`, `create_variant_metafield`, `update_variant_metafield`, `delete_variant_metafield`, `create_product_image_metafield`, `update_product_image_metafield`, `delete_product_image_metafield`, `create_collection_metafield`, `update_collection_metafield`, `delete_collection_metafield`, `bulk_create_variants`, `bulk_update_variants`, `bulk_delete_variants`, `reorder_variants`, `create_selling_plan_group`, `update_selling_plan_group`, `delete_selling_plan_group`, `add_selling_plan_group_products`, `remove_selling_plan_group_products`, `add_selling_plan_group_variants`, `remove_selling_plan_group_variants` |
| `read_orders` | 24: `list_orders`, `get_order`, `list_customers`, `get_customer`, `count_orders`, `list_order_transactions`, `get_order_transaction`, `count_order_transactions`, `list_order_refunds`, `get_order_refund`, `list_abandoned_checkouts`, `count_abandoned_checkouts`, `list_tender_transactions`, `list_order_fulfillments`, `get_order_fulfillment`, `count_order_fulfillments`, `list_fulfillment_order_fulfillments`, `list_fulfillment_events`, `get_fulfillment_event`, `list_customer_orders`, `list_order_events`, `list_order_metafields`, `count_order_metafields`, `get_order_metafield` |
| `write_orders` | 13: `cancel_order`, `refund_order`, `create_order`, `update_order`, `delete_order`, `close_order`, `reopen_order`, `create_order_transaction`, `calculate_refund`, `create_order_metafield`, `update_order_metafield`, `delete_order_metafield`, `mark_order_as_paid` |
| `write_fulfillments` | 7: `fulfill_order`, `cancel_fulfillment`, `create_fulfillment_event`, `delete_fulfillment_event`, `create_fulfillment_service`, `update_fulfillment_service`, `delete_fulfillment_service` |
| `read_customers` | 16: `list_customers`, `get_customer`, `search_customers`, `count_customers`, `list_customer_orders`, `list_customer_addresses`, `get_customer_address`, `list_customer_metafields`, `count_customer_metafields`, `get_customer_metafield`, `list_segments`, `get_segment`, `count_segments`, `list_segment_members`, `list_segment_filters`, `get_customer_segment_membership` |
| `read_inventory` | 5: `list_inventory_levels`, `list_location_inventory_levels`, `list_inventory_items`, `get_inventory_item`, `get_inventory_item_levels` |
| `shop_settings` | 16: `get_shop`, `list_currencies`, `list_webhooks`, `get_webhook`, `count_webhooks`, `list_events`, `get_event`, `count_events`, `list_access_scopes`, `list_policies`, `list_deprecated_api_calls`, `list_shop_metafields`, `count_shop_metafields`, `get_shop_metafield`, `list_bulk_operations`, `get_bulk_operation` |
| `read_locations` | 6: `list_locations`, `get_location`, `count_locations`, `list_location_metafields`, `count_location_metafields`, `get_location_metafield` |
| `write_inventory` | 8: `update_inventory_item`, `adjust_inventory_level`, `set_inventory_level`, `connect_inventory_level`, `delete_inventory_level`, `adjust_inventory_quantities`, `move_inventory_quantities`, `set_inventory_quantities` |
| `read_draft_orders` | 6: `list_draft_orders`, `get_draft_order`, `count_draft_orders`, `list_draft_order_metafields`, `count_draft_order_metafields`, `get_draft_order_metafield` |
| `write_draft_orders` | 8: `create_draft_order`, `update_draft_order`, `delete_draft_order`, `complete_draft_order`, `send_draft_order_invoice`, `create_draft_order_metafield`, `update_draft_order_metafield`, `delete_draft_order_metafield` |
| `read_merchant_managed_fulfillment_orders` | 3: `list_order_fulfillment_orders`, `get_fulfillment_order`, `list_fulfillment_order_move_locations` |
| `write_merchant_managed_fulfillment_orders` | 8: `cancel_fulfillment_order`, `hold_fulfillment_order`, `release_fulfillment_order_hold`, `move_fulfillment_order`, `open_fulfillment_order`, `reschedule_fulfillment_order`, `set_fulfillment_orders_deadline`, `update_fulfillment_tracking` |
| `read_fulfillments` | 2: `list_fulfillment_services`, `get_fulfillment_service` |
| `read_shipping` | 9: `list_carrier_services`, `get_carrier_service`, `list_countries`, `get_country`, `count_countries`, `list_provinces`, `get_province`, `count_provinces`, `list_shipping_zones` |
| `write_shipping` | 3: `create_carrier_service`, `update_carrier_service`, `delete_carrier_service` |
| `write_customers` | 15: `create_customer`, `update_customer`, `delete_customer`, `send_customer_invite`, `create_customer_address`, `update_customer_address`, `delete_customer_address`, `bulk_delete_customer_addresses`, `set_default_customer_address`, `create_customer_metafield`, `update_customer_metafield`, `delete_customer_metafield`, `create_segment`, `update_segment`, `delete_segment` |
| `read_price_rules` | 8: `list_price_rules`, `get_price_rule`, `count_price_rules`, `list_discount_codes`, `get_discount_code`, `count_discount_codes`, `get_discount_code_batch`, `list_discount_code_batch_codes` |
| `write_price_rules` | 7: `create_price_rule`, `update_price_rule`, `delete_price_rule`, `create_discount_code`, `update_discount_code`, `delete_discount_code`, `create_discount_code_batch` |
| `read_content` | 26: `list_pages`, `get_page`, `count_pages`, `list_blogs`, `get_blog`, `count_blogs`, `list_articles`, `get_article`, `count_articles`, `list_article_authors`, `list_article_tags`, `list_comments`, `get_comment`, `count_comments`, `list_redirects`, `get_redirect`, `count_redirects`, `list_page_metafields`, `count_page_metafields`, `get_page_metafield`, `list_blog_metafields`, `count_blog_metafields`, `get_blog_metafield`, `list_article_metafields`, `count_article_metafields`, `get_article_metafield` |
| `write_content` | 28: `create_page`, `update_page`, `delete_page`, `create_blog`, `update_blog`, `delete_blog`, `create_article`, `update_article`, `delete_article`, `create_comment`, `update_comment`, `spam_comment`, `not_spam_comment`, `approve_comment`, `remove_comment`, `restore_comment`, `create_redirect`, `update_redirect`, `delete_redirect`, `create_page_metafield`, `update_page_metafield`, `delete_page_metafield`, `create_blog_metafield`, `update_blog_metafield`, `delete_blog_metafield`, `create_article_metafield`, `update_article_metafield`, `delete_article_metafield` |
| `read_script_tags` | 3: `list_script_tags`, `get_script_tag`, `count_script_tags` |
| `write_script_tags` | 3: `create_script_tag`, `update_script_tag`, `delete_script_tag` |
| `read_themes` | 4: `list_themes`, `get_theme`, `list_theme_assets`, `get_theme_asset` |
| `write_themes` | 5: `create_theme`, `update_theme`, `delete_theme`, `put_theme_asset`, `delete_theme_asset` |
| `shop_admin` | 7: `create_webhook`, `update_webhook`, `delete_webhook`, `create_shop_metafield`, `update_shop_metafield`, `delete_shop_metafield`, `cancel_bulk_operation` |
| `read_gift_cards` | 6: `list_gift_cards`, `get_gift_card`, `count_gift_cards`, `search_gift_cards`, `list_gift_card_adjustments`, `get_gift_card_adjustment` |
| `write_gift_cards` | 6: `create_gift_card`, `update_gift_card`, `disable_gift_card`, `create_gift_card_adjustment`, `send_gift_card_notification_to_customer`, `send_gift_card_notification_to_recipient` |
| `read_shopify_payments_payouts` | 4: `get_payments_balance`, `list_payouts`, `get_payout`, `list_payment_balance_transactions` |
| `read_shopify_payments_disputes` | 2: `list_disputes`, `get_dispute` |
| `read_marketing_events` | 3: `list_marketing_events`, `get_marketing_event`, `count_marketing_events` |
| `write_marketing_events` | 4: `create_marketing_event`, `update_marketing_event`, `delete_marketing_event`, `create_marketing_engagements` |
| `read_users` | 3: `list_users`, `get_user`, `get_current_user` |
| `write_third_party_fulfillment_orders` | 2: `request_fulfillment`, `request_fulfillment_cancellation` |
| `write_locations` | 3: `create_location_metafield`, `update_location_metafield`, `delete_location_metafield` |
| `read_metaobject_definitions` | 3: `list_metaobject_definitions`, `get_metaobject_definition`, `get_metaobject_definition_by_type` |
| `write_metaobject_definitions` | 3: `create_metaobject_definition`, `update_metaobject_definition`, `delete_metaobject_definition` |
| `read_metaobjects` | 3: `list_metaobjects`, `get_metaobject`, `get_metaobject_by_handle` |
| `write_metaobjects` | 3: `create_metaobject`, `update_metaobject`, `delete_metaobject` |
| `read_files` | 1: `list_files` |
| `write_files` | 3: `create_files`, `update_files`, `delete_files` |
| `read_publications` | 1: `list_publications` |
| `write_publications` | 2: `publish_resource`, `unpublish_resource` |
| `read_locales` | 2: `list_shop_locales`, `list_available_locales` |
| `write_locales` | 3: `enable_shop_locale`, `update_shop_locale`, `disable_shop_locale` |
| `read_translations` | 4: `list_translatable_resources`, `get_translatable_resource`, `list_market_localizable_resources`, `get_market_localizable_resource` |
| `write_translations` | 4: `register_translations`, `remove_translations`, `register_market_localizations`, `remove_market_localizations` |
| `read_discounts` | 5: `list_discounts`, `get_discount`, `count_discounts`, `get_code_discount_by_code`, `get_discount_redeem_code_bulk_creation` |
| `write_discounts` | 24: `create_basic_code_discount`, `update_basic_code_discount`, `create_bxgy_code_discount`, `update_bxgy_code_discount`, `create_free_shipping_code_discount`, `update_free_shipping_code_discount`, `create_basic_automatic_discount`, `update_basic_automatic_discount`, `create_bxgy_automatic_discount`, `update_bxgy_automatic_discount`, `create_free_shipping_automatic_discount`, `update_free_shipping_automatic_discount`, `activate_code_discount`, `deactivate_code_discount`, `delete_code_discount`, `activate_automatic_discount`, `deactivate_automatic_discount`, `delete_automatic_discount`, `bulk_activate_code_discounts`, `bulk_deactivate_code_discounts`, `bulk_delete_code_discounts`, `bulk_delete_automatic_discounts`, `add_discount_redeem_codes`, `bulk_delete_discount_redeem_codes` |
| `read_markets` | 9: `list_markets`, `get_market`, `create_market`, `update_market`, `delete_market`, `list_web_presences`, `create_web_presence`, `update_web_presence`, `delete_web_presence` |
| `write_markets` | 6: `create_market`, `update_market`, `delete_market`, `create_web_presence`, `update_web_presence`, `delete_web_presence` |
| `read_returns` | 4: `list_returnable_fulfillments`, `list_order_returns`, `get_return`, `calculate_return` |
| `write_returns` | 10: `create_return`, `request_return`, `approve_return_request`, `decline_return_request`, `cancel_return`, `close_return`, `reopen_return`, `process_return`, `create_reverse_delivery`, `dispose_reverse_fulfillment_order_items` |
| `write_order_edits` | 11: `begin_order_edit`, `add_order_edit_variant`, `add_order_edit_custom_item`, `set_order_edit_quantity`, `add_order_edit_line_item_discount`, `update_order_edit_discount`, `remove_order_edit_discount`, `add_order_edit_shipping_line`, `update_order_edit_shipping_line`, `remove_order_edit_shipping_line`, `commit_order_edit` |
| `read_purchase_options` | 2: `list_selling_plan_groups`, `get_selling_plan_group` |
| `write_purchase_options` | 7: `create_selling_plan_group`, `update_selling_plan_group`, `delete_selling_plan_group`, `add_selling_plan_group_products`, `remove_selling_plan_group_products`, `add_selling_plan_group_variants`, `remove_selling_plan_group_variants` |
| `read_companies` | 6: `list_companies`, `get_company`, `count_companies`, `list_company_locations`, `get_company_location`, `get_company_contact` |
| `write_companies` | 14: `create_company`, `update_company`, `delete_company`, `create_company_location`, `update_company_location`, `delete_company_location`, `create_company_contact`, `update_company_contact`, `delete_company_contact`, `assign_customer_as_company_contact`, `assign_company_main_contact`, `revoke_company_main_contact`, `assign_company_contact_roles`, `revoke_company_contact_roles` |
| `read_store_credit_accounts` | 2: `get_store_credit_account`, `list_customer_store_credit_accounts` |
| `write_store_credit_account_transactions` | 2: `credit_store_credit_account`, `debit_store_credit_account` |
| `write_gift_card_transactions` | 2: `credit_gift_card`, `debit_gift_card` |
| `read_inventory_transfers` | 2: `list_inventory_transfers`, `get_inventory_transfer` |
| `write_inventory_transfers` | 9: `create_inventory_transfer`, `create_ready_to_ship_inventory_transfer`, `edit_inventory_transfer`, `set_inventory_transfer_items`, `remove_inventory_transfer_items`, `mark_inventory_transfer_ready_to_ship`, `cancel_inventory_transfer`, `delete_inventory_transfer`, `duplicate_inventory_transfer` |
| `read_inventory_shipments` | 1: `get_inventory_shipment` |
| `write_inventory_shipments` | 8: `create_inventory_shipment`, `create_in_transit_inventory_shipment`, `add_inventory_shipment_items`, `remove_inventory_shipment_items`, `mark_inventory_shipment_in_transit`, `set_inventory_shipment_tracking`, `update_inventory_shipment_item_quantities`, `delete_inventory_shipment` |
| `write_inventory_shipments_received_items` | 1: `receive_inventory_shipment` |

API-key shape — scopes are set when the user installs the custom app, not via OAuth. The Connect modal should help-text the minimum required scope set per capability.

`shop_settings` and `shop_admin` are Constellation scopes, not Shopify ones. Shopify needs no access scope for store settings, webhooks, events, shop metafields, or bulk operation status, so these two options exist only so a grant can include or leave out those calls. Webhook topics still need the Shopify scope of the resource they report on.

## Verify method

**Probe:** `shopify.get_shop` (`GET https://{shop_domain}/admin/api/{version}/shop.json`), run once through `probe_verify`. No other capability is tried. It confirms both the domain and the token.

**Credentials exercised:** the stored Admin API access token in `X-Shopify-Access-Token` (NOT `Authorization: Bearer` — Shopify uses a custom header scheme for Admin API tokens) AND the stored `shop_domain` (verify is the canonical check that the `.myshopify.com` subdomain still resolves to a live shop — shops can be deleted or migrated).

**Status mapping:**
- 200 → `verified=true`.
- 401 / 402 / 403 → `INVALID_TOKEN`. Mark the integration "needs reconnect".
- 404 → `UPSTREAM_ERROR`. Usually a deleted shop or a domain typo.
- 429 → `RATE_LIMITED` (transient; Shopify returns `Retry-After` and `X-Shopify-Shop-Api-Call-Limit`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **`shop_domain` is the `.myshopify.com` subdomain.** Not the storefront's custom domain (e.g. `acme.com`). Surface this clearly — operators routinely paste the wrong one.
- **Token prefix `shpat_` is enforced by `FormatRegex`.** Catches operators who paste the API key (`shpka_…`) or the secret (`shpss_…`) by mistake.
- **HTTP 402 → INVALID_TOKEN.** Shopify returns 402 `shop_inactive` when a shop's payment plan is frozen; the `_ShopifyHTTPClient` subclass remaps it to INVALID_TOKEN so the backend treats it as a re-auth failure rather than a transient.
- **Pagination via `Link` header**, not JSON body. Adapter parses `rel="next"` URLs, extracts `page_info`, and surfaces it as `next_page_info`. Passing `page_info` back resumes; do not also send filter params — Shopify rejects mixed cursor + filter.
- **`update_product.variants` is destructive.** Sending the array replaces the entire variant set. Document in help-text; agents that want to change one variant should fetch, mutate, and round-trip the full list (or use `bulk_update_variants`, which calls GraphQL `productVariantsBulkUpdate` and leaves other variants alone).
- **Fulfillment scopes follow the operation, not the REST resource page.** `update_fulfillment_tracking` needs a fulfillment-order write scope (`write_merchant_managed_fulfillment_orders` here) and fulfillment events need `write_fulfillments`, as the GraphQL `fulfillmentTrackingInfoUpdate` and `fulfillmentEventCreate` references state. The REST FulfillmentEvent page still lists only the `orders` scope.
- **`fulfill_order` auto-derives line items.** If `line_items_by_fulfillment_order` is omitted, adapter calls `/orders/{id}/fulfillment_orders.json` and fulfills every open fulfillment order in full. Good UX, but means an agent can fulfill an entire order with `{order_id}` alone — scope `write_fulfillments` accordingly.
- **API version `2026-10` is pinned** for REST and GraphQL. Shopify supports each version for 12 months and then serves the oldest supported version instead, so bump `API_VERSION` each year. The `X-Shopify-API-Version` response header shows the version that served a call.
- **No idempotency keys.** The REST Admin API has no idempotency-key header. `create_order`, `create_order_transaction`, `refund_order`, `complete_draft_order`, `create_gift_card` and `create_gift_card_adjustment` are sent once: a timeout, connection error or 5xx is not retried by the adapter and comes back as a non-retryable UPSTREAM_ERROR, because Shopify may have applied the write. Only 429 is retried. Check `list_order_transactions`, `list_order_refunds` or `list_gift_card_adjustments` before retrying yourself. Set `remote_transaction_ref` on `create_gift_card_adjustment` so a retry can be matched to the first attempt.
- **Rate limits.** REST: 2 req/sec leaky bucket per shop (40 burst, 2 refill). Shared `HTTPClient` honors `Retry-After` on 429. Single-shot writes retry 429 with exponential backoff instead.
- **GraphQL idempotency.** Inventory quantity mutations and the inventory transfer and shipment mutations that Shopify marks `@idempotent` take a required `idempotency_key`, sent as `@idempotent(key: ...)`. Shopify keeps keys for 24 hours. Reuse a key only to retry the same request.
- **GraphQL money calls without keys.** `credit_gift_card`, `debit_gift_card`, `credit_store_credit_account`, `debit_store_credit_account` and `process_return` have no idempotency key in the API, so they are sent once in the same way. Check `get_store_credit_account`, `list_gift_card_adjustments` or `get_return` before retrying after a timeout.
- **GraphQL query cost.** Shopify rejects a query whose requested cost is over 1000 points. Lists that nest objects or connections in each node have a smaller page size: `list_returnable_fulfillments` (max 10, default 5, 25 line items per fulfillment), `list_selling_plan_groups` (max 50, default 25, 5 selling plans per group; `get_selling_plan_group` returns 20), and `list_discounts`, `list_markets`, `list_web_presences`, `list_companies`, `list_company_locations` and `list_inventory_transfers` (max 100). `list_discounts` returns 5 codes per discount and `get_discount` 10. `list_order_returns` returns return summaries only; `get_return` has the line items. A larger `limit` is lowered to the maximum.
- **Order editing is a session.** `begin_order_edit` returns a calculated order. The `*_order_edit_*` capabilities stage changes on it, and nothing changes on the order until `commit_order_edit`.
- **Inline input objects.** Some GraphQL capabilities (returns, inventory transfers and shipments, gift card transactions) build the input object in the document from top-level variables, so their top-level ID parameters accept numeric IDs. IDs nested inside array items, such as `fulfillmentLineItemId`, must be GIDs.

## Roadmap

- **GraphQL areas not covered yet:** metafield definitions, navigation menus, location create/edit/activate (REST locations are read only), tags add/remove, price lists and catalogs, delivery profiles, product options and bundles, customer merge, fulfillment order split/merge, shop policy updates, and saved searches.
- **Excluded deprecated REST endpoints:** variant create, delete and count (deprecated in REST 2024-04), the product image endpoints (deprecated in REST 2025-01), and `GET /discount_codes/lookup.json` (deprecated, answers with a 303 redirect). Use `bulk_create_variants`, `bulk_delete_variants`, the `images` field of `create_product` or `update_product`, `create_files`, and `get_code_discount_by_code` instead.
- **Excluded GraphQL areas:** `bulkOperationRunQuery` and `bulkOperationRunMutation` take a free-form GraphQL string, which would be a raw query passthrough. App discounts, cart transforms, validations, and payment or delivery customizations need a Shopify Function deployed by the app. Subscription contracts are limited to contracts the app created. Customer payment methods need a protected scope Shopify must approve.
- **API version.** `2026-10` is supported until October 16, 2027. Bump it before then and re-validate the GraphQL documents against the new schema.
