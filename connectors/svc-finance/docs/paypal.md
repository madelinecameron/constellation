# PayPal Connector Spec

**Provider ID:** `paypal`
**Category:** `CategoryFinance`
**Auth flow:** `FlowGenericOAuth2`

## Summary

Accept payments, manage billing and handle post-sale work on PayPal.
Covers Orders v2, Payments v2 (authorizations, captures, refunds),
Payouts, Transaction Search and balances, Invoicing v2, Catalog Products,
Subscriptions, Customer Disputes, Webhooks, Vault v3 payment tokens,
Add Tracking and Payment Links. Sandbox and live are both reachable from the same OAuth
credentials via a per-call `environment` param; sandbox is the default.

## Provider config

```go
"paypal": {
    ID:              "paypal",
    DisplayName:     "PayPal",
    Description:     "Accept payments and manage orders on PayPal",
    Category:        CategoryFinance,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://www.paypal.com/connect",
    TokenURL:        "https://api-m.paypal.com/v1/oauth2/token",
    ClientIDEnv:     "PAYPAL_CLIENT_ID",
    ClientSecretEnv: "PAYPAL_CLIENT_SECRET",
},
```

## Auth setup

Operator:

1. Create a "Log in with PayPal" / REST app at
   https://developer.paypal.com/dashboard/applications.
2. Set redirect URI to `{host}/v1/integrations/paypal/connect/callback`.
3. Enable the features the agent needs on the app (see Scope options):
   `openid` always, plus the payments, reporting, invoicing,
   subscriptions, disputes, webhooks, vault, tracking and payment links
   URIs as wanted.
4. Capture `client_id` / `client_secret` into `PAYPAL_CLIENT_ID` /
   `PAYPAL_CLIENT_SECRET`.

User: complete OAuth flow. `openid` is mandatory on every authorize call
(it's how PayPal's flow is shaped — "Log in with PayPal").

## Capabilities

| Capability | Description | Required scopes | Params | Destructive |
|---|---|---|---|---|
| `paypal.create_order` | Create an Orders v2 order | `payments/realtimepayment` | `intent`, `amount`, `currency_code`, `purchase_units`, `application_context`, `payment_source`, `request_id`, `environment` | y |
| `paypal.get_order` | Fetch an order | `payments/realtimepayment` | `order_id` (req), `environment` | n |
| `paypal.capture_order` | Capture an APPROVED order (intent=CAPTURE) | `payments/realtimepayment` | `order_id` (req), `request_id`, `environment` | y |
| `paypal.list_transactions` | List transactions in a date range | `reporting/search/read` | `start_date` (req), `end_date` (req), `transaction_id`, `transaction_type`, `fields`, `page_size`, `page`, `transaction_status`, `transaction_amount`, `transaction_currency`, `payment_instrument_type`, `store_id`, `terminal_id`, `balance_affecting_records_only`, `environment` | n |
| `paypal.create_payout` | Send a batch of payouts | `payments/payouts` | `sender_batch_id`, `email_subject`, `email_message`, `items` (req), `environment` | y |
| `paypal.get_payout` | Fetch a payout batch by ID | `payments/payouts` | `batch_id` (req), `environment` | n |
| `paypal.update_order` | Update an order that is not yet captured or authorized | `payments/payment` | `order_id` (req), `operations` (req), `environment` | y |
| `paypal.confirm_order_payment_source` | Attach and confirm a payment source on an order | `payments/payment` | `order_id` (req), `payment_source` (req), `processing_instruction`, `application_context`, `environment` | y |
| `paypal.authorize_order` | Authorize payment for an APPROVED order (intent=AUTHORIZE) | `payments/payment` | `order_id` (req), `payment_source`, `request_id` (req), `environment` | y |
| `paypal.add_order_tracking` | Add shipment tracking to a captured order | `payments/payment` | `order_id` (req), `capture_id` (req), `tracking_number` (req), `carrier` (req), `carrier_name_other`, `notify_payer`, `items`, `environment` | y |
| `paypal.update_order_tracker` | Update or cancel a tracker on an order | `payments/payment` | `order_id` (req), `tracker_id` (req), `operations` (req), `environment` | y |
| `paypal.get_authorization` | Fetch an authorized payment | `payments/payment/authcapture` | `authorization_id` (req), `environment` | n |
| `paypal.capture_authorization` | Capture an authorized payment | `payments/payment/authcapture` | `authorization_id` (req), `amount`, `currency_code`, `final_capture`, `invoice_id`, `note_to_payer`, `soft_descriptor`, `request_id` (req), `environment` | y |
| `paypal.reauthorize_authorization` | Reauthorize an authorized payment after the honor period | `payments/payment/authcapture` | `authorization_id` (req), `amount`, `currency_code`, `request_id` (req), `environment` | y |
| `paypal.void_authorization` | Void an authorized payment so it can no longer be captured | `payments/payment/authcapture` | `authorization_id` (req), `request_id` (req), `environment` | y |
| `paypal.get_capture` | Fetch a captured payment | `payments/payment/authcapture` | `capture_id` (req), `environment` | n |
| `paypal.refund_capture` | Refund a captured payment in full or in part | `payments/refund` | `capture_id` (req), `amount`, `currency_code`, `invoice_id`, `custom_id`, `note_to_payer`, `request_id` (req), `environment` | y |
| `paypal.get_refund` | Fetch a refund | `payments/refund` | `refund_id` (req), `environment` | n |
| `paypal.get_payout_item` | Fetch a single payout item | `payments/payouts` | `payout_item_id` (req), `environment` | n |
| `paypal.cancel_payout_item` | Cancel an unclaimed payout item and return the funds | `payments/payouts` | `payout_item_id` (req), `environment` | y |
| `paypal.get_balances` | List account balances by currency | `reporting/balances/read` | `as_of_time`, `currency_code`, `environment` | n |
| `paypal.get_balance_net_summary` | Summarize opening and closing balances and net activity for a date range | `reporting/dataapiserv/balance-net-activity/read` | `from_date` (req), `to_date` (req), `locale`, `environment` | n |
| `paypal.get_daily_summary` | Summarize activity per day and currency for a date range | `reporting/dataapiserv/daily/read` | `from_date` (req), `to_date` (req), `locale`, `environment` | n |
| `paypal.get_userinfo` | Fetch the connected PayPal account's profile | `openid` | `environment` | n |
| `paypal.list_invoices` | List invoices page by page, with optional totals | `invoicing/invoices/read` | `page`, `page_size`, `total_required`, `fields`, `environment` | n |
| `paypal.search_invoices` | Search invoices by recipient, status, amount or dates | `invoicing/invoices/read` | `recipient_email`, `recipient_first_name`, `recipient_last_name`, `recipient_business_name`, `invoice_number`, `status`, `reference`, `currency_code`, `memo`, `archived`, `fields`, `total_amount_range`, `invoice_date_range`, `due_date_range`, `payment_date_range`, `creation_date_range`, `page`, `page_size`, `total_required`, `environment` | n |
| `paypal.get_invoice` | Fetch an invoice | `invoicing/invoices/read` | `invoice_id` (req, x-enum-from: list_invoices), `environment` | n |
| `paypal.create_invoice` | Create a draft invoice | `invoicing/invoices/readwrite` | `detail` (req), `invoicer`, `primary_recipients`, `additional_recipients`, `items`, `configuration`, `amount`, `environment` | y |
| `paypal.update_invoice` | Replace an invoice with a full new version | `invoicing/invoices/readwrite` | `invoice_id` (req, x-enum-from: list_invoices), `detail` (req), `invoicer`, `primary_recipients`, `additional_recipients`, `items`, `configuration`, `amount`, `send_to_recipient`, `send_to_invoicer`, `environment` | y |
| `paypal.delete_invoice` | Delete a draft or scheduled invoice | `invoicing/invoices/readwrite` | `invoice_id` (req, x-enum-from: list_invoices), `environment` | y |
| `paypal.send_invoice` | Send a draft invoice to its recipients | `invoicing/invoices/readwrite` | `invoice_id` (req, x-enum-from: list_invoices), `subject`, `note`, `send_to_invoicer`, `send_to_recipient`, `additional_recipients`, `environment` | y |
| `paypal.remind_invoice` | Send a payment reminder for an invoice | `invoicing/invoices/readwrite` | `invoice_id` (req, x-enum-from: list_invoices), `subject`, `note`, `send_to_invoicer`, `send_to_recipient`, `additional_recipients`, `environment` | y |
| `paypal.cancel_invoice` | Cancel a sent invoice | `invoicing/invoices/readwrite` | `invoice_id` (req, x-enum-from: list_invoices), `subject`, `note`, `send_to_invoicer`, `send_to_recipient`, `additional_recipients`, `environment` | y |
| `paypal.record_invoice_payment` | Record a payment received outside PayPal on an invoice | `invoicing/invoices/readwrite` | `invoice_id` (req, x-enum-from: list_invoices), `method` (req), `payment_date`, `amount`, `currency_code`, `note`, `payment_id`, `environment` | y |
| `paypal.delete_invoice_payment` | Delete an external payment recorded on an invoice | `invoicing/invoices/readwrite` | `invoice_id` (req, x-enum-from: list_invoices), `transaction_id` (req), `environment` | y |
| `paypal.record_invoice_refund` | Record a refund made outside PayPal on an invoice | `invoicing/invoices/readwrite` | `invoice_id` (req, x-enum-from: list_invoices), `method` (req), `refund_date`, `amount`, `currency_code`, `environment` | y |
| `paypal.delete_invoice_refund` | Delete an external refund recorded on an invoice | `invoicing/invoices/readwrite` | `invoice_id` (req, x-enum-from: list_invoices), `transaction_id` (req), `environment` | y |
| `paypal.generate_invoice_qr_code` | Generate a QR code PNG (base64) for paying an invoice | `invoicing/invoices/readwrite` | `invoice_id` (req, x-enum-from: list_invoices), `width`, `height`, `action`, `environment` | n |
| `paypal.generate_invoice_number` | Reserve the next invoice number in sequence | `invoicing/invoices/readwrite` | `environment` | y |
| `paypal.list_invoice_conditional_rules` | List conditional rules, such as early payment discounts, on an invoice | `invoicing/invoices/read` | `invoice_id` (req, x-enum-from: list_invoices), `environment` | n |
| `paypal.get_invoice_conditional_rule` | Fetch one conditional rule on an invoice | `invoicing/invoices/read` | `invoice_id` (req, x-enum-from: list_invoices), `conditional_rule_id` (req), `environment` | n |
| `paypal.list_invoice_templates` | List saved invoice templates, including the default one | `invoicing/invoices/read` | `page`, `page_size`, `fields`, `environment` | n |
| `paypal.get_invoice_template` | Fetch an invoice template | `invoicing/invoices/read` | `template_id` (req, x-enum-from: list_invoice_templates), `environment` | n |
| `paypal.create_invoice_template` | Save reusable invoice defaults as a new template | `invoicing/invoices/readwrite` | `name` (req), `default_template`, `template_info`, `settings`, `unit_of_measure`, `environment` | y |
| `paypal.update_invoice_template` | Replace an invoice template | `invoicing/invoices/readwrite` | `template_id` (req, x-enum-from: list_invoice_templates), `name` (req), `default_template`, `template_info`, `settings`, `unit_of_measure`, `environment` | y |
| `paypal.delete_invoice_template` | Delete an invoice template so it is no longer offered for new invoices | `invoicing/invoices/readwrite` | `template_id` (req, x-enum-from: list_invoice_templates), `environment` | y |
| `paypal.list_products` | List catalog products | `subscriptions` | `page`, `page_size`, `total_required`, `environment` | n |
| `paypal.get_product` | Fetch a catalog product | `subscriptions` | `product_id` (req, x-enum-from: list_products), `environment` | n |
| `paypal.create_product` | Create a catalog product for billing plans | `subscriptions` | `name` (req), `type` (req), `id`, `description`, `category`, `image_url`, `home_url`, `request_id`, `environment` | y |
| `paypal.update_product` | Update a catalog product | `subscriptions` | `product_id` (req, x-enum-from: list_products), `operations` (req), `environment` | y |
| `paypal.list_plans` | List billing plans | `subscriptions` | `product_id` (x-enum-from: list_products), `page`, `page_size`, `total_required`, `environment` | n |
| `paypal.get_plan` | Fetch a billing plan | `subscriptions` | `plan_id` (req, x-enum-from: list_plans), `environment` | n |
| `paypal.create_plan` | Create a billing plan for a catalog product | `subscriptions` | `product_id` (req, x-enum-from: list_products), `name` (req), `billing_cycles` (req), `payment_preferences` (req), `status`, `description`, `taxes`, `quantity_supported`, `request_id`, `environment` | y |
| `paypal.update_plan` | Update a billing plan | `subscriptions` | `plan_id` (req, x-enum-from: list_plans), `operations` (req), `environment` | y |
| `paypal.activate_plan` | Activate a billing plan | `subscriptions` | `plan_id` (req, x-enum-from: list_plans), `environment` | y |
| `paypal.deactivate_plan` | Deactivate a billing plan | `subscriptions` | `plan_id` (req, x-enum-from: list_plans), `environment` | y |
| `paypal.update_plan_pricing` | Change pricing for a billing plan's cycles | `subscriptions` | `plan_id` (req, x-enum-from: list_plans), `pricing_schemes` (req), `environment` | y |
| `paypal.list_subscriptions` | List subscriptions, filtered by plan, status or dates | `subscriptions` | `plan_ids`, `statuses`, `created_after`, `created_before`, `status_updated_after`, `status_updated_before`, `page`, `page_size`, `environment` | n |
| `paypal.get_subscription` | Fetch a subscription | `subscriptions` | `subscription_id` (req, x-enum-from: list_subscriptions), `fields`, `environment` | n |
| `paypal.create_subscription` | Create a subscription that the subscriber must approve | `subscriptions` | `plan_id` (req, x-enum-from: list_plans), `start_time`, `quantity`, `shipping_amount`, `subscriber`, `auto_renewal`, `application_context`, `custom_id`, `plan`, `request_id`, `environment` | y |
| `paypal.update_subscription` | Patch subscription fields, such as custom_id, shipping or auto-renewal | `subscriptions` | `subscription_id` (req, x-enum-from: list_subscriptions), `operations` (req), `environment` | y |
| `paypal.revise_subscription` | Change a subscription's plan or quantity | `subscriptions` | `subscription_id` (req, x-enum-from: list_subscriptions), `plan_id` (x-enum-from: list_plans), `quantity`, `shipping_amount`, `shipping_address`, `application_context`, `plan`, `environment` | y |
| `paypal.suspend_subscription` | Pause billing on an active subscription until it is reactivated | `subscriptions` | `subscription_id` (req, x-enum-from: list_subscriptions), `reason` (req), `environment` | y |
| `paypal.cancel_subscription` | Cancel a subscription permanently; billing stops and it cannot be reactivated | `subscriptions` | `subscription_id` (req, x-enum-from: list_subscriptions), `reason` (req), `environment` | y |
| `paypal.activate_subscription` | Reactivate a suspended subscription | `subscriptions` | `subscription_id` (req, x-enum-from: list_subscriptions), `reason`, `environment` | y |
| `paypal.capture_subscription` | Charge a subscription's outstanding balance | `subscriptions` | `subscription_id` (req, x-enum-from: list_subscriptions), `note` (req), `amount` (req), `currency_code`, `request_id` (req), `environment` | y |
| `paypal.list_subscription_transactions` | List payments made on a subscription | `subscriptions` | `subscription_id` (req, x-enum-from: list_subscriptions), `start_time` (req), `end_time` (req), `environment` | n |
| `paypal.list_disputes` | List disputes, filtered by transaction, state or dates | `disputes/read-seller` | `disputed_transaction_id`, `dispute_state`, `start_time`, `create_time_after`, `create_time_before`, `update_time_after`, `update_time_before`, `page_size`, `next_page_token`, `environment` | n |
| `paypal.get_dispute` | Fetch a dispute with its messages, offers and allowed responses | `disputes/read-seller` | `dispute_id` (req, x-enum-from: list_disputes), `environment` | n |
| `paypal.update_dispute` | Update a dispute, such as adding a note | `disputes/update-seller` | `dispute_id` (req, x-enum-from: list_disputes), `operations` (req), `environment` | y |
| `paypal.provide_dispute_evidence` | Submit evidence such as tracking or refund IDs on a dispute | `disputes/update-seller` | `dispute_id` (req, x-enum-from: list_disputes), `evidences` (req), `return_shipping_address`, `environment` | y |
| `paypal.appeal_dispute` | Appeal a resolved dispute with new evidence | `disputes/update-seller` | `dispute_id` (req, x-enum-from: list_disputes), `evidences` (req), `environment` | y |
| `paypal.accept_dispute_claim` | Accept liability for a claim; PayPal refunds the buyer from your balance | `disputes/update-seller` | `dispute_id` (req, x-enum-from: list_disputes), `note` (req), `accept_claim_type`, `accept_claim_reason`, `refund_amount`, `currency_code`, `invoice_id`, `return_shipping_address`, `environment` | y |
| `paypal.make_dispute_offer` | Offer the buyer a refund or replacement to resolve a dispute | `disputes/update-seller` | `dispute_id` (req, x-enum-from: list_disputes), `note` (req), `offer_type` (req), `offer_amount`, `currency_code`, `invoice_id`, `return_shipping_address`, `environment` | y |
| `paypal.send_dispute_message` | Send a message to the other party while a dispute is an inquiry | `disputes/update-seller` | `dispute_id` (req, x-enum-from: list_disputes), `message` (req), `environment` | y |
| `paypal.acknowledge_dispute_return` | Acknowledge that the buyer returned the item | `disputes/update-seller` | `dispute_id` (req, x-enum-from: list_disputes), `note`, `acknowledgement_type`, `environment` | y |
| `paypal.provide_dispute_supporting_info` | Send supporting notes to PayPal for a dispute under review | `disputes/update-seller` | `dispute_id` (req, x-enum-from: list_disputes), `notes` (req), `environment` | y |
| `paypal.escalate_dispute` | Escalate an inquiry to a PayPal claim (buyer) | `disputes/update-buyer` | `dispute_id` (req, x-enum-from: list_disputes), `note` (req), `buyer_escalation_reason`, `environment` | y |
| `paypal.accept_dispute_offer` | Accept the merchant's offer to resolve a dispute (buyer) | `disputes/update-buyer` | `dispute_id` (req, x-enum-from: list_disputes), `note`, `environment` | y |
| `paypal.deny_dispute_offer` | Deny the merchant's offer to resolve a dispute (buyer) | `disputes/update-buyer` | `dispute_id` (req, x-enum-from: list_disputes), `note` (req), `environment` | y |
| `paypal.list_webhooks` | List webhooks registered for your app or account | `applications/webhooks` | `anchor_type`, `environment` | n |
| `paypal.get_webhook` | Fetch a webhook | `applications/webhooks` | `webhook_id` (req, x-enum-from: list_webhooks), `environment` | n |
| `paypal.create_webhook` | Register a webhook URL for event types | `applications/webhooks` | `url` (req), `event_types` (req), `environment` | y |
| `paypal.update_webhook` | Change a webhook's URL or event types | `applications/webhooks` | `webhook_id` (req, x-enum-from: list_webhooks), `operations` (req), `environment` | y |
| `paypal.delete_webhook` | Delete a webhook so PayPal stops sending events to its URL | `applications/webhooks` | `webhook_id` (req, x-enum-from: list_webhooks), `environment` | y |
| `paypal.list_webhook_subscriptions` | List the event types a webhook is subscribed to | `applications/webhooks` | `webhook_id` (req, x-enum-from: list_webhooks), `environment` | n |
| `paypal.list_webhook_event_types` | List every webhook event type PayPal supports | `applications/webhooks` | `environment` | n |
| `paypal.list_webhook_events` | List webhook event notifications | `applications/webhooks` | `page_size`, `start_time`, `end_time`, `transaction_id`, `event_type`, `environment` | n |
| `paypal.get_webhook_event` | Fetch a webhook event notification | `applications/webhooks` | `event_id` (req, x-enum-from: list_webhook_events), `environment` | n |
| `paypal.resend_webhook_event` | Resend a webhook event notification | `applications/webhooks` | `event_id` (req, x-enum-from: list_webhook_events), `webhook_ids`, `environment` | y |
| `paypal.verify_webhook_signature` | Verify a received webhook's signature with PayPal | `applications/webhooks` | `auth_algo` (req), `cert_url` (req), `transmission_id` (req), `transmission_sig` (req), `transmission_time` (req), `webhook_id` (req), `webhook_event` (req), `environment` | n |
| `paypal.simulate_webhook_event` | Send a sample webhook event to a webhook or URL | `applications/webhooks` | `event_type` (req), `webhook_id`, `url`, `resource_version`, `environment` | y |
| `paypal.list_webhook_lookups` | List webhook lookups that tie your app to an account | `applications/webhooks` | `environment` | n |
| `paypal.get_webhook_lookup` | Fetch a webhook lookup | `applications/webhooks` | `lookup_id` (req, x-enum-from: list_webhook_lookups), `environment` | n |
| `paypal.create_webhook_lookup` | Tie your app to the account so its non-app events reach your webhooks | `applications/webhooks` | `environment` | y |
| `paypal.delete_webhook_lookup` | Delete a webhook lookup, unlinking a merchant account from the app's webhooks | `applications/webhooks` | `lookup_id` (req, x-enum-from: list_webhook_lookups), `environment` | y |
| `paypal.list_payment_tokens` | List a customer's saved payment methods | `vault/payment-tokens/readwrite` | `customer_id` (req), `page`, `page_size`, `total_required`, `environment` | n |
| `paypal.get_payment_token` | Fetch a saved payment method | `vault/payment-tokens/readwrite` | `payment_token_id` (req), `environment` | n |
| `paypal.create_payment_token` | Save a payment method from an approved setup token | `vault/payment-tokens/readwrite` | `payment_source` (req), `customer`, `request_id`, `environment` | y |
| `paypal.delete_payment_token` | Delete a saved payment method | `vault/payment-tokens/readwrite` | `payment_token_id` (req), `environment` | y |
| `paypal.create_setup_token` | Start saving a payment method; returns an approval link for PayPal | `vault/payment-tokens/read` | `payment_source` (req), `customer`, `request_id`, `environment` | y |
| `paypal.get_setup_token` | Fetch a setup token's status | `vault/payment-tokens/read` | `setup_token_id` (req), `environment` | n |
| `paypal.add_shipping_trackers` | Add shipment tracking to one or more PayPal transactions | `shipping/trackers/readwrite` | `trackers` (req), `environment` | y |
| `paypal.list_shipping_trackers` | List shipment trackers for a PayPal transaction | `shipping/trackers/read` | `transaction_id` (req), `tracking_number`, `environment` | n |
| `paypal.get_shipping_tracker` | Fetch a shipment tracker | `shipping/trackers/read` | `tracker_id` (req), `environment` | n |
| `paypal.update_shipping_tracker` | Replace a shipment tracker, such as to mark it delivered | `shipping/trackers/readwrite` | `tracker_id` (req), `transaction_id` (req), `tracking_number`, `status` (req), `carrier`, `carrier_name_other`, `tracking_number_type`, `tracking_url`, `shipment_date`, `notify_buyer`, `environment` | y |
| `paypal.add_shipping_tracker` | Add shipment tracking to a single PayPal transaction | `shipping/trackers/readwrite` | `transaction_id` (req), `tracking_number`, `status` (req), `carrier`, `carrier_name_other`, `tracking_number_type`, `tracking_url`, `shipment_date`, `notify_buyer`, `environment` | y |
| `paypal.list_payment_links` | List payment links on the account, page by page via next_page_token | `checkout/payment-resources/read` | `page_size`, `page_token`, `total_required`, `environment` | n |
| `paypal.get_payment_link` | Fetch a PayPal payment link and its URL | `checkout/payment-resources/read` | `payment_link_id` (req, x-enum-from: list_payment_links), `environment` | n |
| `paypal.create_payment_link` | Create a shareable PayPal payment link for a purchase | `checkout/payment-resources/readwrite` | `line_items` (req), `return_url`, `integration_mode`, `type`, `reusable`, `request_id`, `environment` | y |
| `paypal.update_payment_link` | Replace a PayPal payment link's items and settings | `checkout/payment-resources/readwrite` | `payment_link_id` (req, x-enum-from: list_payment_links), `line_items` (req), `return_url`, `integration_mode`, `type`, `reusable`, `environment` | y |
| `paypal.delete_payment_link` | Delete a PayPal payment link so it can no longer be paid | `checkout/payment-resources/readwrite` | `payment_link_id` (req, x-enum-from: list_payment_links), `environment` | y |

## Scope options

PayPal uses URI-formatted scope strings on top of `openid`.

```python
{
    "scope": "openid",
    "label": "Identify your PayPal account (required)",
    "default": True,
    "capabilities": ["<all>"],
}
{
    "scope": "https://uri.paypal.com/services/payments/realtimepayment",
    "label": "Create and capture PayPal orders",
    "default": True,
    "capabilities": ["paypal.create_order", "paypal.get_order", "paypal.capture_order"],
}
{
    "scope": "https://uri.paypal.com/services/reporting/search/read",
    "label": "Read PayPal transactions",
    "default": True,
    "capabilities": ["paypal.list_transactions"],
}
{
    "scope": "https://uri.paypal.com/payments/payouts",
    "label": "Send PayPal payouts (mass payments)",
    "default": False,
    "capabilities": [
        "paypal.create_payout",
        "paypal.get_payout",
        "paypal.get_payout_item",
        "paypal.cancel_payout_item",
    ],
}
{
    "scope": "https://uri.paypal.com/services/payments/payment",
    "label": "Update, authorize and track PayPal orders",
    "default": True,
    "capabilities": [
        "paypal.update_order",
        "paypal.confirm_order_payment_source",
        "paypal.authorize_order",
        "paypal.add_order_tracking",
        "paypal.update_order_tracker",
    ],
}
{
    "scope": "https://uri.paypal.com/services/payments/payment/authcapture",
    "label": "Capture, reauthorize and void authorized payments",
    "default": False,
    "capabilities": [
        "paypal.get_authorization",
        "paypal.capture_authorization",
        "paypal.reauthorize_authorization",
        "paypal.void_authorization",
        "paypal.get_capture",
    ],
}
{
    "scope": "https://uri.paypal.com/services/payments/refund",
    "label": "Refund captured PayPal payments",
    "default": False,
    "capabilities": ["paypal.refund_capture", "paypal.get_refund"],
}
{
    "scope": "https://uri.paypal.com/services/reporting/balances/read",
    "label": "Read PayPal account balances",
    "default": True,
    "capabilities": ["paypal.get_balances"],
}
{
    "scope": "https://uri.paypal.com/services/reporting/dataapiserv/balance-net-activity/read",
    "label": "Read PayPal balance and net activity summaries",
    "default": False,
    "capabilities": ["paypal.get_balance_net_summary"],
}
{
    "scope": "https://uri.paypal.com/services/reporting/dataapiserv/daily/read",
    "label": "Read PayPal daily activity summaries",
    "default": False,
    "capabilities": ["paypal.get_daily_summary"],
}
{
    "scope": "https://uri.paypal.com/services/invoicing/invoices/read",
    "label": "Read PayPal invoices and templates",
    "default": False,
    "capabilities": [
        "paypal.list_invoices",
        "paypal.search_invoices",
        "paypal.get_invoice",
        "paypal.list_invoice_conditional_rules",
        "paypal.get_invoice_conditional_rule",
        "paypal.list_invoice_templates",
        "paypal.get_invoice_template",
    ],
}
{
    "scope": "https://uri.paypal.com/services/invoicing/invoices/readwrite",
    "label": "Create, send and manage PayPal invoices",
    "default": False,
    "capabilities": [
        "paypal.create_invoice",
        "paypal.update_invoice",
        "paypal.delete_invoice",
        "paypal.send_invoice",
        "paypal.remind_invoice",
        "paypal.cancel_invoice",
        "paypal.record_invoice_payment",
        "paypal.delete_invoice_payment",
        "paypal.record_invoice_refund",
        "paypal.delete_invoice_refund",
        "paypal.generate_invoice_qr_code",
        "paypal.generate_invoice_number",
        "paypal.create_invoice_template",
        "paypal.update_invoice_template",
        "paypal.delete_invoice_template",
    ],
}
{
    "scope": "https://uri.paypal.com/services/subscriptions",
    "label": "Manage PayPal catalog products, plans and subscriptions",
    "default": False,
    "capabilities": [
        "paypal.list_products",
        "paypal.get_product",
        "paypal.create_product",
        "paypal.update_product",
        "paypal.list_plans",
        "paypal.get_plan",
        "paypal.create_plan",
        "paypal.update_plan",
        "paypal.activate_plan",
        "paypal.deactivate_plan",
        "paypal.update_plan_pricing",
        "paypal.list_subscriptions",
        "paypal.get_subscription",
        "paypal.create_subscription",
        "paypal.update_subscription",
        "paypal.revise_subscription",
        "paypal.suspend_subscription",
        "paypal.cancel_subscription",
        "paypal.activate_subscription",
        "paypal.capture_subscription",
        "paypal.list_subscription_transactions",
    ],
}
{
    "scope": "https://uri.paypal.com/services/disputes/read-seller",
    "label": "Read PayPal disputes (seller)",
    "default": False,
    "capabilities": ["paypal.list_disputes", "paypal.get_dispute"],
}
{
    "scope": "https://uri.paypal.com/services/disputes/update-seller",
    "label": "Respond to PayPal disputes as the seller",
    "default": False,
    "capabilities": [
        "paypal.update_dispute",
        "paypal.provide_dispute_evidence",
        "paypal.appeal_dispute",
        "paypal.accept_dispute_claim",
        "paypal.make_dispute_offer",
        "paypal.send_dispute_message",
        "paypal.acknowledge_dispute_return",
        "paypal.provide_dispute_supporting_info",
    ],
}
{
    "scope": "https://uri.paypal.com/services/disputes/update-buyer",
    "label": "Respond to PayPal disputes as the buyer",
    "default": False,
    "capabilities": [
        "paypal.escalate_dispute",
        "paypal.accept_dispute_offer",
        "paypal.deny_dispute_offer",
    ],
}
{
    "scope": "https://uri.paypal.com/services/applications/webhooks",
    "label": "Manage PayPal webhooks and webhook events",
    "default": False,
    "capabilities": [
        "paypal.list_webhooks",
        "paypal.get_webhook",
        "paypal.create_webhook",
        "paypal.update_webhook",
        "paypal.delete_webhook",
        "paypal.list_webhook_subscriptions",
        "paypal.list_webhook_event_types",
        "paypal.list_webhook_events",
        "paypal.get_webhook_event",
        "paypal.resend_webhook_event",
        "paypal.verify_webhook_signature",
        "paypal.simulate_webhook_event",
        "paypal.list_webhook_lookups",
        "paypal.get_webhook_lookup",
        "paypal.create_webhook_lookup",
        "paypal.delete_webhook_lookup",
    ],
}
{
    "scope": "https://uri.paypal.com/services/vault/payment-tokens/read",
    "label": "Start saving payment methods (setup tokens)",
    "default": False,
    "capabilities": ["paypal.create_setup_token", "paypal.get_setup_token"],
}
{
    "scope": "https://uri.paypal.com/services/vault/payment-tokens/readwrite",
    "label": "Read, save and delete saved payment methods",
    "default": False,
    "capabilities": [
        "paypal.list_payment_tokens",
        "paypal.get_payment_token",
        "paypal.create_payment_token",
        "paypal.delete_payment_token",
    ],
}
{
    "scope": "https://uri.paypal.com/services/shipping/trackers/read",
    "label": "Read shipment tracking on PayPal transactions",
    "default": False,
    "capabilities": ["paypal.list_shipping_trackers", "paypal.get_shipping_tracker"],
}
{
    "scope": "https://uri.paypal.com/services/shipping/trackers/readwrite",
    "label": "Add and update shipment tracking on PayPal transactions",
    "default": False,
    "capabilities": [
        "paypal.add_shipping_trackers",
        "paypal.update_shipping_tracker",
        "paypal.add_shipping_tracker",
    ],
}
{
    "scope": "https://uri.paypal.com/services/checkout/payment-resources/read",
    "label": "Read PayPal payment links",
    "default": False,
    "capabilities": ["paypal.list_payment_links", "paypal.get_payment_link"],
}
{
    "scope": "https://uri.paypal.com/services/checkout/payment-resources/readwrite",
    "label": "Create, edit and delete PayPal payment links",
    "default": False,
    "capabilities": [
        "paypal.create_payment_link",
        "paypal.update_payment_link",
        "paypal.delete_payment_link",
    ],
}
```

## Verify method

**Probe:** `paypal.get_userinfo` (`GET /v1/identity/oauth2/userinfo?schema=paypalv1.1`), which needs only `openid`. `verify()` runs this one capability; no other capability is tried.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify (PayPal access tokens are 9h-lived but always include `expires_in`).

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (scope reduced or app revoked).
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **`openid` is mandatory.** PayPal's authorize endpoint requires it on
  every flow, since this is "Log in with PayPal" plumbing — service
  permissions are layered on via URI-formatted scopes.
- **No token refresh.** Adapter takes a Bearer `access_token` from
  `credentials.access_token` and trusts the caller to re-mint when
  expired (PayPal tokens last ~9h).
- **Idempotency** via the `PayPal-Request-Id` header. Adapter wires
  `request_id` from params into the header on `create_order` and
  `capture_order`. `authorize_order`, `capture_authorization`,
  `reauthorize_authorization`, `void_authorization`, `refund_capture`,
  `capture_subscription` and `create_payment_link` always send it,
  generating a UUID4 when `request_id` is omitted. Product, plan, subscription and vault creates
  accept an optional `request_id`.
- **Disputes.** Actions PayPal defines as multipart (evidence, appeal,
  accept claim, message, return acknowledgement, supporting info) send the
  JSON payload as the `input` part. File attachments are not supported.
  PayPal accepts `escalate` with either `update-seller` or
  `update-buyer`, but `required_scopes` cannot express "either", so
  `escalate_dispute` is limited to buyer connections (`update-buyer`), next
  to the other buyer actions (`accept_dispute_offer`, `deny_dispute_offer`).
- **Payment links** are PayPal "payment resources". Only
  `integration_mode=LINK`, `type=BUY_NOW` and `reusable=MULTIPLE` exist
  today, so the adapter defaults the first two. `update_payment_link` is a
  full replace (PUT): send every line item, not just the changed ones.
  `list_payment_links` returns `next_page_token`; pass it back as
  `page_token`.
- **Invoice QR codes** come back as a base64 PNG string in
  `qr_code_base64`.
- **Path IDs** (order, authorization, capture, refund, payout item, ...)
  must match `[A-Za-z0-9_-]{1,128}`; anything else is rejected before a
  request is made.
- **Patch capabilities** (`update_order`, `update_order_tracker`, ...)
  take `operations`, a JSON Patch list of `{op, path, value, from}`.
- **Sandbox = `api-m.sandbox.paypal.com`**, live = `api-m.paypal.com`.
  Adapter routes on `environment` (default `sandbox`).
- **`amount` convenience.** Schema allows a single `amount` +
  `currency_code` shortcut that the adapter wraps into a single-purchase
  `purchase_units[0]` — full nested form is also accepted.

## Not covered

- **Deprecated APIs:** Payments v1 (`/v1/payments/payment`, sales),
  Billing Agreements v1, Invoicing v1, Payment Experience web profiles and
  Vault v2. Orders v2, Payments v2, Invoicing v2 and Vault v3 replace them.
- **Partner-only APIs:** Partner Referrals, Managed Accounts and
  Referenced Payouts need PayPal partner approval.
- **PayPal-internal scope:** recurring invoices, invoice and recurring
  invoice conditional rule writes, auto-reminder configuration and
  `cancel-reminders` all require `invoicing/internal` on top of
  `invoices/readwrite`. Conditional rule reads only need `invoices/read`
  and are covered.
- **Sandbox simulation:** dispute `adjudicate` and `require-evidence`.
- **Server callbacks:** `order-update-callback` and the callback cert
  fetch are called by PayPal, not by clients.
- **File uploads** on dispute evidence and messages.
- **Limited-release:** `find-eligible-methods` (Payments-Ready).
