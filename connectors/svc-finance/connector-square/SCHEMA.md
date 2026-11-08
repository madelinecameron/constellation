# connector-square — capability schema

Square REST v2 connector. Base URL `https://connect.squareup.com/v2`
(production) or `https://connect.squareupsandbox.com/v2` (sandbox).

| Capability | HTTP | Required scopes | Destructive |
|---|---|---|---|
| `square.list_locations` | `GET /v2/locations` | `MERCHANT_PROFILE_READ` | n |
| `square.list_payments` | `GET /v2/payments` | `PAYMENTS_READ` | n |
| `square.get_payment` | `GET /v2/payments/{payment_id}` | `PAYMENTS_READ` | n |
| `square.refund_payment` | `POST /v2/refunds` | `PAYMENTS_WRITE` | y |
| `square.list_orders` | `POST /v2/orders/search` | `ORDERS_READ` | n |
| `square.get_order` | `GET /v2/orders/{order_id}` | `ORDERS_READ` | n |
| `square.list_customers` | `GET /v2/customers` | `CUSTOMERS_READ` | n |
| `square.create_customer` | `POST /v2/customers` | `CUSTOMERS_WRITE` | y |
| `square.search_catalog_items` | `POST /v2/catalog/search-catalog-items` | `ITEMS_READ` | n |
| `square.list_invoices` | `GET /v2/invoices` | `INVOICES_READ` | n |
| `square.get_location` | `GET /v2/locations/{location_id}` | `MERCHANT_PROFILE_READ` | n |
| `square.create_location` | `POST /v2/locations` | `MERCHANT_PROFILE_WRITE` | y |
| `square.update_location` | `PUT /v2/locations/{location_id}` | `MERCHANT_PROFILE_WRITE` | y |
| `square.list_merchants` | `GET /v2/merchants` | `MERCHANT_PROFILE_READ` | n |
| `square.get_merchant` | `GET /v2/merchants/{merchant_id}` | `MERCHANT_PROFILE_READ` | n |
| `square.get_token_status` | `POST /oauth2/token/status` | none (listed under `MERCHANT_PROFILE_READ`) | n |
| `square.create_payment` | `POST /v2/payments` | `PAYMENTS_WRITE` | y |
| `square.update_payment` | `PUT /v2/payments/{payment_id}` | `PAYMENTS_WRITE` | y |
| `square.cancel_payment` | `POST /v2/payments/{payment_id}/cancel` | `PAYMENTS_WRITE` | y |
| `square.complete_payment` | `POST /v2/payments/{payment_id}/complete` | `PAYMENTS_WRITE` | y |
| `square.cancel_payment_by_idempotency_key` | `POST /v2/payments/cancel` | `PAYMENTS_WRITE` | y |
| `square.list_refunds` | `GET /v2/refunds` | `PAYMENTS_READ` | n |
| `square.get_refund` | `GET /v2/refunds/{refund_id}` | `PAYMENTS_READ` | n |
| `square.list_cards` | `GET /v2/cards` | `PAYMENTS_READ` | n |
| `square.get_card` | `GET /v2/cards/{card_id}` | `PAYMENTS_READ` | n |
| `square.create_card` | `POST /v2/cards` | `PAYMENTS_WRITE` | y |
| `square.disable_card` | `POST /v2/cards/{card_id}/disable` | `PAYMENTS_WRITE` | y |
| `square.list_payouts` | `GET /v2/payouts` | `PAYOUTS_READ` | n |
| `square.get_payout` | `GET /v2/payouts/{payout_id}` | `PAYOUTS_READ` | n |
| `square.list_payout_entries` | `GET /v2/payouts/{payout_id}/payout-entries` | `PAYOUTS_READ` | n |
| `square.list_bank_accounts` | `GET /v2/bank-accounts` | `BANK_ACCOUNTS_READ` | n |
| `square.get_bank_account` | `GET /v2/bank-accounts/{bank_account_id}` | `BANK_ACCOUNTS_READ` | n |
| `square.get_bank_account_by_v1_id` | `GET /v2/bank-accounts/by-v1-id/{v1_bank_account_id}` | `BANK_ACCOUNTS_READ` | n |
| `square.list_disputes` | `GET /v2/disputes` | `DISPUTES_READ` | n |
| `square.get_dispute` | `GET /v2/disputes/{dispute_id}` | `DISPUTES_READ` | n |
| `square.list_dispute_evidence` | `GET /v2/disputes/{dispute_id}/evidence` | `DISPUTES_READ` | n |
| `square.get_dispute_evidence` | `GET /v2/disputes/{dispute_id}/evidence/{evidence_id}` | `DISPUTES_READ` | n |
| `square.accept_dispute` | `POST /v2/disputes/{dispute_id}/accept` | `DISPUTES_WRITE` | y |
| `square.create_dispute_evidence_text` | `POST /v2/disputes/{dispute_id}/evidence-text` | `DISPUTES_WRITE` | y |
| `square.delete_dispute_evidence` | `DELETE /v2/disputes/{dispute_id}/evidence/{evidence_id}` | `DISPUTES_WRITE` | y |
| `square.submit_dispute_evidence` | `POST /v2/disputes/{dispute_id}/submit-evidence` | `DISPUTES_WRITE` | y |
| `square.list_cash_drawer_shifts` | `GET /v2/cash-drawers/shifts` | `CASH_DRAWER_READ` | n |
| `square.get_cash_drawer_shift` | `GET /v2/cash-drawers/shifts/{shift_id}` | `CASH_DRAWER_READ` | n |
| `square.list_cash_drawer_shift_events` | `GET /v2/cash-drawers/shifts/{shift_id}/events` | `CASH_DRAWER_READ` | n |
| `square.create_order` | `POST /v2/orders` | `ORDERS_WRITE` | y |
| `square.batch_get_orders` | `POST /v2/orders/batch-retrieve` | `ORDERS_READ` | n |
| `square.calculate_order` | `POST /v2/orders/calculate` | none (listed under `ORDERS_READ`) | n |
| `square.clone_order` | `POST /v2/orders/clone` | `ORDERS_WRITE` | y |
| `square.update_order` | `PUT /v2/orders/{order_id}` | `ORDERS_WRITE` | y |
| `square.pay_order` | `POST /v2/orders/{order_id}/pay` | `ORDERS_WRITE`, `PAYMENTS_WRITE` | y |
| `square.list_payment_links` | `GET /v2/online-checkout/payment-links` | `ORDERS_READ` | n |
| `square.get_payment_link` | `GET /v2/online-checkout/payment-links/{payment_link_id}` | `ORDERS_READ` | n |
| `square.create_payment_link` | `POST /v2/online-checkout/payment-links` | `ORDERS_WRITE`, `ORDERS_READ`, `PAYMENTS_WRITE` | y |
| `square.update_payment_link` | `PUT /v2/online-checkout/payment-links/{payment_link_id}` | `ORDERS_WRITE`, `ORDERS_READ`, `PAYMENTS_WRITE` | y |
| `square.delete_payment_link` | `DELETE /v2/online-checkout/payment-links/{payment_link_id}` | `ORDERS_WRITE`, `ORDERS_READ` | y |
| `square.get_location_checkout_settings` | `GET /v2/online-checkout/location-settings/{location_id}` | `MERCHANT_PROFILE_READ` | n |
| `square.update_location_checkout_settings` | `PUT /v2/online-checkout/location-settings/{location_id}` | `MERCHANT_PROFILE_WRITE`, `MERCHANT_PROFILE_READ` | y |
| `square.get_merchant_checkout_settings` | `GET /v2/online-checkout/merchant-settings` | `MERCHANT_PROFILE_READ`, `PAYMENT_METHODS_READ` | n |
| `square.update_merchant_checkout_settings` | `PUT /v2/online-checkout/merchant-settings` | `MERCHANT_PROFILE_WRITE`, `MERCHANT_PROFILE_READ`, `PAYMENT_METHODS_READ` | y |
| `square.get_invoice` | `GET /v2/invoices/{invoice_id}` | `INVOICES_READ` | n |
| `square.search_invoices` | `POST /v2/invoices/search` | `INVOICES_READ` | n |
| `square.create_invoice` | `POST /v2/invoices` | `INVOICES_WRITE`, `ORDERS_WRITE` | y |
| `square.update_invoice` | `PUT /v2/invoices/{invoice_id}` | `INVOICES_WRITE`, `ORDERS_WRITE` | y |
| `square.delete_invoice` | `DELETE /v2/invoices/{invoice_id}` | `INVOICES_WRITE`, `ORDERS_WRITE` | y |
| `square.cancel_invoice` | `POST /v2/invoices/{invoice_id}/cancel` | `INVOICES_WRITE`, `ORDERS_WRITE` | y |
| `square.publish_invoice` | `POST /v2/invoices/{invoice_id}/publish` | `INVOICES_WRITE`, `ORDERS_WRITE` | y |
| `square.delete_invoice_attachment` | `DELETE /v2/invoices/{invoice_id}/attachments/{attachment_id}` | `INVOICES_WRITE` | y |
| `square.list_subscriptions` | `POST /v2/subscriptions/search` | `SUBSCRIPTIONS_READ` | n |
| `square.get_subscription` | `GET /v2/subscriptions/{subscription_id}` | `SUBSCRIPTIONS_READ` | n |
| `square.list_subscription_events` | `GET /v2/subscriptions/{subscription_id}/events` | `SUBSCRIPTIONS_READ` | n |
| `square.create_subscription` | `POST /v2/subscriptions` | `SUBSCRIPTIONS_WRITE`, `CUSTOMERS_READ`, `PAYMENTS_WRITE`, `ITEMS_READ`, `ORDERS_WRITE`, `INVOICES_WRITE` | y |
| `square.update_subscription` | `PUT /v2/subscriptions/{subscription_id}` | `SUBSCRIPTIONS_WRITE`, `CUSTOMERS_READ`, `PAYMENTS_WRITE`, `ITEMS_READ`, `ORDERS_WRITE`, `INVOICES_WRITE` | y |
| `square.cancel_subscription` | `POST /v2/subscriptions/{subscription_id}/cancel` | `SUBSCRIPTIONS_WRITE` | y |
| `square.pause_subscription` | `POST /v2/subscriptions/{subscription_id}/pause` | `SUBSCRIPTIONS_WRITE`, `CUSTOMERS_READ`, `PAYMENTS_WRITE`, `ITEMS_READ`, `ORDERS_WRITE`, `INVOICES_WRITE` | y |
| `square.resume_subscription` | `POST /v2/subscriptions/{subscription_id}/resume` | `SUBSCRIPTIONS_WRITE`, `CUSTOMERS_READ`, `PAYMENTS_WRITE`, `ITEMS_READ`, `ORDERS_WRITE`, `INVOICES_WRITE` | y |
| `square.swap_subscription_plan` | `POST /v2/subscriptions/{subscription_id}/swap-plan` | `SUBSCRIPTIONS_WRITE`, `CUSTOMERS_READ`, `PAYMENTS_WRITE`, `ITEMS_READ`, `ORDERS_WRITE`, `INVOICES_WRITE` | y |
| `square.change_subscription_billing_anchor` | `POST /v2/subscriptions/{subscription_id}/billing-anchor` | `SUBSCRIPTIONS_WRITE`, `SUBSCRIPTIONS_READ`, `ITEMS_READ` | y |
| `square.delete_subscription_action` | `DELETE /v2/subscriptions/{subscription_id}/actions/{action_id}` | `SUBSCRIPTIONS_WRITE` | y |
| `square.bulk_swap_subscription_plan` | `POST /v2/subscriptions/bulk-swap-plan` | `SUBSCRIPTIONS_WRITE`, `SUBSCRIPTIONS_READ`, `ITEMS_READ` | y |
| `square.get_customer` | `GET /v2/customers/{customer_id}` | `CUSTOMERS_READ` | n |
| `square.search_customers` | `POST /v2/customers/search` | `CUSTOMERS_READ` | n |
| `square.update_customer` | `PUT /v2/customers/{customer_id}` | `CUSTOMERS_WRITE` | y |
| `square.delete_customer` | `DELETE /v2/customers/{customer_id}` | `CUSTOMERS_WRITE` | y |
| `square.bulk_create_customers` | `POST /v2/customers/bulk-create` | `CUSTOMERS_WRITE` | y |
| `square.bulk_update_customers` | `POST /v2/customers/bulk-update` | `CUSTOMERS_WRITE` | y |
| `square.bulk_delete_customers` | `POST /v2/customers/bulk-delete` | `CUSTOMERS_WRITE` | y |
| `square.bulk_get_customers` | `POST /v2/customers/bulk-retrieve` | `CUSTOMERS_READ` | n |
| `square.list_customer_groups` | `GET /v2/customers/groups` | `CUSTOMERS_READ` | n |
| `square.get_customer_group` | `GET /v2/customers/groups/{group_id}` | `CUSTOMERS_READ` | n |
| `square.create_customer_group` | `POST /v2/customers/groups` | `CUSTOMERS_WRITE` | y |
| `square.update_customer_group` | `PUT /v2/customers/groups/{group_id}` | `CUSTOMERS_WRITE` | y |
| `square.delete_customer_group` | `DELETE /v2/customers/groups/{group_id}` | `CUSTOMERS_WRITE` | y |
| `square.add_customer_to_group` | `PUT /v2/customers/{customer_id}/groups/{group_id}` | `CUSTOMERS_WRITE` | y |
| `square.remove_customer_from_group` | `DELETE /v2/customers/{customer_id}/groups/{group_id}` | `CUSTOMERS_WRITE` | y |
| `square.list_customer_segments` | `GET /v2/customers/segments` | `CUSTOMERS_READ` | n |
| `square.get_customer_segment` | `GET /v2/customers/segments/{segment_id}` | `CUSTOMERS_READ` | n |
| `square.list_catalog` | `GET /v2/catalog/list` | `ITEMS_READ` | n |
| `square.get_catalog_object` | `GET /v2/catalog/object/{object_id}` | `ITEMS_READ` | n |
| `square.batch_get_catalog_objects` | `POST /v2/catalog/batch-retrieve` | `ITEMS_READ` | n |
| `square.search_catalog_objects` | `POST /v2/catalog/search` | `ITEMS_READ` | n |
| `square.get_catalog_info` | `GET /v2/catalog/info` | `ITEMS_READ` | n |
| `square.upsert_catalog_object` | `POST /v2/catalog/object` | `ITEMS_WRITE` | y |
| `square.batch_upsert_catalog_objects` | `POST /v2/catalog/batch-upsert` | `ITEMS_WRITE` | y |
| `square.delete_catalog_object` | `DELETE /v2/catalog/object/{object_id}` | `ITEMS_WRITE` | y |
| `square.batch_delete_catalog_objects` | `POST /v2/catalog/batch-delete` | `ITEMS_WRITE` | y |
| `square.update_item_taxes` | `POST /v2/catalog/update-item-taxes` | `ITEMS_WRITE` | y |
| `square.update_item_modifier_lists` | `POST /v2/catalog/update-item-modifier-lists` | `ITEMS_WRITE` | y |
| `square.batch_retrieve_inventory_counts` | `POST /v2/inventory/counts/batch-retrieve` | `INVENTORY_READ` | n |
| `square.get_inventory_count` | `GET /v2/inventory/{catalog_object_id}` | `INVENTORY_READ` | n |
| `square.batch_retrieve_inventory_changes` | `POST /v2/inventory/changes/batch-retrieve` | `INVENTORY_READ` | n |
| `square.batch_change_inventory` | `POST /v2/inventory/changes/batch-create` | `INVENTORY_WRITE` | y |
| `square.get_inventory_adjustment` | `GET /v2/inventory/adjustments/{adjustment_id}` | `INVENTORY_READ` | n |
| `square.get_inventory_physical_count` | `GET /v2/inventory/physical-counts/{physical_count_id}` | `INVENTORY_READ` | n |
Square scopes are uppercase resource-permission strings. Every capability is
listed under the scope option of each scope it requires. Capabilities Square
gates on no permission (events, Terminal dismiss, Apple Pay domains, order calculation) are
listed under the closest existing option. Seller-level bookings need both
`APPOINTMENTS_READ` and `APPOINTMENTS_ALL_READ` (or the `_WRITE` pair).
## Credentials

| Field | Required | Notes |
|---|---|---|
| `access_token` | yes | OAuth bearer token or personal access token |
| `environment` | no | `production` (default) or `sandbox` |
| `api_version` | no | Defaults to `2024-10-17`. Sent as `Square-Version` header. |

## Mutation conventions

- **Idempotency.** Every mutation accepts an `idempotency_key` (string, max 45
  chars). When omitted, the adapter generates a UUID4. Documented so callers
  can opt into deterministic keys for safe retries.
- **`amount_money`.** Shape: `{"amount": <positive int cents>, "currency":
  "<ISO 4217>"}`. The adapter validates both fields before sending.

## Permissioning hinges

- `location_id` — a Square account may have many locations; a single OAuth
  token can span all of them. Bind agent grants to specific locations.
- `customer_id` — surfaced by `list_customers` / `create_customer`.
- `order_id` — surfaced by `list_orders` / `get_order`.

## Risk callouts

- Money movers: `square.refund_payment`, `square.create_payment`,
  `square.complete_payment` (captures a delayed-capture payment),
  `square.update_payment` (can change amount or tip before capture),
  `square.pay_order`, `square.accept_dispute`, `square.publish_invoice`
  (can charge a card on file), `square.create_subscription` (recurring
  charges), `square.create_terminal_checkout`, `square.create_terminal_refund`
  and `square.create_gift_card_activity` (loads and redeems gift card
  balances). Deny by default in low-trust grants (see
  `docs/agent-permissioning/square.md`).
- `square.create_device_code` returns a pairing code that signs a Square
  Terminal into the seller account. The code is the purpose of the call, so it
  is returned as is; it expires after five minutes.
- `square.upsert_snippet` injects markup into every page of a Square Online
  site.
- `square.submit_dispute_evidence` and `square.delete_catalog_object` cannot
  be undone.
