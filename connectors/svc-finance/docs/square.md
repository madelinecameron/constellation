# Square Connector Spec

**Provider ID:** `square`
**Category:** `CategoryFinance`
**Auth flow:** `FlowGenericOAuth2`

## Summary

Manage Square locations, merchants, payments, refunds, cards on file,
payouts, bank accounts, disputes, cash drawers, orders, payment links,
invoices, subscriptions, customers, catalog, inventory, transfer orders,
vendors, Terminal requests, devices, gift cards, loyalty, bookings, team
members, labor, custom attributes, events, Square Online sites and snippets,
and sales channels. Reads are on by default; every write is marked
destructive and sits behind a non-default write scope. A single OAuth token can span every location on a merchant
account; policy is expected to bind agent grants to specific `location_id`s.

## Provider config

```go
"square": {
    ID:              "square",
    DisplayName:     "Square",
    Description:     "Manage Square payments, orders, customers, catalog, and invoices",
    Category:        CategoryFinance,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://connect.squareup.com/oauth2/authorize",
    TokenURL:        "https://connect.squareup.com/oauth2/token",
    ClientIDEnv:     "SQUARE_CLIENT_ID",
    ClientSecretEnv: "SQUARE_CLIENT_SECRET",
},
```

## Auth setup

Operator:

1. Register an app at https://developer.squareup.com/apps.
2. Set redirect URI to `{host}/v1/integrations/square/connect/callback`.
3. Enable the OAuth permissions the connector exposes (see scopes below).
4. Capture client_id/secret into `SQUARE_CLIENT_ID` / `SQUARE_CLIENT_SECRET`.

User: complete OAuth flow.

## Capabilities

294 capabilities. Every one accepts `environment` (`production` /
`sandbox`) and `api_version` (defaults `2024-10-17`). Capabilities that existed
before scopes were tracked per capability declare `required_scopes: []` and are
listed under the scope option shown here.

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
| `square.create_terminal_checkout` | `POST /v2/terminals/checkouts` | `PAYMENTS_WRITE` | y |
| `square.search_terminal_checkouts` | `POST /v2/terminals/checkouts/search` | `PAYMENTS_READ` | n |
| `square.get_terminal_checkout` | `GET /v2/terminals/checkouts/{checkout_id}` | `PAYMENTS_READ` | n |
| `square.cancel_terminal_checkout` | `POST /v2/terminals/checkouts/{checkout_id}/cancel` | `PAYMENTS_WRITE` | y |
| `square.dismiss_terminal_checkout` | `POST /v2/terminals/checkouts/{checkout_id}/dismiss` | none (listed under `PAYMENTS_WRITE`) | y |
| `square.create_terminal_refund` | `POST /v2/terminals/refunds` | `PAYMENTS_WRITE` | y |
| `square.search_terminal_refunds` | `POST /v2/terminals/refunds/search` | `PAYMENTS_READ` | n |
| `square.get_terminal_refund` | `GET /v2/terminals/refunds/{terminal_refund_id}` | `PAYMENTS_READ` | n |
| `square.cancel_terminal_refund` | `POST /v2/terminals/refunds/{terminal_refund_id}/cancel` | `PAYMENTS_WRITE` | y |
| `square.dismiss_terminal_refund` | `POST /v2/terminals/refunds/{terminal_refund_id}/dismiss` | none (listed under `PAYMENTS_WRITE`) | y |
| `square.create_terminal_action` | `POST /v2/terminals/actions` | `PAYMENTS_WRITE` | y |
| `square.search_terminal_actions` | `POST /v2/terminals/actions/search` | `PAYMENTS_READ` | n |
| `square.get_terminal_action` | `GET /v2/terminals/actions/{action_id}` | `PAYMENTS_READ` | n |
| `square.cancel_terminal_action` | `POST /v2/terminals/actions/{action_id}/cancel` | `PAYMENTS_WRITE` | y |
| `square.dismiss_terminal_action` | `POST /v2/terminals/actions/{action_id}/dismiss` | none (listed under `PAYMENTS_WRITE`) | y |
| `square.list_devices` | `GET /v2/devices` | `DEVICES_READ` | n |
| `square.get_device` | `GET /v2/devices/{device_id}` | `DEVICES_READ` | n |
| `square.list_device_codes` | `GET /v2/devices/codes` | `DEVICE_CREDENTIAL_MANAGEMENT` | n |
| `square.get_device_code` | `GET /v2/devices/codes/{id}` | `DEVICE_CREDENTIAL_MANAGEMENT` | n |
| `square.create_device_code` | `POST /v2/devices/codes` | `DEVICE_CREDENTIAL_MANAGEMENT` | y |
| `square.list_gift_cards` | `GET /v2/gift-cards` | `GIFTCARDS_READ` | n |
| `square.get_gift_card` | `GET /v2/gift-cards/{id}` | `GIFTCARDS_READ` | n |
| `square.get_gift_card_from_gan` | `POST /v2/gift-cards/from-gan` | `GIFTCARDS_READ` | n |
| `square.get_gift_card_from_nonce` | `POST /v2/gift-cards/from-nonce` | `GIFTCARDS_READ` | n |
| `square.create_gift_card` | `POST /v2/gift-cards` | `GIFTCARDS_WRITE` | y |
| `square.link_customer_to_gift_card` | `POST /v2/gift-cards/{gift_card_id}/link-customer` | `GIFTCARDS_WRITE` | y |
| `square.unlink_customer_from_gift_card` | `POST /v2/gift-cards/{gift_card_id}/unlink-customer` | `GIFTCARDS_WRITE` | y |
| `square.list_gift_card_activities` | `GET /v2/gift-cards/activities` | `GIFTCARDS_READ` | n |
| `square.create_gift_card_activity` | `POST /v2/gift-cards/activities` | `GIFTCARDS_WRITE` | y |
| `square.create_loyalty_account` | `POST /v2/loyalty/accounts` | `LOYALTY_WRITE` | y |
| `square.search_loyalty_accounts` | `POST /v2/loyalty/accounts/search` | `LOYALTY_READ` | n |
| `square.get_loyalty_account` | `GET /v2/loyalty/accounts/{account_id}` | `LOYALTY_READ` | n |
| `square.accumulate_loyalty_points` | `POST /v2/loyalty/accounts/{account_id}/accumulate` | `LOYALTY_WRITE` | y |
| `square.adjust_loyalty_points` | `POST /v2/loyalty/accounts/{account_id}/adjust` | `LOYALTY_WRITE` | y |
| `square.search_loyalty_events` | `POST /v2/loyalty/events/search` | `LOYALTY_READ` | n |
| `square.get_loyalty_program` | `GET /v2/loyalty/programs/{program_id}` | `LOYALTY_READ` | n |
| `square.calculate_loyalty_points` | `POST /v2/loyalty/programs/{program_id}/calculate` | `LOYALTY_READ` | n |
| `square.list_loyalty_promotions` | `GET /v2/loyalty/programs/{program_id}/promotions` | `LOYALTY_READ` | n |
| `square.get_loyalty_promotion` | `GET /v2/loyalty/programs/{program_id}/promotions/{promotion_id}` | `LOYALTY_READ` | n |
| `square.create_loyalty_promotion` | `POST /v2/loyalty/programs/{program_id}/promotions` | `LOYALTY_WRITE` | y |
| `square.cancel_loyalty_promotion` | `POST /v2/loyalty/programs/{program_id}/promotions/{promotion_id}/cancel` | `LOYALTY_WRITE` | y |
| `square.create_loyalty_reward` | `POST /v2/loyalty/rewards` | `LOYALTY_WRITE` | y |
| `square.search_loyalty_rewards` | `POST /v2/loyalty/rewards/search` | `LOYALTY_READ` | n |
| `square.get_loyalty_reward` | `GET /v2/loyalty/rewards/{reward_id}` | `LOYALTY_READ` | n |
| `square.delete_loyalty_reward` | `DELETE /v2/loyalty/rewards/{reward_id}` | `LOYALTY_WRITE` | y |
| `square.redeem_loyalty_reward` | `POST /v2/loyalty/rewards/{reward_id}/redeem` | `LOYALTY_WRITE` | y |
| `square.search_team_members` | `POST /v2/team-members/search` | `EMPLOYEES_READ` | n |
| `square.get_team_member` | `GET /v2/team-members/{team_member_id}` | `EMPLOYEES_READ` | n |
| `square.create_team_member` | `POST /v2/team-members` | `EMPLOYEES_WRITE` | y |
| `square.update_team_member` | `PUT /v2/team-members/{team_member_id}` | `EMPLOYEES_WRITE` | y |
| `square.bulk_create_team_members` | `POST /v2/team-members/bulk-create` | `EMPLOYEES_WRITE` | y |
| `square.bulk_update_team_members` | `POST /v2/team-members/bulk-update` | `EMPLOYEES_WRITE` | y |
| `square.list_jobs` | `GET /v2/team-members/jobs` | `EMPLOYEES_READ` | n |
| `square.get_job` | `GET /v2/team-members/jobs/{job_id}` | `EMPLOYEES_READ` | n |
| `square.create_job` | `POST /v2/team-members/jobs` | `EMPLOYEES_WRITE` | y |
| `square.update_job` | `PUT /v2/team-members/jobs/{job_id}` | `EMPLOYEES_WRITE` | y |
| `square.get_wage_setting` | `GET /v2/team-members/{team_member_id}/wage-setting` | `EMPLOYEES_READ` | n |
| `square.update_wage_setting` | `PUT /v2/team-members/{team_member_id}/wage-setting` | `EMPLOYEES_WRITE` | y |
| `square.list_break_types` | `GET /v2/labor/break-types` | `TIMECARDS_SETTINGS_READ` | n |
| `square.get_break_type` | `GET /v2/labor/break-types/{id}` | `TIMECARDS_SETTINGS_READ` | n |
| `square.create_break_type` | `POST /v2/labor/break-types` | `TIMECARDS_SETTINGS_WRITE` | y |
| `square.update_break_type` | `PUT /v2/labor/break-types/{id}` | `TIMECARDS_SETTINGS_WRITE`, `TIMECARDS_SETTINGS_READ` | y |
| `square.delete_break_type` | `DELETE /v2/labor/break-types/{id}` | `TIMECARDS_SETTINGS_WRITE` | y |
| `square.list_team_member_wages` | `GET /v2/labor/team-member-wages` | `EMPLOYEES_READ` | n |
| `square.get_team_member_wage` | `GET /v2/labor/team-member-wages/{id}` | `EMPLOYEES_READ` | n |
| `square.list_workweek_configs` | `GET /v2/labor/workweek-configs` | `TIMECARDS_SETTINGS_READ` | n |
| `square.update_workweek_config` | `PUT /v2/labor/workweek-configs/{id}` | `TIMECARDS_SETTINGS_WRITE`, `TIMECARDS_SETTINGS_READ` | y |
| `square.search_timecards` | `POST /v2/labor/timecards/search` | `TIMECARDS_READ` | n |
| `square.get_timecard` | `GET /v2/labor/timecards/{id}` | `TIMECARDS_READ` | n |
| `square.create_timecard` | `POST /v2/labor/timecards` | `TIMECARDS_WRITE` | y |
| `square.update_timecard` | `PUT /v2/labor/timecards/{id}` | `TIMECARDS_WRITE`, `TIMECARDS_READ` | y |
| `square.delete_timecard` | `DELETE /v2/labor/timecards/{id}` | `TIMECARDS_WRITE` | y |
| `square.search_scheduled_shifts` | `POST /v2/labor/scheduled-shifts/search` | `TIMECARDS_READ` | n |
| `square.get_scheduled_shift` | `GET /v2/labor/scheduled-shifts/{id}` | `TIMECARDS_READ` | n |
| `square.create_scheduled_shift` | `POST /v2/labor/scheduled-shifts` | `TIMECARDS_WRITE` | y |
| `square.update_scheduled_shift` | `PUT /v2/labor/scheduled-shifts/{id}` | `TIMECARDS_WRITE` | y |
| `square.publish_scheduled_shift` | `POST /v2/labor/scheduled-shifts/{id}/publish` | `TIMECARDS_WRITE` | y |
| `square.bulk_publish_scheduled_shifts` | `POST /v2/labor/scheduled-shifts/bulk-publish` | `TIMECARDS_WRITE` | y |
| `square.list_bookings` | `GET /v2/bookings` | `APPOINTMENTS_READ`, `APPOINTMENTS_ALL_READ` | n |
| `square.get_booking` | `GET /v2/bookings/{booking_id}` | `APPOINTMENTS_READ`, `APPOINTMENTS_ALL_READ` | n |
| `square.bulk_get_bookings` | `POST /v2/bookings/bulk-retrieve` | `APPOINTMENTS_READ`, `APPOINTMENTS_ALL_READ` | n |
| `square.search_booking_availability` | `POST /v2/bookings/availability/search` | `APPOINTMENTS_READ`, `APPOINTMENTS_ALL_READ` | n |
| `square.create_booking` | `POST /v2/bookings` | `APPOINTMENTS_WRITE`, `APPOINTMENTS_ALL_WRITE` | y |
| `square.update_booking` | `PUT /v2/bookings/{booking_id}` | `APPOINTMENTS_WRITE`, `APPOINTMENTS_ALL_WRITE` | y |
| `square.cancel_booking` | `POST /v2/bookings/{booking_id}/cancel` | `APPOINTMENTS_WRITE`, `APPOINTMENTS_ALL_WRITE` | y |
| `square.get_business_booking_profile` | `GET /v2/bookings/business-booking-profile` | `APPOINTMENTS_BUSINESS_SETTINGS_READ` | n |
| `square.list_location_booking_profiles` | `GET /v2/bookings/location-booking-profiles` | `APPOINTMENTS_BUSINESS_SETTINGS_READ` | n |
| `square.get_location_booking_profile` | `GET /v2/bookings/location-booking-profiles/{location_id}` | `APPOINTMENTS_BUSINESS_SETTINGS_READ` | n |
| `square.list_team_member_booking_profiles` | `GET /v2/bookings/team-member-booking-profiles` | `APPOINTMENTS_BUSINESS_SETTINGS_READ` | n |
| `square.bulk_get_team_member_booking_profiles` | `POST /v2/bookings/team-member-booking-profiles/bulk-retrieve` | `APPOINTMENTS_BUSINESS_SETTINGS_READ` | n |
| `square.get_team_member_booking_profile` | `GET /v2/bookings/team-member-booking-profiles/{team_member_id}` | `APPOINTMENTS_BUSINESS_SETTINGS_READ` | n |
| `square.search_vendors` | `POST /v2/vendors/search` | `VENDOR_READ` | n |
| `square.get_vendor` | `GET /v2/vendors/{vendor_id}` | `VENDOR_READ` | n |
| `square.bulk_get_vendors` | `POST /v2/vendors/bulk-retrieve` | `VENDOR_READ` | n |
| `square.create_vendor` | `POST /v2/vendors/create` | `VENDOR_WRITE` | y |
| `square.update_vendor` | `PUT /v2/vendors/{vendor_id}` | `VENDOR_WRITE` | y |
| `square.bulk_create_vendors` | `POST /v2/vendors/bulk-create` | `VENDOR_WRITE` | y |
| `square.bulk_update_vendors` | `PUT /v2/vendors/bulk-update` | `VENDOR_WRITE` | y |
| `square.search_transfer_orders` | `POST /v2/transfer-orders/search` | `INVENTORY_READ` | n |
| `square.get_transfer_order` | `GET /v2/transfer-orders/{transfer_order_id}` | `INVENTORY_READ` | n |
| `square.create_transfer_order` | `POST /v2/transfer-orders` | `INVENTORY_WRITE`, `INVENTORY_READ` | y |
| `square.update_transfer_order` | `PUT /v2/transfer-orders/{transfer_order_id}` | `INVENTORY_WRITE`, `INVENTORY_READ` | y |
| `square.delete_transfer_order` | `DELETE /v2/transfer-orders/{transfer_order_id}` | `INVENTORY_WRITE` | y |
| `square.start_transfer_order` | `POST /v2/transfer-orders/{transfer_order_id}/start` | `INVENTORY_WRITE`, `INVENTORY_READ` | y |
| `square.receive_transfer_order` | `POST /v2/transfer-orders/{transfer_order_id}/receive` | `INVENTORY_WRITE`, `INVENTORY_READ` | y |
| `square.cancel_transfer_order` | `POST /v2/transfer-orders/{transfer_order_id}/cancel` | `INVENTORY_WRITE`, `INVENTORY_READ` | y |
| `square.list_inventory_adjustment_reasons` | `GET /v2/inventory/adjustment-reasons` | `INVENTORY_READ` | n |
| `square.get_inventory_adjustment_reason` | `POST /v2/inventory/adjustment-reasons/retrieve` | `INVENTORY_READ` | n |
| `square.create_inventory_adjustment_reason` | `POST /v2/inventory/adjustment-reasons/create` | `INVENTORY_WRITE` | y |
| `square.update_inventory_adjustment_reason` | `PUT /v2/inventory/adjustment-reasons/update` | `INVENTORY_WRITE` | y |
| `square.delete_inventory_adjustment_reason` | `POST /v2/inventory/adjustment-reasons/delete` | `INVENTORY_WRITE` | y |
| `square.restore_inventory_adjustment_reason` | `POST /v2/inventory/adjustment-reasons/restore` | `INVENTORY_WRITE` | y |
| `square.update_inventory_adjustment` | `PUT /v2/inventory/adjustments/update` | `INVENTORY_WRITE` | y |
| `square.search_events` | `POST /v2/events` | none (listed under `MERCHANT_PROFILE_READ`) | n |
| `square.list_event_types` | `GET /v2/events/types` | none (listed under `MERCHANT_PROFILE_READ`) | n |
| `square.enable_events` | `PUT /v2/events/enable` | none (listed under `MERCHANT_PROFILE_WRITE`) | y |
| `square.disable_events` | `PUT /v2/events/disable` | none (listed under `MERCHANT_PROFILE_WRITE`) | y |
| `square.list_sites` | `GET /v2/sites` | `ONLINE_STORE_SITE_READ` | n |
| `square.get_snippet` | `GET /v2/sites/{site_id}/snippet` | `ONLINE_STORE_SNIPPETS_READ` | n |
| `square.upsert_snippet` | `POST /v2/sites/{site_id}/snippet` | `ONLINE_STORE_SNIPPETS_WRITE` | y |
| `square.delete_snippet` | `DELETE /v2/sites/{site_id}/snippet` | `ONLINE_STORE_SNIPPETS_WRITE` | y |
| `square.list_channels` | `GET /v2/channels` | `CHANNELS_READ` | n |
| `square.get_channel` | `GET /v2/channels/{channel_id}` | `CHANNELS_READ` | n |
| `square.bulk_get_channels` | `POST /v2/channels/bulk-retrieve` | `CHANNELS_READ` | n |
| `square.create_bank_account` | `POST /v2/bank-accounts` | `BANK_ACCOUNTS_WRITE` | y |
| `square.disable_bank_account` | `POST /v2/bank-accounts/{bank_account_id}/disable` | `BANK_ACCOUNTS_WRITE` | y |
| `square.register_apple_pay_domain` | `POST /v2/apple-pay/domains` | none (listed under `PAYMENTS_WRITE`) | y |
| `square.list_location_custom_attribute_definitions` | `GET /v2/locations/custom-attribute-definitions` | `MERCHANT_PROFILE_READ` | n |
| `square.get_location_custom_attribute_definition` | `GET /v2/locations/custom-attribute-definitions/{key}` | `MERCHANT_PROFILE_READ` | n |
| `square.create_location_custom_attribute_definition` | `POST /v2/locations/custom-attribute-definitions` | `MERCHANT_PROFILE_WRITE` | y |
| `square.update_location_custom_attribute_definition` | `PUT /v2/locations/custom-attribute-definitions/{key}` | `MERCHANT_PROFILE_WRITE` | y |
| `square.delete_location_custom_attribute_definition` | `DELETE /v2/locations/custom-attribute-definitions/{key}` | `MERCHANT_PROFILE_WRITE` | y |
| `square.list_location_custom_attributes` | `GET /v2/locations/{location_id}/custom-attributes` | `MERCHANT_PROFILE_READ` | n |
| `square.get_location_custom_attribute` | `GET /v2/locations/{location_id}/custom-attributes/{key}` | `MERCHANT_PROFILE_READ` | n |
| `square.upsert_location_custom_attribute` | `POST /v2/locations/{location_id}/custom-attributes/{key}` | `MERCHANT_PROFILE_WRITE` | y |
| `square.delete_location_custom_attribute` | `DELETE /v2/locations/{location_id}/custom-attributes/{key}` | `MERCHANT_PROFILE_WRITE` | y |
| `square.bulk_upsert_location_custom_attributes` | `POST /v2/locations/custom-attributes/bulk-upsert` | `MERCHANT_PROFILE_WRITE` | y |
| `square.bulk_delete_location_custom_attributes` | `POST /v2/locations/custom-attributes/bulk-delete` | `MERCHANT_PROFILE_WRITE` | y |
| `square.list_merchant_custom_attribute_definitions` | `GET /v2/merchants/custom-attribute-definitions` | `MERCHANT_PROFILE_READ` | n |
| `square.get_merchant_custom_attribute_definition` | `GET /v2/merchants/custom-attribute-definitions/{key}` | `MERCHANT_PROFILE_READ` | n |
| `square.create_merchant_custom_attribute_definition` | `POST /v2/merchants/custom-attribute-definitions` | `MERCHANT_PROFILE_WRITE` | y |
| `square.update_merchant_custom_attribute_definition` | `PUT /v2/merchants/custom-attribute-definitions/{key}` | `MERCHANT_PROFILE_WRITE` | y |
| `square.delete_merchant_custom_attribute_definition` | `DELETE /v2/merchants/custom-attribute-definitions/{key}` | `MERCHANT_PROFILE_WRITE` | y |
| `square.list_merchant_custom_attributes` | `GET /v2/merchants/{merchant_id}/custom-attributes` | `MERCHANT_PROFILE_READ` | n |
| `square.get_merchant_custom_attribute` | `GET /v2/merchants/{merchant_id}/custom-attributes/{key}` | `MERCHANT_PROFILE_READ` | n |
| `square.upsert_merchant_custom_attribute` | `POST /v2/merchants/{merchant_id}/custom-attributes/{key}` | `MERCHANT_PROFILE_WRITE` | y |
| `square.delete_merchant_custom_attribute` | `DELETE /v2/merchants/{merchant_id}/custom-attributes/{key}` | `MERCHANT_PROFILE_WRITE` | y |
| `square.bulk_upsert_merchant_custom_attributes` | `POST /v2/merchants/custom-attributes/bulk-upsert` | `MERCHANT_PROFILE_WRITE` | y |
| `square.bulk_delete_merchant_custom_attributes` | `POST /v2/merchants/custom-attributes/bulk-delete` | `MERCHANT_PROFILE_WRITE` | y |
| `square.list_order_custom_attribute_definitions` | `GET /v2/orders/custom-attribute-definitions` | `ORDERS_READ` | n |
| `square.get_order_custom_attribute_definition` | `GET /v2/orders/custom-attribute-definitions/{key}` | `ORDERS_READ` | n |
| `square.create_order_custom_attribute_definition` | `POST /v2/orders/custom-attribute-definitions` | `ORDERS_WRITE` | y |
| `square.update_order_custom_attribute_definition` | `PUT /v2/orders/custom-attribute-definitions/{key}` | `ORDERS_WRITE` | y |
| `square.delete_order_custom_attribute_definition` | `DELETE /v2/orders/custom-attribute-definitions/{key}` | `ORDERS_WRITE` | y |
| `square.list_order_custom_attributes` | `GET /v2/orders/{order_id}/custom-attributes` | `ORDERS_READ` | n |
| `square.get_order_custom_attribute` | `GET /v2/orders/{order_id}/custom-attributes/{custom_attribute_key}` | `ORDERS_READ` | n |
| `square.upsert_order_custom_attribute` | `POST /v2/orders/{order_id}/custom-attributes/{custom_attribute_key}` | `ORDERS_WRITE` | y |
| `square.delete_order_custom_attribute` | `DELETE /v2/orders/{order_id}/custom-attributes/{custom_attribute_key}` | `ORDERS_WRITE` | y |
| `square.bulk_upsert_order_custom_attributes` | `POST /v2/orders/custom-attributes/bulk-upsert` | `ORDERS_WRITE` | y |
| `square.bulk_delete_order_custom_attributes` | `POST /v2/orders/custom-attributes/bulk-delete` | `ORDERS_WRITE` | y |
| `square.list_customer_custom_attribute_definitions` | `GET /v2/customers/custom-attribute-definitions` | `CUSTOMERS_READ` | n |
| `square.get_customer_custom_attribute_definition` | `GET /v2/customers/custom-attribute-definitions/{key}` | `CUSTOMERS_READ` | n |
| `square.create_customer_custom_attribute_definition` | `POST /v2/customers/custom-attribute-definitions` | `CUSTOMERS_WRITE` | y |
| `square.update_customer_custom_attribute_definition` | `PUT /v2/customers/custom-attribute-definitions/{key}` | `CUSTOMERS_WRITE` | y |
| `square.delete_customer_custom_attribute_definition` | `DELETE /v2/customers/custom-attribute-definitions/{key}` | `CUSTOMERS_WRITE` | y |
| `square.list_customer_custom_attributes` | `GET /v2/customers/{customer_id}/custom-attributes` | `CUSTOMERS_READ` | n |
| `square.get_customer_custom_attribute` | `GET /v2/customers/{customer_id}/custom-attributes/{key}` | `CUSTOMERS_READ` | n |
| `square.upsert_customer_custom_attribute` | `POST /v2/customers/{customer_id}/custom-attributes/{key}` | `CUSTOMERS_WRITE` | y |
| `square.delete_customer_custom_attribute` | `DELETE /v2/customers/{customer_id}/custom-attributes/{key}` | `CUSTOMERS_WRITE` | y |
| `square.bulk_upsert_customer_custom_attributes` | `POST /v2/customers/custom-attributes/bulk-upsert` | `CUSTOMERS_WRITE` | y |
| `square.list_booking_custom_attribute_definitions` | `GET /v2/bookings/custom-attribute-definitions` | `APPOINTMENTS_READ`, `APPOINTMENTS_ALL_READ` | n |
| `square.get_booking_custom_attribute_definition` | `GET /v2/bookings/custom-attribute-definitions/{key}` | `APPOINTMENTS_READ`, `APPOINTMENTS_ALL_READ` | n |
| `square.create_booking_custom_attribute_definition` | `POST /v2/bookings/custom-attribute-definitions` | `APPOINTMENTS_WRITE`, `APPOINTMENTS_ALL_WRITE` | y |
| `square.update_booking_custom_attribute_definition` | `PUT /v2/bookings/custom-attribute-definitions/{key}` | `APPOINTMENTS_WRITE`, `APPOINTMENTS_ALL_WRITE` | y |
| `square.delete_booking_custom_attribute_definition` | `DELETE /v2/bookings/custom-attribute-definitions/{key}` | `APPOINTMENTS_WRITE`, `APPOINTMENTS_ALL_WRITE` | y |
| `square.list_booking_custom_attributes` | `GET /v2/bookings/{booking_id}/custom-attributes` | `APPOINTMENTS_READ`, `APPOINTMENTS_ALL_READ` | n |
| `square.get_booking_custom_attribute` | `GET /v2/bookings/{booking_id}/custom-attributes/{key}` | `APPOINTMENTS_READ`, `APPOINTMENTS_ALL_READ` | n |
| `square.upsert_booking_custom_attribute` | `PUT /v2/bookings/{booking_id}/custom-attributes/{key}` | `APPOINTMENTS_WRITE`, `APPOINTMENTS_ALL_WRITE` | y |
| `square.delete_booking_custom_attribute` | `DELETE /v2/bookings/{booking_id}/custom-attributes/{key}` | `APPOINTMENTS_WRITE`, `APPOINTMENTS_ALL_WRITE` | y |
| `square.bulk_upsert_booking_custom_attributes` | `POST /v2/bookings/custom-attributes/bulk-upsert` | `APPOINTMENTS_WRITE`, `APPOINTMENTS_ALL_WRITE` | y |
| `square.bulk_delete_booking_custom_attributes` | `POST /v2/bookings/custom-attributes/bulk-delete` | `APPOINTMENTS_WRITE`, `APPOINTMENTS_ALL_WRITE` | y |

## Scope options

Square scopes are uppercase resource-permission strings. Every capability is
listed under the scope option of each scope it requires. Capabilities Square
gates on no permission (events, Terminal dismiss, Apple Pay domains, order calculation) are
listed under the closest existing option. Seller-level bookings need both
`APPOINTMENTS_READ` and `APPOINTMENTS_ALL_READ` (or the `_WRITE` pair).

| Scope | Label | Default | Capabilities |
|---|---|---|---|
| `MERCHANT_PROFILE_READ` | Read your Square merchant profile and locations | y | 19 |
| `PAYMENTS_READ` | Read Square payments, refunds and cards on file | y | 12 |
| `ORDERS_READ` | Read Square orders and payment links | y | 13 |
| `CUSTOMERS_READ` | Read Square customers, groups and segments | y | 17 |
| `ITEMS_READ` | Read Square catalog items | y | 13 |
| `INVOICES_READ` | Read Square invoices | y | 3 |
| `CUSTOMERS_WRITE` | Create, edit and delete Square customers and groups | n | 17 |
| `PAYMENTS_WRITE` | Take, change and refund Square payments and save cards | n | 26 |
| `PAYOUTS_READ` | Read Square payouts to your bank account | y | 3 |
| `BANK_ACCOUNTS_READ` | Read linked Square bank accounts | y | 3 |
| `DISPUTES_READ` | Read Square disputes (chargebacks) | y | 4 |
| `CASH_DRAWER_READ` | Read Square cash drawer shifts | y | 3 |
| `DISPUTES_WRITE` | Accept disputes and submit dispute evidence | n | 4 |
| `ORDERS_WRITE` | Create, update and pay Square orders and payment links | n | 24 |
| `SUBSCRIPTIONS_READ` | Read Square subscriptions | y | 5 |
| `INVOICES_WRITE` | Create, publish and cancel Square invoices | n | 11 |
| `SUBSCRIPTIONS_WRITE` | Create, change and cancel Square subscriptions | n | 9 |
| `INVENTORY_READ` | Read Square inventory counts and changes | y | 14 |
| `ITEMS_WRITE` | Create, edit and delete Square catalog objects | n | 6 |
| `INVENTORY_WRITE` | Adjust Square inventory counts | n | 12 |
| `MERCHANT_PROFILE_WRITE` | Create and edit Square locations and checkout settings | n | 20 |
| `DEVICES_READ` | Read Square devices and their status | y | 2 |
| `DEVICE_CREDENTIAL_MANAGEMENT` | Create and read Square Terminal pairing codes | n | 3 |
| `GIFTCARDS_READ` | Read Square gift cards and their activity | y | 5 |
| `GIFTCARDS_WRITE` | Create, load and link Square gift cards | n | 4 |
| `LOYALTY_READ` | Read Square loyalty accounts, programs and rewards | y | 9 |
| `LOYALTY_WRITE` | Change Square loyalty points, promotions and rewards | n | 8 |
| `EMPLOYEES_READ` | Read Square team members, jobs and wages | y | 7 |
| `EMPLOYEES_WRITE` | Add and edit Square team members, jobs and wages | n | 7 |
| `TIMECARDS_READ` | Read Square timecards and scheduled shifts | y | 5 |
| `TIMECARDS_WRITE` | Create, edit and publish Square timecards and shifts | n | 7 |
| `TIMECARDS_SETTINGS_READ` | Read Square break types and workweek settings | y | 5 |
| `TIMECARDS_SETTINGS_WRITE` | Change Square break types and workweek settings | n | 4 |
| `APPOINTMENTS_READ` | Read Square bookings and availability | y | 8 |
| `APPOINTMENTS_ALL_READ` | Read all of the seller's Square bookings, not just your own | y | 8 |
| `APPOINTMENTS_WRITE` | Create, change and cancel Square bookings | n | 10 |
| `APPOINTMENTS_ALL_WRITE` | Change any of the seller's Square bookings | n | 10 |
| `APPOINTMENTS_BUSINESS_SETTINGS_READ` | Read Square booking profiles and booking settings | y | 6 |
| `VENDOR_READ` | Read Square vendors (suppliers) | y | 3 |
| `VENDOR_WRITE` | Create and edit Square vendors (suppliers) | n | 4 |
| `ONLINE_STORE_SITE_READ` | Read Square Online sites | y | 1 |
| `ONLINE_STORE_SNIPPETS_READ` | Read code snippets on Square Online sites | y | 1 |
| `ONLINE_STORE_SNIPPETS_WRITE` | Add and remove code snippets on Square Online sites | n | 2 |
| `CHANNELS_READ` | Read Square sales channels | y | 3 |
| `BANK_ACCOUNTS_WRITE` | Save and disable buyer bank accounts for ACH payments | n | 2 |
| `PAYMENT_METHODS_READ` | Read the payment methods enabled for Square Online Checkout | y | 2 |

## Verify method

**Probe:** `square.list_locations` (`GET https://connect.squareup.com/v2/locations`) with no params, run once through `probe_verify`. No other capability is tried. Requires only `MERCHANT_PROFILE_READ`.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer` plus the static `Square-Version` header. Standard `FlowGenericOAuth2` refresh runs before verify (Square access tokens are 30-day-lived).

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (`MERCHANT_PROFILE_READ` scope downgraded or merchant deactivated).
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **`Square-Version` header.** Adapter pins to `2024-10-17` by default;
  callers can override per request. Square versions are date-shaped.
  Capabilities for APIs added later raise the version to the first one that
  serves them when the caller and credential pin an older date: jobs
  (`2024-12-18`), timecards and scheduled shifts (`2025-05-21`), transfer
  orders and channels (`2025-10-16`), inventory adjustment reasons and bank
  account writes (`2026-09-16`). The same applies to newer filters:
  `sort_field` and `updated_at_*` on `square.list_payments` (`2024-12-18`)
  and `square.list_refunds` (`2025-02-20`). An explicit `api_version` always
  wins.
- **Gift card numbers.** Gift card objects carry the GAN (the number on the
  card). It is the seller's own data and is needed to hand a digital card to
  a buyer, so it is returned unmasked.
- **Idempotency.** Every mutation accepts `idempotency_key` (max 45 chars).
  When omitted, the adapter generates a UUID4. Document so callers can
  opt into deterministic keys.
- **`amount_money` shape.** `{amount: <positive int cents>, currency: <ISO
  4217>}`. Adapter validates both before sending.
- **Multi-location tokens.** A single OAuth token can span every location
  on the merchant account. Bind grants to `location_id` rather than the
  token alone (note from SCHEMA.md "Permissioning hinges").
- **Money movers.** Refunds, payments, payment capture
  (`complete_payment`), payment amount or tip changes (`update_payment`),
  order payment, Terminal checkouts and refunds, subscriptions, invoice
  publishing and gift card activities move money. Deny them by default in
  low-trust grants (see `docs/agent-permissioning/square.md`).

## Coverage gaps and exclusions

Every operation in Square's public API reference that a seller OAuth token can
call is covered, apart from:

- OAuth token obtain and revoke: need the app client secret; the platform
  handles the OAuth flow.
- Mobile authorization codes: issue a credential for the retired Reader SDK.
- Webhook subscriptions and webhook event types: need the application's
  personal access token, not a seller OAuth token.
- Multipart uploads (dispute evidence files, invoice attachments, catalog
  image create and update): binary bodies the JSON contract does not carry.
- Deprecated endpoints: CreateCheckout, customer cards, Employees,
  Transactions, Shifts, Employee wages, ListLoyaltyPrograms, v1 orders and
  webhooks, and the deprecated inventory paths.

The legacy inventory transfer read (`GET /v2/inventory/transfers/{id}`) is
left out: it is gone from Square's current API reference, and
`InventoryChangeType` no longer has a `TRANSFER` value. Track stock moves
between locations with the transfer order capabilities
(`square.search_transfer_orders`, `square.get_transfer_order`).
