# Stripe Connector Spec

**Provider ID:** `stripe`
**Category:** `CategoryFinance`
**Auth flow:** `FlowGenericOAuth2`

## Summary

Typed access to most of the Stripe v1 REST API that a Connect OAuth token
(or a secret / restricted key) can reach: payments, customers, billing,
catalog, Checkout and payment links, usage billing (meters, credits,
alerts), Stripe Tax, payouts and Connect money movement, Connect account
management, Terminal, Identity, Financial Connections, Climate, Reporting,
Sigma, Radar, webhook endpoints, Payment Records, legacy plans, files,
and the v2 Accounts, persons, account links, meter events, events and
event destinations. Every capability has an explicit
parameter schema; there is no raw passthrough. Stripe Connect's OAuth
grammar is binary (`read_only` / `read_write`); finer-grained restrictions
live on restricted API keys minted from the dashboard.

## Provider config

```go
"stripe": {
    ID:              "stripe",
    DisplayName:     "Stripe",
    Description:     "Accept payments and manage customers on Stripe",
    Category:        CategoryFinance,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://connect.stripe.com/oauth/authorize",
    TokenURL:        "https://connect.stripe.com/oauth/token",
    ClientIDEnv:     "STRIPE_CLIENT_ID",
    ClientSecretEnv: "STRIPE_CLIENT_SECRET",
},
```

## Auth setup

Operator:

1. Configure Stripe Connect at https://dashboard.stripe.com/settings/connect.
   Pick "Standard" accounts unless you need Express/Custom semantics.
2. Set redirect URI to `{host}/v1/integrations/stripe/connect/callback`.
3. `STRIPE_CLIENT_ID` = `ca_...` (the Connect client ID).
   `STRIPE_CLIENT_SECRET` is your platform's restricted/secret key.

User: complete OAuth flow.

## Capabilities

| Capability | Description | Required scopes | Params | Destructive |
|---|---|---|---|---|
| `stripe.list_charges` | Recent charges | `read_only` | `limit` (≤100, default 10), `starting_after`, `ending_before`, `customer` (x-enum-from: list_customers) | n |
| `stripe.get_charge` | Single charge | `read_only` | `charge_id` (req) (x-enum-from: list_charges) | n |
| `stripe.create_payment_intent` | Create a PaymentIntent | `read_write` | `amount`+`currency` (req, amount in smallest unit), `customer` (x-enum-from: list_customers), `description`, `receipt_email`, `statement_descriptor`, `confirm` (req, bool), `automatic_payment_methods`, `payment_method`, `metadata`, `idempotency_key` | y |
| `stripe.get_payment_intent` | Single PaymentIntent | `read_only` | `payment_intent_id` (req) (x-enum-from: list_payment_intents) | n |
| `stripe.list_payment_intents` | List PaymentIntents | `read_only` | `limit`, `customer` (x-enum-from: list_customers), `starting_after` | n |
| `stripe.confirm_payment_intent` | Confirm a PaymentIntent | `read_write` | `payment_intent_id` (req) (x-enum-from: list_payment_intents), `payment_method`, `return_url`, `confirm` (req, bool), `idempotency_key` | y |
| `stripe.cancel_payment_intent` | Cancel a PaymentIntent | `read_write` | `payment_intent_id` (req) (x-enum-from: list_payment_intents), `cancellation_reason`, `confirm` (req, bool) | y |
| `stripe.list_customers` | List customers | `read_only` | `limit`, `email`, `starting_after` | n |
| `stripe.get_customer` | Single customer | `read_only` | `customer_id` (req) (x-enum-from: list_customers) | n |
| `stripe.create_customer` | Create customer | `read_write` | `email`, `name`, `phone`, `description`, `metadata`, `address`, `confirm` (req, bool), `idempotency_key` | y |
| `stripe.update_customer` | Update a customer | `read_write` | `customer_id` (req) (x-enum-from: list_customers), `email`, `name`, `phone`, `description`, `metadata`, `address`, `confirm` (req, bool) | y |
| `stripe.list_subscriptions` | List subscriptions | `read_only` | `limit`, `customer` (x-enum-from: list_customers), `status`, `starting_after` | n |
| `stripe.get_subscription` | Single subscription | `read_only` | `subscription_id` (req) (x-enum-from: list_subscriptions) | n |
| `stripe.cancel_subscription` | Cancel a subscription | `read_write` | `subscription_id` (req) (x-enum-from: list_subscriptions), `invoice_now`, `prorate`, `confirm` (req, bool) | y |
| `stripe.list_invoices` | List invoices | `read_only` | `limit`, `customer` (x-enum-from: list_customers), `status`, `subscription` (x-enum-from: list_subscriptions), `starting_after` | n |
| `stripe.get_invoice` | Single invoice | `read_only` | `invoice_id` (req) (x-enum-from: list_invoices) | n |
| `stripe.create_invoice` | Create a draft invoice | `read_write` | `customer` (req) (x-enum-from: list_customers), `description`, `metadata`, `auto_advance`, `collection_method`, `confirm` (req, bool), `idempotency_key` | y |
| `stripe.finalize_invoice` | Finalize a draft invoice | `read_write` | `invoice_id` (req) (x-enum-from: list_invoices), `auto_advance`, `confirm` (req, bool) | y |
| `stripe.list_invoice_items` | List invoice line items | `read_only` | `invoice` (req) (x-enum-from: list_invoices), `limit`, `starting_after` | n |
| `stripe.create_refund` | Refund a charge / PI | `read_write` | `charge` (x-enum-from: list_charges) or `payment_intent` (x-enum-from: list_payment_intents), `amount`, `reason` (duplicate/fraudulent/requested_by_customer), `metadata`, `confirm` (req, bool), `idempotency_key` | y |
| `stripe.list_refunds` | List refunds | `read_only` | `charge` (x-enum-from: list_charges), `payment_intent` (x-enum-from: list_payment_intents), `limit`, `starting_after` | n |
| `stripe.get_refund` | Single refund | `read_only` | `refund_id` (req) (x-enum-from: list_refunds) | n |
| `stripe.list_disputes` | List disputes | `read_only` | `charge` (x-enum-from: list_charges), `payment_intent` (x-enum-from: list_payment_intents), `limit`, `starting_after` | n |
| `stripe.get_dispute` | Single dispute | `read_only` | `dispute_id` (req) (x-enum-from: list_disputes) | n |
| `stripe.submit_dispute_evidence` | Submit evidence on a dispute | `read_write` | `dispute_id` (req) (x-enum-from: list_disputes), `evidence` (object), `submit` (bool), `confirm` (req, bool), `idempotency_key` | y |
| `stripe.create_payout` | Create a payout to bank | `read_write` | `amount`+`currency` (req), `method`, `destination`, `statement_descriptor`, `metadata`, `confirm` (req, bool), `idempotency_key` | y |
| `stripe.create_transfer` | Create a transfer between Connect accounts | `read_write` | `amount`+`currency`+`destination` (req), `transfer_group`, `source_transaction`, `metadata`, `confirm` (req, bool), `idempotency_key` | y |
| `stripe.list_payouts` | List payouts to the bank | `read_only` | `status`, `limit`, `arrival_date`, `starting_after` | n |
| `stripe.get_payout` | Single payout | `read_only` | `payout_id` (req) (x-enum-from: list_payouts) | n |
| `stripe.list_balance_transactions` | List balance transactions (ledger) | `read_only` | `limit`, `type`, `payout` (x-enum-from: list_payouts), `starting_after` | n |
| `stripe.get_balance` | Account balance | `read_only` | — | n |
| `stripe.list_products` | List products | `read_only` | `active`, `limit`, `starting_after` | n |
| `stripe.get_product` | Single product | `read_only` | `product_id` (req) (x-enum-from: list_products) | n |
| `stripe.list_prices` | List prices | `read_only` | `product` (x-enum-from: list_products), `active`, `currency`, `limit`, `starting_after` | n |
| `stripe.get_price` | Single price | `read_only` | `price_id` (req) (x-enum-from: list_prices) | n |
| `stripe.list_checkout_sessions` | List Checkout Sessions | `read_only` | `customer` (x-enum-from: list_customers), `payment_intent` (x-enum-from: list_payment_intents), `subscription` (x-enum-from: list_subscriptions), `limit` | n |
| `stripe.create_checkout_session` | Create a Checkout Session | `read_write` | `mode` (payment/subscription/setup) (req), `line_items[]`, `success_url`, `cancel_url`, `customer` (x-enum-from: list_customers), `metadata`, `confirm` (req, bool), `idempotency_key` | y |
| `stripe.list_payment_methods` | List a customer's payment methods | `read_only` | `customer` (req) (x-enum-from: list_customers), `type`, `limit` | n |
| `stripe.get_payment_method` | Single payment method | `read_only` | `payment_method_id` (req) | n |
| `stripe.list_setup_intents` | List SetupIntents | `read_only` | `customer` (x-enum-from: list_customers), `limit`, `starting_after` | n |
| `stripe.create_setup_intent` | Create a SetupIntent (save card off-session) | `read_write` | `customer` (x-enum-from: list_customers), `payment_method_types[]` (API versions before 2026-09-30), `allowed_payment_method_types[]`, `excluded_payment_method_types[]`, `usage`, `metadata`, `confirm` (req, bool), `idempotency_key` | y |
| `stripe.list_events` | List Stripe events (webhook backfill) | `read_only` | `type`, `created`, `limit`, `starting_after` | n |
| `stripe.get_event` | Single event | `read_only` | `event_id` (req) (x-enum-from: list_events) | n |
| `stripe.update_charge` | Update charge description, metadata, receipt email, shipping | `read_write` | `charge_id` (req) (x-enum-from: list_charges), `description`, `metadata`, `receipt_email`, `shipping`, `fraud_details`, `transfer_group` | y |
| `stripe.capture_charge` | Capture an uncaptured charge | `read_write` | `charge_id` (req), `amount`, `receipt_email`, `statement_descriptor`, `statement_descriptor_suffix`, `idempotency_key` (req, auto) | y |
| `stripe.search_charges` | Search charges | `read_only` | `query` (req), `limit`, `page` | n |
| `stripe.update_payment_intent` | Update a PaymentIntent | `read_write` | `payment_intent_id` (req), `amount`, `currency`, `customer`, `description`, `metadata`, `payment_method`, `allowed_payment_method_types`, `excluded_payment_method_types`, `receipt_email`, `setup_future_usage`, `shipping`, `statement_descriptor`, `statement_descriptor_suffix` | y |
| `stripe.capture_payment_intent` | Capture an authorized PaymentIntent | `read_write` | `payment_intent_id` (req), `amount_to_capture`, `final_capture`, `metadata`, `statement_descriptor`, `statement_descriptor_suffix`, `idempotency_key` (req, auto) | y |
| `stripe.increment_payment_intent_authorization` | Raise the authorized amount | `read_write` | `payment_intent_id` (req), `amount` (req), `description`, `metadata`, `statement_descriptor`, `idempotency_key` (req, auto) | y |
| `stripe.apply_payment_intent_customer_balance` | Pay a PaymentIntent from cash balance | `read_write` | `payment_intent_id` (req), `amount`, `currency`, `idempotency_key` (req, auto) | y |
| `stripe.verify_payment_intent_microdeposits` | Verify bank microdeposits | `read_write` | `payment_intent_id` (req), `amounts[]` or `descriptor_code` | y |
| `stripe.search_payment_intents` | Search PaymentIntents | `read_only` | `query` (req), `limit`, `page` | n |
| `stripe.get_setup_intent` | Single SetupIntent | `read_only` | `setup_intent_id` (req) (x-enum-from: list_setup_intents) | n |
| `stripe.update_setup_intent` | Update a SetupIntent | `read_write` | `setup_intent_id` (req), `customer`, `description`, `metadata`, `payment_method`, `allowed_payment_method_types`, `excluded_payment_method_types`, `flow_directions` | y |
| `stripe.confirm_setup_intent` | Confirm a SetupIntent | `read_write` | `setup_intent_id` (req), `payment_method`, `return_url`, `mandate_data` | y |
| `stripe.cancel_setup_intent` | Cancel a SetupIntent | `read_write` | `setup_intent_id` (req), `cancellation_reason` | y |
| `stripe.verify_setup_intent_microdeposits` | Verify bank microdeposits | `read_write` | `setup_intent_id` (req), `amounts[]` or `descriptor_code` | y |
| `stripe.list_setup_attempts` | List SetupIntent attempts | `read_only` | `setup_intent` (req), `created`, paging | n |
| `stripe.attach_payment_method` | Attach a PaymentMethod to a customer | `read_write` | `payment_method_id` (req), `customer` (req) | y |
| `stripe.detach_payment_method` | Detach a PaymentMethod | `read_write` | `payment_method_id` (req) | y |
| `stripe.update_payment_method` | Update a PaymentMethod | `read_write` | `payment_method_id` (req), `billing_details`, `metadata`, `card`, `allow_redisplay` | y |
| `stripe.get_customer_payment_method` | One of a customer's payment methods | `read_only` | `customer_id` (req), `payment_method_id` (req) | n |
| `stripe.update_refund` | Update refund metadata | `read_write` | `refund_id` (req), `metadata` (req) | y |
| `stripe.cancel_refund` | Cancel a pending refund | `read_write` | `refund_id` (req) | y |
| `stripe.get_mandate` | Single mandate | `read_only` | `mandate_id` (req) | n |
| `stripe.get_confirmation_token` | Single ConfirmationToken | `read_only` | `confirmation_token_id` (req) | n |
| `stripe.list_payment_method_domains` | List wallet domains | `read_only` | `domain_name`, `enabled`, paging | n |
| `stripe.get_payment_method_domain` | Single wallet domain | `read_only` | `payment_method_domain_id` (req) | n |
| `stripe.create_payment_method_domain` | Register a wallet domain | `read_write` | `domain_name` (req), `enabled`, `idempotency_key` | y |
| `stripe.update_payment_method_domain` | Enable or disable a wallet domain | `read_write` | `payment_method_domain_id` (req), `enabled` (req) | y |
| `stripe.validate_payment_method_domain` | Re-verify a wallet domain | `read_write` | `payment_method_domain_id` (req) | y |
| `stripe.delete_customer` | Delete a customer | `read_write` | `customer_id` (req) | y |
| `stripe.search_customers` | Search customers | `read_only` | `query` (req), `limit`, `page` | n |
| `stripe.delete_customer_discount` | Remove a customer's discount | `read_write` | `customer_id` (req) | y |
| `stripe.list_customer_balance_transactions` | List customer credit balance adjustments | `read_only` | `customer_id` (req), `invoice`, `created`, paging | n |
| `stripe.get_customer_balance_transaction` | Single balance adjustment | `read_only` | `customer_id` (req), `transaction_id` (req) | n |
| `stripe.create_customer_balance_transaction` | Credit or debit a customer balance | `read_write` | `customer_id`, `amount`, `currency` (req), `description`, `metadata`, `idempotency_key` (req, auto) | y |
| `stripe.update_customer_balance_transaction` | Update a balance adjustment | `read_write` | `customer_id`, `transaction_id` (req), `description`, `metadata` | y |
| `stripe.get_customer_cash_balance` | Customer cash balance | `read_only` | `customer_id` (req) | n |
| `stripe.update_customer_cash_balance` | Change cash balance reconciliation | `read_write` | `customer_id` (req), `settings` (req) | y |
| `stripe.list_customer_cash_balance_transactions` | List cash balance movements | `read_only` | `customer_id` (req), paging | n |
| `stripe.get_customer_cash_balance_transaction` | Single cash balance movement | `read_only` | `customer_id`, `transaction_id` (req) | n |
| `stripe.create_customer_funding_instructions` | Bank transfer details for a customer | `read_write` | `customer_id`, `bank_transfer`, `currency`, `funding_type` (req) | y |
| `stripe.list_customer_tax_ids` | List customer tax IDs | `read_only` | `customer_id` (req), paging | n |
| `stripe.get_customer_tax_id` | Single customer tax ID | `read_only` | `customer_id`, `tax_id` (req) | n |
| `stripe.create_customer_tax_id` | Add a customer tax ID | `read_write` | `customer_id`, `type`, `value` (req) | y |
| `stripe.delete_customer_tax_id` | Remove a customer tax ID | `read_write` | `customer_id`, `tax_id` (req) | y |
| `stripe.create_subscription` | Start a subscription | `read_write` | `customer`, `items[]` (req), `currency`, `add_invoice_items`, `automatic_tax`, `billing_cycle_anchor`, `cancel_at`, `cancel_at_period_end`, `collection_method`, `days_until_due`, `default_payment_method`, `default_tax_rates`, `description`, `discounts`, `metadata`, `off_session`, `payment_behavior`, `payment_settings`, `proration_behavior`, `trial_end`, `trial_from_plan`, `trial_period_days`, `trial_settings`, `idempotency_key` (req, auto) | y |
| `stripe.update_subscription` | Change a subscription | `read_write` | `subscription_id` (req), `items[]`, `pause_collection`, `proration_date`, same optional fields as create except `currency` and `trial_period_days`, `idempotency_key` | y |
| `stripe.resume_subscription` | Resume a paused subscription | `read_write` | `subscription_id` (req), `billing_cycle_anchor`, `proration_behavior`, `proration_date`, `idempotency_key` (req, auto) | y |
| `stripe.search_subscriptions` | Search subscriptions | `read_only` | `query` (req), `limit`, `page` | n |
| `stripe.delete_subscription_discount` | Remove a subscription discount | `read_write` | `subscription_id` (req) | y |
| `stripe.list_subscription_items` | List subscription items | `read_only` | `subscription` (req), paging | n |
| `stripe.get_subscription_item` | Single subscription item | `read_only` | `subscription_item_id` (req) | n |
| `stripe.create_subscription_item` | Add a price to a subscription | `read_write` | `subscription` (req), `price`, `price_data`, `quantity`, `metadata`, `discounts`, `tax_rates`, `payment_behavior`, `proration_behavior`, `proration_date` | y |
| `stripe.update_subscription_item` | Change a subscription item | `read_write` | `subscription_item_id` (req), same fields as create plus `off_session` | y |
| `stripe.delete_subscription_item` | Remove a subscription item | `read_write` | `subscription_item_id` (req), `proration_behavior`, `proration_date`, `clear_usage` | y |
| `stripe.list_subscription_schedules` | List subscription schedules, filtered by customer, scheduled state or creation time | `read_only` | `customer`, `scheduled`, `created`, paging | n |
| `stripe.get_subscription_schedule` | Single subscription schedule | `read_only` | `schedule_id` (req) (x-enum-from: list_subscription_schedules) | n |
| `stripe.create_subscription_schedule` | Create a subscription schedule | `read_write` | `customer` or `from_subscription`, `start_date`, `end_behavior` (cancel/none/release/renew), `phases[]`, `default_settings`, `metadata`, `idempotency_key` (req, auto) | y |
| `stripe.update_subscription_schedule` | Change a subscription schedule | `read_write` | `schedule_id` (req), `phases[]`, `end_behavior` (cancel/none/release/renew), `default_settings`, `metadata`, `proration_behavior` | y |
| `stripe.cancel_subscription_schedule` | Cancel a schedule and its subscription | `read_write` | `schedule_id` (req), `invoice_now`, `prorate` | y |
| `stripe.release_subscription_schedule` | Release a schedule | `read_write` | `schedule_id` (req), `preserve_cancel_date` | y |
| `stripe.update_invoice` | Update an invoice | `read_write` | `invoice_id` (req), `auto_advance`, `automatic_tax`, `collection_method`, `custom_fields`, `days_until_due`, `default_payment_method`, `default_tax_rates`, `description`, `discounts`, `due_date`, `footer`, `metadata`, `payment_settings`, `shipping_details`, `statement_descriptor` | y |
| `stripe.delete_invoice` | Delete a draft invoice | `read_write` | `invoice_id` (req) | y |
| `stripe.pay_invoice` | Collect payment on an invoice | `read_write` | `invoice_id` (req), `forgive`, `mandate`, `off_session`, `paid_out_of_band`, `payment_method`, `idempotency_key` (req, auto) | y |
| `stripe.send_invoice` | Email an invoice | `read_write` | `invoice_id` (req) | y |
| `stripe.void_invoice` | Void an invoice | `read_write` | `invoice_id` (req) | y |
| `stripe.mark_invoice_uncollectible` | Mark an invoice uncollectible | `read_write` | `invoice_id` (req) | y |
| `stripe.create_invoice_preview` | Preview the next invoice (no object is created) | `read_write` | one of `customer`/`subscription`/`schedule`, `subscription_details`, `schedule_details`, `invoice_items`, `automatic_tax`, `currency`, `discounts`, `customer_details`, `preview_mode` | n |
| `stripe.add_invoice_lines` | Add lines to a draft invoice | `read_write` | `invoice_id`, `lines[]` (req), `invoice_metadata` | y |
| `stripe.update_invoice_lines` | Update draft invoice lines | `read_write` | `invoice_id`, `lines[]` (req), `invoice_metadata` | y |
| `stripe.remove_invoice_lines` | Remove draft invoice lines | `read_write` | `invoice_id`, `lines[]` (req), `invoice_metadata` | y |
| `stripe.list_invoice_lines` | List invoice line items | `read_only` | `invoice_id` (req), paging | n |
| `stripe.search_invoices` | Search invoices | `read_only` | `query` (req), `limit`, `page` | n |
| `stripe.list_invoice_payments` | List invoice payments | `read_only` | `invoice`, `status`, `payment`, paging | n |
| `stripe.get_invoice_payment` | Single invoice payment | `read_only` | `invoice_payment_id` (req) | n |
| `stripe.get_invoice_item` | Single invoice item | `read_only` | `invoice_item_id` (req) | n |
| `stripe.create_invoice_item` | Add a pending invoice item | `read_write` | `customer` (req), `currency`, `invoice`, `subscription`, `amount`, `description`, `discountable`, `discounts`, `metadata`, `period`, `pricing`, `price_data`, `quantity`, `tax_behavior`, `tax_rates`, `unit_amount_decimal`, `idempotency_key` | y |
| `stripe.update_invoice_item` | Update an invoice item | `read_write` | `invoice_item_id` (req), same optional fields as create | y |
| `stripe.delete_invoice_item` | Delete an invoice item | `read_write` | `invoice_item_id` (req) | y |
| `stripe.list_credit_notes` | List credit notes, filtered by customer, invoice or creation time | `read_only` | `customer`, `invoice`, `created`, paging | n |
| `stripe.get_credit_note` | Single credit note | `read_only` | `credit_note_id` (req) (x-enum-from: list_credit_notes) | n |
| `stripe.preview_credit_note` | Preview a credit note | `read_only` | `invoice` (req), `lines[]`, `credit_amount`, `refund_amount`, `out_of_band_amount`, `effective_at`, `email_type`, `memo`, `metadata`, `reason`, `refunds`, `shipping_cost` | n |
| `stripe.list_credit_note_lines` | List credit note lines | `read_only` | `credit_note_id` (req), paging | n |
| `stripe.list_credit_note_preview_lines` | Page through the lines a previewed credit note would have | `read_only` | `invoice` (req), same fields as `preview_credit_note`, paging | n |
| `stripe.create_credit_note` | Issue a credit note | `read_write` | `invoice` (req), same fields as preview, `idempotency_key` (req, auto) | y |
| `stripe.update_credit_note` | Update a credit note | `read_write` | `credit_note_id` (req), `memo`, `metadata` | y |
| `stripe.void_credit_note` | Void a credit note | `read_write` | `credit_note_id` (req) | y |
| `stripe.list_quotes` | List quotes, filtered by customer or status | `read_only` | `customer`, `status`, paging | n |
| `stripe.get_quote` | Single quote | `read_only` | `quote_id` (req) (x-enum-from: list_quotes) | n |
| `stripe.list_quote_line_items` | List quote line items | `read_only` | `quote_id` (req), paging | n |
| `stripe.list_quote_upfront_line_items` | List computed upfront quote lines | `read_only` | `quote_id` (req), paging | n |
| `stripe.create_quote` | Create a draft quote | `read_write` | `customer`, `line_items[]`, `automatic_tax`, `collection_method`, `default_tax_rates`, `description`, `discounts`, `expires_at`, `footer`, `header`, `invoice_settings`, `metadata`, `subscription_data`, `from_quote`, `idempotency_key` | y |
| `stripe.update_quote` | Update a draft quote | `read_write` | `quote_id` (req), same fields as create | y |
| `stripe.finalize_quote` | Finalize a quote | `read_write` | `quote_id` (req), `expires_at` | y |
| `stripe.accept_quote` | Accept a quote | `read_write` | `quote_id` (req), `idempotency_key` (req, auto) | y |
| `stripe.cancel_quote` | Cancel a quote | `read_write` | `quote_id` (req) | y |
| `stripe.create_product` | Create a product | `read_write` | `name` (req), `id`, `default_price_data`, `active`, `description`, `images`, `marketing_features`, `metadata`, `package_dimensions`, `shippable`, `statement_descriptor`, `tax_code`, `unit_label`, `url`, `idempotency_key` | y |
| `stripe.update_product` | Update a product | `read_write` | `product_id` (req), `name`, `default_price`, same optional fields as create | y |
| `stripe.delete_product` | Delete a product | `read_write` | `product_id` (req) | y |
| `stripe.search_products` | Search products | `read_only` | `query` (req), `limit`, `page` | n |
| `stripe.list_product_features` | List product entitlement features | `read_only` | `product_id` (req), paging | n |
| `stripe.get_product_feature` | Single product feature | `read_only` | `product_id`, `product_feature_id` (req) | n |
| `stripe.create_product_feature` | Attach a feature to a product | `read_write` | `product_id`, `entitlement_feature` (req) | y |
| `stripe.delete_product_feature` | Detach a feature from a product | `read_write` | `product_id`, `product_feature_id` (req) | y |
| `stripe.create_price` | Create a price | `read_write` | `currency` (req), `product` or `product_data`, `unit_amount`, `unit_amount_decimal`, `recurring`, `billing_scheme`, `tiers`, `tiers_mode`, `transform_quantity`, `custom_unit_amount`, `currency_options`, `active`, `nickname`, `lookup_key`, `transfer_lookup_key`, `tax_behavior`, `metadata`, `idempotency_key` | y |
| `stripe.update_price` | Update a price | `read_write` | `price_id` (req), `active`, `nickname`, `lookup_key`, `transfer_lookup_key`, `tax_behavior`, `currency_options`, `metadata` | y |
| `stripe.search_prices` | Search prices | `read_only` | `query` (req), `limit`, `page` | n |
| `stripe.list_coupons` | List coupons and their discount terms, filtered by creation time | `read_only` | `created`, paging | n |
| `stripe.get_coupon` | Single coupon | `read_only` | `coupon_id` (req) (x-enum-from: list_coupons) | n |
| `stripe.create_coupon` | Create a coupon | `read_write` | `percent_off` or `amount_off`, `id`, `name`, `currency`, `currency_options`, `duration`, `duration_in_months`, `max_redemptions`, `redeem_by`, `applies_to`, `metadata`, `idempotency_key` | y |
| `stripe.update_coupon` | Update a coupon | `read_write` | `coupon_id` (req), `name`, `currency_options`, `metadata` | y |
| `stripe.delete_coupon` | Delete a coupon | `read_write` | `coupon_id` (req) | y |
| `stripe.list_promotion_codes` | List promotion codes, filtered by code, coupon, customer or active state | `read_only` | `code`, `coupon`, `customer`, `active`, `created`, paging | n |
| `stripe.get_promotion_code` | Single promotion code | `read_only` | `promotion_code_id` (req) | n |
| `stripe.create_promotion_code` | Create a promotion code | `read_write` | `coupon` (req, sent as `promotion[coupon]`), `code`, `active`, `customer`, `expires_at`, `max_redemptions`, `restrictions`, `metadata`, `idempotency_key` | y |
| `stripe.update_promotion_code` | Update a promotion code | `read_write` | `promotion_code_id` (req), `active`, `restrictions`, `metadata` | y |
| `stripe.list_tax_rates` | List tax rates, filtered by active, inclusive or creation time | `read_only` | `active`, `inclusive`, `created`, paging | n |
| `stripe.get_tax_rate` | Single tax rate | `read_only` | `tax_rate_id` (req) | n |
| `stripe.create_tax_rate` | Create a tax rate | `read_write` | `display_name`, `inclusive`, `percentage` (req), `active`, `country`, `description`, `jurisdiction`, `metadata`, `state`, `tax_type`, `idempotency_key` | y |
| `stripe.update_tax_rate` | Update a tax rate | `read_write` | `tax_rate_id` (req), same optional fields as create | y |
| `stripe.list_tax_codes` | List product tax codes | `read_only` | paging | n |
| `stripe.get_tax_code` | Single tax code | `read_only` | `tax_code_id` (req) | n |
| `stripe.list_shipping_rates` | List shipping rates, filtered by currency, active state or creation time | `read_only` | `currency`, `active`, `created`, paging | n |
| `stripe.get_shipping_rate` | Single shipping rate | `read_only` | `shipping_rate_id` (req) | n |
| `stripe.create_shipping_rate` | Create a shipping rate | `read_write` | `display_name` (req), `type`, `fixed_amount`, `delivery_estimate`, `tax_behavior`, `tax_code`, `metadata`, `idempotency_key` | y |
| `stripe.update_shipping_rate` | Update a shipping rate | `read_write` | `shipping_rate_id` (req), `active`, `fixed_amount`, `tax_behavior`, `metadata` | y |
| `stripe.get_checkout_session` | Single Checkout Session | `read_only` | `checkout_session_id` (req) (x-enum-from: list_checkout_sessions) | n |
| `stripe.list_checkout_session_line_items` | List Checkout Session line items | `read_only` | `checkout_session_id` (req), paging | n |
| `stripe.update_checkout_session` | Update an open Checkout Session | `read_write` | `checkout_session_id` (req), `metadata`, `line_items`, `shipping_options`, `collected_information` | y |
| `stripe.expire_checkout_session` | Expire a Checkout Session | `read_write` | `checkout_session_id` (req) | y |
| `stripe.list_payment_links` | List payment links, filtered by active state | `read_only` | `active`, paging | n |
| `stripe.get_payment_link` | Single payment link | `read_only` | `payment_link_id` (req) (x-enum-from: list_payment_links) | n |
| `stripe.list_payment_link_line_items` | List payment link line items | `read_only` | `payment_link_id` (req), paging | n |
| `stripe.create_payment_link` | Create a payment link | `read_write` | `line_items[]` (req), `currency`, `shipping_options`, `after_completion`, `allow_promotion_codes`, `automatic_tax`, `billing_address_collection`, `custom_fields`, `custom_text`, `customer_creation`, `inactive_message`, `invoice_creation`, `metadata`, `payment_method_collection`, `payment_method_types`, `phone_number_collection`, `restrictions`, `shipping_address_collection`, `submit_type`, `subscription_data`, `tax_id_collection`, `idempotency_key` | y |
| `stripe.update_payment_link` | Update a payment link | `read_write` | `payment_link_id` (req), `active`, `line_items`, same optional fields as create | y |
| `stripe.create_billing_portal_session` | Customer portal link | `read_write` | `customer` (req), `return_url`, `configuration`, `flow_data`, `locale` | y |
| `stripe.list_billing_portal_configurations` | List portal configurations | `read_only` | `active`, `is_default`, paging | n |
| `stripe.get_billing_portal_configuration` | Single portal configuration | `read_only` | `configuration_id` (req) | n |
| `stripe.create_billing_portal_configuration` | Create a portal configuration | `read_write` | `features` (req), `business_profile`, `default_return_url`, `login_page`, `metadata`, `name`, `idempotency_key` | y |
| `stripe.update_billing_portal_configuration` | Update a portal configuration | `read_write` | `configuration_id` (req), `active`, `features`, `business_profile`, `default_return_url`, `login_page`, `metadata`, `name` | y |
| `stripe.list_billing_feedback_options` | List the reasons customers can pick when canceling in the portal | `read_only` | `status` (active/inactive), paging | n |
| `stripe.get_billing_feedback_option` | Fetch a portal cancellation feedback option | `read_only` | `feedback_option_id` (req) | n |
| `stripe.create_billing_feedback_option` | Add a reason customers can pick when canceling in the portal | `read_write` | `description` (req, max 100 chars), `idempotency_key` | y |
| `stripe.update_billing_feedback_option` | Change the text of a portal cancellation feedback option | `read_write` | `feedback_option_id` (req), `description` (req) | y |
| `stripe.deactivate_billing_feedback_option` | Deactivate a feedback option so portal configurations can no longer use it | `read_write` | `feedback_option_id` (req) | y |
| `stripe.update_payout` | Update payout metadata | `read_write` | `payout_id`, `metadata` (req) | y |
| `stripe.cancel_payout` | Cancel a pending payout | `read_write` | `payout_id` (req) | y |
| `stripe.reverse_payout` | Reverse a paid payout | `read_write` | `payout_id` (req), `metadata`, `idempotency_key` (req, auto) | y |
| `stripe.get_balance_transaction` | Single balance transaction | `read_only` | `balance_transaction_id` (req) (x-enum-from: list_balance_transactions) | n |
| `stripe.list_transfers` | List transfers | `read_only` | `destination`, `transfer_group`, `created`, paging | n |
| `stripe.get_transfer` | Single transfer | `read_only` | `transfer_id` (req) (x-enum-from: list_transfers) | n |
| `stripe.update_transfer` | Update a transfer | `read_write` | `transfer_id` (req), `description`, `metadata` | y |
| `stripe.list_transfer_reversals` | List transfer reversals | `read_only` | `transfer_id` (req), paging | n |
| `stripe.get_transfer_reversal` | Single transfer reversal | `read_only` | `transfer_id`, `reversal_id` (req) | n |
| `stripe.create_transfer_reversal` | Reverse a transfer | `read_write` | `transfer_id` (req), `amount`, `description`, `metadata`, `refund_application_fee`, `idempotency_key` (req, auto) | y |
| `stripe.update_transfer_reversal` | Update reversal metadata | `read_write` | `transfer_id`, `reversal_id`, `metadata` (req) | y |
| `stripe.list_application_fees` | List application fees | `read_only` | `charge`, `created`, paging | n |
| `stripe.get_application_fee` | Single application fee | `read_only` | `application_fee_id` (req) | n |
| `stripe.list_application_fee_refunds` | List fee refunds | `read_only` | `application_fee_id` (req), paging | n |
| `stripe.get_application_fee_refund` | Single fee refund | `read_only` | `application_fee_id`, `refund_id` (req) | n |
| `stripe.create_application_fee_refund` | Refund an application fee | `read_write` | `application_fee_id` (req), `amount`, `metadata`, `idempotency_key` (req, auto) | y |
| `stripe.update_application_fee_refund` | Update fee refund metadata | `read_write` | `application_fee_id`, `refund_id`, `metadata` (req) | y |
| `stripe.list_topups` | List top-ups | `read_only` | `status`, `amount`, `created`, paging | n |
| `stripe.get_topup` | Single top-up | `read_only` | `topup_id` (req) | n |
| `stripe.create_topup` | Top up the Stripe balance | `read_write` | `amount`, `currency` (req), `description`, `metadata`, `source`, `statement_descriptor`, `transfer_group`, `idempotency_key` (req, auto) | y |
| `stripe.update_topup` | Update a top-up | `read_write` | `topup_id` (req), `description`, `metadata` | y |
| `stripe.cancel_topup` | Cancel a pending top-up | `read_write` | `topup_id` (req) | y |
| `stripe.get_account` | The connected account's details | `read_only` | none | n |
| `stripe.list_connected_accounts` | List the platform's connected accounts | `read_only` | `created`, paging | n |
| `stripe.get_connected_account` | Single connected account | `read_only` | `account_id` (req) | n |
| `stripe.list_country_specs` | List country specs | `read_only` | paging | n |
| `stripe.get_country_spec` | Single country spec | `read_only` | `country` (req) | n |
| `stripe.close_dispute` | Close a dispute (accept the loss) | `read_write` | `dispute_id` (req) | y |
| `stripe.list_early_fraud_warnings` | List early fraud warnings | `read_only` | `charge`, `payment_intent`, `created`, paging | n |
| `stripe.get_early_fraud_warning` | Single early fraud warning | `read_only` | `early_fraud_warning_id` (req) | n |
| `stripe.list_reviews` | List open Radar reviews | `read_only` | `created`, paging | n |
| `stripe.get_review` | Single Radar review | `read_only` | `review_id` (req) | n |
| `stripe.approve_review` | Approve a held payment | `read_write` | `review_id` (req) | y |
| `stripe.list_value_lists` | List Radar value lists | `read_only` | `alias`, `contains`, `created`, paging | n |
| `stripe.get_value_list` | Single value list | `read_only` | `value_list_id` (req) | n |
| `stripe.create_value_list` | Create a value list | `read_write` | `alias`, `name` (req), `item_type`, `metadata` | y |
| `stripe.update_value_list` | Update a value list | `read_write` | `value_list_id` (req), `alias`, `name`, `metadata` | y |
| `stripe.delete_value_list` | Delete a value list | `read_write` | `value_list_id` (req) | y |
| `stripe.list_value_list_items` | List value list items | `read_only` | `value_list` (req), `value`, `created`, paging | n |
| `stripe.get_value_list_item` | Single value list item | `read_only` | `value_list_item_id` (req) | n |
| `stripe.create_value_list_item` | Add a value to a list | `read_write` | `value_list`, `value` (req) | y |
| `stripe.delete_value_list_item` | Remove a value from a list | `read_write` | `value_list_item_id` (req) | y |
| `stripe.list_webhook_endpoints` | List webhook endpoints (`secret` scrubbed) | `read_only` | paging | n |
| `stripe.get_webhook_endpoint` | Single webhook endpoint (`secret` scrubbed) | `read_only` | `webhook_endpoint_id` (req) | n |
| `stripe.create_webhook_endpoint` | Register a webhook endpoint (`secret` scrubbed) | `read_write` | `url`, `enabled_events[]` (req), `api_version`, `connect`, `description`, `metadata` | y |
| `stripe.update_webhook_endpoint` | Update a webhook endpoint (`secret` scrubbed) | `read_write` | `webhook_endpoint_id` (req), `url`, `enabled_events[]`, `disabled`, `description`, `metadata` | y |
| `stripe.delete_webhook_endpoint` | Delete a webhook endpoint | `read_write` | `webhook_endpoint_id` (req) | y |
| `stripe.list_files` | List uploaded files | `read_only` | `purpose`, `created`, paging | n |
| `stripe.get_file` | Single file's metadata | `read_only` | `file_id` (req) | n |
| `stripe.list_file_links` | List file links | `read_only` | `file`, `expired`, `created`, paging | n |
| `stripe.get_file_link` | Single file link | `read_only` | `file_link_id` (req) | n |
| `stripe.create_file_link` | Create a public file URL | `read_write` | `file` (req), `expires_at`, `metadata` | y |
| `stripe.update_file_link` | Update or expire a file link | `read_write` | `file_link_id` (req), `expires_at`, `metadata` | y |
| `stripe.list_billing_meters` | List usage meters | `read_only` | `status`, paging | n |
| `stripe.get_billing_meter` | Fetch a usage meter | `read_only` | `meter_id` (req) | n |
| `stripe.create_billing_meter` | Create a usage meter that aggregates meter events | `read_write` | `display_name` (req), `event_name` (req), `default_aggregation` (req), `customer_mapping`, `event_time_window`, `value_settings`, `idempotency_key` | y |
| `stripe.update_billing_meter` | Rename a usage meter | `read_write` | `meter_id` (req), `display_name` (req) | y |
| `stripe.deactivate_billing_meter` | Deactivate a usage meter so it stops accepting events | `read_write` | `meter_id` (req) | y |
| `stripe.reactivate_billing_meter` | Reactivate a deactivated usage meter | `read_write` | `meter_id` (req) | y |
| `stripe.list_billing_meter_event_summaries` | List aggregated usage for a customer on a meter over a time range | `read_only` | `meter_id` (req), `customer` (req), `start_time` (req), `end_time` (req), `value_grouping_window`, paging | n |
| `stripe.create_billing_meter_event` | Report billable usage for a customer on a meter | `read_write` | `event_name` (req), `payload` (req), `identifier`, `timestamp`, `idempotency_key` (req, auto) | y |
| `stripe.create_billing_meter_event_adjustment` | Cancel a previously reported meter event | `read_write` | `event_name` (req), `cancel` (req), `type` (default cancel), `idempotency_key` | y |
| `stripe.list_billing_credit_grants` | List credit grants with their amounts and expiry, filtered by customer | `read_only` | `customer`, paging | n |
| `stripe.get_billing_credit_grant` | Fetch a billing credit grant | `read_only` | `credit_grant_id` (req) | n |
| `stripe.create_billing_credit_grant` | Grant billing credits a customer can spend on usage | `read_write` | `customer` (req), `amount` (req), `applicability_config` (req), `category` (req), `effective_at`, `expires_at`, `metadata`, `name`, `priority`, `idempotency_key` (req, auto) | y |
| `stripe.update_billing_credit_grant` | Change a credit grant's expiry or metadata | `read_write` | `credit_grant_id` (req), `expires_at`, `metadata` | y |
| `stripe.expire_billing_credit_grant` | Expire a credit grant now | `read_write` | `credit_grant_id` (req) | y |
| `stripe.void_billing_credit_grant` | Void a credit grant so its remaining credit can't be used | `read_write` | `credit_grant_id` (req) | y |
| `stripe.get_billing_credit_balance_summary` | Fetch a customer's available credit balance | `read_only` | `customer` (req), `filter` (req) | n |
| `stripe.list_billing_credit_balance_transactions` | List credit balance transactions for a customer | `read_only` | `customer` (req), `credit_grant`, paging | n |
| `stripe.get_billing_credit_balance_transaction` | Fetch a credit balance transaction | `read_only` | `credit_balance_transaction_id` (req) | n |
| `stripe.list_billing_alerts` | List billing usage alerts | `read_only` | `alert_type`, `meter`, paging | n |
| `stripe.get_billing_alert` | Fetch a billing usage alert | `read_only` | `alert_id` (req) | n |
| `stripe.create_billing_alert` | Create an alert that fires when metered usage crosses a threshold | `read_write` | `alert_type` (req), `title` (req), `usage_threshold` (req), `idempotency_key` | y |
| `stripe.activate_billing_alert` | Activate a billing alert | `read_write` | `alert_id` (req) | y |
| `stripe.deactivate_billing_alert` | Pause a billing alert | `read_write` | `alert_id` (req) | y |
| `stripe.archive_billing_alert` | Archive a billing alert permanently | `read_write` | `alert_id` (req) | y |
| `stripe.list_test_clocks` | List test clocks (test mode) | `read_only` | paging | n |
| `stripe.get_test_clock` | Fetch a test clock (test mode) | `read_only` | `test_clock_id` (req) | n |
| `stripe.create_test_clock` | Create a test clock to simulate billing over time (test mode) | `read_write` | `frozen_time` (req), `name` | y |
| `stripe.advance_test_clock` | Move a test clock forward, running billing events in between (test mode) | `read_write` | `test_clock_id` (req), `frozen_time` (req) | y |
| `stripe.delete_test_clock` | Delete a test clock and its test objects (test mode) | `read_write` | `test_clock_id` (req) | y |
| `stripe.list_entitlement_features` | List features products can grant, filtered by lookup_key or archived | `read_only` | `lookup_key`, `archived`, paging | n |
| `stripe.get_entitlement_feature` | Fetch an entitlement feature | `read_only` | `feature_id` (req) | n |
| `stripe.create_entitlement_feature` | Create a feature that products can grant to customers | `read_write` | `lookup_key` (req), `name` (req), `metadata`, `idempotency_key` | y |
| `stripe.update_entitlement_feature` | Rename, archive or restore an entitlement feature | `read_write` | `feature_id` (req), `active`, `metadata`, `name` | y |
| `stripe.list_active_entitlements` | List the features a customer is currently entitled to | `read_only` | `customer` (req), paging | n |
| `stripe.get_active_entitlement` | Fetch an active entitlement | `read_only` | `active_entitlement_id` (req) | n |
| `stripe.list_invoice_rendering_templates` | List invoice PDF templates, filtered by status | `read_only` | `status`, paging | n |
| `stripe.get_invoice_rendering_template` | Fetch an invoice rendering template | `read_only` | `template_id` (req), `version` | n |
| `stripe.archive_invoice_rendering_template` | Archive an invoice rendering template | `read_write` | `template_id` (req) | y |
| `stripe.unarchive_invoice_rendering_template` | Restore an archived invoice rendering template | `read_write` | `template_id` (req) | y |
| `stripe.update_invoice_line` | Update one line item on a draft invoice | `read_write` | `invoice_id` (req), `line_item_id` (req), `amount`, `description`, `discountable`, `discounts`, `metadata`, `period`, `price_data`, `pricing`, `quantity`, `tax_amounts`, `tax_rates` | y |
| `stripe.attach_invoice_payment` | Attach an existing PaymentIntent payment to an invoice | `read_write` | `invoice_id` (req), `payment_intent`, `payment_record`, `idempotency_key` | y |
| `stripe.list_payment_method_configurations` | List payment method configurations, filtered by Connect application | `read_only` | `application`, paging | n |
| `stripe.get_payment_method_configuration` | Fetch a payment method configuration | `read_only` | `payment_method_configuration_id` (req) | n |
| `stripe.create_payment_method_configuration` | Create a payment method configuration for checkout and elements | `read_write` | `name`, `parent`, `payment_methods`, `idempotency_key` | y |
| `stripe.update_payment_method_configuration` | Turn payment methods on or off in a configuration | `read_write` | `payment_method_configuration_id` (req), `active`, `name`, `payment_methods` | y |
| `stripe.list_payment_intent_amount_details_line_items` | List the line items recorded in a PaymentIntent's amount details | `read_only` | `payment_intent_id` (req), paging | n |
| `stripe.create_tax_calculation` | Calculate tax for a cart with Stripe Tax; the result expires after 90 days | `read_write` | `currency` (req), `line_items` (req), `customer`, `customer_details`, `ship_from_details`, `shipping_cost`, `tax_date`, `idempotency_key` | y |
| `stripe.get_tax_calculation` | Fetch a tax calculation | `read_only` | `calculation_id` (req) | n |
| `stripe.list_tax_calculation_line_items` | List the taxed line items of a tax calculation | `read_only` | `calculation_id` (req), paging | n |
| `stripe.create_tax_transaction_from_calculation` | Record a tax calculation as a tax transaction for reporting | `read_write` | `calculation` (req), `reference` (req), `metadata`, `posted_at`, `idempotency_key` | y |
| `stripe.create_tax_transaction_reversal` | Reverse all or part of a tax transaction after a refund | `read_write` | `mode` (req), `original_transaction` (req), `reference` (req), `flat_amount`, `line_items`, `metadata`, `shipping_cost`, `idempotency_key` | y |
| `stripe.get_tax_transaction` | Fetch a tax transaction | `read_only` | `transaction_id` (req) | n |
| `stripe.list_tax_transaction_line_items` | List the line items of a tax transaction | `read_only` | `transaction_id` (req), paging | n |
| `stripe.list_tax_registrations` | List the places the account is registered to collect tax | `read_only` | `status`, paging | n |
| `stripe.get_tax_registration` | Fetch a tax registration | `read_only` | `registration_id` (req) | n |
| `stripe.create_tax_registration` | Register to collect tax in a country or state | `read_write` | `active_from` (req), `country` (req), `country_options` (req), `expires_at`, `idempotency_key` | y |
| `stripe.update_tax_registration` | Change when a tax registration starts or ends | `read_write` | `registration_id` (req), `active_from`, `expires_at` | y |
| `stripe.list_tax_locations` | List venues used to tax services or tickets by where they happen | `read_only` | `type` (default performance), paging | n |
| `stripe.get_tax_location` | Fetch a tax location and its address | `read_only` | `location_id` (req) | n |
| `stripe.create_tax_location` | Create a venue to tax a service or ticket by its location | `read_write` | `address` (req), `type` (default performance), `description`, `idempotency_key` | y |
| `stripe.get_tax_settings` | Fetch the account's Stripe Tax settings | `read_only` | none | n |
| `stripe.update_tax_settings` | Update the account's default tax code, tax behavior or head office | `read_write` | `defaults`, `head_office` | y |
| `stripe.list_tax_ids` | List tax IDs for the account or for any owner | `read_only` | `owner`, paging | n |
| `stripe.get_tax_id` | Fetch a tax ID | `read_only` | `tax_id` (req) | n |
| `stripe.create_tax_id` | Add a tax ID for the account or another owner | `read_write` | `type` (req), `value` (req), `owner`, `idempotency_key` | y |
| `stripe.delete_tax_id` | Delete a tax ID | `read_write` | `tax_id` (req) | y |
| `stripe.list_identity_verification_sessions` | List Identity verification sessions (client secrets removed) | `read_only` | `status`, `client_reference_id`, `related_customer`, `created`, paging | n |
| `stripe.get_identity_verification_session` | Fetch an Identity verification session (client secret removed) | `read_only` | `verification_session_id` (req) | n |
| `stripe.create_identity_verification_session` | Start an Identity verification; share the returned url with the person | `read_write` | `type`, `verification_flow`, `client_reference_id`, `metadata`, `options`, `provided_details`, `related_customer`, `related_person`, `return_url`, `idempotency_key` | y |
| `stripe.update_identity_verification_session` | Change the checks of an unfinished verification session | `read_write` | `verification_session_id` (req), `type`, `metadata`, `options`, `provided_details` | y |
| `stripe.cancel_identity_verification_session` | Cancel an unfinished verification session | `read_write` | `verification_session_id` (req) | y |
| `stripe.redact_identity_verification_session` | Permanently delete the personal data collected by a verification session | `read_write` | `verification_session_id` (req), `idempotency_key` (req, auto) | y |
| `stripe.list_identity_verification_reports` | List Identity verification results, filtered by session, type or reference | `read_only` | `verification_session`, `type`, `client_reference_id`, `created`, paging | n |
| `stripe.get_identity_verification_report` | Fetch an Identity verification report with its check results | `read_only` | `verification_report_id` (req) | n |
| `stripe.list_report_types` | List the financial report types available to the account | `read_only` | none | n |
| `stripe.get_report_type` | Fetch a report type with its available date range and columns | `read_only` | `report_type_id` (req) | n |
| `stripe.list_report_runs` | List financial report runs | `read_only` | `created`, paging | n |
| `stripe.get_report_run` | Fetch a report run; when it succeeds, result holds the report file | `read_only` | `report_run_id` (req) | n |
| `stripe.create_report_run` | Start a financial report run; poll get_report_run for the result | `read_write` | `report_type` (req), `parameters`, `idempotency_key` | y |
| `stripe.list_scheduled_query_runs` | List Sigma scheduled query runs | `read_only` | paging | n |
| `stripe.get_scheduled_query_run` | Fetch a Sigma scheduled query run and its result file | `read_only` | `scheduled_query_run_id` (req) | n |
| `stripe.list_terminal_locations` | List Terminal locations with their addresses | `read_only` | paging | n |
| `stripe.get_terminal_location` | Fetch a Terminal location | `read_only` | `location_id` (req) | n |
| `stripe.create_terminal_location` | Create a Terminal location to group readers | `read_write` | `display_name` (req), `address` (req), `configuration_overrides`, `metadata`, `idempotency_key` | y |
| `stripe.update_terminal_location` | Update a Terminal location | `read_write` | `location_id` (req), `address`, `configuration_overrides`, `display_name`, `metadata` | y |
| `stripe.delete_terminal_location` | Delete a Terminal location | `read_write` | `location_id` (req) | y |
| `stripe.list_terminal_readers` | List Terminal card readers | `read_only` | `device_type`, `location`, `serial_number`, `status`, paging | n |
| `stripe.get_terminal_reader` | Fetch a Terminal reader and its current action | `read_only` | `reader_id` (req) | n |
| `stripe.create_terminal_reader` | Register a smart reader using the code it displays | `read_write` | `registration_code` (req), `label`, `location`, `metadata`, `idempotency_key` | y |
| `stripe.update_terminal_reader` | Rename a Terminal reader or change its metadata | `read_write` | `reader_id` (req), `label`, `metadata` | y |
| `stripe.delete_terminal_reader` | Delete a Terminal reader | `read_write` | `reader_id` (req) | y |
| `stripe.process_terminal_payment_intent` | Hand a PaymentIntent to a reader to collect and process the card | `read_write` | `reader_id` (req), `payment_intent` (req), `process_config`, `idempotency_key` (req, auto) | y |
| `stripe.process_terminal_setup_intent` | Hand a SetupIntent to a reader to save a card | `read_write` | `reader_id` (req), `setup_intent` (req), `allow_redisplay` (req), `process_config`, `idempotency_key` | y |
| `stripe.collect_terminal_payment_method` | Collect a card on a reader for a PaymentIntent without confirming it | `read_write` | `reader_id` (req), `payment_intent` (req), `collect_config`, `idempotency_key` | y |
| `stripe.confirm_terminal_payment_intent` | Confirm a PaymentIntent whose card was collected on the reader | `read_write` | `reader_id` (req), `payment_intent` (req), `confirm_config`, `idempotency_key` (req, auto) | y |
| `stripe.refund_terminal_payment` | Refund an in-person payment on the reader (Interac and similar) | `read_write` | `reader_id` (req), `charge`, `payment_intent`, `amount`, `metadata`, `refund_application_fee`, `refund_payment_config`, `reverse_transfer`, `idempotency_key` (req, auto) | y |
| `stripe.set_terminal_reader_display` | Show a cart on a reader's screen | `read_write` | `reader_id` (req), `type` (req), `cart` (req) | y |
| `stripe.collect_terminal_inputs` | Ask the customer for text, email, signature or selections on the reader | `read_write` | `reader_id` (req), `inputs` (req), `metadata` | y |
| `stripe.cancel_terminal_reader_action` | Cancel the action the reader is running | `read_write` | `reader_id` (req) | y |
| `stripe.list_terminal_configurations` | List Terminal reader configurations | `read_only` | `is_account_default`, paging | n |
| `stripe.get_terminal_configuration` | Fetch a Terminal reader configuration | `read_only` | `configuration_id` (req) | n |
| `stripe.create_terminal_configuration` | Create a Terminal reader configuration | `read_write` | `name`, `bbpos_wisepad3`, `bbpos_wisepos_e`, `offline`, `reboot_window`, `stripe_s700`, `tipping`, `verifone_p400`, `wifi`, `idempotency_key` | y |
| `stripe.update_terminal_configuration` | Update a Terminal reader configuration | `read_write` | `configuration_id` (req), `name`, `bbpos_wisepad3`, `bbpos_wisepos_e`, `offline`, `reboot_window`, `stripe_s700`, `tipping`, `verifone_p400`, `wifi` | y |
| `stripe.delete_terminal_configuration` | Delete a Terminal reader configuration | `read_write` | `configuration_id` (req) | y |
| `stripe.list_financial_connections_accounts` | List bank accounts linked through Financial Connections | `read_only` | `account_holder`, `session`, paging | n |
| `stripe.get_financial_connections_account` | Fetch a linked bank account with its balance and ownership state | `read_only` | `account_id` (req) | n |
| `stripe.disconnect_financial_connections_account` | Disconnect a linked bank account so Stripe stops reading its data | `read_write` | `account_id` (req) | y |
| `stripe.refresh_financial_connections_account` | Ask the bank for fresh balance, ownership or transaction data | `read_write` | `account_id` (req), `features` (req) | y |
| `stripe.subscribe_financial_connections_account` | Subscribe to daily transaction refreshes for a linked account | `read_write` | `account_id` (req), `features` (req) | y |
| `stripe.unsubscribe_financial_connections_account` | Stop daily transaction refreshes for a linked account | `read_write` | `account_id` (req), `features` (req) | y |
| `stripe.list_financial_connections_account_owners` | List the owners Stripe found for a linked account | `read_only` | `account_id` (req), `ownership` (req), paging | n |
| `stripe.list_financial_connections_transactions` | List transactions Stripe fetched for a linked account | `read_only` | `account` (req), `transacted_at`, `transaction_refresh`, paging | n |
| `stripe.get_financial_connections_transaction` | Fetch a linked account transaction | `read_only` | `transaction_id` (req) | n |
| `stripe.get_financial_connections_session` | Fetch a Financial Connections session and the accounts it linked | `read_only` | `session_id` (req) | n |
| `stripe.list_climate_orders` | List Stripe Climate carbon removal orders | `read_only` | paging | n |
| `stripe.get_climate_order` | Fetch a Climate order | `read_only` | `order_id` (req) | n |
| `stripe.create_climate_order` | Buy carbon removal by amount or tonnes; paid from the Stripe balance | `read_write` | `product` (req), `amount`, `currency`, `metric_tons`, `beneficiary`, `metadata`, `idempotency_key` (req, auto) | y |
| `stripe.update_climate_order` | Change a Climate order's beneficiary or metadata | `read_write` | `order_id` (req), `beneficiary`, `metadata` | y |
| `stripe.cancel_climate_order` | Cancel a Climate order before it is confirmed; funds are refunded | `read_write` | `order_id` (req) | y |
| `stripe.list_climate_products` | List carbon removal products and their prices | `read_only` | paging | n |
| `stripe.get_climate_product` | Fetch a carbon removal product | `read_only` | `product_id` (req) | n |
| `stripe.list_climate_suppliers` | List carbon removal suppliers | `read_only` | paging | n |
| `stripe.get_climate_supplier` | Fetch a carbon removal supplier | `read_only` | `supplier_id` (req) | n |
| `stripe.create_connected_account` | Create a connected account on the platform | `read_write` | `type`, `country`, `controller`, `business_profile`, `business_type`, `capabilities`, `company`, `default_currency`, `email`, `external_account`, `individual`, `metadata`, `settings`, `tos_acceptance`, `idempotency_key` | y |
| `stripe.update_connected_account` | Update a connected account's details or settings | `read_write` | `account_id` (req), `business_profile`, `business_type`, `capabilities`, `company`, `default_currency`, `email`, `external_account`, `individual`, `metadata`, `settings`, `tos_acceptance` | y |
| `stripe.delete_connected_account` | Delete a connected account (only accounts with zero balance) | `read_write` | `account_id` (req) | y |
| `stripe.reject_connected_account` | Reject a connected account so it can no longer charge or pay out | `read_write` | `account_id` (req), `reason` (req: credit, fraud_no_intent_to_fulfill, fraud_other, fraud_payment_method_casher, fraud_payment_method_tester, other, terms_of_service) | y |
| `stripe.unreject_connected_account` | Reverse a rejection your platform made so the account can be used again | `read_write` | `account_id` (req) | y |
| `stripe.list_account_capabilities` | List a connected account's capabilities and their status | `read_only` | `account_id` (req) | n |
| `stripe.get_account_capability` | Fetch one capability of a connected account | `read_only` | `account_id` (req), `capability` (req) | n |
| `stripe.update_account_capability` | Request or remove a capability on a connected account | `read_write` | `account_id` (req), `capability` (req), `requested` (req) | y |
| `stripe.list_account_persons` | List the people tied to a connected account | `read_only` | `account_id` (req), `relationship`, paging | n |
| `stripe.get_account_person` | Fetch a person tied to a connected account | `read_only` | `account_id` (req), `person_id` (req) | n |
| `stripe.create_account_person` | Add a person, such as an owner or representative, to a connected account | `read_write` | `account_id` (req), `first_name`, `last_name`, `email`, `phone`, `dob`, `address`, `relationship`, `id_number`, `ssn_last_4`, `metadata`, `idempotency_key` | y |
| `stripe.update_account_person` | Update a person on a connected account | `read_write` | `account_id` (req), `person_id` (req), `first_name`, `last_name`, `email`, `phone`, `dob`, `address`, `relationship`, `id_number`, `ssn_last_4`, `metadata` | y |
| `stripe.delete_account_person` | Remove a person from a connected account | `read_write` | `account_id` (req), `person_id` (req) | y |
| `stripe.list_external_accounts` | List a connected account's payout bank accounts and cards | `read_only` | `account_id` (req), `object`, paging | n |
| `stripe.get_external_account` | Fetch a connected account's payout bank account or card | `read_only` | `account_id` (req), `external_account_id` (req) | n |
| `stripe.create_external_account` | Add a payout bank account or debit card to a connected account | `read_write` | `account_id` (req), `external_account` (req), `default_for_currency`, `metadata`, `idempotency_key` | y |
| `stripe.update_external_account` | Update a connected account's payout bank account or card | `read_write` | `account_id` (req), `external_account_id` (req), `account_holder_name`, `account_holder_type`, `default_for_currency`, `metadata` | y |
| `stripe.delete_external_account` | Remove a payout bank account or card from a connected account | `read_write` | `account_id` (req), `external_account_id` (req) | y |
| `stripe.create_account_link` | Create a short-lived Stripe-hosted onboarding or update link for an account | `read_write` | `account` (req), `type` (req), `refresh_url`, `return_url`, `collection_options` | y |
| `stripe.create_login_link` | Create a single-use Express Dashboard login link for a connected account | `read_write` | `account_id` (req) | y |
| `stripe.get_balance_settings` | Fetch payout schedule and negative balance settings | `read_only` | none | n |
| `stripe.update_balance_settings` | Change the payout schedule and negative balance settings | `read_write` | `payments` (req) | y |
| `stripe.list_v2_events` | List v2 thin events from the last 30 days | `read_only` | `object_id`, `types`, `created`, `limit`, `page` | n |
| `stripe.get_v2_event` | Fetch a v2 event | `read_only` | `event_id` (req) | n |
| `stripe.list_event_destinations` | List event destinations (signing secrets removed) | `read_only` | `include`, `limit`, `page` | n |
| `stripe.get_event_destination` | Fetch an event destination (signing secret removed) | `read_only` | `event_destination_id` (req), `include` | n |
| `stripe.create_event_destination` | Create an event destination for webhooks, EventBridge or Event Grid | `read_write` | `name` (req), `type` (req), `event_payload` (req), `enabled_events` (req), `webhook_endpoint`, `amazon_eventbridge`, `azure_event_grid`, `description`, `events_from`, `include`, `metadata`, `snapshot_api_version` | y |
| `stripe.update_event_destination` | Change an event destination's events, target or labels | `read_write` | `event_destination_id` (req), `name`, `description`, `enabled_events`, `webhook_endpoint`, `include`, `metadata` | y |
| `stripe.delete_event_destination` | Delete an event destination | `read_write` | `event_destination_id` (req) | y |
| `stripe.disable_event_destination` | Stop delivering events to a destination | `read_write` | `event_destination_id` (req) | y |
| `stripe.enable_event_destination` | Resume delivering events to a destination | `read_write` | `event_destination_id` (req) | y |
| `stripe.ping_event_destination` | Send a test ping event to a destination to check delivery | `read_write` | `event_destination_id` (req) | y |
| `stripe.fund_test_customer_cash_balance` | Simulate a bank transfer into a customer's cash balance (test mode) | `read_write` | `customer_id` (req), `amount` (req), `currency` (req), `reference`, `idempotency_key` (req, auto) | y |
| `stripe.expire_test_refund` | Expire a pending refund that requires customer action (test mode) | `read_write` | `refund_id` (req) | y |
| `stripe.present_test_terminal_payment_method` | Simulate tapping or inserting a card on a simulated reader (test mode) | `read_write` | `reader_id` (req), `amount_tip`, `card_present`, `interac_present`, `type` | y |
| `stripe.create_test_confirmation_token` | Create a confirmation token from a test PaymentMethod (test mode) | `read_write` | `payment_method` (req), `payment_method_options`, `return_url`, `setup_future_usage`, `shipping` | y |
| `stripe.list_plans` | List legacy plans (Prices replace Plans) | `read_only` | `active`, `product`, `created`, paging | n |
| `stripe.get_plan` | Fetch a legacy plan | `read_only` | `plan_id` (req) | n |
| `stripe.create_plan` | Create a legacy recurring plan for a product | `read_write` | `currency` (req), `interval` (req), `product` (req), `amount`, `amount_decimal`, `active`, `billing_scheme`, `id`, `interval_count`, `meter`, `nickname`, `tiers`, `tiers_mode`, `transform_usage`, `trial_period_days`, `usage_type`, `metadata`, `idempotency_key` | y |
| `stripe.update_plan` | Change a legacy plan's name, status or trial length | `read_write` | `plan_id` (req), `active`, `nickname`, `product`, `trial_period_days`, `metadata` | y |
| `stripe.delete_plan` | Delete a legacy plan; existing subscribers keep it | `read_write` | `plan_id` (req) | y |
| `stripe.pause_subscription` | Pause a subscription so it stops invoicing until resumed | `read_write` | `subscription_id` (req), `bill_for`, `invoicing_behavior`, `type`, `idempotency_key` | y |
| `stripe.migrate_subscription` | Upgrade a subscription's billing mode, e.g. to flexible | `read_write` | `subscription_id` (req), `billing_mode` (req), `idempotency_key` | y |
| `stripe.create_terminal_onboarding_link` | Create a Tap to Pay on iPhone onboarding link | `read_write` | `link_type` (req), `link_options` (req), `on_behalf_of` | y |
| `stripe.succeed_test_terminal_input_collection` | Simulate a customer completing collect_inputs on a simulated reader (test mode) | `read_write` | `reader_id` (req), `skip_non_required_inputs` | y |
| `stripe.timeout_test_terminal_input_collection` | Simulate collect_inputs timing out on a simulated reader (test mode) | `read_write` | `reader_id` (req) | y |
| `stripe.list_payment_records` | List Payment Records for on- and off-Stripe payments, filtered by creation time | `read_only` | `created_after`, `created_before`, paging | n |
| `stripe.get_payment_record` | Fetch a Payment Record for an on- or off-Stripe payment | `read_only` | `payment_record_id` (req) | n |
| `stripe.report_payment` | Record a payment made outside Stripe, e.g. to mark an invoice paid | `read_write` | `amount_requested` (req), `processor_details` (req), `customer_presence`, `outcome`, `initiated_at` (req), `payment_method_details` (req), `canceled`, `customer_details`, `description`, `failed`, `guaranteed`, `metadata`, `shipping_details`, `idempotency_key` (req, auto) | y |
| `stripe.report_payment_attempt` | Record a new attempt on a Payment Record after earlier ones failed | `read_write` | `payment_record_id` (req), `outcome`, `initiated_at` (req), `canceled`, `description`, `failed`, `guaranteed`, `metadata`, `payment_method_details`, `shipping_details`, `idempotency_key` (req, auto) | y |
| `stripe.report_payment_attempt_canceled` | Mark the latest attempt on a Payment Record as canceled | `read_write` | `payment_record_id` (req), `canceled_at` (req), `metadata`, `idempotency_key` | y |
| `stripe.report_payment_attempt_failed` | Mark the latest attempt on a Payment Record as failed | `read_write` | `payment_record_id` (req), `failed_at` (req), `metadata`, `idempotency_key` | y |
| `stripe.report_payment_attempt_guaranteed` | Mark the latest attempt on a Payment Record as guaranteed (paid) | `read_write` | `payment_record_id` (req), `guaranteed_at` (req), `metadata`, `idempotency_key` | y |
| `stripe.report_payment_attempt_informational` | Update a Payment Record's description, customer or shipping details | `read_write` | `payment_record_id` (req), `customer_details`, `description`, `metadata`, `shipping_details`, `idempotency_key` | y |
| `stripe.report_payment_refund` | Record that the latest attempt on a Payment Record was refunded | `read_write` | `payment_record_id` (req), `outcome` (req), `processor_details` (req), `amount`, `initiated_at`, `refunded`, `metadata`, `idempotency_key` (req, auto) | y |
| `stripe.list_payment_attempt_records` | List the attempts on a Payment Record | `read_only` | `payment_record` (req), `limit`, `starting_after` (no `ending_before`) | n |
| `stripe.get_payment_attempt_record` | Fetch one attempt on a Payment Record | `read_only` | `payment_attempt_record_id` (req) | n |
| `stripe.list_v2_accounts` | List Accounts v2 (connected accounts, customers and recipients) | `read_only` | `applied_configurations`, `closed`, `limit`, `page` | n |
| `stripe.get_v2_account` | Fetch an Account v2 with optional sections | `read_only` | `account_id` (req), `include` | n |
| `stripe.create_v2_account` | Create an Account v2 as a merchant, customer or recipient | `read_write` | `account_token`, `configuration`, `contact_email`, `contact_phone`, `dashboard`, `defaults`, `display_name`, `identity`, `include`, `metadata`, `idempotency_key` | y |
| `stripe.update_v2_account` | Change an Account v2's identity, configurations or defaults | `read_write` | `account_id` (req), `account_token`, `configuration`, `contact_email`, `contact_phone`, `dashboard`, `defaults`, `display_name`, `identity`, `include`, `metadata` | y |
| `stripe.close_v2_account` | Close an Account v2; it can no longer be used | `read_write` | `account_id` (req), `applied_configurations` | y |
| `stripe.list_v2_account_persons` | List the persons on an Account v2 | `read_only` | `account_id` (req), `limit`, `page` | n |
| `stripe.get_v2_account_person` | Fetch a person on an Account v2 | `read_only` | `account_id` (req), `person_id` (req) | n |
| `stripe.create_v2_account_person` | Add an owner, director or representative to an Account v2 | `read_write` | `account_id` (req), `additional_addresses`, `additional_names`, `additional_terms_of_service`, `address`, `date_of_birth`, `documents`, `email`, `given_name`, `id_numbers`, `legal_gender`, `metadata`, `nationalities`, `person_token`, `phone`, `political_exposure`, `relationship`, `script_addresses`, `script_names`, `surname`, `idempotency_key` | y |
| `stripe.update_v2_account_person` | Change a person's details on an Account v2 | `read_write` | `account_id` (req), `person_id` (req), `additional_addresses`, `additional_names`, `additional_terms_of_service`, `address`, `date_of_birth`, `documents`, `email`, `given_name`, `id_numbers`, `legal_gender`, `metadata`, `nationalities`, `person_token`, `phone`, `political_exposure`, `relationship`, `script_addresses`, `script_names`, `surname` | y |
| `stripe.delete_v2_account_person` | Remove a person from an Account v2 | `read_write` | `account_id` (req), `person_id` (req) | y |
| `stripe.create_v2_account_link` | Create a single-use onboarding or update link for an Account v2 | `read_write` | `account` (req), `use_case` (req) | y |
| `stripe.create_v2_billing_meter_event` | Report usage to a meter with synchronous validation (v2) | `read_write` | `event_name` (req), `payload` (req), `identifier`, `timestamp`, `idempotency_key` (req, auto) | y |
| `stripe.create_v2_billing_meter_event_adjustment` | Cancel a previously reported v2 meter event | `read_write` | `event_name` (req), `type` (req), `cancel` (req), `idempotency_key` (req, auto) | y |

## Scope options

Stripe OAuth only supports two scopes; granular splits don't exist in the
OAuth grammar. `capabilities.py` is the source of truth.

- `read_only` (default): every list, get, search and preview capability
  that is a GET request, plus `stripe.verify_webhook`.
- `read_write`: every capability that creates, updates, deletes, cancels,
  captures, pays or moves money, plus `stripe.create_invoice_preview`
  (a POST that creates nothing, but read-only tokens can't call POST).

A test asserts that every capability appears under exactly one scope
option and that no destructive capability sits under `read_only`.

## Verify method

**Probe:** `stripe.get_balance` (`GET https://api.stripe.com/v1/balance`). One request, no fallback. It needs only the `read_only` scope and returns even for empty accounts.

**Credentials exercised:** the OAuth2 access token (or restricted API key for direct integrations) in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify. If a `Stripe-Account` header is configured for a Connect platform setup, it's also sent on verify — surfaces "user disconnected the platform" failures at sweep time rather than first capability call.

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (`Stripe-Account` no longer connected to the platform, or restricted-key permissions reduced).
- 429 → `RATE_LIMITED` (transient; Stripe enforces 100 read req/s per account).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Form-encoded POST.** Stripe's API uses form-encoded bodies with
  bracket notation for nested fields. `_form()` in the adapter flattens
  dicts into the correct shape.
- **`Authorization: Bearer <secret_key>`.** Adapter optionally pins a
  version with the `Stripe-Version` header.
- **Idempotency.** Pass `idempotency_key` for safe retries on POSTs;
  Stripe stores responses keyed by it for 24h.
- **Webhook verification** is handled by the platform (see
  `_platform-changes.md` §5), not surfaced per-capability.
- **OAuth-scope vs restricted-key.** OAuth `read_only`/`read_write` is the
  user-facing knob, but for tighter blast radius Stripe also supports
  restricted API keys (e.g. customers-only, refunds-only) — these are
  out-of-band of OAuth and aren't surfaced here.

## Request conventions

- **Path IDs are escaped.** Every ID that goes into a URL path is
  percent-encoded and `.`/`..` are rejected, so a param can't reach a
  different endpoint. The host is fixed to `api.stripe.com`.
- **Money movers always send an `Idempotency-Key`.** Captures, invoice
  payments, credit notes, subscription create/resume, schedule create,
  quote accept, customer balance adjustments, payout reversals, transfer
  reversals, fee refunds, top-ups, meter events (v1 and v2), credit
  grants, Terminal payment processing and refunds, Payment Record reports
  (payment, attempt, refund), Climate orders, cash balance funding and
  Identity redaction require `idempotency_key` in the schema and generate
  a UUID4 when the caller omits it.
  `create_payment_intent`, `confirm_payment_intent`, `create_refund`,
  `create_payout` and `create_transfer` also generate a key when it is
  omitted, so a retried request can't charge or pay out twice. Other
  creates take an optional `idempotency_key`.
- **Pagination.** Lists take `limit` (1 to 100, default 10),
  `starting_after` and `ending_before`, and return the items plus
  `has_more`. Search capabilities take `query`, `limit` and `page` and also
  return `next_page`.
- **v2 endpoints.** `/v2/core/accounts` (and its persons),
  `/v2/core/account_links`, `/v2/core/events`, `/v2/core/event_destinations`
  and `/v2/billing/meter_events` / `meter_event_adjustments` take JSON
  bodies, send `Stripe-Version` (default `2026-09-30.endive`, overridden
  only by a `v2_api_version` credential; the v1 `api_version` pin is not
  applied) and page with `limit` and `page`; results carry
  `next_page` instead of `has_more`. v2 timestamps, including the
  `list_v2_events` `created` filter, are RFC 3339 strings.
- **Non-paginated lists.** `list_report_types` and
  `list_account_capabilities` return everything in one call and ignore
  `limit`.
- **Scrubbed fields.** Webhook endpoint responses drop `secret` (the
  `whsec_...` signing secret) on create, get, update and list. Event
  destinations drop `webhook_endpoint.signing_secret`, and `include` only
  accepts `webhook_endpoint.url`. Identity verification sessions and
  Financial Connections sessions drop `client_secret`; the Identity
  hosted `url` is kept so the person can be sent to it.
- **Links that grant access.** `create_account_link`,
  `create_v2_account_link` and `create_login_link` return short-lived, single-use URLs that let the
  holder onboard or sign in as the connected account. Treat them like
  credentials when passing them on.

## Roadmap

Out of scope: Issuing, Treasury, Capital, Forwarding, Global Payouts and
the v2 money management APIs (need Stripe approval); Sources, Orders,
SKUs, recipients, exchange rates, Apple Pay domains, usage records and the
upcoming-invoice endpoints (deprecated or removed); customer sources
(legacy cards and bank accounts that need tokens); file upload, Terminal
`print_content` and PDF downloads (multipart / binary on
files.stripe.com); creating tokens, v2 account tokens, v2 person tokens or
PaymentMethods from raw card or identity data (client-side
tokenization, PCI scope); ephemeral keys, customer and account sessions,
Financial Connections session creation, Terminal connection tokens and
Apps secrets (they mint client credentials); the v2 meter event session
and stream endpoints (they mint a session token for a high-throughput
stream); downloading report and Sigma result files (binary on
files.stripe.com); Tax associations (need a beta `Stripe-Version` flag);
APIs that are only in private preview, such as Terminal reader gift card
activate, reload, cashout and balance check.
