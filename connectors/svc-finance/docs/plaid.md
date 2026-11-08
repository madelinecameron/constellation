# Plaid Connector Spec

**Provider ID:** `plaid`
**Category:** `CategoryFinance`
**Auth flow:** `FlowAPIKey`

## Summary

Aggregate bank account data through Plaid and move money with Plaid
Transfer, Payment Initiation and e-wallets. The connector covers accounts,
balances, transactions, Auth, Identity, Investments, Liabilities,
Statements, Signal, Assets, Cashflow Report, Users, Income, Identity
Verification, Business Verification, Monitor, Protect, institution issues,
Link tokens, webhooks and the matching Sandbox simulators. Auth uses Plaid's standard three-piece scheme: a `client_id`,
`secret`, and `access_token` (the latter issued by Plaid Link for a
specific Item — not generated manually).

## Provider config

```go
"plaid": {
    ID:          "plaid",
    DisplayName: "Plaid",
    Description: "Aggregate bank account data via Plaid",
    Category:    CategoryFinance,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "client_id", HelpText: "Use the credentials for the environment that issued your access_token. Sandbox, Development, and Production keys aren't interchangeable.", DocURL: "https://dashboard.plaid.com/team/keys"},
        {Name: "secret", DocURL: "https://dashboard.plaid.com/team/keys"},
        {Name: "access_token", HelpText: "Issued by Plaid Link for a specific Item; not a value you generate manually."},
    },
},
```

## Auth setup

Operator: Plaid app provisioned at https://dashboard.plaid.com.

User flow:

1. `client_id` + `secret` come from the Plaid dashboard. Sandbox, Development,
   and Production each have **separate** key pairs and **are not
   interchangeable** — the `access_token` is bound to the environment that
   issued it.
2. `access_token` is **not** a value the user types. It's issued at the end
   of the Plaid Link flow (`item/public_token/exchange` → `access_token`)
   for one specific Item (= one connected institution). The connector
   currently accepts a pre-exchanged token; integrating Link is a separate
   piece of platform work.

## Capabilities

Every call is a `POST`. "Item" endpoints send the stored `access_token`;
client-level endpoints (institutions, Link, Transfer records, Payment
Initiation, wallets, sandbox simulators) send only `client_id` + `secret`.
`asset_report_create` sends the stored token inside `access_tokens`.
User-based products (Users, Income, Identity Verification, Protect) key on a
Plaid `user_id` from `user_create`; older integrations can pass `user_token`
instead. `credit_sessions_get` drops the `public_token` from each Item-add
result, since it can be exchanged for an Item `access_token`.

| Capability | Endpoint | Description | Required scopes | Params | Destructive |
|---|---|---|---|---|---|
| `plaid.get_accounts` | `/accounts/get` | Retrieve linked bank accounts and account metadata | `accounts` | `account_ids` (x-enum-from: get_accounts) | n |
| `plaid.get_balances` | `/accounts/balance/get` | Retrieve real-time account balances | `accounts` | `account_ids` (x-enum-from: get_accounts) | n |
| `plaid.get_transactions` | `/transactions/get` | Retrieve bank transactions for a date range | `transactions` | `start_date` (req), `end_date` (req), `account_ids` (x-enum-from: get_accounts), `count`, `offset` | n |
| `plaid.sync_transactions` | `/transactions/sync` | Incremental transaction sync via /transactions/sync | `transactions` | `cursor`, `count`, `options` | n |
| `plaid.get_item` | `/item/get` | Item (institution link) status | `accounts` | none | n |
| `plaid.remove_item` | `/item/remove` | Unlink an Item (revokes the access_token) | `accounts` | `confirm` | y |
| `plaid.get_institution_by_id` | `/institutions/get_by_id` | Institution metadata | `accounts` | `institution_id` (req), `country_codes` (req) | n |
| `plaid.search_institutions` | `/institutions/search` | Search institutions | `accounts` | `query` (req), `products`, `country_codes` (req) | n |
| `plaid.transfer_authorization_create` | `/transfer/authorization/create` | Create a transfer authorization (Plaid Transfer) | `transfer` | `account_id` (req) (x-enum-from: get_accounts), `type`, `network`, `amount`, `iso_currency_code`, `user` | y |
| `plaid.transfer_create` | `/transfer/create` | Create a Plaid Transfer (money movement) | `transfer` | `account_id` (req) (x-enum-from: get_accounts), `authorization_id` (req), `amount`, `description` | y |
| `plaid.transfer_cancel` | `/transfer/cancel` | Cancel a Plaid Transfer | `transfer` | `transfer_id` (req) | y |
| `plaid.transfer_list` | `/transfer/list` | List Plaid Transfers | `transfer` | `start_date`, `end_date`, `count`, `offset`, `origination_account_id` | n |
| `plaid.payment_initiation_create` | `/payment_initiation/payment/create` | Initiate an outbound payment (UK/EU PIS) | `payment_initiation` | `recipient_id` (req), `reference` (req), `amount` (req), `schedule` | y |
| `plaid.payment_initiation_get` | `/payment_initiation/payment/get` | Get a Payment Initiation payment | `payment_initiation` | `payment_id` (req) | n |
| `plaid.payment_initiation_list` | `/payment_initiation/payment/list` | List Payment Initiation payments | `payment_initiation` | `count`, `cursor` | n |
| `plaid.signal_evaluate` | `/signal/evaluate` | Evaluate ACH risk via Plaid Signal | `signal` | `account_id` (req) (x-enum-from: get_accounts), `client_transaction_id` (req), `amount` (req), `user_present`, `client_user_id` | n |
| `plaid.list_institutions` | `/institutions/get` | List supported institutions, paged | `accounts` | `country_codes` (req), `count`, `offset`, `products`, `routing_numbers`, `oauth`, `include_optional_metadata`, `include_auth_metadata`, `include_payment_initiation_metadata` | n |
| `plaid.update_item_webhook` | `/item/webhook/update` | Set the webhook URL for the linked Item | `item_management` | `webhook` (req) | y |
| `plaid.terminate_item_products` | `/item/products/terminate` | Stop billing and access for products on the linked Item | `item_management` | `reason_code` (req), `reason_note` | y |
| `plaid.get_application` | `/application/get` | Retrieve a connected application's details | `accounts` | `application_id` (req) (x-enum-from: list_item_applications) | n |
| `plaid.list_item_applications` | `/item/application/list` | List applications the user connected to this Item | `accounts` | none | n |
| `plaid.list_item_activity` | `/item/activity/list` | List data access and consent activity for the Item | `accounts` | `cursor`, `count` | n |
| `plaid.get_consent_events` | `/consent/events/get` | List the Item's consent event history | `accounts` | none | n |
| `plaid.get_webhook_verification_key` | `/webhook_verification_key/get` | Fetch the public JWK used to verify a webhook signature | `accounts` | `key_id` (req) | n |
| `plaid.list_webhook_events` | `/beta/webhook_events/list` | List webhooks Plaid sent in the last 7 days | `webhooks` | `cursor`, `start_time`, `count`, `webhook_types`, `webhook_codes`, `item_ids`, `delivery_statuses` | n |
| `plaid.create_link_token` | `/link/token/create` | Create a Link token to start a Plaid Link session | `link` | `client_name` (req), `client_user_id` (req), `country_codes` (req), `language`, `products`, `optional_products`, `required_if_supported_products`, `webhook`, `redirect_uri`, `android_package_name`, `link_customization_name`, `account_filters`, `update_mode`, `user_id`, `payment_initiation`, `identity_verification`, `income_verification`, `employment` | y |
| `plaid.get_link_token` | `/link/token/get` | Retrieve a Link token's sessions and results | `accounts` | `link_token` (req) | n |
| `plaid.sandbox_create_public_token` | `/sandbox/public_token/create` | Create a Sandbox Item and return its public_token | `sandbox` | `institution_id` (req), `initial_products` (req), `options` | y |
| `plaid.sandbox_reset_login` | `/sandbox/item/reset_login` | Force the Sandbox Item into ITEM_LOGIN_REQUIRED | `sandbox` | none | y |
| `plaid.sandbox_fire_webhook` | `/sandbox/item/fire_webhook` | Fire a test webhook for the Sandbox Item | `sandbox` | `webhook_code` (req), `webhook_type` | y |
| `plaid.sandbox_set_verification_status` | `/sandbox/item/set_verification_status` | Set a Sandbox account's micro-deposit verification status | `sandbox` | `account_id` (req) (x-enum-from: get_accounts), `verification_status` (req) | y |
| `plaid.get_transactions_recurring` | `/transactions/recurring/get` | List recurring inflow and outflow transaction streams | `transactions` | `account_ids` (x-enum-from: get_accounts) | n |
| `plaid.refresh_transactions` | `/transactions/refresh` | Ask Plaid to fetch new transactions for the Item now | `transactions_manage` | none | y |
| `plaid.enrich_transactions` | `/transactions/enrich` | Enrich your own transaction records with merchant and category data | `transactions` | `account_type` (req), `transactions` (req) | n |
| `plaid.sandbox_create_transactions` | `/sandbox/transactions/create` | Add custom transactions to the Sandbox Item | `sandbox` | `transactions` (req) | y |
| `plaid.get_auth` | `/auth/get` | Retrieve account and routing numbers for ACH | `auth` | `account_ids` (x-enum-from: get_accounts) | n |
| `plaid.verify_auth_numbers` | `/auth/verify` | Check account and routing numbers against Plaid's database | `auth` | `numbers` (req), `legal_name` | n |
| `plaid.get_identity` | `/identity/get` | Retrieve account-holder names, emails, phones and addresses | `identity` | `account_ids` (x-enum-from: get_accounts) | n |
| `plaid.match_identity` | `/identity/match` | Score how well user details match the account holder | `identity` | `user` (req), `account_ids` (x-enum-from: get_accounts) | n |
| `plaid.refresh_identity` | `/identity/refresh` | Ask Plaid to fetch fresh identity data for the Item | `identity` | none | y |
| `plaid.get_identity_document_uploads` | `/identity/documents/uploads/get` | Retrieve identity data from documents the user uploaded | `identity` | `account_ids` (x-enum-from: get_accounts) | n |
| `plaid.list_identity_match_attempts` | `/identity/match/list` | List Link identity match attempts in a time window | `identity` | `start_time` (req), `end_time` (req), `count`, `cursor` | n |
| `plaid.get_investment_holdings` | `/investments/holdings/get` | Retrieve investment holdings and securities | `investments` | `account_ids` (x-enum-from: get_accounts) | n |
| `plaid.get_investment_transactions` | `/investments/transactions/get` | Retrieve investment transactions for a date range | `investments` | `start_date` (req), `end_date` (req), `account_ids` (x-enum-from: get_accounts), `count`, `offset` | n |
| `plaid.refresh_investments` | `/investments/refresh` | Ask Plaid to fetch fresh investment data for the Item | `investments` | none | y |
| `plaid.get_investments_auth` | `/investments/auth/get` | Retrieve data needed to move an investment account | `investments` | `account_ids` (x-enum-from: get_accounts) | n |
| `plaid.get_liabilities` | `/liabilities/get` | Retrieve credit card, student loan and mortgage details | `liabilities` | `account_ids` (x-enum-from: get_accounts) | n |
| `plaid.list_statements` | `/statements/list` | List bank statements available for the Item | `statements` | none | n |
| `plaid.refresh_statements` | `/statements/refresh` | Ask Plaid to fetch statements for a date range | `statements` | `start_date` (req), `end_date` (req) | y |
| `plaid.signal_decision_report` | `/signal/decision/report` | Report whether you initiated an ACH debit scored by Signal | `signal` | `client_transaction_id` (req), `initiated` (req), `days_funds_on_hold`, `decision_outcome`, `payment_method`, `amount_instantly_available`, `submitted_at` | y |
| `plaid.signal_return_report` | `/signal/return/report` | Report an ACH return for a Signal-scored transaction | `signal` | `client_transaction_id` (req), `return_code` (req), `returned_at` | y |
| `plaid.signal_prepare` | `/signal/prepare` | Opt the Item into Signal so later scores are more accurate | `signal` | none | y |
| `plaid.signal_schedule` | `/signal/schedule` | Get the best date to submit a planned ACH debit | `signal` | `account_id` (req) (x-enum-from: get_accounts), `client_transaction_id` (req), `amount` (req), `default_payment_method` | n |
| `plaid.transfer_get` | `/transfer/get` | Retrieve a transfer by transfer or authorization ID | `transfer` | `transfer_id` (x-enum-from: transfer_list), `authorization_id` | n |
| `plaid.transfer_authorization_cancel` | `/transfer/authorization/cancel` | Cancel an unused transfer authorization | `transfer` | `authorization_id` (req) | y |
| `plaid.transfer_event_list` | `/transfer/event/list` | List transfer events with filters | `transfer` | `start_date`, `end_date`, `transfer_id` (x-enum-from: transfer_list), `account_id` (x-enum-from: get_accounts), `transfer_type`, `event_types`, `sweep_id` (x-enum-from: transfer_sweep_list), `count`, `offset`, `origination_account_id`, `funding_account_id` | n |
| `plaid.transfer_event_sync` | `/transfer/event/sync` | Fetch transfer events after a known event ID | `transfer` | `after_id` (req), `count` | n |
| `plaid.transfer_sweep_get` | `/transfer/sweep/get` | Retrieve a sweep | `transfer` | `sweep_id` (req) (x-enum-from: transfer_sweep_list) | n |
| `plaid.transfer_sweep_list` | `/transfer/sweep/list` | List sweeps with filters | `transfer` | `start_date`, `end_date`, `count`, `offset`, `amount`, `status`, `funding_account_id`, `transfer_id` (x-enum-from: transfer_list), `trigger` | n |
| `plaid.transfer_capabilities_get` | `/transfer/capabilities/get` | Check which transfer networks an account supports | `transfer` | `account_id` (req) (x-enum-from: get_accounts) | n |
| `plaid.transfer_configuration_get` | `/transfer/configuration/get` | Retrieve your Transfer limits and configuration | `transfer` | none | n |
| `plaid.transfer_metrics_get` | `/transfer/metrics/get` | Retrieve Transfer volume, return rates and limit usage | `transfer` | none | n |
| `plaid.transfer_ledger_get` | `/transfer/ledger/get` | Retrieve a Plaid Ledger balance | `transfer` | `ledger_id` | n |
| `plaid.transfer_ledger_event_list` | `/transfer/ledger/event/list` | List Plaid Ledger events | `transfer` | `start_date`, `end_date`, `ledger_id`, `ledger_event_id`, `source_type`, `source_id`, `count`, `offset` | n |
| `plaid.transfer_ledger_deposit` | `/transfer/ledger/deposit` | Deposit funds from your funding account into a Plaid Ledger | `transfer` | `amount` (req), `network` (req), `funding_account_id`, `ledger_id`, `description`, `idempotency_key` (req) | y |
| `plaid.transfer_ledger_withdraw` | `/transfer/ledger/withdraw` | Withdraw funds from a Plaid Ledger to your funding account | `transfer` | `amount` (req), `network` (req), `funding_account_id`, `ledger_id`, `description`, `idempotency_key` (req) | y |
| `plaid.transfer_ledger_distribute` | `/transfer/ledger/distribute` | Move available balance between two Plaid Ledgers | `transfer` | `from_ledger_id` (req), `to_ledger_id` (req), `amount` (req), `description`, `idempotency_key` (req) | y |
| `plaid.transfer_recurring_create` | `/transfer/recurring/create` | Create a recurring transfer on a schedule | `transfer` | `account_id` (req) (x-enum-from: get_accounts), `type` (req), `network` (req), `amount` (req), `description` (req), `schedule` (req), `user` (req), `ach_class`, `funding_account_id`, `user_present`, `iso_currency_code`, `test_clock_id` (x-enum-from: sandbox_transfer_test_clock_list), `device`, `idempotency_key` (req) | y |
| `plaid.transfer_recurring_get` | `/transfer/recurring/get` | Retrieve a recurring transfer | `transfer` | `recurring_transfer_id` (req) (x-enum-from: transfer_recurring_list) | n |
| `plaid.transfer_recurring_list` | `/transfer/recurring/list` | List recurring transfers | `transfer` | `start_time`, `end_time`, `count`, `offset`, `funding_account_id` | n |
| `plaid.transfer_recurring_cancel` | `/transfer/recurring/cancel` | Cancel a recurring transfer | `transfer` | `recurring_transfer_id` (req) (x-enum-from: transfer_recurring_list) | y |
| `plaid.transfer_refund_create` | `/transfer/refund/create` | Refund all or part of a debit transfer | `transfer` | `transfer_id` (req) (x-enum-from: transfer_list), `amount` (req), `idempotency_key` (req) | y |
| `plaid.transfer_refund_get` | `/transfer/refund/get` | Retrieve a refund | `transfer` | `refund_id` (req) | n |
| `plaid.transfer_refund_cancel` | `/transfer/refund/cancel` | Cancel a pending refund | `transfer` | `refund_id` (req) | y |
| `plaid.transfer_intent_create` | `/transfer/intent/create` | Create a transfer intent to run through the Transfer UI | `transfer` | `mode` (req), `amount` (req), `description` (req), `user` (req), `account_id` (x-enum-from: get_accounts), `network`, `ach_class`, `origination_account_id`, `funding_account_id`, `metadata`, `iso_currency_code`, `require_guarantee` | y |
| `plaid.transfer_intent_get` | `/transfer/intent/get` | Retrieve a transfer intent and its outcome | `transfer` | `transfer_intent_id` (req) | n |
| `plaid.transfer_repayment_list` | `/transfer/repayment/list` | List Guarantee repayments | `transfer` | `start_date`, `end_date`, `count`, `offset` | n |
| `plaid.transfer_repayment_return_list` | `/transfer/repayment/return/list` | List the returns covered by a repayment | `transfer` | `repayment_id` (req) (x-enum-from: transfer_repayment_list), `count`, `offset` | n |
| `plaid.sandbox_transfer_simulate` | `/sandbox/transfer/simulate` | Simulate a transfer event in Sandbox | `transfer` | `transfer_id` (req) (x-enum-from: transfer_list), `event_type` (req), `failure_reason`, `test_clock_id` (x-enum-from: sandbox_transfer_test_clock_list), `webhook` | y |
| `plaid.sandbox_transfer_sweep_simulate` | `/sandbox/transfer/sweep/simulate` | Simulate creating a sweep in Sandbox | `transfer` | `test_clock_id` (x-enum-from: sandbox_transfer_test_clock_list), `webhook` | y |
| `plaid.sandbox_transfer_refund_simulate` | `/sandbox/transfer/refund/simulate` | Simulate a refund event in Sandbox | `transfer` | `refund_id` (req), `event_type` (req), `failure_reason`, `test_clock_id` (x-enum-from: sandbox_transfer_test_clock_list), `webhook` | y |
| `plaid.sandbox_transfer_fire_webhook` | `/sandbox/transfer/fire_webhook` | Fire a TRANSFER_EVENTS_UPDATE webhook in Sandbox | `transfer` | `webhook` (req) | y |
| `plaid.sandbox_transfer_ledger_simulate_available` | `/sandbox/transfer/ledger/simulate_available` | Simulate pending Ledger balance becoming available in Sandbox | `transfer` | `ledger_id`, `test_clock_id` (x-enum-from: sandbox_transfer_test_clock_list), `webhook` | y |
| `plaid.sandbox_transfer_ledger_deposit_simulate` | `/sandbox/transfer/ledger/deposit/simulate` | Simulate a Ledger deposit sweep event in Sandbox | `transfer` | `sweep_id` (req) (x-enum-from: transfer_sweep_list), `event_type` (req), `failure_reason` | y |
| `plaid.sandbox_transfer_ledger_withdraw_simulate` | `/sandbox/transfer/ledger/withdraw/simulate` | Simulate a Ledger withdrawal sweep event in Sandbox | `transfer` | `sweep_id` (req) (x-enum-from: transfer_sweep_list), `event_type` (req), `failure_reason` | y |
| `plaid.sandbox_transfer_test_clock_create` | `/sandbox/transfer/test_clock/create` | Create a Sandbox test clock for recurring transfers | `transfer` | `virtual_time` | y |
| `plaid.sandbox_transfer_test_clock_advance` | `/sandbox/transfer/test_clock/advance` | Advance a Sandbox test clock | `transfer` | `test_clock_id` (req) (x-enum-from: sandbox_transfer_test_clock_list), `new_virtual_time` (req) | y |
| `plaid.sandbox_transfer_test_clock_get` | `/sandbox/transfer/test_clock/get` | Retrieve a Sandbox test clock | `transfer` | `test_clock_id` (req) (x-enum-from: sandbox_transfer_test_clock_list) | n |
| `plaid.sandbox_transfer_test_clock_list` | `/sandbox/transfer/test_clock/list` | List Sandbox test clocks | `transfer` | `start_virtual_time`, `end_virtual_time`, `count`, `offset` | n |
| `plaid.payment_initiation_recipient_create` | `/payment_initiation/recipient/create` | Create a payment recipient (UK/EU PIS) | `payment_initiation` | `name` (req), `iban`, `bacs`, `address` | y |
| `plaid.payment_initiation_recipient_get` | `/payment_initiation/recipient/get` | Retrieve a payment recipient | `payment_initiation` | `recipient_id` (req) (x-enum-from: payment_initiation_recipient_list) | n |
| `plaid.payment_initiation_recipient_list` | `/payment_initiation/recipient/list` | List payment recipients | `payment_initiation` | `count`, `cursor` | n |
| `plaid.payment_initiation_reverse` | `/payment_initiation/payment/reverse` | Refund a settled payment to the payer from your e-wallet | `payment_initiation` | `payment_id` (req) (x-enum-from: payment_initiation_list), `reference` (req), `amount`, `counterparty_date_of_birth`, `counterparty_address`, `idempotency_key` (req) | y |
| `plaid.payment_initiation_consent_create` | `/payment_initiation/consent/create` | Create a payment consent for variable recurring payments | `payment_initiation` | `recipient_id` (req) (x-enum-from: payment_initiation_recipient_list), `reference` (req), `constraints` (req), `scopes`, `type`, `payer_details` | y |
| `plaid.payment_initiation_consent_get` | `/payment_initiation/consent/get` | Retrieve a payment consent | `payment_initiation` | `consent_id` (req) | n |
| `plaid.payment_initiation_consent_revoke` | `/payment_initiation/consent/revoke` | Revoke a payment consent | `payment_initiation` | `consent_id` (req) | y |
| `plaid.payment_initiation_consent_execute` | `/payment_initiation/consent/payment/execute` | Make a payment under an authorised payment consent | `payment_initiation` | `consent_id` (req), `amount` (req), `reference`, `scope`, `processing_mode`, `idempotency_key` (req) | y |
| `plaid.sandbox_payment_simulate` | `/sandbox/payment/simulate` | Simulate a payment status change in Sandbox | `payment_initiation` | `payment_id` (req) (x-enum-from: payment_initiation_list), `status` (req), `webhook` (req) | y |
| `plaid.wallet_create` | `/wallet/create` | Create an e-wallet | `wallet` | `iso_currency_code` (req) | y |
| `plaid.wallet_get` | `/wallet/get` | Retrieve an e-wallet's balance and account numbers | `wallet` | `wallet_id` (req) (x-enum-from: wallet_list) | n |
| `plaid.wallet_list` | `/wallet/list` | List e-wallets | `wallet` | `iso_currency_code`, `cursor`, `count` | n |
| `plaid.wallet_transaction_execute` | `/wallet/transaction/execute` | Pay out from an e-wallet to a counterparty | `wallet` | `wallet_id` (req) (x-enum-from: wallet_list), `counterparty` (req), `amount` (req), `reference` (req), `originating_fund_source`, `idempotency_key` (req) | y |
| `plaid.wallet_transaction_get` | `/wallet/transaction/get` | Retrieve an e-wallet transaction | `wallet` | `transaction_id` (req) (x-enum-from: wallet_transaction_list) | n |
| `plaid.wallet_transaction_list` | `/wallet/transaction/list` | List an e-wallet's transactions | `wallet` | `wallet_id` (req) (x-enum-from: wallet_list), `cursor`, `count`, `start_time`, `end_time` | n |
| `plaid.unlink_item_application` | `/item/application/unlink` | Disconnect an application from the Item | `item_management` | `application_id` (req) (x-enum-from: list_item_applications) | y |
| `plaid.update_item_application_scopes` | `/item/application/scopes/update` | Change which products and accounts an application can access | `item_management` | `application_id` (req) (x-enum-from: list_item_applications), `scopes` (req), `context` (req), `state` | y |
| `plaid.sandbox_seed_item_application` | `/sandbox/item/application/seed` | Connect an application to the Sandbox Item for Permissions Manager tests | `sandbox` | `application_id` (req) | y |
| `plaid.exchange_link_correlation_id` | `/link/oauth/correlation_id/exchange` | Exchange an OAuth redirect link_correlation_id for its Link token | `link` | `link_correlation_id` (req) | n |
| `plaid.sandbox_select_oauth_accounts` | `/sandbox/oauth/select_accounts` | Save account choices for a Sandbox Platypus OAuth connection | `sandbox` | `oauth_state_id` (req), `accounts` (req) | y |
| `plaid.issues_search` | `/issues/search` | Find a known connection issue for an Item or Link session | `accounts` | `item_id`, `link_session_id`, `link_session_request_id` | n |
| `plaid.issues_get` | `/issues/get` | Retrieve a connection issue | `accounts` | `issue_id` (req) | n |
| `plaid.issues_subscribe` | `/issues/subscribe` | Get a webhook when a connection issue changes status | `webhooks` | `issue_id` (req), `webhook` (req) | y |
| `plaid.institution_issues_get` | `/beta/issues/v1/get` | Retrieve a known institution issue | `accounts` | `issue_id` (req) | n |
| `plaid.institution_issues_list` | `/beta/issues/v1/list` | List high-severity issues at an institution | `accounts` | `institution_id` (req) (x-enum-from: list_institutions) | n |
| `plaid.institution_issues_match` | `/beta/issues/v1/match` | Match an Item, account, request or Link session to institution issues | `accounts` | `identifier_type` (req), `identifier` (req) | n |
| `plaid.institution_issues_subscribe` | `/beta/issues/v1/subscribe` | Get a webhook when an institution issue is resolved | `webhooks` | `issue_id` (req), `webhook` (req) | y |
| `plaid.institution_issues_unsubscribe` | `/beta/issues/v1/unsubscribe` | Stop webhooks for an institution issue | `webhooks` | `issue_id` (req) | y |
| `plaid.get_network_status` | `/network/status/get` | Check whether Plaid has a returning-user profile for a phone number | `identity` | `phone_number` (req), `template_id` | n |
| `plaid.get_profile_network_status` | `/profile/network_status/get` | Check whether Plaid has a matching profile for a phone number | `identity` | `phone_number` (req) | n |
| `plaid.cashflow_report_get` | `/cashflow_report/get` | Retrieve the Item's Cashflow Report transactions, paged | `transactions` | `days_requested` (req), `count`, `cursor`, `account_ids` (x-enum-from: get_accounts) | n |
| `plaid.cashflow_report_transactions_get` | `/cashflow_report/transactions/get` | Page through the transactions in the Item's Cashflow Report | `transactions` | `count`, `cursor`, `account_ids` (x-enum-from: get_accounts) | n |
| `plaid.cashflow_report_insights_get` | `/cashflow_report/insights/get` | Retrieve cash flow insights from the Item's Cashflow Report | `transactions` | none | n |
| `plaid.cashflow_report_refresh` | `/cashflow_report/refresh` | Rebuild the Item's Cashflow Report with fresh data | `transactions_manage` | `days_requested` (req) | y |
| `plaid.transactions_rules_create` | `/beta/transactions/rules/v1/create` | Create a rule that recategorizes a user's matching transactions | `transactions_manage` | `client_user_id` (req), `pfc_primary_category` (req), `pfc_detailed_category` (req), `rule_details` (req) | y |
| `plaid.transactions_rules_list` | `/beta/transactions/rules/v1/list` | List a user's transaction category rules | `transactions` | `client_user_id` (req) | n |
| `plaid.transactions_rules_remove` | `/beta/transactions/rules/v1/remove` | Delete a transaction category rule | `transactions_manage` | `client_user_id` (req), `rule_id` (req) | y |
| `plaid.transactions_user_insights_get` | `/beta/transactions/user_insights/v1/get` | Retrieve insights built from a user's enriched transactions | `transactions` | `client_user_id` (req) | n |
| `plaid.transfer_return_recover` | `/transfer/return/recover` | Record money recovered after a transfer was returned | `transfer` | `transfer_id` (req) (x-enum-from: transfer_list), `amount` (req), `idempotency_key` (req) | y |
| `plaid.asset_report_create` | `/asset_report/create` | Create an Asset Report for the Item | `assets` | `days_requested` (req), `client_report_id`, `webhook`, `include_fast_report`, `products`, `add_ons`, `user`, `require_all_items` | y |
| `plaid.asset_report_get` | `/asset_report/get` | Retrieve a finished Asset Report | `assets` | `asset_report_token` (req), `include_insights`, `fast_report`, `days_to_include` | n |
| `plaid.asset_report_refresh` | `/asset_report/refresh` | Create a new Asset Report from an existing one with fresh data | `assets` | `asset_report_token` (req), `days_requested`, `client_report_id`, `webhook`, `user` | y |
| `plaid.asset_report_filter` | `/asset_report/filter` | Create a copy of an Asset Report without some accounts | `assets` | `asset_report_token` (req), `account_ids_to_exclude` (req) (x-enum-from: get_accounts) | y |
| `plaid.asset_report_remove` | `/asset_report/remove` | Delete an Asset Report and revoke its audit copies | `assets` | `asset_report_token` (req) | y |
| `plaid.asset_report_audit_copy_remove` | `/asset_report/audit_copy/remove` | Revoke an auditor's access to an Asset Report audit copy | `assets` | `audit_copy_token` (req) | y |
| `plaid.credit_audit_copy_token_remove` | `/credit/audit_copy_token/remove` | Revoke an Asset or Income Report audit copy token | `assets` | `audit_copy_token` (req) | y |
| `plaid.user_create` | `/user/create` | Create a Plaid user for user-based products | `users` | `client_user_id` (req), `identity`, `end_customer`, `with_upgraded_user` | y |
| `plaid.user_get` | `/user/get` | Retrieve a Plaid user and their identity details | `users` | `user_id` (req) | n |
| `plaid.user_update` | `/user/update` | Update a Plaid user's identity details | `users` | `user_id`, `user_token`, `identity` (req) | y |
| `plaid.user_remove` | `/user/remove` | Delete a Plaid user and its associated Items | `users` | `user_id`, `user_token` | y |
| `plaid.user_identity_remove` | `/user/identity/remove` | Erase a Plaid user's stored identity details | `users` | `user_id` (req) | y |
| `plaid.user_products_terminate` | `/user/products/terminate` | End billing for a user's user-based products | `users` | `user_id` (req), `reason_code` (req), `reason_note` | y |
| `plaid.user_items_get` | `/user/items/get` | List the Items associated with a Plaid user | `users` | `user_id`, `user_token` | n |
| `plaid.user_items_associate` | `/user/items/associate` | Associate Items with a Plaid user | `users` | `user_id` (req), `item_ids` (req) | y |
| `plaid.user_items_remove` | `/user/items/remove` | Remove Items from a Plaid user | `users` | `user_id`, `user_token`, `item_ids` (req) | y |
| `plaid.user_third_party_token_remove` | `/user/third_party_token/remove` | Revoke a third-party user token | `users` | `third_party_user_token` (req) | y |
| `plaid.user_transactions_refresh` | `/user/transactions/refresh` | Refresh transactions on all of a user's Items | `users` | `user_id` (req) | y |
| `plaid.user_financial_data_refresh` | `/user/financial_data/refresh` | Refresh financial data on all of a user's Items | `users` | `user_id` (req) | y |
| `plaid.credit_sessions_get` | `/credit/sessions/get` | List a user's Link sessions and their results | `users` | `user_id`, `user_token` | n |
| `plaid.sandbox_user_reset_login` | `/sandbox/user/reset_login` | Force a Sandbox user's Items into a login-required state | `users` | `user_id`, `user_token`, `item_ids` | y |
| `plaid.sandbox_user_fire_webhook` | `/sandbox/user/fire_webhook` | Fire a test user webhook in Sandbox | `users` | `user_id`, `user_token`, `webhook_type` (req), `webhook_code` (req), `webhook` (req) | y |
| `plaid.credit_bank_income_get` | `/credit/bank_income/get` | Retrieve a user's bank income report | `income` | `user_id`, `user_token`, `count` | n |
| `plaid.credit_payroll_income_get` | `/credit/payroll_income/get` | Retrieve a user's payroll income data | `income` | `user_id`, `user_token`, `item_ids` | n |
| `plaid.credit_payroll_income_risk_signals_get` | `/credit/payroll_income/risk_signals/get` | Retrieve fraud signals for a user's uploaded payroll documents | `income` | `user_id`, `user_token` | n |
| `plaid.credit_payroll_income_refresh` | `/credit/payroll_income/refresh` | Refresh a user's digital payroll income data | `income` | `user_id`, `user_token`, `item_ids`, `webhook` | y |
| `plaid.credit_payroll_income_parsing_config_update` | `/credit/payroll_income/parsing_config/update` | Choose which analyses run on a user's uploaded income documents | `income` | `user_id`, `user_token`, `item_id`, `parsing_config` (req) | y |
| `plaid.credit_bank_statements_uploads_get` | `/credit/bank_statements/uploads/get` | Retrieve data parsed from a user's uploaded bank statements | `income` | `user_id`, `user_token`, `item_ids` | n |
| `plaid.credit_employment_get` | `/credit/employment/get` | Retrieve a user's employment summary | `income` | `user_id`, `user_token` | n |
| `plaid.credit_bank_employment_get` | `/beta/credit/v1/bank_employment/get` | Retrieve employment reports derived from a user's bank data | `income` | `user_token` (req) | n |
| `plaid.sandbox_income_fire_webhook` | `/sandbox/income/fire_webhook` | Fire a test Income webhook in Sandbox | `income` | `item_id` (req), `user_id`, `webhook` (req), `webhook_code` (req), `verification_status` | y |
| `plaid.identity_verification_create` | `/identity_verification/create` | Start an Identity Verification for a user | `identity_verification` | `template_id` (req), `client_user_id`, `user_id`, `gave_consent` (req), `is_shareable` (req), `language`, `user`, `is_idempotent` | y |
| `plaid.identity_verification_get` | `/identity_verification/get` | Retrieve an Identity Verification | `identity_verification` | `identity_verification_id` (req) (x-enum-from: identity_verification_list) | n |
| `plaid.identity_verification_list` | `/identity_verification/list` | List a user's Identity Verifications for a template | `identity_verification` | `template_id` (req), `client_user_id`, `user_id`, `cursor` | n |
| `plaid.identity_verification_retry` | `/identity_verification/retry` | Let a user retry an Identity Verification | `identity_verification` | `client_user_id` (req), `template_id` (req), `strategy` (req), `user`, `steps`, `is_shareable` | y |
| `plaid.identity_verification_autofill_create` | `/identity_verification/autofill/create` | Prefill an Identity Verification with data Plaid already holds | `identity_verification` | `identity_verification_id` (req) (x-enum-from: identity_verification_list) | y |
| `plaid.business_verification_create` | `/business_verification/create` | Start a Business Verification (KYB) for a business | `identity_verification` | `client_user_id` (req), `business` | y |
| `plaid.business_verification_get` | `/business_verification/get` | Retrieve a Business Verification | `identity_verification` | `business_verification_id` (req) | n |
| `plaid.watchlist_screening_individual_create` | `/watchlist_screening/individual/create` | Screen a person against watchlists | `monitor` | `search_terms` (req), `client_user_id` | y |
| `plaid.watchlist_screening_individual_get` | `/watchlist_screening/individual/get` | Retrieve an individual watchlist screening | `monitor` | `watchlist_screening_id` (req) (x-enum-from: watchlist_screening_individual_list) | n |
| `plaid.watchlist_screening_individual_update` | `/watchlist_screening/individual/update` | Update an individual watchlist screening's terms, status or assignee | `monitor` | `watchlist_screening_id` (req) (x-enum-from: watchlist_screening_individual_list), `search_terms`, `assignee` (x-enum-from: dashboard_user_list), `status`, `client_user_id`, `reset_fields` | y |
| `plaid.watchlist_screening_individual_list` | `/watchlist_screening/individual/list` | List individual watchlist screenings in a program | `monitor` | `watchlist_program_id` (req) (x-enum-from: watchlist_screening_individual_program_list), `client_user_id`, `status`, `assignee` (x-enum-from: dashboard_user_list), `cursor` | n |
| `plaid.watchlist_screening_individual_history_list` | `/watchlist_screening/individual/history/list` | List the change history of an individual screening | `monitor` | `watchlist_screening_id` (req) (x-enum-from: watchlist_screening_individual_list), `cursor` | n |
| `plaid.watchlist_screening_individual_hit_list` | `/watchlist_screening/individual/hit/list` | List watchlist hits for an individual screening | `monitor` | `watchlist_screening_id` (req) (x-enum-from: watchlist_screening_individual_list), `cursor` | n |
| `plaid.watchlist_screening_individual_review_create` | `/watchlist_screening/individual/review/create` | Confirm or dismiss hits on an individual screening | `monitor` | `watchlist_screening_id` (req) (x-enum-from: watchlist_screening_individual_list), `confirmed_hits`, `dismissed_hits`, `comment` | y |
| `plaid.watchlist_screening_individual_review_list` | `/watchlist_screening/individual/review/list` | List reviews of an individual screening | `monitor` | `watchlist_screening_id` (req) (x-enum-from: watchlist_screening_individual_list), `cursor` | n |
| `plaid.watchlist_screening_individual_program_get` | `/watchlist_screening/individual/program/get` | Retrieve an individual watchlist screening program | `monitor` | `watchlist_program_id` (req) (x-enum-from: watchlist_screening_individual_program_list) | n |
| `plaid.watchlist_screening_individual_program_list` | `/watchlist_screening/individual/program/list` | List individual watchlist screening programs | `monitor` | `cursor` | n |
| `plaid.watchlist_screening_entity_create` | `/watchlist_screening/entity/create` | Screen an entity against watchlists | `monitor` | `search_terms` (req), `client_user_id` | y |
| `plaid.watchlist_screening_entity_get` | `/watchlist_screening/entity/get` | Retrieve an entity watchlist screening | `monitor` | `entity_watchlist_screening_id` (req) (x-enum-from: watchlist_screening_entity_list) | n |
| `plaid.watchlist_screening_entity_update` | `/watchlist_screening/entity/update` | Update an entity watchlist screening's terms, status or assignee | `monitor` | `entity_watchlist_screening_id` (req) (x-enum-from: watchlist_screening_entity_list), `search_terms`, `assignee` (x-enum-from: dashboard_user_list), `status`, `client_user_id`, `reset_fields` | y |
| `plaid.watchlist_screening_entity_list` | `/watchlist_screening/entity/list` | List entity watchlist screenings in a program | `monitor` | `entity_watchlist_program_id` (req) (x-enum-from: watchlist_screening_entity_program_list), `client_user_id`, `status`, `assignee` (x-enum-from: dashboard_user_list), `cursor` | n |
| `plaid.watchlist_screening_entity_history_list` | `/watchlist_screening/entity/history/list` | List the change history of an entity screening | `monitor` | `entity_watchlist_screening_id` (req) (x-enum-from: watchlist_screening_entity_list), `cursor` | n |
| `plaid.watchlist_screening_entity_hit_list` | `/watchlist_screening/entity/hit/list` | List watchlist hits for an entity screening | `monitor` | `entity_watchlist_screening_id` (req) (x-enum-from: watchlist_screening_entity_list), `cursor` | n |
| `plaid.watchlist_screening_entity_review_create` | `/watchlist_screening/entity/review/create` | Confirm or dismiss hits on an entity screening | `monitor` | `entity_watchlist_screening_id` (req) (x-enum-from: watchlist_screening_entity_list), `confirmed_hits`, `dismissed_hits`, `comment` | y |
| `plaid.watchlist_screening_entity_review_list` | `/watchlist_screening/entity/review/list` | List reviews of an entity screening | `monitor` | `entity_watchlist_screening_id` (req) (x-enum-from: watchlist_screening_entity_list), `cursor` | n |
| `plaid.watchlist_screening_entity_program_get` | `/watchlist_screening/entity/program/get` | Retrieve an entity watchlist screening program | `monitor` | `entity_watchlist_program_id` (req) (x-enum-from: watchlist_screening_entity_program_list) | n |
| `plaid.watchlist_screening_entity_program_list` | `/watchlist_screening/entity/program/list` | List entity watchlist screening programs | `monitor` | `cursor` | n |
| `plaid.dashboard_user_get` | `/dashboard_user/get` | Retrieve a Plaid Dashboard user, such as a screening reviewer | `monitor` | `dashboard_user_id` (req) (x-enum-from: dashboard_user_list) | n |
| `plaid.dashboard_user_list` | `/dashboard_user/list` | List Plaid Dashboard users | `monitor` | `cursor` | n |
| `plaid.protect_compute` | `/protect/compute` | Compute a Protect Trust Index score for a user | `protect` | `model` (req), `user_id`, `client_user_id`, `model_inputs` | n |
| `plaid.protect_user_insights_get` | `/protect/user/insights/get` | Retrieve a user's latest Protect score and fraud reports | `protect` | `user_id`, `client_user_id` | n |
| `plaid.protect_report_create` | `/protect/report/create` | Report a fraud or risk incident to Plaid Protect | `protect` | `report_type` (req), `report_confidence` (req), `report_source` (req), `user_id`, `incident_event`, `bank_account`, `ach_return_code`, `notes` | y |
| `plaid.protect_cash_advance_decision_create` | `/protect/cash_advance/decision/create` | Record a cash advance approval or decline for Protect scoring | `protect` | `user_id`, `client_user_id`, `decision` (req), `decision_time` (req), `is_taken`, `client_advance_id`, `advance_type`, `previous_advance_count`, `cash_advance` | y |
| `plaid.protect_cash_advance_repayment_create` | `/protect/cash_advance/repayment/create` | Record a cash advance repayment for Protect scoring | `protect` | `user_id`, `client_user_id`, `client_advance_id` (req), `status` (req), `repayment` (req), `repayment_time` | y |
| `plaid.ewa_report_get` | `/beta/ewa_report/v1/get` | Retrieve the Item's earned wage access risk scores | `protect` | none | n |
| `plaid.cash_advance_income_insights_get` | `/beta/cash_advance/income_insights/v1/get` | Retrieve a user's next pay date and income streams for cash advances | `protect` | `user_id` (req) | n |

Money movers (`transfer_ledger_deposit`, `transfer_ledger_withdraw`,
`transfer_ledger_distribute`, `transfer_recurring_create`,
`transfer_refund_create`, `payment_initiation_reverse`,
`payment_initiation_consent_execute`, `wallet_transaction_execute`,
`transfer_return_recover`) always
send an `idempotency_key`. The schema requires it, so a retry reuses the
caller's key and Plaid returns the original result instead of moving money
twice. The adapter generates a UUID4 only for a direct call that skips
schema validation. Plaid caps the key at 50 characters on Transfer and 128
on Payment Initiation and wallets.

## Scope options

| Scope | Label | Default | Capabilities |
|---|---|---|---|
| `accounts` | View linked bank accounts, items, institutions | yes | 18: `get_accounts`, `get_balances`, `get_item`, `remove_item`, `get_institution_by_id`, `search_institutions`, `list_institutions`, `get_application`, `list_item_applications`, `list_item_activity`, `get_consent_events`, `get_webhook_verification_key`, `get_link_token`, `issues_search`, `issues_get`, `institution_issues_get`, `institution_issues_list`, `institution_issues_match` |
| `transactions` | View bank transactions | yes | 9: `get_transactions`, `sync_transactions`, `get_transactions_recurring`, `enrich_transactions`, `cashflow_report_get`, `cashflow_report_transactions_get`, `cashflow_report_insights_get`, `transactions_rules_list`, `transactions_user_insights_get` |
| `item_management` | Change Item webhooks, products and connected apps | no | 4: `update_item_webhook`, `terminate_item_products`, `unlink_item_application`, `update_item_application_scopes` |
| `link` | Create Plaid Link tokens to connect bank accounts | no | 2: `create_link_token`, `exchange_link_correlation_id` |
| `webhooks` | View webhook history and subscribe to issue alerts | no | 4: `list_webhook_events`, `issues_subscribe`, `institution_issues_subscribe`, `institution_issues_unsubscribe` |
| `sandbox` | Simulate Items, logins and transactions in Sandbox | no | 7: `sandbox_create_public_token`, `sandbox_reset_login`, `sandbox_fire_webhook`, `sandbox_set_verification_status`, `sandbox_seed_item_application`, `sandbox_select_oauth_accounts`, `sandbox_create_transactions` |
| `transactions_manage` | Refresh transactions and manage categorization rules | no | 4: `refresh_transactions`, `cashflow_report_refresh`, `transactions_rules_create`, `transactions_rules_remove` |
| `transfer` | Move money via Plaid Transfer (ACH) | no | 41: `transfer_authorization_create`, `transfer_create`, `transfer_cancel`, `transfer_list`, `transfer_get`, `transfer_authorization_cancel`, `transfer_event_list`, `transfer_event_sync`, `transfer_sweep_get`, `transfer_sweep_list`, `transfer_capabilities_get`, `transfer_configuration_get`, `transfer_metrics_get`, `transfer_ledger_get`, `transfer_ledger_event_list`, `transfer_ledger_deposit`, `transfer_ledger_withdraw`, `transfer_ledger_distribute`, `transfer_recurring_create`, `transfer_recurring_get`, `transfer_recurring_list`, `transfer_recurring_cancel`, `transfer_refund_create`, `transfer_refund_get`, `transfer_refund_cancel`, `transfer_intent_create`, `transfer_intent_get`, `transfer_repayment_list`, `transfer_repayment_return_list`, `sandbox_transfer_simulate`, `sandbox_transfer_sweep_simulate`, `sandbox_transfer_refund_simulate`, `sandbox_transfer_fire_webhook`, `sandbox_transfer_ledger_simulate_available`, `sandbox_transfer_ledger_deposit_simulate`, `sandbox_transfer_ledger_withdraw_simulate`, `sandbox_transfer_test_clock_create`, `sandbox_transfer_test_clock_advance`, `sandbox_transfer_test_clock_get`, `sandbox_transfer_test_clock_list`, `transfer_return_recover` |
| `payment_initiation` | Initiate outbound payments (UK/EU PIS) | no | 12: `payment_initiation_create`, `payment_initiation_get`, `payment_initiation_list`, `payment_initiation_recipient_create`, `payment_initiation_recipient_get`, `payment_initiation_recipient_list`, `payment_initiation_reverse`, `payment_initiation_consent_create`, `payment_initiation_consent_get`, `payment_initiation_consent_revoke`, `payment_initiation_consent_execute`, `sandbox_payment_simulate` |
| `signal` | Score ACH risk via Plaid Signal | no | 5: `signal_evaluate`, `signal_decision_report`, `signal_return_report`, `signal_prepare`, `signal_schedule` |
| `identity` | View account-holder identity | no | 7: `get_identity`, `match_identity`, `refresh_identity`, `get_identity_document_uploads`, `list_identity_match_attempts`, `get_network_status`, `get_profile_network_status` |
| `auth` | View ACH routing/account numbers | no | 2: `get_auth`, `verify_auth_numbers` |
| `investments` | View investment holdings and transactions | no | 4: `get_investment_holdings`, `get_investment_transactions`, `refresh_investments`, `get_investments_auth` |
| `liabilities` | View credit and loan liabilities | no | 1: `get_liabilities` |
| `statements` | View bank statement records | no | 2: `list_statements`, `refresh_statements` |
| `wallet` | Manage e-wallets and pay out from them (UK/EU) | no | 6: `wallet_create`, `wallet_get`, `wallet_list`, `wallet_transaction_execute`, `wallet_transaction_get`, `wallet_transaction_list` |
| `assets` | Create and manage Asset Reports | no | 7: `asset_report_create`, `asset_report_get`, `asset_report_refresh`, `asset_report_filter`, `asset_report_remove`, `asset_report_audit_copy_remove`, `credit_audit_copy_token_remove` |
| `users` | Manage Plaid users for user-based products | no | 15: `user_create`, `user_get`, `user_update`, `user_remove`, `user_identity_remove`, `user_products_terminate`, `user_items_get`, `user_items_associate`, `user_items_remove`, `user_third_party_token_remove`, `user_transactions_refresh`, `user_financial_data_refresh`, `credit_sessions_get`, `sandbox_user_reset_login`, `sandbox_user_fire_webhook` |
| `income` | View income and employment data | no | 9: `credit_bank_income_get`, `credit_payroll_income_get`, `credit_payroll_income_risk_signals_get`, `credit_payroll_income_refresh`, `credit_payroll_income_parsing_config_update`, `credit_bank_statements_uploads_get`, `credit_employment_get`, `credit_bank_employment_get`, `sandbox_income_fire_webhook` |
| `identity_verification` | Run identity and business verification (KYC/KYB) | no | 7: `identity_verification_create`, `identity_verification_get`, `identity_verification_list`, `identity_verification_retry`, `identity_verification_autofill_create`, `business_verification_create`, `business_verification_get` |
| `monitor` | Screen people and businesses against watchlists | no | 22: `watchlist_screening_individual_create`, `watchlist_screening_individual_get`, `watchlist_screening_individual_update`, `watchlist_screening_individual_list`, `watchlist_screening_individual_history_list`, `watchlist_screening_individual_hit_list`, `watchlist_screening_individual_review_create`, `watchlist_screening_individual_review_list`, `watchlist_screening_individual_program_get`, `watchlist_screening_individual_program_list`, `watchlist_screening_entity_create`, `watchlist_screening_entity_get`, `watchlist_screening_entity_update`, `watchlist_screening_entity_list`, `watchlist_screening_entity_history_list`, `watchlist_screening_entity_hit_list`, `watchlist_screening_entity_review_create`, `watchlist_screening_entity_review_list`, `watchlist_screening_entity_program_get`, `watchlist_screening_entity_program_list`, `dashboard_user_get`, `dashboard_user_list` |
| `protect` | Score fraud and cash advance risk (Protect) | no | 7: `protect_compute`, `protect_user_insights_get`, `protect_report_create`, `protect_cash_advance_decision_create`, `protect_cash_advance_repayment_create`, `ewa_report_get`, `cash_advance_income_insights_get` |

These mirror Plaid's product enablement (each product is toggled per app +
per Item in the dashboard). The two default scopes are read-only, apart from
`remove_item`. Item changes, Link tokens, client-wide webhook history, issue
subscriptions, billable refreshes and transaction rules each sit in their own
opt-in scope. Item and transaction simulators sit in `sandbox`; the other
simulators sit in the scope of the product they simulate. Plaid rejects
simulators outside the Sandbox environment.

## Verify method

**Probe:** `plaid.get_accounts` (`POST https://{env}.plaid.com/accounts/get` with the Item's `access_token`), run once with no params. It is the cheapest signed call and surfaces `ITEM_LOGIN_REQUIRED`. A failed probe is the verify result; nothing else is tried.

**Credentials exercised:** the stored `client_id` + `secret` in the request body AND the per-Item `access_token` (NOT an HTTP auth header — Plaid carries all credentials in the JSON envelope).

**Status mapping (Plaid returns HTTP 4xx with structured error envelopes — inspect `error_code` in addition to HTTP status):**
- 200 → `verified=true`.
- 400 with `error_code: "ITEM_LOGIN_REQUIRED"` → `INVALID_TOKEN` — mark the integration "needs reconnect" (user must redo Plaid Link).
- 400 with `error_code: "INVALID_API_KEYS"` → `INVALID_TOKEN` (`client_id`/`secret` rotated or wrong env).
- 400 with `error_code: "INVALID_ACCESS_TOKEN"` → `INVALID_TOKEN`.
- 400 with `error_code: "PRODUCT_NOT_READY"` → `UPSTREAM_ERROR`, retryable.
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** Plaid's "Item needs re-auth" is the canonical credential-rot failure for this connector. Verify must trigger an `ITEM_LOGIN_REQUIRED` re-Link prompt in the UI, not just mark the integration broken.

## Provider notes

- **Everything is POST.** Plaid's API takes `client_id` / `secret` in the
  POST body — not Bearer headers. Item-scoped calls also include
  `access_token` in the body.
- **Auth-error promotion.** A 400 with `error_code: INVALID_API_KEYS`,
  `INVALID_ACCESS_TOKEN` or `ITEM_LOGIN_REQUIRED` is mapped to
  `INVALID_TOKEN` (instead of the default `BAD_REQUEST`) so the platform
  triggers a re-auth flow. This is implemented via a `_PlaidHTTPClient`
  subclass.
- **Reports still building.** Asset, Cashflow and Income reads return a 400
  with `error_code: PRODUCT_NOT_READY` until the report is ready. That maps
  to a retryable `UPSTREAM_ERROR`, so callers poll again later.
- **Environment lockout.** Sandbox / Development / Production keys + tokens
  must all come from the same environment. The connector doesn't validate
  this client-side — Plaid 400s if you mix them.
- **Link tokens, not exchange.** `create_link_token` mints a Link token
  (pass `update_mode` to re-link the stored Item). Exchanging the resulting
  `public_token` is left to the platform: the response is the
  `access_token` credential itself, which an agent must never see.
- **Excluded endpoints.** `/item/public_token/exchange`, `/item/import`,
  `/item/access_token/invalidate` and `/transfer/migrate_account` return a
  new `access_token`; the `/processor/*` token minting endpoints return
  third-party credentials. Processor-token reads, `/partner/*` reseller
  calls, Transfer for Platforms originator onboarding and FDX endpoints
  need credentials or partner approval this connector does not hold.
  `/statements/download` and the `*/pdf/get` endpoints return binary PDFs.
  Deprecated endpoints (`/bank_transfer/*`, `/beacon/*`, legacy income,
  `/categories/get`, `/payment_profile/*`) are not exposed.
- **Sharing tokens are not minted.** `/asset_report/audit_copy/create`,
  `/credit/audit_copy_token/create`, `/credit/audit_copy_token/update`,
  `/credit/relay/create` and `/user/third_party_token/create` hand another
  Plaid client access to report or user data, the same class as processor
  tokens. Their revoke and remove calls are exposed.
  `/asset_report/audit_copy/get` and the `/credit/relay/*` reads are called
  by the receiving auditor or partner with its own keys.
  `/protect/cash_advance/feedback/upload` is a multipart CSV upload of up to
  20 MB with header auth, which the JSON contract cannot carry.
- **Plaid Check is out of scope.** `/cra/*`, `/consumer_report/*` and
  `/sandbox/cra/*` need FCRA approval and a permissible purpose.
- **Other auth and gated products.** `/oauth/token`, `/oauth/introspect`
  and `/oauth/revoke` are Plaid's OAuth API for data partners and use their
  own OAuth credentials. `/session/token/create`,
  `/user_account/session/get` and `/user_account/session/event/send` are
  Layer only and need Layer enablement plus a Layer session token.
  `/credit/asset_report/freddie_mac/get` and
  `/credit/freddie_mac/reports/get` are served to Freddie Mac only.
  `/idv_classic/*`, `/items/transactions/notify` and
  `/transactions/recurring/deactivate` are undocumented and have no request
  contract in the spec.

## Roadmap

- Every non-deprecated endpoint this auth can reach is exposed, apart from
  the exclusions listed under Provider notes.
