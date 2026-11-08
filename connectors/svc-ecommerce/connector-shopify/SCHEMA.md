# Shopify Connector — Target Schema Spec

Target `parameter_schema` for every Shopify capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/shopify.md`](../docs/agent-permissioning/shopify.md)
- Provider docs: <https://shopify.dev/docs/api/admin-rest>

## Design decisions (settled)

1. **`shop_domain` is per-credential**, supplied alongside `access_token`. It is
   not surfaced as a capability parameter because every call against a given
   credential targets the same store. The permissioning surface for "which
   store is this agent allowed to touch" is therefore the credential record,
   not a runtime field.
2. **`product_id` resolver-binds to `shopify.list_products`** (per-credential
   enum sourced from `$.products[*].id`).
3. **`order_id` resolver-binds to `shopify.list_orders`** with `$.orders[*].name`
   as the human-friendly label (Shopify uses `#1001`-style names).
4. **`customer_id` resolver-binds to `shopify.list_customers`** with email as
   label.
5. **No `location_id` / `inventory_item_id` resolver bindings yet.** Inventory
   IDs come from variant payloads — those are deep enough in the catalog that
   we surface them as opaque runtime IDs for now.
6. **`variants`, `options`, `images`, `line_items_by_fulfillment_order`,
   `tracking_info`** stay free-form arrays/objects. Per-store and per-app
   shapes vary; the schema cannot meaningfully constrain the union.
7. **REST not GraphQL** for the first cut. GraphQL Admin API has higher
   throughput, but REST gives us simpler 1:1 capability → endpoint mapping.

## Shared property builders

```python
def _product_id_prop():
    return {
        "type": "string",
        "description": "Shopify product ID",
        "x-enum-from": "shopify.list_products",
        "x-enum-value-path": "$.products[*].id",
        "x-enum-label-path": "$.products[*].title",
    }


def _order_id_prop():
    return {
        "type": "string",
        "description": "Shopify order ID",
        "x-enum-from": "shopify.list_orders",
        "x-enum-value-path": "$.orders[*].id",
        "x-enum-label-path": "$.orders[*].name",
    }


def _customer_id_prop():
    return {
        "type": "string",
        "description": "Shopify customer ID",
        "x-enum-from": "shopify.list_customers",
        "x-enum-value-path": "$.customers[*].id",
        "x-enum-label-path": "$.customers[*].email",
    }
```

## Per-capability target schemas

### `shopify.list_products`

Filters: `limit` (1-250), `page_info`, `status` (active|archived|draft|any),
`vendor`, `product_type`. All optional. Source for `product_id` resolver.

### `shopify.get_product`

Required: `product_id` (bound to `list_products`).

### `shopify.create_product`

Required: `title`. Optional: `body_html`, `vendor`, `product_type`, `status`
(default `draft`), `tags`, `variants` (array, free-form), `options`, `images`.
Granting this is full catalog write access.

### `shopify.update_product`

Required: `product_id`. Optional: any of the create fields. Note: sending
`variants` replaces the existing variant set on the product — documented inline.

### `shopify.list_orders`

Filters: `limit`, `status`, `financial_status`, `fulfillment_status`,
`created_at_min`, `created_at_max`, `page_info`. Source for `order_id` resolver.

### `shopify.get_order`

Required: `order_id` (bound to `list_orders`).

### `shopify.fulfill_order`

Required: `order_id`. Optional: `line_items_by_fulfillment_order` (array of
`{fulfillment_order_id, fulfillment_order_line_items?}`), `tracking_info`,
`notify_customer` (default `true`). If `line_items_by_fulfillment_order` is
omitted the adapter fetches open fulfillment orders and fulfills them in full.

### `shopify.list_customers`

Filters: `limit`, `ids` (array of customer IDs), `page_info`. Source for
`customer_id` resolver.

### `shopify.get_customer`

Required: `customer_id` (bound to `list_customers`).

### `shopify.list_inventory_levels`

At least one of `location_ids` or `inventory_item_ids` must be provided.
Adapter rejects with `BAD_REQUEST` if both are empty.

### Store, locations, and inventory

- `shopify.get_shop`: none
- `shopify.list_currencies`: none
- `shopify.list_locations`: none
- `shopify.get_location`: location_id*
- `shopify.count_locations`: none
- `shopify.list_location_inventory_levels`: location_id*, limit, page_info
- `shopify.list_inventory_items`: ids*, limit, page_info
- `shopify.get_inventory_item`: inventory_item_id*
- `shopify.update_inventory_item`: inventory_item_id*, sku, cost, tracked, requires_shipping, country_code_of_origin, province_code_of_origin, harmonized_system_code
- `shopify.adjust_inventory_level`: inventory_item_id*, location_id*, available_adjustment*
- `shopify.set_inventory_level`: inventory_item_id*, location_id*, available*, disconnect_if_necessary
- `shopify.connect_inventory_level`: inventory_item_id*, location_id*, relocate_if_necessary
- `shopify.delete_inventory_level`: inventory_item_id*, location_id*

### Products and collections

- `shopify.count_products`: vendor, product_type, collection_id, created_at_min, created_at_max, updated_at_min, updated_at_max, published_status, published_at_min, published_at_max
- `shopify.list_custom_collections`: ids, title, handle, product_id, since_id, published_status, published_at_min, published_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.get_custom_collection`: custom_collection_id*
- `shopify.count_custom_collections`: title, product_id, published_status, published_at_min, published_at_max, updated_at_min, updated_at_max
- `shopify.create_custom_collection`: title*, body_html, handle, published, sort_order, template_suffix, image, collects
- `shopify.update_custom_collection`: custom_collection_id*, title, body_html, handle, published, sort_order, template_suffix, image, collects
- `shopify.delete_custom_collection`: custom_collection_id*
- `shopify.list_smart_collections`: ids, title, handle, product_id, since_id, published_status, published_at_min, published_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.get_smart_collection`: smart_collection_id*
- `shopify.count_smart_collections`: title, product_id, published_status, published_at_min, published_at_max, updated_at_min, updated_at_max
- `shopify.create_smart_collection`: title*, body_html, handle, published, sort_order, template_suffix, image, rules*, disjunctive
- `shopify.update_smart_collection`: smart_collection_id*, title, body_html, handle, published, sort_order, template_suffix, image, rules, disjunctive
- `shopify.delete_smart_collection`: smart_collection_id*
- `shopify.reorder_smart_collection`: smart_collection_id*, product_ids*, sort_order
- `shopify.get_collection`: collection_id*
- `shopify.list_collection_products`: collection_id*, limit, page_info
- `shopify.list_collects`: since_id, limit, page_info
- `shopify.get_collect`: collect_id*
- `shopify.count_collects`: none
- `shopify.create_collect`: product_id*, collection_id*, position, sort_value
- `shopify.delete_collect`: collect_id*

### Orders, transactions, refunds, and draft orders

- `shopify.count_orders`: status, financial_status, fulfillment_status, created_at_min, created_at_max, updated_at_min, updated_at_max
- `shopify.create_order`: line_items*, email, phone, customer, billing_address, shipping_address, financial_status, fulfillment_status, transactions, shipping_lines, tax_lines, discount_codes, note, tags, currency, send_receipt, send_fulfillment_receipt, inventory_behaviour, test
- `shopify.update_order`: order_id*, email, phone, note, tags, note_attributes, shipping_address, buyer_accepts_marketing
- `shopify.delete_order`: order_id*
- `shopify.close_order`: order_id*
- `shopify.reopen_order`: order_id*
- `shopify.list_order_transactions`: order_id*, since_id, in_shop_currency
- `shopify.get_order_transaction`: order_id*, transaction_id*, in_shop_currency
- `shopify.count_order_transactions`: order_id*
- `shopify.create_order_transaction`: order_id*, kind*, amount, currency, parent_id, gateway, source, test
- `shopify.list_order_refunds`: order_id*, in_shop_currency, limit, page_info
- `shopify.get_order_refund`: order_id*, refund_id*, in_shop_currency
- `shopify.calculate_refund`: order_id*, currency, shipping, refund_line_items, refund_duties
- `shopify.list_abandoned_checkouts`: since_id, status, created_at_min, created_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.count_abandoned_checkouts`: since_id, status, created_at_min, created_at_max, updated_at_min, updated_at_max
- `shopify.list_tender_transactions`: since_id, processed_at, processed_at_min, processed_at_max, order, limit, page_info
- `shopify.list_draft_orders`: ids, status, since_id, updated_at_min, updated_at_max, limit, page_info
- `shopify.get_draft_order`: draft_order_id*
- `shopify.count_draft_orders`: status, since_id, updated_at_min, updated_at_max
- `shopify.create_draft_order`: line_items*, customer, email, note, tags, shipping_address, billing_address, shipping_line, applied_discount, use_customer_default_address, tax_exempt, note_attributes
- `shopify.update_draft_order`: draft_order_id*, line_items, customer, email, note, tags, shipping_address, billing_address, shipping_line, applied_discount, use_customer_default_address, tax_exempt, note_attributes
- `shopify.delete_draft_order`: draft_order_id*
- `shopify.complete_draft_order`: draft_order_id*, payment_pending
- `shopify.send_draft_order_invoice`: draft_order_id*, to, from, bcc, subject, custom_message

### Fulfillment orders, fulfillments, and shipping services

- `shopify.list_order_fulfillment_orders`: order_id*
- `shopify.get_fulfillment_order`: fulfillment_order_id*
- `shopify.cancel_fulfillment_order`: fulfillment_order_id*
- `shopify.hold_fulfillment_order`: fulfillment_order_id*, reason*, reason_notes, notify_merchant, fulfillment_order_line_items
- `shopify.release_fulfillment_order_hold`: fulfillment_order_id*
- `shopify.move_fulfillment_order`: fulfillment_order_id*, new_location_id*, fulfillment_order_line_items
- `shopify.list_fulfillment_order_move_locations`: fulfillment_order_id*
- `shopify.open_fulfillment_order`: fulfillment_order_id*
- `shopify.reschedule_fulfillment_order`: fulfillment_order_id*, new_fulfill_at*
- `shopify.set_fulfillment_orders_deadline`: fulfillment_order_ids*, fulfillment_deadline*
- `shopify.request_fulfillment`: fulfillment_order_id*, message, notify_customer, fulfillment_order_line_items
- `shopify.request_fulfillment_cancellation`: fulfillment_order_id*, message
- `shopify.list_order_fulfillments`: order_id*, since_id, created_at_min, created_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.get_order_fulfillment`: order_id*, fulfillment_id*
- `shopify.count_order_fulfillments`: order_id*, created_at_min, created_at_max, updated_at_min, updated_at_max
- `shopify.list_fulfillment_order_fulfillments`: fulfillment_order_id*
- `shopify.update_fulfillment_tracking`: fulfillment_id*, tracking_info*, notify_customer
- `shopify.list_fulfillment_events`: order_id*, fulfillment_id*
- `shopify.get_fulfillment_event`: order_id*, fulfillment_id*, event_id*
- `shopify.create_fulfillment_event`: order_id*, fulfillment_id*, status*, message, happened_at, estimated_delivery_at, address1, city, province, country, zip, latitude, longitude
- `shopify.delete_fulfillment_event`: order_id*, fulfillment_id*, event_id*
- `shopify.list_fulfillment_services`: scope
- `shopify.get_fulfillment_service`: fulfillment_service_id*
- `shopify.create_fulfillment_service`: name*, callback_url*, inventory_management, tracking_support, requires_shipping_method, fulfillment_orders_opt_in, permits_sku_sharing, format
- `shopify.update_fulfillment_service`: fulfillment_service_id*, name, callback_url, inventory_management, tracking_support, requires_shipping_method, fulfillment_orders_opt_in, permits_sku_sharing, format
- `shopify.delete_fulfillment_service`: fulfillment_service_id*
- `shopify.list_carrier_services`: none
- `shopify.get_carrier_service`: carrier_service_id*
- `shopify.create_carrier_service`: name*, callback_url*, service_discovery, active
- `shopify.update_carrier_service`: carrier_service_id*, name, callback_url, service_discovery, active
- `shopify.delete_carrier_service`: carrier_service_id*

### Customers and addresses

- `shopify.search_customers`: query, order, limit, page_info
- `shopify.count_customers`: created_at_min, created_at_max, updated_at_min, updated_at_max
- `shopify.create_customer`: first_name, last_name, email, phone, tags, note, verified_email, tax_exempt, addresses, email_marketing_consent, sms_marketing_consent, send_email_welcome
- `shopify.update_customer`: customer_id*, first_name, last_name, email, phone, tags, note, verified_email, tax_exempt, addresses, email_marketing_consent, sms_marketing_consent
- `shopify.delete_customer`: customer_id*
- `shopify.list_customer_orders`: customer_id*, status, limit, page_info
- `shopify.send_customer_invite`: customer_id*, to, from, bcc, subject, custom_message
- `shopify.list_customer_addresses`: customer_id*, limit, page_info
- `shopify.get_customer_address`: customer_id*, address_id*
- `shopify.create_customer_address`: customer_id*, first_name, last_name, company, address1, address2, city, province, province_code, country, country_code, zip, phone
- `shopify.update_customer_address`: customer_id*, address_id*, first_name, last_name, company, address1, address2, city, province, province_code, country, country_code, zip, phone
- `shopify.delete_customer_address`: customer_id*, address_id*
- `shopify.bulk_delete_customer_addresses`: customer_id*, address_ids*
- `shopify.set_default_customer_address`: customer_id*, address_id*

### Discounts

- `shopify.list_price_rules`: since_id, created_at_min, created_at_max, updated_at_min, updated_at_max, starts_at_min, starts_at_max, ends_at_min, ends_at_max, times_used, limit, page_info
- `shopify.get_price_rule`: price_rule_id*
- `shopify.count_price_rules`: none
- `shopify.create_price_rule`: title*, target_type*, target_selection*, allocation_method*, value_type*, value*, customer_selection*, starts_at*, ends_at, once_per_customer, usage_limit, allocation_limit, entitled_product_ids, entitled_variant_ids, entitled_collection_ids, entitled_country_ids, prerequisite_product_ids, prerequisite_variant_ids, prerequisite_collection_ids, prerequisite_customer_ids, customer_segment_prerequisite_ids, prerequisite_subtotal_range, prerequisite_quantity_range, prerequisite_shipping_price_range, prerequisite_to_entitlement_quantity_ratio, prerequisite_to_entitlement_purchase
- `shopify.update_price_rule`: price_rule_id*, title, target_type, target_selection, allocation_method, value_type, value, customer_selection, starts_at, ends_at, once_per_customer, usage_limit, allocation_limit, entitled_product_ids, entitled_variant_ids, entitled_collection_ids, entitled_country_ids, prerequisite_product_ids, prerequisite_variant_ids, prerequisite_collection_ids, prerequisite_customer_ids, customer_segment_prerequisite_ids, prerequisite_subtotal_range, prerequisite_quantity_range, prerequisite_shipping_price_range, prerequisite_to_entitlement_quantity_ratio, prerequisite_to_entitlement_purchase
- `shopify.delete_price_rule`: price_rule_id*
- `shopify.list_discount_codes`: price_rule_id*, limit, page_info
- `shopify.get_discount_code`: price_rule_id*, discount_code_id*
- `shopify.count_discount_codes`: times_used, times_used_min, times_used_max
- `shopify.create_discount_code`: price_rule_id*, code*
- `shopify.update_discount_code`: price_rule_id*, discount_code_id*, code
- `shopify.delete_discount_code`: price_rule_id*, discount_code_id*
- `shopify.create_discount_code_batch`: price_rule_id*, discount_codes*
- `shopify.get_discount_code_batch`: price_rule_id*, batch_id*
- `shopify.list_discount_code_batch_codes`: price_rule_id*, batch_id*

### Online store pages, blogs, and comments

- `shopify.list_pages`: title, handle, since_id, created_at_min, created_at_max, updated_at_min, updated_at_max, published_status, published_at_min, published_at_max, limit, page_info
- `shopify.get_page`: page_id*
- `shopify.count_pages`: title, created_at_min, created_at_max, updated_at_min, updated_at_max, published_status, published_at_min, published_at_max
- `shopify.create_page`: title*, body_html, handle, author, published, published_at, template_suffix
- `shopify.update_page`: page_id*, title, body_html, handle, author, published, published_at, template_suffix
- `shopify.delete_page`: page_id*
- `shopify.list_blogs`: handle, since_id, limit, page_info
- `shopify.get_blog`: blog_id*
- `shopify.count_blogs`: none
- `shopify.create_blog`: title*, handle, commentable, template_suffix, tags
- `shopify.update_blog`: blog_id*, title, handle, commentable, template_suffix, tags
- `shopify.delete_blog`: blog_id*
- `shopify.list_articles`: blog_id*, author, handle, tag, since_id, created_at_min, created_at_max, updated_at_min, updated_at_max, published_status, published_at_min, published_at_max, limit, page_info
- `shopify.get_article`: blog_id*, article_id*
- `shopify.count_articles`: blog_id*, created_at_min, created_at_max, updated_at_min, updated_at_max, published_status, published_at_min, published_at_max
- `shopify.create_article`: blog_id*, title*, author, body_html, summary_html, tags, handle, published, published_at, image, template_suffix
- `shopify.update_article`: blog_id*, article_id*, title, author, body_html, summary_html, tags, handle, published, published_at, image, template_suffix
- `shopify.delete_article`: blog_id*, article_id*
- `shopify.list_article_authors`: none
- `shopify.list_article_tags`: limit, popular
- `shopify.list_comments`: since_id, blog_id, article_id, status, created_at_min, created_at_max, updated_at_min, updated_at_max, published_status, published_at_min, published_at_max, limit, page_info
- `shopify.get_comment`: comment_id*
- `shopify.count_comments`: blog_id, article_id, status, created_at_min, created_at_max, updated_at_min, updated_at_max, published_status, published_at_min, published_at_max
- `shopify.create_comment`: blog_id*, article_id*, body*, body_html, author*, email*, ip, published_at
- `shopify.update_comment`: comment_id*, body, body_html, author, email, ip, published_at
- `shopify.spam_comment`: comment_id*
- `shopify.not_spam_comment`: comment_id*
- `shopify.approve_comment`: comment_id*
- `shopify.remove_comment`: comment_id*
- `shopify.restore_comment`: comment_id*

### Redirects and script tags

- `shopify.list_redirects`: path, target, since_id, limit, page_info
- `shopify.get_redirect`: redirect_id*
- `shopify.count_redirects`: path, target
- `shopify.create_redirect`: path*, target*
- `shopify.update_redirect`: redirect_id*, path, target
- `shopify.delete_redirect`: redirect_id*
- `shopify.list_script_tags`: src, since_id, created_at_min, created_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.get_script_tag`: script_tag_id*
- `shopify.count_script_tags`: src
- `shopify.create_script_tag`: src*, event*, display_scope, cache
- `shopify.update_script_tag`: script_tag_id*, src, event, display_scope, cache
- `shopify.delete_script_tag`: script_tag_id*

### Themes and theme files

- `shopify.list_themes`: role
- `shopify.get_theme`: theme_id*
- `shopify.create_theme`: name*, src, role
- `shopify.update_theme`: theme_id*, name, role
- `shopify.delete_theme`: theme_id*
- `shopify.list_theme_assets`: theme_id*
- `shopify.get_theme_asset`: theme_id*, key*
- `shopify.put_theme_asset`: theme_id*, key*, value, attachment, src, source_key
- `shopify.delete_theme_asset`: theme_id*, key*

### Webhooks and events

- `shopify.list_webhooks`: address, topic, since_id, created_at_min, created_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.get_webhook`: webhook_id*
- `shopify.count_webhooks`: address, topic
- `shopify.create_webhook`: topic*, address*, format, fields, metafield_namespaces
- `shopify.update_webhook`: webhook_id*, address, format, fields, metafield_namespaces
- `shopify.delete_webhook`: webhook_id*
- `shopify.list_events`: filter, verb, since_id, created_at_min, created_at_max, limit, page_info
- `shopify.get_event`: event_id*
- `shopify.count_events`: created_at_min, created_at_max
- `shopify.list_order_events`: order_id*, verb, since_id, limit, page_info
- `shopify.list_product_events`: product_id*, verb, since_id, limit, page_info

### Gift cards

- `shopify.list_gift_cards`: status, since_id, limit, page_info
- `shopify.get_gift_card`: gift_card_id*
- `shopify.count_gift_cards`: status
- `shopify.search_gift_cards`: query, order, limit, page_info
- `shopify.create_gift_card`: initial_value*, code, currency, note, expires_on, customer_id, template_suffix
- `shopify.update_gift_card`: gift_card_id*, note, expires_on, customer_id, template_suffix
- `shopify.disable_gift_card`: gift_card_id*
- `shopify.list_gift_card_adjustments`: gift_card_id*
- `shopify.get_gift_card_adjustment`: gift_card_id*, adjustment_id*
- `shopify.create_gift_card_adjustment`: gift_card_id*, amount*, note, remote_transaction_ref, remote_transaction_url, processed_at

### Shopify Payments

- `shopify.get_payments_balance`: none
- `shopify.list_payouts`: since_id, last_id, status, date, date_min, date_max, limit, page_info
- `shopify.get_payout`: payout_id*
- `shopify.list_payment_balance_transactions`: since_id, last_id, payout_id, payout_status, test, limit, page_info
- `shopify.list_disputes`: since_id, last_id, status, initiated_at, limit, page_info
- `shopify.get_dispute`: dispute_id*

### Marketing events

- `shopify.list_marketing_events`: limit, offset
- `shopify.get_marketing_event`: marketing_event_id*
- `shopify.count_marketing_events`: none
- `shopify.create_marketing_event`: event_type*, marketing_channel*, paid*, started_at*, ended_at, scheduled_to_end_at, utm_campaign, utm_source, utm_medium, budget, budget_type, currency, referring_domain, description, manage_url, preview_url, remote_id, marketed_resources
- `shopify.update_marketing_event`: marketing_event_id*, event_type, marketing_channel, paid, started_at, ended_at, scheduled_to_end_at, utm_campaign, utm_source, utm_medium, budget, budget_type, currency, referring_domain, description, manage_url, preview_url, remote_id, marketed_resources
- `shopify.delete_marketing_event`: marketing_event_id*
- `shopify.create_marketing_engagements`: marketing_event_id*, engagements*

### Staff, access, and store settings

- `shopify.list_users`: limit, page_info
- `shopify.get_user`: user_id*
- `shopify.get_current_user`: none
- `shopify.list_access_scopes`: none
- `shopify.list_countries`: since_id
- `shopify.get_country`: country_id*
- `shopify.count_countries`: none
- `shopify.list_provinces`: country_id*, since_id
- `shopify.get_province`: country_id*, province_id*
- `shopify.count_provinces`: country_id*
- `shopify.list_policies`: none
- `shopify.list_shipping_zones`: none
- `shopify.list_deprecated_api_calls`: none

### Metafields

- `shopify.list_shop_metafields`: namespace, key, type, since_id, fields, created_at_min, created_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.count_shop_metafields`: none
- `shopify.get_shop_metafield`: metafield_id*
- `shopify.create_shop_metafield`: namespace*, key*, value*, type*, description
- `shopify.update_shop_metafield`: metafield_id*, value, type, description
- `shopify.delete_shop_metafield`: metafield_id*
- `shopify.list_product_metafields`: product_id*, namespace, key, type, since_id, fields, created_at_min, created_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.count_product_metafields`: product_id*
- `shopify.get_product_metafield`: product_id*, metafield_id*
- `shopify.create_product_metafield`: product_id*, namespace*, key*, value*, type*, description
- `shopify.update_product_metafield`: product_id*, metafield_id*, value, type, description
- `shopify.delete_product_metafield`: product_id*, metafield_id*
- `shopify.list_variant_metafields`: variant_id*, namespace, key, type, since_id, fields, created_at_min, created_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.count_variant_metafields`: variant_id*
- `shopify.get_variant_metafield`: variant_id*, metafield_id*
- `shopify.create_variant_metafield`: variant_id*, namespace*, key*, value*, type*, description
- `shopify.update_variant_metafield`: variant_id*, metafield_id*, value, type, description
- `shopify.delete_variant_metafield`: variant_id*, metafield_id*
- `shopify.list_product_image_metafields`: image_id*, namespace, key, type, since_id, fields, created_at_min, created_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.count_product_image_metafields`: image_id*
- `shopify.get_product_image_metafield`: image_id*, metafield_id*
- `shopify.create_product_image_metafield`: image_id*, namespace*, key*, value*, type*, description
- `shopify.update_product_image_metafield`: image_id*, metafield_id*, value, type, description
- `shopify.delete_product_image_metafield`: image_id*, metafield_id*
- `shopify.list_collection_metafields`: collection_id*, namespace, key, type, since_id, fields, created_at_min, created_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.count_collection_metafields`: collection_id*
- `shopify.get_collection_metafield`: collection_id*, metafield_id*
- `shopify.create_collection_metafield`: collection_id*, namespace*, key*, value*, type*, description
- `shopify.update_collection_metafield`: collection_id*, metafield_id*, value, type, description
- `shopify.delete_collection_metafield`: collection_id*, metafield_id*
- `shopify.list_customer_metafields`: customer_id*, namespace, key, type, since_id, fields, created_at_min, created_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.count_customer_metafields`: customer_id*
- `shopify.get_customer_metafield`: customer_id*, metafield_id*
- `shopify.create_customer_metafield`: customer_id*, namespace*, key*, value*, type*, description
- `shopify.update_customer_metafield`: customer_id*, metafield_id*, value, type, description
- `shopify.delete_customer_metafield`: customer_id*, metafield_id*
- `shopify.list_order_metafields`: order_id*, namespace, key, type, since_id, fields, created_at_min, created_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.count_order_metafields`: order_id*
- `shopify.get_order_metafield`: order_id*, metafield_id*
- `shopify.create_order_metafield`: order_id*, namespace*, key*, value*, type*, description
- `shopify.update_order_metafield`: order_id*, metafield_id*, value, type, description
- `shopify.delete_order_metafield`: order_id*, metafield_id*
- `shopify.list_draft_order_metafields`: draft_order_id*, namespace, key, type, since_id, fields, created_at_min, created_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.count_draft_order_metafields`: draft_order_id*
- `shopify.get_draft_order_metafield`: draft_order_id*, metafield_id*
- `shopify.create_draft_order_metafield`: draft_order_id*, namespace*, key*, value*, type*, description
- `shopify.update_draft_order_metafield`: draft_order_id*, metafield_id*, value, type, description
- `shopify.delete_draft_order_metafield`: draft_order_id*, metafield_id*
- `shopify.list_location_metafields`: location_id*, namespace, key, type, since_id, fields, created_at_min, created_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.count_location_metafields`: location_id*
- `shopify.get_location_metafield`: location_id*, metafield_id*
- `shopify.create_location_metafield`: location_id*, namespace*, key*, value*, type*, description
- `shopify.update_location_metafield`: location_id*, metafield_id*, value, type, description
- `shopify.delete_location_metafield`: location_id*, metafield_id*
- `shopify.list_page_metafields`: page_id*, namespace, key, type, since_id, fields, created_at_min, created_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.count_page_metafields`: page_id*
- `shopify.get_page_metafield`: page_id*, metafield_id*
- `shopify.create_page_metafield`: page_id*, namespace*, key*, value*, type*, description
- `shopify.update_page_metafield`: page_id*, metafield_id*, value, type, description
- `shopify.delete_page_metafield`: page_id*, metafield_id*
- `shopify.list_blog_metafields`: blog_id*, namespace, key, type, since_id, fields, created_at_min, created_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.count_blog_metafields`: blog_id*
- `shopify.get_blog_metafield`: blog_id*, metafield_id*
- `shopify.create_blog_metafield`: blog_id*, namespace*, key*, value*, type*, description
- `shopify.update_blog_metafield`: blog_id*, metafield_id*, value, type, description
- `shopify.delete_blog_metafield`: blog_id*, metafield_id*
- `shopify.list_article_metafields`: article_id*, namespace, key, type, since_id, fields, created_at_min, created_at_max, updated_at_min, updated_at_max, limit, page_info
- `shopify.count_article_metafields`: article_id*
- `shopify.get_article_metafield`: article_id*, metafield_id*
- `shopify.create_article_metafield`: article_id*, namespace*, key*, value*, type*, description
- `shopify.update_article_metafield`: article_id*, metafield_id*, value, type, description
- `shopify.delete_article_metafield`: article_id*, metafield_id*

### GraphQL capabilities

- `shopify.list_metaobject_definitions`: limit, page_info
- `shopify.get_metaobject_definition`: metaobject_definition_id*
- `shopify.get_metaobject_definition_by_type`: type*
- `shopify.create_metaobject_definition`: type*, field_definitions*, name, description, display_name_key, access, capabilities
- `shopify.update_metaobject_definition`: metaobject_definition_id*, field_definitions, reset_field_order, name, description, display_name_key, access, capabilities
- `shopify.delete_metaobject_definition`: metaobject_definition_id*
- `shopify.list_metaobjects`: type*, sort_key, reverse, limit, page_info
- `shopify.get_metaobject`: metaobject_id*
- `shopify.get_metaobject_by_handle`: type*, handle*
- `shopify.create_metaobject`: type*, handle, fields*, capabilities
- `shopify.update_metaobject`: metaobject_id*, handle, fields, capabilities, redirect_new_handle
- `shopify.delete_metaobject`: metaobject_id*
- `shopify.list_files`: query, sort_key, reverse, limit, page_info
- `shopify.create_files`: files*
- `shopify.update_files`: files*
- `shopify.delete_files`: file_ids*
- `shopify.bulk_create_variants`: product_id*, variants*
- `shopify.bulk_update_variants`: product_id*, variants*, allow_partial_updates
- `shopify.bulk_delete_variants`: product_id*, variant_ids*
- `shopify.reorder_variants`: product_id*, positions*
- `shopify.list_publications`: limit, page_info
- `shopify.publish_resource`: resource_id*, input*
- `shopify.unpublish_resource`: resource_id*, input*
- `shopify.list_shop_locales`: published
- `shopify.list_available_locales`: none
- `shopify.enable_shop_locale`: locale*
- `shopify.update_shop_locale`: locale*, published*
- `shopify.disable_shop_locale`: locale*
- `shopify.list_translatable_resources`: resource_type*, limit, page_info
- `shopify.get_translatable_resource`: resource_id*, locale*
- `shopify.register_translations`: resource_id*, translations*
- `shopify.remove_translations`: resource_id*, translation_keys*, locales*

#### Order editing (GraphQL)

- `shopify.begin_order_edit`: order_id*
- `shopify.add_order_edit_variant`: calculated_order_id*, variant_id*, quantity*, location_id, allow_duplicates
- `shopify.add_order_edit_custom_item`: calculated_order_id*, title*, price*, quantity*, location_id, taxable, requires_shipping
- `shopify.set_order_edit_quantity`: calculated_order_id*, line_item_id*, quantity*, restock
- `shopify.add_order_edit_line_item_discount`: calculated_order_id*, line_item_id*, discount*
- `shopify.update_order_edit_discount`: calculated_order_id*, discount_application_id*, discount*
- `shopify.remove_order_edit_discount`: calculated_order_id*, discount_application_id*
- `shopify.add_order_edit_shipping_line`: calculated_order_id*, shipping_line*
- `shopify.update_order_edit_shipping_line`: calculated_order_id*, shipping_line_id*, shipping_line*
- `shopify.remove_order_edit_shipping_line`: calculated_order_id*, shipping_line_id*
- `shopify.commit_order_edit`: calculated_order_id*, notify_customer, staff_note

#### Discounts (GraphQL)

- `shopify.list_discounts`: query, sort_key, reverse, limit, page_info
- `shopify.get_discount`: discount_id*
- `shopify.count_discounts`: query
- `shopify.get_code_discount_by_code`: code*
- `shopify.create_basic_code_discount`: title*, starts_at*, ends_at, combines_with, context, code*, usage_limit, applies_once_per_customer, minimum_requirement, recurring_cycle_limit, customer_gets*
- `shopify.update_basic_code_discount`: discount_id*, title, starts_at, ends_at, combines_with, context, code, usage_limit, applies_once_per_customer, minimum_requirement, recurring_cycle_limit, customer_gets
- `shopify.create_bxgy_code_discount`: title*, starts_at*, ends_at, combines_with, context, code*, usage_limit, applies_once_per_customer, customer_gets*, customer_buys*, uses_per_order_limit
- `shopify.update_bxgy_code_discount`: discount_id*, title, starts_at, ends_at, combines_with, context, code, usage_limit, applies_once_per_customer, customer_gets, customer_buys, uses_per_order_limit
- `shopify.create_free_shipping_code_discount`: title*, starts_at*, ends_at, combines_with, context, code*, usage_limit, applies_once_per_customer, minimum_requirement, recurring_cycle_limit, destination, maximum_shipping_price, applies_on_one_time_purchase, applies_on_subscription
- `shopify.update_free_shipping_code_discount`: discount_id*, title, starts_at, ends_at, combines_with, context, code, usage_limit, applies_once_per_customer, minimum_requirement, recurring_cycle_limit, destination, maximum_shipping_price, applies_on_one_time_purchase, applies_on_subscription
- `shopify.create_basic_automatic_discount`: title*, starts_at*, ends_at, combines_with, context, minimum_requirement, recurring_cycle_limit, customer_gets*
- `shopify.update_basic_automatic_discount`: discount_id*, title, starts_at, ends_at, combines_with, context, minimum_requirement, recurring_cycle_limit, customer_gets
- `shopify.create_bxgy_automatic_discount`: title*, starts_at*, ends_at, combines_with, context, customer_gets*, customer_buys*, uses_per_order_limit
- `shopify.update_bxgy_automatic_discount`: discount_id*, title, starts_at, ends_at, combines_with, context, customer_gets, customer_buys, uses_per_order_limit
- `shopify.create_free_shipping_automatic_discount`: title*, starts_at*, ends_at, combines_with, context, minimum_requirement, recurring_cycle_limit, destination, maximum_shipping_price, applies_on_one_time_purchase, applies_on_subscription
- `shopify.update_free_shipping_automatic_discount`: discount_id*, title, starts_at, ends_at, combines_with, context, minimum_requirement, recurring_cycle_limit, destination, maximum_shipping_price, applies_on_one_time_purchase, applies_on_subscription
- `shopify.activate_code_discount`: discount_id*
- `shopify.deactivate_code_discount`: discount_id*
- `shopify.delete_code_discount`: discount_id*
- `shopify.activate_automatic_discount`: discount_id*
- `shopify.deactivate_automatic_discount`: discount_id*
- `shopify.delete_automatic_discount`: discount_id*
- `shopify.bulk_activate_code_discounts`: discount_ids*
- `shopify.bulk_deactivate_code_discounts`: discount_ids*
- `shopify.bulk_delete_code_discounts`: discount_ids*
- `shopify.bulk_delete_automatic_discounts`: discount_ids*
- `shopify.add_discount_redeem_codes`: discount_id*, codes*
- `shopify.get_discount_redeem_code_bulk_creation`: bulk_creation_id*
- `shopify.bulk_delete_discount_redeem_codes`: discount_id*, redeem_code_ids*

#### Markets and web presences (GraphQL)

- `shopify.list_markets`: type, query, sort_key, reverse, limit, page_info
- `shopify.get_market`: market_id*
- `shopify.create_market`: name*, handle, status, conditions, currency_settings, price_inclusions, catalogs, web_presences
- `shopify.update_market`: market_id*, name, handle, status, conditions, currency_settings, price_inclusions, catalogs_to_add, catalogs_to_delete, web_presences_to_add, web_presences_to_delete, remove_currency_settings, remove_price_inclusions
- `shopify.delete_market`: market_id*
- `shopify.list_web_presences`: limit, page_info
- `shopify.create_web_presence`: domain_id, default_locale*, alternate_locales, subfolder_suffix
- `shopify.update_web_presence`: web_presence_id*, default_locale, alternate_locales, subfolder_suffix
- `shopify.delete_web_presence`: web_presence_id*
- `shopify.list_market_localizable_resources`: resource_type*, limit, page_info
- `shopify.get_market_localizable_resource`: resource_id*, market_id*
- `shopify.register_market_localizations`: resource_id*, market_localizations*
- `shopify.remove_market_localizations`: resource_id*, market_localization_keys*, market_ids*

#### Customer segments (GraphQL)

- `shopify.list_segments`: query, sort_key, reverse, limit, page_info
- `shopify.get_segment`: segment_id*
- `shopify.count_segments`: none
- `shopify.create_segment`: name*, query*
- `shopify.update_segment`: segment_id*, name, query
- `shopify.delete_segment`: segment_id*
- `shopify.list_segment_members`: segment_id*, sort_key, reverse, limit, page_info
- `shopify.list_segment_filters`: limit, page_info
- `shopify.get_customer_segment_membership`: segment_ids*, customer_id*

#### Returns (GraphQL)

- `shopify.list_returnable_fulfillments`: order_id*, limit, page_info
- `shopify.list_order_returns`: order_id*
- `shopify.get_return`: return_id*
- `shopify.calculate_return`: order_id*, return_line_items, exchange_line_items, return_shipping_fee
- `shopify.create_return`: order_id*, return_line_items*, exchange_line_items, return_shipping_fee, requested_at
- `shopify.request_return`: order_id*, return_line_items*, return_shipping_fee
- `shopify.approve_return_request`: return_id*, notify_customer
- `shopify.decline_return_request`: return_id*, decline_reason*, decline_note, notify_customer
- `shopify.cancel_return`: return_id*
- `shopify.close_return`: return_id*
- `shopify.reopen_return`: return_id*
- `shopify.process_return`: return_id*, return_line_items, exchange_line_items, refund_duties, refund_shipping, financial_transfer, note, notify_customer
- `shopify.create_reverse_delivery`: reverse_fulfillment_order_id*, line_items*, tracking, label, notify_customer
- `shopify.dispose_reverse_fulfillment_order_items`: dispositions*

#### Selling plans (GraphQL)

- `shopify.list_selling_plan_groups`: query, sort_key, reverse, limit, page_info
- `shopify.get_selling_plan_group`: selling_plan_group_id*
- `shopify.create_selling_plan_group`: name*, merchant_code, description, options*, position, selling_plans_to_create*, resources
- `shopify.update_selling_plan_group`: selling_plan_group_id*, name, merchant_code, description, options, position, selling_plans_to_create, selling_plans_to_update, selling_plans_to_delete
- `shopify.delete_selling_plan_group`: selling_plan_group_id*
- `shopify.add_selling_plan_group_products`: selling_plan_group_id*, product_ids*
- `shopify.remove_selling_plan_group_products`: selling_plan_group_id*, product_ids*
- `shopify.add_selling_plan_group_variants`: selling_plan_group_id*, variant_ids*
- `shopify.remove_selling_plan_group_variants`: selling_plan_group_id*, variant_ids*

#### B2B companies (GraphQL)

- `shopify.list_companies`: query, sort_key, reverse, limit, page_info
- `shopify.get_company`: company_id*
- `shopify.count_companies`: none
- `shopify.create_company`: company*, company_contact, company_location
- `shopify.update_company`: company_id*, name, note, external_id, customer_since
- `shopify.delete_company`: company_id*
- `shopify.list_company_locations`: query, sort_key, reverse, limit, page_info
- `shopify.get_company_location`: company_location_id*
- `shopify.create_company_location`: company_id*, name, phone, locale, external_id, note, buyer_experience_configuration, billing_address, shipping_address, billing_same_as_shipping, tax_exempt, tax_registration_id
- `shopify.update_company_location`: company_location_id*, name, phone, locale, external_id, note, buyer_experience_configuration
- `shopify.delete_company_location`: company_location_id*
- `shopify.get_company_contact`: company_contact_id*
- `shopify.create_company_contact`: company_id*, first_name, last_name, email, title, locale, phone
- `shopify.update_company_contact`: company_contact_id*, first_name, last_name, email, title, locale, phone
- `shopify.delete_company_contact`: company_contact_id*
- `shopify.assign_customer_as_company_contact`: company_id*, customer_id*
- `shopify.assign_company_main_contact`: company_id*, company_contact_id*
- `shopify.revoke_company_main_contact`: company_id*
- `shopify.assign_company_contact_roles`: company_contact_id*, roles_to_assign*
- `shopify.revoke_company_contact_roles`: company_contact_id*, role_assignment_ids*

#### Store credit and gift card transactions (GraphQL)

- `shopify.get_store_credit_account`: store_credit_account_id*
- `shopify.list_customer_store_credit_accounts`: customer_id*
- `shopify.credit_store_credit_account`: store_credit_account_id*, amount*, expires_at, notify
- `shopify.debit_store_credit_account`: store_credit_account_id*, amount*
- `shopify.credit_gift_card`: gift_card_id*, amount*, note, processed_at
- `shopify.debit_gift_card`: gift_card_id*, amount*, note, processed_at
- `shopify.send_gift_card_notification_to_customer`: gift_card_id*
- `shopify.send_gift_card_notification_to_recipient`: gift_card_id*

#### Inventory transfers and shipments (GraphQL)

- `shopify.list_inventory_transfers`: query, sort_key, reverse, limit, page_info
- `shopify.get_inventory_transfer`: inventory_transfer_id*
- `shopify.create_inventory_transfer`: origin_location_id, destination_location_id, note, tags, reference_name, line_items*, date_created, idempotency_key*
- `shopify.create_ready_to_ship_inventory_transfer`: origin_location_id, destination_location_id, note, tags, reference_name, line_items*, date_created, idempotency_key*
- `shopify.edit_inventory_transfer`: inventory_transfer_id*, origin_location_id, destination_location_id, note, tags, reference_name, date_created
- `shopify.set_inventory_transfer_items`: inventory_transfer_id*, line_items*, idempotency_key*
- `shopify.remove_inventory_transfer_items`: inventory_transfer_id*, transfer_line_item_ids*
- `shopify.mark_inventory_transfer_ready_to_ship`: inventory_transfer_id*
- `shopify.cancel_inventory_transfer`: inventory_transfer_id*
- `shopify.delete_inventory_transfer`: inventory_transfer_id*
- `shopify.duplicate_inventory_transfer`: inventory_transfer_id*, idempotency_key*
- `shopify.get_inventory_shipment`: inventory_shipment_id*
- `shopify.create_inventory_shipment`: inventory_transfer_id*, line_items*, tracking, date_created, idempotency_key*
- `shopify.create_in_transit_inventory_shipment`: inventory_transfer_id*, line_items*, tracking, date_created, idempotency_key*
- `shopify.add_inventory_shipment_items`: inventory_shipment_id*, line_items*, idempotency_key*
- `shopify.remove_inventory_shipment_items`: inventory_shipment_id*, shipment_line_item_ids*
- `shopify.mark_inventory_shipment_in_transit`: inventory_shipment_id*, date_shipped
- `shopify.set_inventory_shipment_tracking`: inventory_shipment_id*, tracking*
- `shopify.update_inventory_shipment_item_quantities`: inventory_shipment_id*, items*
- `shopify.receive_inventory_shipment`: inventory_shipment_id*, line_items, date_received, bulk_receive_action, idempotency_key*
- `shopify.delete_inventory_shipment`: inventory_shipment_id*

#### Inventory quantities (GraphQL)

- `shopify.get_inventory_item_levels`: inventory_item_id*, names*
- `shopify.adjust_inventory_quantities`: reason*, name*, reference_document_uri, changes*, idempotency_key*
- `shopify.move_inventory_quantities`: reason*, reference_document_uri*, changes*, idempotency_key*
- `shopify.set_inventory_quantities`: reason*, name*, reference_document_uri, quantities*, idempotency_key*

#### Bulk operations (GraphQL)

- `shopify.list_bulk_operations`: query, sort_key, reverse, limit, page_info
- `shopify.get_bulk_operation`: bulk_operation_id*
- `shopify.cancel_bulk_operation`: bulk_operation_id*

#### Order payments (GraphQL)

- `shopify.mark_order_as_paid`: order_id*

## Diff vs. current `capabilities.py`

Initial implementation — no diff. All conventions above are reflected in the
shipped `capabilities.py`.
