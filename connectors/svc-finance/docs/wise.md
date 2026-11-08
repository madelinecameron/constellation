# Wise Connector Spec

**Provider ID:** `wise`
**Category:** `CategoryFinance`
**Auth flow:** `FlowGenericOAuth2`

## Summary

Manage Wise (formerly TransferWise) multi-currency accounts and transfers —
list profiles, balances, recipients, and transfers; create exchange quotes.
Wise's transfer flow is multi-step (quote → recipient → transfer → fund);
this connector exposes the building blocks, not a one-shot send.

## Provider config

```go
"wise": {
    ID:              "wise",
    DisplayName:     "Wise",
    Description:     "Manage multi-currency accounts and transfers via Wise",
    Category:        CategoryFinance,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://wise.com/oauth/authorize",
    TokenURL:        "https://api.transferwise.com/oauth/token",
    ClientIDEnv:     "WISE_CLIENT_ID",
    ClientSecretEnv: "WISE_CLIENT_SECRET",
},
```

## Auth setup

Operator:

1. Onboard the platform as a Wise partner (out-of-band — there is no
   self-serve developer signup for Wise OAuth). Wise issues
   `client_id` / `client_secret` and pre-negotiates the capabilities your
   app can use.
2. Set redirect URI to `{host}/v1/integrations/wise/connect/callback`.
3. Capture creds into `WISE_CLIENT_ID` / `WISE_CLIENT_SECRET`.

User: complete OAuth flow.

## Capabilities

| Capability | Description | Required scopes | Params | Destructive |
|---|---|---|---|---|
| `wise.list_profiles` | Personal/business profiles | (none — pre-negotiated) | `environment` | n |
| `wise.get_profile` | Single profile | (none) | `profile_id` (req) (x-enum-from: list_profiles), `environment` | n |
| `wise.list_balances` | Multi-currency balances for a profile | (none) | `profile_id` (req) (x-enum-from: list_profiles), `types` (default `STANDARD`), `environment` | n |
| `wise.get_balance_statement` | Balance statement (transactions) | (none) | `profile_id` (req) (x-enum-from: list_profiles) + `balance_id` (req) (x-enum-from: list_balances), `interval_start`+`interval_end` (req), `type` (FLAT/COMPACT/PDF), `environment` | n |
| `wise.create_quote` | Exchange quote (source or target amount) | (none) | `profile_id` (req) (x-enum-from: list_profiles) + `source_currency`+`target_currency` (req), `source_amount` or `target_amount`, `pay_out`, `preferred_pay_in`, `target_account` (x-enum-from: list_recipients), `payment_metadata`, `environment` | n |
| `wise.get_quote` | Single quote | (none) | `profile_id` (req) (x-enum-from: list_profiles) + `quote_id` (req), `environment` | n |
| `wise.list_recipients` | Recipients (target accounts) | (none) | `profile_id` (req) (x-enum-from: list_profiles), `currency`, `environment` | n |
| `wise.get_recipient` | Single recipient | (none) | `recipient_id` (req) (x-enum-from: list_recipients), `environment` | n |
| `wise.get_recipient_requirements` | Required fields per currency/recipient type | (none) | `source_currency`+`target_currency`+`source_amount` (req), `environment` | n |
| `wise.create_recipient` | Create a recipient account | (none) | `profile_id` (req) (x-enum-from: list_profiles), `currency` (req), `type` (req), `account_holder_name` (req), `details` (req, per requirements), `confirm` (req, bool), `environment` | y |
| `wise.list_transfers` | Transfers | (none) | `profile` (x-enum-from: list_profiles), `status`, `source_currency`, `target_currency`, `created_date_start`, `created_date_end`, `limit` (≤1000), `offset`, `environment` | n |
| `wise.get_transfer` | Single transfer | (none) | `transfer_id` (req) (x-enum-from: list_transfers), `environment` | n |
| `wise.list_transfer_requirements` | Transfer-time required fields | (none) | `target_account`+`quote_uuid` (req), `environment` | n |
| `wise.create_transfer` | Create a transfer (money movement) | (none) | `target_account` (req) (x-enum-from: list_recipients), `quote_uuid` (req), `customer_transaction_id` (req), `details` (reference, transferPurpose, sourceOfFunds), `confirm` (req, bool), `environment` | y |
| `wise.fund_transfer` | Fund a created transfer from balance | (none) | `profile_id` (req) (x-enum-from: list_profiles), `transfer_id` (req) (x-enum-from: list_transfers), `type` (BALANCE), `confirm` (req, bool), `environment` | y |
| `wise.cancel_transfer` | Cancel a pending transfer | (none) | `transfer_id` (req) (x-enum-from: list_transfers), `confirm` (req, bool), `environment` | y |
| `wise.list_currencies` | Supported currencies | (none) | `environment` | n |
| `wise.get_balance` | Fetch a single balance account | (none) | `profile_id` (req) (x-enum-from: list_profiles), `balance_id` (req) (x-enum-from: list_balances), `environment` | n |
| `wise.create_balance` | Open a currency balance or savings jar | (none) | `profile_id` (req) (x-enum-from: list_profiles), `currency` (req), `type` (STANDARD/SAVINGS), `name`, `idempotency_key` (req), `environment` | y |
| `wise.delete_balance` | Close an empty balance account | (none) | `profile_id` (req) (x-enum-from: list_profiles), `balance_id` (req) (x-enum-from: list_balances), `environment` | y |
| `wise.move_balance` | Convert or move money between balances (money movement) | (none) | `profile_id` (req) (x-enum-from: list_profiles), `quote_id`, `source_balance_id` (x-enum-from: list_balances), `target_balance_id` (x-enum-from: list_balances), `amount`, `currency`, `idempotency_key` (req), `environment` | y |
| `wise.get_balance_capacity` | Deposit limit remaining for a profile | (none) | `profile_id` (req) (x-enum-from: list_profiles), `currency` (req), `environment` | n |
| `wise.get_total_funds` | Total funds across balances in one currency | (none) | `profile_id` (req) (x-enum-from: list_profiles), `currency` (req), `environment` | n |
| `wise.set_excess_money_account` | Set the recipient that receives funds above the hold limit | (none) | `profile_id` (req) (x-enum-from: list_profiles), `recipient_id` (req) (x-enum-from: list_recipients), `environment` | y |
| `wise.list_hold_limit_breaches` | Balances over the regulatory hold limit for the profile's country, with state | (none) | `profile_id` (req) (x-enum-from: list_profiles), `state` (OPEN/CLOSED), `closing_reason` (AUTOMATICALLY_RESOLVED/MANUALLY_RESOLVED), `environment` | n |
| `wise.close_hold_limit_breach` | Close a hold limit breach by refunding excess funds to a recipient | (none) | `profile_id` (req) (x-enum-from: list_profiles), `hold_limit_breach_id` (req) (x-enum-from: list_hold_limit_breaches), `target_recipient_id` (req) (x-enum-from: list_recipients), `environment` | y |
| `wise.list_activities` | List account activity for a profile (cursor paginated) | (none) | `profile_id` (req) (x-enum-from: list_profiles), `monetary_resource_type` (ACCRUAL_CHARGE/ACQUIRING_PAYMENT/ASSETS_WITHDRAWAL/BALANCE_CASHBACK/BALANCE_INTEREST/BALANCE_TRANSACTION/BANK_DETAILS_ORDER/BATCH_TRANSFER/CARD_CASHBACK/CARD_ORDER/CARD_TRANSACTION/DIRECT_DEBIT_INSTRUCTION/DIRECT_DEBIT_TRANSACTION/FEE_REFUND/INCIDENT_REFUND/INCORPORATION_ORDER/OPERATIONAL_TRANSACTION/PAYMENT_REQUEST/REWARD/REWARDS_REDEMPTION/SEND_ORDER/SEND_ORDER_EXECUTION/TRANSFER), `status` (REQUIRES_ATTENTION/IN_PROGRESS/UPCOMING/COMPLETED/CANCELLED), `since`, `until`, `next_cursor`, `size`, `environment` | n |
| `wise.get_multi_currency_account` | Fetch the multi-currency account for a profile | (none) | `profile_id` (req) (x-enum-from: list_profiles), `environment` | n |
| `wise.get_multi_currency_account_eligibility` | Check whether a profile or location can open a multi-currency account | (none) | `profile_id` (x-enum-from: list_profiles), `country`, `state`, `environment` | n |
| `wise.list_available_balance_currencies` | Currencies a profile can open balances in | (none) | `profile_id` (req) (x-enum-from: list_profiles), `environment` | n |
| `wise.list_payin_currencies` | Currencies a profile can receive into with account details | (none) | `profile_id` (req) (x-enum-from: list_profiles), `environment` | n |
| `wise.list_account_details` | Bank account details (IBAN, routing) issued to a profile | (none) | `profile_id` (req) (x-enum-from: list_profiles), `environment` | n |
| `wise.list_account_details_orders` | List bank account details orders for a currency | (none) | `profile_id` (req) (x-enum-from: list_profiles), `currency` (req), `environment` | n |
| `wise.create_account_details_order` | Order bank account details for a currency | (none) | `profile_id` (req) (x-enum-from: list_profiles), `currency` (req), `environment` | y |
| `wise.create_bank_details` | Issue bank account details on an existing balance | (none) | `profile_id` (req) (x-enum-from: list_profiles), `balance_id` (req) (x-enum-from: list_balances), `environment` | y |
| `wise.return_account_details_payment` | Return an incoming payment to its sender (money movement) | (none) | `profile_id` (req) (x-enum-from: list_profiles), `payment_id` (req), `reason` (INCORRECT_ACCOUNT_NUMBER/CLOSED_ACCOUNT/BLOCKED_ACCOUNT/CANCELLATION_REQUEST/REGULATORY/CUSTOMER_REQUEST), `environment` | y |
| `wise.get_rates` | Current or historical exchange rates | (none) | `source`, `target`, `time`, `from`, `to`, `group` (day/hour/minute), `environment` | n |
| `wise.get_comparison` | Compare Wise price and speed against other providers | (none) | `source_currency` (req), `target_currency` (req), `send_amount`, `recipient_gets_amount`, `source_country`, `target_country`, `provider_country`, `pay_in_method`, `filter` (POPULAR), `providers`, `number_of_providers`, `include_wise`, `environment` | n |
| `wise.update_quote` | Attach a recipient or payout method to an existing quote | (none) | `profile_id` (req) (x-enum-from: list_profiles), `quote_id` (req), `target_account` (x-enum-from: list_recipients), `pay_out`, `payment_metadata`, `environment` | y |
| `wise.get_quote_account_requirements` | Recipient fields required for a quote | (none) | `quote_id` (req), `originator_legal_entity_type` (PRIVATE/BUSINESS), `address_required`, `environment` | n |
| `wise.refresh_quote_account_requirements` | Re-check recipient requirements with partly filled details | (none) | `quote_id` (req), `profile_id` (x-enum-from: list_profiles), `currency`, `type`, `account_holder_name`, `owned_by_customer`, `details`, `originator_legal_entity_type` (PRIVATE/BUSINESS), `environment` | n |
| `wise.check_recipient_compatibility` | Check a recipient can receive a quote's payout | (none) | `recipient_id` (req) (x-enum-from: list_recipients), `quote_id` (req), `environment` | n |
| `wise.accept_recipient_confirmations` | Accept name-check confirmation outcomes for a recipient | (none) | `recipient_id` (req) (x-enum-from: list_recipients), `quote_id`, `accepted_outcomes`, `environment` | y |
| `wise.deactivate_recipient` | Deactivate a recipient account | (none) | `recipient_id` (req) (x-enum-from: list_recipients), `environment` | y |
| `wise.list_transfer_payments` | Completed pay-in payments for a transfer | (none) | `transfer_id` (req) (x-enum-from: list_transfers), `environment` | n |
| `wise.get_delivery_estimate` | Estimated delivery time for a transfer | (none) | `transfer_id` (req) (x-enum-from: list_transfers), `timezone`, `environment` | n |
| `wise.get_transfer_payout_info` | Banking partner payout details for a transfer | (none) | `transfer_id` (req) (x-enum-from: list_transfers), `environment` | n |
| `wise.get_transfer_deposit_details` | Bank details to fund a transfer by bank transfer | (none) | `profile_id` (req) (x-enum-from: list_profiles), `transfer_id` (req) (x-enum-from: list_transfers), `environment` | n |
| `wise.get_transfer_receipt` | Transfer receipt PDF (base64) | (none) | `transfer_id` (req) (x-enum-from: list_transfers), `environment` | n |
| `wise.get_transfer_us_combined_receipt` | US combined disclosure receipt PDF (base64) | (none) | `transfer_id` (req) (x-enum-from: list_transfers), `environment` | n |
| `wise.get_transfer_noc` | Non objection certificate PDF for an INR transfer (base64) | (none) | `transfer_id` (req) (x-enum-from: list_transfers), `environment` | n |
| `wise.create_third_party_transfer` | Create a transfer on behalf of a third party (money movement) | (none) | `profile_id` (req) (x-enum-from: list_profiles), `original_transfer_id` (req), `target_account` (req) (x-enum-from: list_recipients), `source_account` (x-enum-from: list_recipients), `quote_id` (req), `details` (req), `originator` (req), `environment` | y |
| `wise.get_third_party_transfer` | Fetch a third party transfer | (none) | `profile_id` (req) (x-enum-from: list_profiles), `transfer_id` (req), `environment` | n |
| `wise.create_paynow_payment` | Generate PayNow QR details to fund an SGD payin session | (none) | `profile_id` (req) (x-enum-from: list_profiles), `payin_session_id` (req), `environment` | y |
| `wise.create_batch_group` | Create a batch group to send up to 1000 transfers together | (none) | `profile_id` (req) (x-enum-from: list_profiles), `source_currency` (req), `name` (req), `environment` | y |
| `wise.get_batch_group` | Fetch a batch group with its status and version | (none) | `profile_id` (req) (x-enum-from: list_profiles), `batch_group_id` (req), `environment` | n |
| `wise.update_batch_group` | Complete (close for funding) or cancel a batch group | (none) | `profile_id` (req) (x-enum-from: list_profiles), `batch_group_id` (req), `status` (req) (COMPLETED/CANCELLED), `version` (req), `environment` | y |
| `wise.create_batch_transfer` | Add a transfer to a batch group | (none) | `profile_id` (req) (x-enum-from: list_profiles), `batch_group_id` (req), `target_account` (req) (x-enum-from: list_recipients), `source_account` (x-enum-from: list_recipients), `quote_uuid` (req), `customer_transaction_id` (req), `details`, `environment` | y |
| `wise.fund_batch_group` | Fund a completed batch group from balance (money movement) | (none) | `profile_id` (req) (x-enum-from: list_profiles), `batch_group_id` (req), `environment` | y |
| `wise.create_batch_payment_initiation` | Fund a completed batch group by direct debit (money movement) | (none) | `profile_id` (req) (x-enum-from: list_profiles), `batch_group_id` (req), `direct_debit_account_id` (req) (x-enum-from: list_direct_debit_accounts), `reference`, `environment` | y |
| `wise.get_batch_payment_initiation` | Fetch a batch group direct debit payment initiation | (none) | `profile_id` (req) (x-enum-from: list_profiles), `batch_group_id` (req), `payment_initiation_id` (req), `environment` | n |
| `wise.list_direct_debit_accounts` | List linked direct debit bank accounts | (none) | `profile_id` (req) (x-enum-from: list_profiles), `type` (ACH/EFT), `currency`, `environment` | n |
| `wise.create_direct_debit_account` | Link a bank account for direct debit funding | (none) | `profile_id` (req) (x-enum-from: list_profiles), `type` (ACH/EFT), `currency`, `details` (req), `environment` | y |
| `wise.get_me` | Fetch the user who owns the access token | (none) | `environment` | n |
| `wise.get_user` | Fetch a Wise user by ID | (none) | `user_id` (req), `environment` | n |
| `wise.get_user_contact_email` | Fetch the contact email set for a user | (none) | `user_id` (req), `environment` | n |
| `wise.set_user_contact_email` | Set the email Wise uses to contact a user | (none) | `user_id` (req), `email` (req), `environment` | y |
| `wise.list_addresses` | List addresses saved on the user's profiles | (none) | `profile_id` (x-enum-from: list_profiles), `environment` | n |
| `wise.get_address` | Fetch a single address | (none) | `address_id` (req) (x-enum-from: list_addresses), `environment` | n |
| `wise.create_address` | Create or update a profile address | (none) | `profile_id` (req) (x-enum-from: list_profiles), `details` (req), `environment` | y |
| `wise.get_address_requirements` | Address fields required per country (pass details for follow-up fields) | (none) | `profile_id` (x-enum-from: list_profiles), `details`, `environment` | n |
| `wise.list_profile_webhooks` | List webhook subscriptions on a profile | (none) | `profile_id` (req) (x-enum-from: list_profiles), `environment` | n |
| `wise.get_profile_webhook` | Fetch a profile webhook subscription | (none) | `profile_id` (req) (x-enum-from: list_profiles), `subscription_id` (req) (x-enum-from: list_profile_webhooks), `environment` | n |
| `wise.create_profile_webhook` | Subscribe an HTTPS URL to a profile event | (none) | `profile_id` (req) (x-enum-from: list_profiles), `name` (req), `trigger_on` (req), `url` (req), `version`, `environment` | y |
| `wise.delete_profile_webhook` | Delete a profile webhook subscription | (none) | `profile_id` (req) (x-enum-from: list_profiles), `subscription_id` (req) (x-enum-from: list_profile_webhooks), `environment` | y |
| `wise.list_cards` | Cards on a profile with status and holder (page_number paginated) | (none) | `profile_id` (req) (x-enum-from: list_profiles), `page_size`, `page_number`, `environment` | n |
| `wise.get_card` | Fetch card details (no PAN or CVV) | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `environment` | n |
| `wise.update_card_status` | Freeze, unfreeze or permanently block a card | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `status` (req) (ACTIVE/FROZEN/BLOCKED), `environment` | y |
| `wise.reset_card_pin_count` | Reset wrong PIN attempts so the card works again | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `environment` | y |
| `wise.get_card_permissions` | Spending permissions (online, ATM, contactless) on a card | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `environment` | n |
| `wise.update_card_permissions` | Enable or disable card spending permissions | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `permissions` (req), `environment` | y |
| `wise.get_card_production` | Kiosk production status of a card | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `environment` | n |
| `wise.produce_card` | Send a card to a kiosk machine for printing | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `kiosk_id` (req), `environment` | y |
| `wise.list_card_payment_tokens` | Digital wallet tokens (Apple Pay, Google Pay) linked to a card | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `wallet_names`, `environment` | n |
| `wise.activate_card_payment_token` | Approve or decline a manually provisioned wallet token | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `payment_token_reference` (req), `activation` (req) (APPROVE/DECLINE), `environment` | y |
| `wise.list_card_orders` | Card orders with status and delivery details (page_number paginated) | (none) | `profile_id` (req) (x-enum-from: list_profiles), `page_size`, `page_number`, `environment` | n |
| `wise.get_card_order` | Fetch a card order | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_order_id` (req) (x-enum-from: list_card_orders), `environment` | n |
| `wise.create_card_order` | Order a virtual or physical card | (none) | `profile_id` (req) (x-enum-from: list_profiles), `program` (req), `card_holder_name` (req), `embossed_name`, `phone_number`, `address`, `delivery_option` (POSTAL_SERVICE_STANDARD/POSTAL_SERVICE_WITH_TRACKING/KIOSK_COLLECTION), `lifetime_limit`, `card_holder_profile_id`, `replacement_details`, `idempotency_key` (req), `environment` | y |
| `wise.list_card_programs` | Card programs a profile can order | (none) | `profile_id` (req) (x-enum-from: list_profiles), `environment` | n |
| `wise.get_card_order_requirements` | Outstanding requirements (KYC, PIN) for a card order | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_order_id` (req) (x-enum-from: list_card_orders), `environment` | n |
| `wise.cancel_card_order` | Cancel a card order | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_order_id` (req) (x-enum-from: list_card_orders), `environment` | y |
| `wise.validate_card_address` | Check a card delivery address is valid | (none) | `first_line`, `second_line`, `third_line`, `city`, `post_code`, `state`, `country` (req), `environment` | n |
| `wise.list_card_transactions` | List transactions on a card (pass last_id for the next page) | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `from_creation_time` (req), `to_creation_time` (req), `page_size`, `last_id`, `environment` | n |
| `wise.get_card_transaction` | Fetch a card transaction | (none) | `profile_id` (req) (x-enum-from: list_profiles), `transaction_id` (req), `environment` | n |
| `wise.get_card_spend_limits` | Spending limits set on a card | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `environment` | n |
| `wise.update_card_spend_limits` | Set per-transaction, daily, monthly or lifetime limits on a card | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `currency` (req), `transaction`, `daily`, `monthly`, `lifetime`, `environment` | y |
| `wise.delete_card_spend_limit` | Remove one spending limit from a card | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `granularity` (req), `environment` | y |
| `wise.get_profile_spend_limits` | Spending limits that apply to every card on a profile | (none) | `profile_id` (req) (x-enum-from: list_profiles), `environment` | n |
| `wise.update_profile_spend_limits` | Set profile-wide daily and monthly card limits; Wise needs both | (none) | `profile_id` (req) (x-enum-from: list_profiles), `type` (req) (PURCHASE/ATM_WITHDRAWAL), `currency` (req), `daily` (req), `monthly` (req), `environment` | y |
| `wise.list_dispute_reasons` | Reasons available when disputing a card transaction | (none) | `profile_id` (req) (x-enum-from: list_profiles), `environment` | n |
| `wise.list_disputes` | List card transaction disputes | (none) | `profile_id` (req) (x-enum-from: list_profiles), `status` (ACTIVE/CLOSED), `transaction_id`, `page_size`, `page_number`, `environment` | n |
| `wise.get_dispute` | Fetch a card dispute | (none) | `profile_id` (req) (x-enum-from: list_profiles), `dispute_id` (req) (x-enum-from: list_disputes), `environment` | n |
| `wise.submit_dispute` | Dispute a card transaction | (none) | `profile_id` (req) (x-enum-from: list_profiles), `scheme` (req) (MASTERCARD/VISA), `reason` (req), `transaction_id` (req), `support_email`, `form`, `disclaimer`, `files`, `environment` | y |
| `wise.withdraw_dispute` | Withdraw an open card dispute | (none) | `profile_id` (req) (x-enum-from: list_profiles), `dispute_id` (req) (x-enum-from: list_disputes), `environment` | y |
| `wise.submit_3ds_challenge_result` | Report the cardholder's answer to a 3DS challenge | (none) | `profile_id` (req) (x-enum-from: list_profiles), `transaction_reference` (req), `challenge_status` (req) (APPROVED/REJECTED), `environment` | y |
| `wise.create_personal_profile` | Create a personal profile for the user | (none) | `first_name` (req), `last_name` (req), `preferred_name`, `first_name_in_kana`, `last_name_in_kana`, `date_of_birth` (req), `address` (req), `contact_details` (req), `nationality`, `external_customer_id`, `occupations`, `idempotency_key` (req), `environment` | y |
| `wise.update_personal_profile` | Update a personal profile (open an update window first if verified) | (none) | `profile_id` (req) (x-enum-from: list_profiles), `first_name`, `last_name`, `preferred_name`, `first_name_in_kana`, `last_name_in_kana`, `date_of_birth`, `address`, `contact_details`, `nationality`, `external_customer_id`, `occupations`, `environment` | y |
| `wise.create_business_profile` | Create a business profile for the user | (none) | `business_name` (req), `business_name_in_katakana`, `business_free_form_description`, `registration_number`, `acn`, `abn`, `arbn`, `company_type` (req), `company_role`, `address` (req), `contact_details`, `external_customer_id`, `first_level_category`, `second_level_category`, `operational_addresses`, `webpage`, `actor_email`, `business_representative`, `idempotency_key` (req), `environment` | y |
| `wise.update_business_profile` | Update a business profile (open an update window first if verified) | (none) | `profile_id` (req) (x-enum-from: list_profiles), `business_name`, `business_name_in_katakana`, `business_free_form_description`, `registration_number`, `acn`, `abn`, `arbn`, `company_type`, `company_role`, `address`, `contact_details`, `external_customer_id`, `first_level_category`, `second_level_category`, `operational_addresses`, `webpage`, `environment` | y |
| `wise.get_business_representative` | Fetch the person representing a business profile | (none) | `profile_id` (req) (x-enum-from: list_profiles), `environment` | n |
| `wise.update_business_representative` | Update or transfer the business representative | (none) | `profile_id` (req) (x-enum-from: list_profiles), `update_context` (UPDATE_DETAILS/TRANSFER_OF_AUTHORISATION), `first_name`, `last_name`, `preferred_name`, `address`, `contact_details`, `date_of_birth`, `actor_email`, `environment` | y |
| `wise.list_directors` | Directors on a business profile with name, birth date and country | (none) | `profile_id` (req) (x-enum-from: list_profiles), `environment` | n |
| `wise.add_directors` | Append directors to a business profile; returns the full director list | (none) | `profile_id` (req) (x-enum-from: list_profiles), `directors` (req), `environment` | y |
| `wise.replace_directors` | Replace the full list of directors on a business profile | (none) | `profile_id` (req) (x-enum-from: list_profiles), `directors` (req), `environment` | y |
| `wise.list_ubos` | List ultimate beneficial owners of a business profile | (none) | `profile_id` (req) (x-enum-from: list_profiles), `environment` | n |
| `wise.add_ubos` | Add ultimate beneficial owners to a business profile | (none) | `profile_id` (req) (x-enum-from: list_profiles), `ubos` (req), `environment` | y |
| `wise.replace_ubos` | Replace the full list of ultimate beneficial owners | (none) | `profile_id` (req) (x-enum-from: list_profiles), `ubos` (req), `environment` | y |
| `wise.open_profile_update_window` | Open a window to edit a verified profile's details | (none) | `profile_id` (req) (x-enum-from: list_profiles), `environment` | y |
| `wise.close_profile_update_window` | Close the profile update window and resubmit for checks | (none) | `profile_id` (req) (x-enum-from: list_profiles), `environment` | y |
| `wise.create_verification_document` | Add an identity document to a profile | (none) | `profile_id` (req) (x-enum-from: list_profiles), `type` (req), `first_name`, `last_name`, `unique_identifier`, `issue_date`, `issuer_country`, `issuer_state`, `expiry_date`, `nationality`, `environment` | y |
| `wise.update_verification_document` | Update an identity document on a profile | (none) | `profile_id` (req) (x-enum-from: list_profiles), `client_id` (req), `type` (req), `first_name`, `last_name`, `unique_identifier`, `issue_date`, `issuer_country`, `issuer_state`, `expiry_date`, `nationality`, `sex` (MALE/FEMALE), `place_of_birth`, `environment` | y |
| `wise.check_verification_status` | Check whether a profile is verified to send from given currencies | (none) | `profile_id` (req) (x-enum-from: list_profiles), `source_currencies` (req), `environment` | n |
| `wise.list_required_evidences` | Additional verification evidence Wise needs from a profile | (none) | `profile_id` (req) (x-enum-from: list_profiles), `environment` | n |
| `wise.submit_verification_evidences` | Answer additional verification questions for a profile | (none) | `profile_id` (req) (x-enum-from: list_profiles), `account_purpose`, `account_purpose_explanation`, `intended_countries`, `yearly_anticipated_volume`, `monthly_anticipated_volume`, `main_source_of_income`, `annual_income`, `income_explanation`, `business_use_case`, `main_source_of_funding`, `environment` | y |
| `wise.list_kyc_reviews` | Active KYC reviews on a profile with status, due date and requirements | (none) | `profile_id` (req) (x-enum-from: list_profiles), `page_number`, `page_size`, `environment` | n |
| `wise.get_kyc_review` | Fetch a KYC review with its requirements | (none) | `profile_id` (req) (x-enum-from: list_profiles), `kyc_review_id` (req) (x-enum-from: list_kyc_reviews), `environment` | n |
| `wise.create_kyc_review` | Start a KYC review for a product action | (none) | `profile_id` (req) (x-enum-from: list_profiles), `type` (req) (QUOTE/PROACTIVE_SEND_MONEY/CARD), `trigger_id`, `environment` | y |
| `wise.update_kyc_review` | Get a hosted KYC link by setting the return URL | (none) | `profile_id` (req) (x-enum-from: list_profiles), `kyc_review_id` (req) (x-enum-from: list_kyc_reviews), `redirect_url` (req), `environment` | y |
| `wise.simulate_balance_topup` | Sandbox only: add test money to a balance | (none) | `profile_id` (req) (x-enum-from: list_profiles), `balance_id` (req) (x-enum-from: list_balances), `currency` (req), `amount` (req), `channel` (TRANSFER/CARD), `environment` | y |
| `wise.simulate_transfer_state` | Sandbox only: move a transfer to the next status | (none) | `transfer_id` (req) (x-enum-from: list_transfers), `status` (req) (processing/funds_converted/outgoing_payment_sent/bounced_back/funds_refunded), `environment` | y |
| `wise.simulate_transfer_payout_failure` | Sandbox only: make a sent transfer fail at payout | (none) | `transfer_id` (req) (x-enum-from: list_transfers), `failure_reason_code`, `environment` | y |
| `wise.simulate_incoming_bank_transfer` | Sandbox only: receive a test bank transfer into account details | (none) | `profile_id` (req) (x-enum-from: list_profiles), `currency` (req), `amount` (req), `reference`, `sender_name`, `sender_bank_code`, `sender_account_number`, `beneficiary_name`, `sender_address`, `beneficiary_address`, `environment` | y |
| `wise.simulate_incoming_swift` | Sandbox only: receive a test SWIFT payment | (none) | `profile_id` (req) (x-enum-from: list_profiles), `currency` (req), `amount` (req), `beneficiary_name`, `beneficiary_account`, `sender_name`, `sender_bic`, `sender_account`, `payment_reference`, `environment` | y |
| `wise.simulate_profile_verification` | Sandbox only: mark one profile as verified | (none) | `profile_id` (req) (x-enum-from: list_profiles), `environment` | y |
| `wise.simulate_verify_all_profiles` | Sandbox only: mark all of the user's profiles as verified | (none) | `environment` | y |
| `wise.simulate_card_production` | Sandbox only: set the kiosk production result for a card | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `status` (PRODUCED/PRODUCTION_ERROR), `error_code`, `environment` | y |
| `wise.simulate_card_authorisation` | Sandbox only: authorise a test card payment | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `amount` (req), `currency` (req), `transaction_type`, `pos`, `mcc`, `environment` | y |
| `wise.simulate_card_clearing` | Sandbox only: clear an authorised test card payment | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `amount` (req), `currency` (req), `ref` (req), `transaction_type`, `environment` | y |
| `wise.simulate_card_reversal` | Sandbox only: reverse an authorised test card payment | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `amount` (req), `currency` (req), `ref` (req), `transaction_type`, `environment` | y |
| `wise.list_simulated_card_transactions` | Sandbox only: list simulated card transactions | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_token` (req) (x-enum-from: list_cards), `limit`, `environment` | n |
| `wise.list_simulated_kyc_requirements` | Sandbox only: requirements that can be simulated on a KYC review | (none) | `profile_id` (req) (x-enum-from: list_profiles), `kyc_review_id` (req) (x-enum-from: list_kyc_reviews), `environment` | n |
| `wise.simulate_kyc_requirement_add` | Sandbox only: add a requirement to a KYC review | (none) | `profile_id` (req) (x-enum-from: list_profiles), `kyc_review_id` (req) (x-enum-from: list_kyc_reviews), `requirement`, `requested_action` (APPROVE/REJECT), `environment` | y |
| `wise.simulate_kyc_requirement_submit` | Sandbox only: submit a KYC requirement as if the user completed it | (none) | `profile_id` (req) (x-enum-from: list_profiles), `kyc_review_id` (req) (x-enum-from: list_kyc_reviews), `requirement` (req), `environment` | y |
| `wise.simulate_kyc_review_verify` | Sandbox only: approve or reject a KYC review | (none) | `profile_id` (req) (x-enum-from: list_profiles), `kyc_review_id` (req) (x-enum-from: list_kyc_reviews), `requested_action` (APPROVE/REJECT), `requirements`, `environment` | y |
| `wise.get_account_details` | Fetch one set of GB, US or BE account details by ID | (none) | `account_details_id` (req) (x-enum-from: list_account_details), `environment` | n |
| `wise.get_cardholder_spend_limits` | Purchase limits shared by all of one cardholder's business cards | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_holder_profile_id` (req), `environment` | n |
| `wise.update_cardholder_spend_limits` | Set daily or monthly purchase limits for a cardholder | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_holder_profile_id` (req), `currency` (req), `daily`, `monthly`, `environment` | y |
| `wise.delete_cardholder_spend_limits` | Remove both daily and monthly limits from a cardholder | (none) | `profile_id` (req) (x-enum-from: list_profiles), `card_holder_profile_id` (req), `environment` | y |
| `wise.create_payment_instrument` | Save a bank account for direct debit funding; starts PENDING | (none) | `profile_id` (req) (x-enum-from: list_profiles), `type` (req) (BACS/SEPA/ACH/EFT), `account_number` (req), `account_holder_name`, `branch_code`, `bank_code`, `account_type` (CHECKING/SAVINGS), `reference`, `account_owner_details`, `environment` | y |
| `wise.get_payment_instrument` | Fetch a direct debit payment instrument and its status | (none) | `profile_id` (req) (x-enum-from: list_profiles), `payment_instrument_id` (req), `environment` | n |
| `wise.confirm_payment_instrument` | Activate a payment instrument after the payer authorised it | (none) | `profile_id` (req) (x-enum-from: list_profiles), `payment_instrument_id` (req), `environment` | y |
| `wise.list_payment_instrument_payins` | Direct debit payins taken from a payment instrument | (none) | `profile_id` (req) (x-enum-from: list_profiles), `payment_instrument_id` (req), `environment` | n |
| `wise.create_payment_instrument_payin` | Pull money by direct debit to fund a transfer | (none) | `profile_id` (req) (x-enum-from: list_profiles), `payment_instrument_id` (req), `payin_session_id` (req), `reference`, `environment` | y |
| `wise.simulate_payment_instrument_status` | Sandbox only: mark a payment instrument as disconnected | (none) | `profile_id` (req) (x-enum-from: list_profiles), `payment_instrument_id` (req), `scenario` (req) (DISCONNECTED), `environment` | y |
| `wise.simulate_payin_status` | Sandbox only: move a direct debit payin to FAILED or SETTLED | (none) | `profile_id` (req) (x-enum-from: list_profiles), `payment_instrument_id` (req), `payin_id` (req) (x-enum-from: list_payment_instrument_payins), `scenario` (req) (FAILED/SETTLED), `environment` | y |
| `wise.create_recipient_link_request` | Get a short-lived Wise-hosted link where the user adds a recipient | (none) | `profile_id` (req) (x-enum-from: list_profiles), `redirect_url` (req), `target_currency`, `environment` | y |
| `wise.create_payment_instrument_link_request` | Get a short-lived Wise-hosted link where the user sets up a direct debit | (none) | `profile_id` (req) (x-enum-from: list_profiles), `redirect_url` (req), `method` (req) (BACS/SEPA/ACH/EFT), `environment` | y |
| `wise.create_kyc_review_link_request` | Get a short-lived Wise-hosted link where the user completes a KYC review | (none) | `profile_id` (req) (x-enum-from: list_profiles), `redirect_url` (req), `kyc_review_id` (req) (x-enum-from: list_kyc_reviews), `environment` | y |
| `wise.get_embedded_link_request` | Fetch the configuration behind an embedded flow link | (none) | `link_request_id` (req), `environment` | n |
| `wise.simulate_transfer_delivery_update` | Sandbox only: send a test transfers#delivery-update webhook | (none) | `transfer_id` (req) (x-enum-from: list_transfers), `delivery_update` (req) (partner_accepted/recipient_provider_accepted/scheme_settled/account_credited/funds_available), `delivery_update_path`, `scheme` (sepa_instant_credit_transfer), `estimated_delivery_at`, `environment` | y |
| `wise.simulate_sanction_case` | Sandbox only: open or close a sanction case on a transfer | (none) | `transfer_id` (req) (x-enum-from: list_transfers), `profile_id` (req) (x-enum-from: list_profiles), `status` (req) (OPEN/CLOSE), `sub_type` (REFERENCE_SANCTION_HIT/RECIPIENT_SANCTION_HIT/REFERENCE_LOCATION_HIT/RECIPIENT_LOCATION_HIT/DEPOSIT_SANCTION_HIT), `case_id`, `closing_reason` (EXPIRED/INVALIDATED/ABORTED/COMPLETED), `environment` | y |

Every capability accepts `environment` (`sandbox` default / `live`).

## Scope options

Wise's OAuth flow doesn't take a `scope` parameter — capabilities are
locked at partner onboarding. The connector still surfaces a single empty
scope so the backend's scope-machinery doesn't choke.

```python
{
    "scope": "",
    "default": True,
    "label": "Access Wise on your behalf (capabilities set by partner onboarding)",
    "capabilities": [
        "wise.list_profiles",
        "wise.get_profile",
        "wise.list_balances",
        "wise.get_balance_statement",
        "wise.create_quote",
        "wise.get_quote",
        "wise.list_recipients",
        "wise.get_recipient",
        "wise.get_recipient_requirements",
        "wise.create_recipient",
        "wise.list_transfers",
        "wise.get_transfer",
        "wise.list_transfer_requirements",
        "wise.create_transfer",
        "wise.fund_transfer",
        "wise.cancel_transfer",
        "wise.list_currencies",
        "wise.get_balance",
        "wise.create_balance",
        "wise.delete_balance",
        "wise.move_balance",
        "wise.get_balance_capacity",
        "wise.get_total_funds",
        "wise.set_excess_money_account",
        "wise.list_hold_limit_breaches",
        "wise.close_hold_limit_breach",
        "wise.list_activities",
        "wise.get_multi_currency_account",
        "wise.get_multi_currency_account_eligibility",
        "wise.list_available_balance_currencies",
        "wise.list_payin_currencies",
        "wise.list_account_details",
        "wise.list_account_details_orders",
        "wise.create_account_details_order",
        "wise.create_bank_details",
        "wise.return_account_details_payment",
        "wise.get_rates",
        "wise.get_comparison",
        "wise.update_quote",
        "wise.get_quote_account_requirements",
        "wise.refresh_quote_account_requirements",
        "wise.check_recipient_compatibility",
        "wise.accept_recipient_confirmations",
        "wise.deactivate_recipient",
        "wise.list_transfer_payments",
        "wise.get_delivery_estimate",
        "wise.get_transfer_payout_info",
        "wise.get_transfer_deposit_details",
        "wise.get_transfer_receipt",
        "wise.get_transfer_us_combined_receipt",
        "wise.get_transfer_noc",
        "wise.create_third_party_transfer",
        "wise.get_third_party_transfer",
        "wise.create_paynow_payment",
        "wise.create_batch_group",
        "wise.get_batch_group",
        "wise.update_batch_group",
        "wise.create_batch_transfer",
        "wise.fund_batch_group",
        "wise.create_batch_payment_initiation",
        "wise.get_batch_payment_initiation",
        "wise.list_direct_debit_accounts",
        "wise.create_direct_debit_account",
        "wise.get_me",
        "wise.get_user",
        "wise.get_user_contact_email",
        "wise.set_user_contact_email",
        "wise.list_addresses",
        "wise.get_address",
        "wise.create_address",
        "wise.get_address_requirements",
        "wise.list_profile_webhooks",
        "wise.get_profile_webhook",
        "wise.create_profile_webhook",
        "wise.delete_profile_webhook",
        "wise.list_cards",
        "wise.get_card",
        "wise.update_card_status",
        "wise.reset_card_pin_count",
        "wise.get_card_permissions",
        "wise.update_card_permissions",
        "wise.get_card_production",
        "wise.produce_card",
        "wise.list_card_payment_tokens",
        "wise.activate_card_payment_token",
        "wise.list_card_orders",
        "wise.get_card_order",
        "wise.create_card_order",
        "wise.list_card_programs",
        "wise.get_card_order_requirements",
        "wise.cancel_card_order",
        "wise.validate_card_address",
        "wise.list_card_transactions",
        "wise.get_card_transaction",
        "wise.get_card_spend_limits",
        "wise.update_card_spend_limits",
        "wise.delete_card_spend_limit",
        "wise.get_profile_spend_limits",
        "wise.update_profile_spend_limits",
        "wise.list_dispute_reasons",
        "wise.list_disputes",
        "wise.get_dispute",
        "wise.submit_dispute",
        "wise.withdraw_dispute",
        "wise.submit_3ds_challenge_result",
        "wise.create_personal_profile",
        "wise.update_personal_profile",
        "wise.create_business_profile",
        "wise.update_business_profile",
        "wise.get_business_representative",
        "wise.update_business_representative",
        "wise.list_directors",
        "wise.add_directors",
        "wise.replace_directors",
        "wise.list_ubos",
        "wise.add_ubos",
        "wise.replace_ubos",
        "wise.open_profile_update_window",
        "wise.close_profile_update_window",
        "wise.create_verification_document",
        "wise.update_verification_document",
        "wise.check_verification_status",
        "wise.list_required_evidences",
        "wise.submit_verification_evidences",
        "wise.list_kyc_reviews",
        "wise.get_kyc_review",
        "wise.create_kyc_review",
        "wise.update_kyc_review",
        "wise.simulate_balance_topup",
        "wise.simulate_transfer_state",
        "wise.simulate_transfer_payout_failure",
        "wise.simulate_incoming_bank_transfer",
        "wise.simulate_incoming_swift",
        "wise.simulate_profile_verification",
        "wise.simulate_verify_all_profiles",
        "wise.simulate_card_production",
        "wise.simulate_card_authorisation",
        "wise.simulate_card_clearing",
        "wise.simulate_card_reversal",
        "wise.list_simulated_card_transactions",
        "wise.list_simulated_kyc_requirements",
        "wise.simulate_kyc_requirement_add",
        "wise.simulate_kyc_requirement_submit",
        "wise.simulate_kyc_review_verify",
        "wise.get_account_details",
        "wise.get_cardholder_spend_limits",
        "wise.update_cardholder_spend_limits",
        "wise.delete_cardholder_spend_limits",
        "wise.create_payment_instrument",
        "wise.get_payment_instrument",
        "wise.confirm_payment_instrument",
        "wise.list_payment_instrument_payins",
        "wise.create_payment_instrument_payin",
        "wise.simulate_payment_instrument_status",
        "wise.simulate_payin_status",
        "wise.create_recipient_link_request",
        "wise.create_payment_instrument_link_request",
        "wise.create_kyc_review_link_request",
        "wise.get_embedded_link_request",
        "wise.simulate_transfer_delivery_update",
        "wise.simulate_sanction_case",
    ],
}
```

## Verify method

**Probe:** `wise.get_me` (`GET /v1/me` on the configured environment). `verify()` runs this one capability; no other capability is tried.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify (Wise access tokens are 12h-lived).

**Status mapping:**
- 200 → `verified=true` (cache `profile.id`s — payment and transfer capabilities are profile-scoped).
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (Strong Customer Authentication challenge — Wise PSD2 SCA can require re-auth without explicit revocation).
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** `list_profiles` is parameterless and works as the default probe. It also doubles as profile discovery, which transfer and balance capabilities need.

## Provider notes

- **Empty `scope=` param.** Wise's authorize endpoint ignores `scope`;
  whatever your partner agreement says you can do is what the token can do.
  Surfacing it as `""` keeps the consent UI from showing a `scope:` chip.
- **Transfer flow is multi-step.** `create_quote` → `create_recipient` (or
  reuse one from `list_recipients`) → `create_transfer` → `fund_transfer`.
  Funding is the point at which money moves. Strong customer
  authentication (SCA) may still be required by Wise out-of-band
  depending on the corridor.
- **`environment` defaults to `sandbox`.** Live is `api.transferwise.com`;
  sandbox is `api.wise-sandbox.com`. Sandbox tokens won't work on live and
  vice versa.
- **List params drift.** `list_balances` uses `profile_id`,
  `list_transfers` uses `profile` (no `_id`). Mirror Wise's inconsistency
  rather than papering over it — callers reading Wise docs will expect
  this.

- **Simulation is sandbox only.** `wise.simulate_*` and
  `wise.list_simulated_*` refuse `environment: live` before any request.
- **Idempotency.** `create_balance`, `move_balance`, `create_card_order`,
  `create_personal_profile` and `create_business_profile` send
  `X-idempotence-uuid` from `idempotency_key` (UUID4 generated when omitted).
  Transfers dedupe on `customer_transaction_id` / `original_transfer_id`.
  Direct debit payins have no idempotency header; Wise ties each payin to
  the transfer's `payin_session_id`.
- **No automatic retry on unkeyed money movement.**
  `create_payment_instrument_payin`, `create_batch_payment_initiation`,
  `fund_batch_group` and `return_account_details_payment` have no
  idempotency header, so the connector sends them once. A timeout, 429 or
  5xx comes back as a retryable error; check the transfer, batch or payment
  status before calling again.
- **Embedded flow links.** `redirect_url` on the link request capabilities
  and `update_kyc_review` must use https.
- **Documents.** Receipt and certificate PDFs come back base64 encoded,
  capped at 10 MiB. A larger document fails with `UPSTREAM_ERROR`.
- **Calendar-versioned endpoints.** Endpoints Wise only publishes under its
  calendar version (account details by ID, cardholder limits, payment
  instruments, embedded link requests, newer simulations) are called as
  `/2026Q4/...` on the same host as the versioned legacy paths.

## Not covered

- **Card secrets.** PAN, CVV, PIN, preset PIN and Apple/Google Pay push
  provisioning (`/twcard-data/v1/*`) need client-side JWE encryption and
  return card secrets. They are left out on purpose.
- **Card phone number update** is deprecated by Wise.
- **Dispute dynamic flow and file upload.** The dynamic flow endpoint feeds
  Wise's UI framework, and file upload is multipart. Use `wise.submit_dispute`
  with file IDs obtained elsewhere.
- **Incoming transfers** (`GET /incoming-transfers/{id}`) are not public;
  Wise enables them per partner on request.
- **Application-level and interactive endpoints.** Anything that needs a
  client credentials token (application webhooks, cases, settlements, spend
  controls, user signup), SCA enrolment and one-time-token challenges, and
  multipart document uploads are left out.
