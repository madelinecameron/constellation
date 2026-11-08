# Mercury Connector Spec

**Provider ID:** `mercury`
**Category:** `CategoryFinance`
**Auth flow:** `FlowAPIKey`

## Summary

Covers Mercury's public REST API (`https://api.mercury.com/api/v1`) that an
API token can reach: bank, treasury and credit accounts, transactions,
statements, recipients and recipient invites, payments and internal
transfers (direct or through approval requests), categories, merchants, card
issuing, invoicing (customers and invoices), budgets, users, SAFEs, change
events and webhook endpoints.

## Provider config

```go
"mercury": {
    ID:          "mercury",
    DisplayName: "Mercury",
    Description: "Read and manage your Mercury banking, cards and invoicing",
    Category:    CategoryFinance,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "access_token", DocURL: "https://app.mercury.com/settings/tokens"},
    },
},
```

## Auth setup

User-issued. Mint an API token at
https://app.mercury.com/settings/tokens. Paste into `access_token`; the
adapter sends it as `Authorization: Bearer <token>`. No operator setup.

Mercury tokens are `Read Only`, `Read and Write`, or `Custom` (per-scope).
Write tokens need an IP allowlist on Mercury's side, and Mercury downgrades
tokens that go 45 days without using their write access. A read-only token
is enough for every `mercury_read` capability.

## Capabilities

| Capability | Description | Required scopes | Params | Destructive |
|---|---|---|---|---|
| `mercury.list_accounts` | List Mercury bank accounts | `mercury_read` | `limit`, `order`, `start_after`, `end_before` | n |
| `mercury.get_account` | Fetch a single account | `mercury_read` | `account_id` (req) (x-enum-from: list_accounts) | n |
| `mercury.list_transactions` | List transactions for an account | `mercury_read` | `account_id` (req) (x-enum-from: list_accounts), `limit`, `offset`, `start`, `end`, `status`, `search`, `order`, `request_id`, `mercury_category`, `category_id` (x-enum-from: list_categories) | n |
| `mercury.get_transaction` | Fetch a single transaction | `mercury_read` | `account_id` (req) (x-enum-from: list_accounts), `transaction_id` (req) | n |
| `mercury.list_statements` | List statements for an account | `mercury_read` | `account_id` (req) (x-enum-from: list_accounts), `start`, `end`, `limit`, `order`, `start_after`, `end_before` | n |
| `mercury.get_statement` | Fetch a single statement (PDF metadata) | `mercury_read` | `account_id` (req) (x-enum-from: list_accounts), `statement_id` (req) | n |
| `mercury.list_cards` | List cards for an account | `mercury_read` | `account_id` (req) (x-enum-from: list_accounts) | n |
| `mercury.list_recipients` | List saved payment recipients | `mercury_read` | `limit`, `order`, `start_after`, `end_before` | n |
| `mercury.get_recipient` | Fetch a single recipient | `mercury_read` | `recipient_id` (req) (x-enum-from: list_recipients) | n |
| `mercury.list_treasury_accounts` | List treasury (yield) accounts | `mercury_read` | `limit`, `order`, `start_after`, `end_before` | n |
| `mercury.list_treasury_transactions` | List treasury account transactions | `mercury_read` | `treasury_id` (req) (x-enum-from: list_treasury_accounts), `limit`, `offset`, `start`, `end`, `order`, `cursor` | n |
| `mercury.list_treasury_statements` | List treasury account statements | `mercury_read` | `treasury_id` (req) (x-enum-from: list_treasury_accounts), `start`, `end`, `limit`, `order`, `start_after`, `end_before`, `document_type` | n |
| `mercury.request_send_money` | Request a payment to a saved recipient that needs approval in Mercury | `mercury_write` | `account_id` (req) (x-enum-from: list_accounts), `recipient_id` (req) (x-enum-from: list_recipients), `amount` (req), `payment_method`, `purpose_category`, `purpose_info`, `charge_type`, `note`, `external_memo`, `idempotency_key` | y |
| `mercury.send_money` | Send money to a saved recipient now, subject to approval policies | `mercury_write` | `account_id` (req) (x-enum-from: list_accounts), `recipient_id` (req) (x-enum-from: list_recipients), `amount` (req), `payment_method` (req), `idempotency_key` (req), `note`, `external_memo`, `purpose_category`, `purpose_info` | y |
| `mercury.create_internal_transfer` | Move money between two accounts in your organization | `mercury_write` | `source_account_id` (req) (x-enum-from: list_accounts), `destination_account_id` (req) (x-enum-from: list_accounts), `amount` (req), `idempotency_key` (req), `note` | y |
| `mercury.request_transfer` | Request a transfer between your accounts that needs approval | `mercury_write` | `source_account_id` (req) (x-enum-from: list_accounts), `destination_account_id` (req) (x-enum-from: list_accounts), `amount` (req), `idempotency_key` (req), `note` | y |
| `mercury.list_send_money_requests` | List send money approval requests with status, amount and recipient | `mercury_read` | `account_id` (x-enum-from: list_accounts), `status`, `limit`, `start_after`, `end_before` | n |
| `mercury.get_send_money_request` | Fetch a send money approval request's status, amount and recipient | `mercury_read` | `request_id` (req) (x-enum-from: list_send_money_requests) | n |
| `mercury.list_transfer_requests` | List transfer approval requests between your accounts | `mercury_read` | `source_account_id` (x-enum-from: list_accounts), `destination_account_id` (x-enum-from: list_accounts), `status`, `limit`, `order`, `start_after`, `end_before`, `start_at` | n |
| `mercury.get_transfer_request` | Fetch a transfer approval request's status, amount and accounts | `mercury_read` | `request_id` (req) (x-enum-from: list_transfer_requests) | n |
| `mercury.list_all_transactions` | List transactions across all accounts | `mercury_read` | `start`, `end`, `posted_start`, `posted_end`, `search`, `status`, `account_ids` (x-enum-from: list_accounts), `card_ids` (x-enum-from: list_all_cards), `mercury_category`, `category_id` (x-enum-from: list_categories), `limit`, `order`, `start_after`, `end_before`, `start_at` | n |
| `mercury.get_transaction_by_id` | Fetch a transaction by ID without knowing its account | `mercury_read` | `transaction_id` (req) | n |
| `mercury.update_transaction` | Set or clear a transaction's note and custom category | `mercury_bookkeeping` | `transaction_id` (req), `note`, `category_id` (x-enum-from: list_categories), `clear_category` | y |
| `mercury.list_categories` | List custom expense categories | `mercury_read` | `limit`, `order`, `start_after`, `end_before` | n |
| `mercury.create_category` | Create a custom expense category | `mercury_bookkeeping` | `name` (req), `visible_for_card_spend`, `visible_for_reimbursements`, `visible_for_other` | y |
| `mercury.update_category` | Rename a custom expense category or change where it applies | `mercury_bookkeeping` | `category_id` (req) (x-enum-from: list_categories), `name`, `visible_for_card_spend`, `visible_for_reimbursements`, `visible_for_other` | y |
| `mercury.delete_category` | Delete a custom expense category | `mercury_bookkeeping` | `category_id` (req) (x-enum-from: list_categories) | y |
| `mercury.list_merchants` | List merchants usable for card merchant locks | `mercury_read` | `search`, `limit`, `order`, `start_after`, `end_before` | n |
| `mercury.create_recipient` | Add a payment recipient | `mercury_recipients` | `name` (req), `nickname`, `emails` (req), `contact_email`, `electronic_routing_info`, `domestic_wire_routing_info`, `real_time_payment_routing_info`, `check_info` | y |
| `mercury.update_recipient` | Edit a payment recipient's details | `mercury_recipients` | `recipient_id` (req) (x-enum-from: list_recipients), `name`, `nickname`, `emails`, `contact_email`, `electronic_routing_info`, `domestic_wire_routing_info`, `real_time_payment_routing_info`, `check_info` | y |
| `mercury.delete_recipient` | Delete a payment recipient | `mercury_recipients` | `recipient_id` (req) (x-enum-from: list_recipients) | y |
| `mercury.list_recipient_attachments` | List tax form attachments across all recipients | `mercury_read` | `limit`, `order`, `start_after`, `end_before` | n |
| `mercury.list_recipient_invites` | List invites asking recipients to submit payment details | `mercury_read` | `status`, `limit`, `order`, `start_after`, `end_before` | n |
| `mercury.get_recipient_invite` | Fetch a recipient invite's status, contact email and payment methods | `mercury_read` | `invite_id` (req) (x-enum-from: list_recipient_invites) | n |
| `mercury.create_recipient_invite` | Invite a new or existing recipient to submit payment details | `mercury_recipients` | `contact_email` (req), `payment_methods` (req), `recipient_id` (x-enum-from: list_recipients), `name`, `notes`, `organization_name_on_request`, `require_tax_document`, `send_email` | y |
| `mercury.delete_recipient_invite` | Delete an active recipient invite | `mercury_recipients` | `invite_id` (req) (x-enum-from: list_recipient_invites) | y |
| `mercury.get_organization` | Fetch your organization's legal name, EIN and DBAs | `mercury_read` | - | n |
| `mercury.list_users` | List users in your Mercury organization | `mercury_read` | `limit`, `order`, `start_after`, `end_before` | n |
| `mercury.get_user` | Fetch a user in your organization | `mercury_read` | `user_id` (req) (x-enum-from: list_users) | n |
| `mercury.list_credit_accounts` | List Mercury credit accounts and balances | `mercury_read` | - | n |
| `mercury.list_credit_statements` | List statements for a credit account | `mercury_read` | `credit_account_id` (req) (x-enum-from: list_credit_accounts), `start`, `end`, `limit`, `order`, `start_after`, `end_before` | n |
| `mercury.list_safes` | List SAFE fundraising requests | `mercury_read` | - | n |
| `mercury.get_safe` | Fetch a SAFE request, including its document link | `mercury_read` | `safe_id` (req) (x-enum-from: list_safes) | n |
| `mercury.list_events` | List change events for transactions and account balances | `mercury_read` | `resource_type`, `resource_id`, `limit`, `order`, `start_after`, `end_before` | n |
| `mercury.get_event` | Fetch a change event with before and after values | `mercury_read` | `event_id` (req) (x-enum-from: list_events) | n |
| `mercury.list_all_cards` | List debit and credit cards across the organization | `mercury_read` | `account_ids` (x-enum-from: list_accounts), `status`, `type`, `kind`, `user_id` (x-enum-from: list_users), `is_agent_card`, `limit`, `order`, `start_after`, `end_before` | n |
| `mercury.get_card` | Fetch a card's status, limits and locks | `mercury_read` | `card_id` (req) (x-enum-from: list_all_cards) | n |
| `mercury.create_card` | Issue a new virtual debit or credit card | `mercury_cards` | `user_id` (req) (x-enum-from: list_users), `kind` (req), `type`, `account_id` (x-enum-from: list_accounts), `nickname`, `spend_limit` | y |
| `mercury.update_card` | Change a card's nickname or spending limit | `mercury_cards` | `card_id` (req) (x-enum-from: list_all_cards), `nickname`, `spend_limit` | y |
| `mercury.freeze_card` | Temporarily freeze an active card | `mercury_cards` | `card_id` (req) (x-enum-from: list_all_cards) | y |
| `mercury.unfreeze_card` | Unfreeze a frozen card | `mercury_cards` | `card_id` (req) (x-enum-from: list_all_cards) | y |
| `mercury.cancel_card` | Permanently cancel a card; this cannot be undone | `mercury_cards` | `card_id` (req) (x-enum-from: list_all_cards) | y |
| `mercury.list_webhooks` | List webhook endpoints with their URL, status and event filters | `mercury_read` | `status`, `limit`, `order`, `start_after`, `end_before` | n |
| `mercury.get_webhook` | Fetch a webhook endpoint's URL, status and event filters | `mercury_read` | `webhook_id` (req) (x-enum-from: list_webhooks) | n |
| `mercury.create_webhook` | Register a webhook endpoint for Mercury events | `mercury_webhooks` | `url` (req), `event_types`, `filter_paths` | y |
| `mercury.update_webhook` | Change a webhook's URL, filters or status | `mercury_webhooks` | `webhook_id` (req) (x-enum-from: list_webhooks), `url`, `status`, `event_types`, `filter_paths`, `subscribe_all_events` | y |
| `mercury.verify_webhook` | Send a test event to a webhook endpoint | `mercury_webhooks` | `webhook_id` (req) (x-enum-from: list_webhooks), `event_type` | y |
| `mercury.delete_webhook` | Delete a webhook endpoint so Mercury stops sending it events | `mercury_webhooks` | `webhook_id` (req) (x-enum-from: list_webhooks) | y |
| `mercury.list_customers` | List invoicing customers with name, email and address | `mercury_read` | `limit`, `order`, `start_after`, `end_before` | n |
| `mercury.get_customer` | Fetch an invoicing customer's name, email and address | `mercury_read` | `customer_id` (req) (x-enum-from: list_customers) | n |
| `mercury.create_customer` | Add an invoicing customer | `mercury_invoicing` | `name` (req), `email` (req), `address` | y |
| `mercury.update_customer` | Replace an invoicing customer's name, email and address | `mercury_invoicing` | `customer_id` (req) (x-enum-from: list_customers), `name` (req), `email` (req), `address`, `resend_open_invoices` | y |
| `mercury.delete_customer` | Delete an invoicing customer; this cannot be undone | `mercury_invoicing` | `customer_id` (req) (x-enum-from: list_customers) | y |
| `mercury.list_invoices` | List invoices with status, amount, customer and due date | `mercury_read` | `limit`, `order`, `start_after`, `end_before` | n |
| `mercury.get_invoice` | Fetch an invoice with its status and payment details | `mercury_read` | `invoice_id` (req) (x-enum-from: list_invoices) | n |
| `mercury.create_invoice` | Create an invoice and optionally email it to the customer | `mercury_invoicing` | `customer_id` (req) (x-enum-from: list_customers), `destination_account_id` (req) (x-enum-from: list_accounts), `invoice_date` (req), `due_date` (req), `line_items` (req), `invoice_number`, `cc_emails`, `credit_card_enabled`, `ach_debit_enabled`, `use_real_account_number`, `payer_memo`, `internal_note`, `po_number`, `service_period_start_date`, `service_period_end_date`, `currency_code`, `send_email_option` | y |
| `mercury.update_invoice` | Replace an invoice's dates, line items and payment options | `mercury_invoicing` | `invoice_id` (req) (x-enum-from: list_invoices), `invoice_date` (req), `due_date` (req), `line_items` (req), `invoice_number` (req), `cc_emails` (req), `credit_card_enabled` (req), `ach_debit_enabled` (req), `use_real_account_number` (req), `payer_memo`, `internal_note`, `po_number`, `service_period_start_date`, `service_period_end_date` | y |
| `mercury.cancel_invoice` | Cancel an invoice; this cannot be undone | `mercury_invoicing` | `invoice_id` (req) (x-enum-from: list_invoices) | y |
| `mercury.list_invoice_attachments` | List files attached to an invoice | `mercury_read` | `invoice_id` (req) (x-enum-from: list_invoices) | n |
| `mercury.get_invoice_attachment` | Fetch an invoice attachment with a fresh download URL | `mercury_read` | `attachment_id` (req) | n |
| `mercury.list_budgets` | List spend budgets with name, status and cadence | `mercury_read` | `limit`, `order`, `start_after`, `end_before`, `start_at` | n |
| `mercury.get_budget` | Fetch a budget's status, limit, cadence and dates | `mercury_read` | `budget_id` (req) (x-enum-from: list_budgets) | n |
| `mercury.create_budget` | Create a draft budget; publish it from the Mercury dashboard | `mercury_budgets` | `frequency` (req), `name`, `description`, `amount_per_user_per_period`, `start_date`, `end_date`, `idempotency_key` | y |
| `mercury.update_budget` | Edit a budget; a published budget gets a new version | `mercury_budgets` | `budget_id` (req) (x-enum-from: list_budgets), `frequency`, `name`, `description`, `amount_per_user_per_period`, `start_date`, `end_date`, `idempotency_key` | y |
| `mercury.archive_budget` | Archive a published budget or delete a draft | `mercury_budgets` | `budget_id` (req) (x-enum-from: list_budgets), `idempotency_key` | y |
| `mercury.assign_transaction_to_budget` | Count a transaction against a budget | `mercury_budgets` | `budget_id` (req) (x-enum-from: list_budgets), `transaction_id` (req), `allow_overspend`, `idempotency_key` | y |
| `mercury.list_budget_expenditures` | List transactions assigned to a budget | `mercury_read` | `budget_id` (req) (x-enum-from: list_budgets), `limit`, `order`, `start_after`, `end_before`, `start_at` | n |
| `mercury.list_budget_members` | List a budget's members and their cycle spend | `mercury_read` | `budget_id` (req) (x-enum-from: list_budgets), `limit`, `order`, `start_after`, `end_before`, `start_at` | n |

List capabilities that take `limit`, `order`, `start_after`, `end_before`
(and sometimes `start_at`) use Mercury's cursor pagination: pass the
`page.nextPage` value from one call as `start_after` on the next.
`list_send_money_requests` has no `order`, because Mercury does not sort
that endpoint.

## Scope options

| Scope | Default | Covers |
|---|---|---|
| `mercury_read` | yes | Every read-only capability above, including organization details (EIN), users, cards, webhooks, invoices and budgets |
| `mercury_write` | no | `request_send_money`, `send_money`, `create_internal_transfer`, `request_transfer` |
| `mercury_bookkeeping` | no | `update_transaction`, `create_category`, `update_category`, `delete_category` |
| `mercury_recipients` | no | `create_recipient`, `update_recipient`, `delete_recipient`, `create_recipient_invite`, `delete_recipient_invite` |
| `mercury_cards` | no | `create_card`, `update_card`, `freeze_card`, `unfreeze_card`, `cancel_card` |
| `mercury_webhooks` | no | `create_webhook`, `update_webhook`, `verify_webhook`, `delete_webhook` |
| `mercury_invoicing` | no | `create_customer`, `update_customer`, `delete_customer`, `create_invoice`, `update_invoice`, `cancel_invoice` |
| `mercury_budgets` | no | `create_budget`, `update_budget`, `archive_budget`, `assign_transaction_to_budget` |

Mercury's API token is the real permission boundary; these scopes are
connector-side conventions that let a grant narrow what an agent may do.

## Verify method

**Probe:** `verify()` runs `mercury.list_accounts` with `limit=1` (`GET https://api.mercury.com/api/v1/accounts?limit=1`). One request, no fallback.

**Credentials exercised:** the stored API token in `Authorization: Bearer`.

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (token disabled or org suspended).
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Bearer auth.** Standard `Authorization: Bearer <access_token>`.
- **`/api/v1/` base** at `https://api.mercury.com`.
- **Money movement.** `request_send_money` and `request_transfer` create
  approval requests that move money only after approval in Mercury.
  `send_money` and `create_internal_transfer` move money right away, subject
  to the organization's approval policies. Mercury rejects a
  `request_send_money` call without a `payment_method`, and the param
  description says so. `send_money`,
  `create_internal_transfer` and `request_transfer` require a
  caller-supplied `idempotency_key`. Mercury answers a reused key on
  `send_money` with HTTP 409 and the original transaction; the connector
  returns that transaction with `duplicate: true`. Wires need `purpose_category` (and `purpose_info` for
  vendor, contractor and other).
- **Payment methods** are snake_case in the connector (`domestic_wire`,
  `real_time_payment`) and mapped to Mercury's camelCase values.
- **Treasury.** Treasury transactions page with an integer `cursor`; the
  legacy `offset`, `start` and `end` params on `list_treasury_transactions`
  and `start`/`end` on `list_treasury_statements` are accepted so existing
  callers keep working, but Mercury no longer supports them, so they are not
  sent. Their schemas mark them `deprecated` and say they are ignored.
- **Transactions** carry the counterparty's nickname as
  `counterparty_nickname`. The older `counterparty_account_number` key holds
  the same nickname, not an account number, and stays only for existing
  callers.
- **`get_statement`.** Mercury has no single-statement JSON endpoint; the
  connector pages through the account's statements and returns the match,
  or `NOT_FOUND`.
- **Webhooks.** The signing `secret` is dropped from every webhook response,
  including `create_webhook`, so an agent cannot read the signing key.
- **Invoices.** `update_invoice` replaces the whole invoice, so it requires
  every field Mercury needs, including `cc_emails`; pass `[]` to clear them.
- **Budgets** writes accept an optional `idempotency_key`, sent as the
  `Idempotency-Key` header.

## Not covered

- File uploads (`POST /transaction/{id}/attachments`,
  `POST /recipient/{id}/attachments`): multipart binary uploads the JSON
  contract does not carry.
- PDF downloads (`/statements/{id}/pdf`, `/ar/invoices/{id}/pdf`,
  `/safes/{id}/document`): binary. Statement, invoice attachment and SAFE
  responses include download URLs instead.
- Card vault (`GET /cards/{id}/reveal`): returns the full card number and
  CVC, which is credential material the connector does not hand to agents.
- OAuth2 endpoints (`/oauth2/*`): a different auth flow; this connector
  uses API tokens.
