# Wave Connector Spec

**Provider ID:** `wave`
**Category:** `CategoryFinance`
**Auth flow:** `FlowGenericOAuth2`

## Summary

Read and write Wave accounting data: businesses, customers, vendors,
products, sales taxes, the chart of accounts, invoices and their payments,
estimates and their deposits, and money transactions. Reference data
(currencies, countries, account types) is exposed for building inputs.
`run_query` remains as a raw GraphQL passthrough. Wave's API is a single
GraphQL endpoint.

## Provider config

```go
"wave": {
    ID:              "wave",
    DisplayName:     "Wave Accounting",
    Description:     "Read and write Wave accounting data",
    Category:        CategoryFinance,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://api.waveapps.com/oauth2/authorize",
    TokenURL:        "https://api.waveapps.com/oauth2/token",
    ClientIDEnv:     "WAVE_CLIENT_ID",
    ClientSecretEnv: "WAVE_CLIENT_SECRET",
},
```

## Auth setup

Operator:

1. Register a Wave Developer app at
   https://developer.waveapps.com/hc/en-us/articles/360019762711.
2. Set redirect URI to `{host}/v1/integrations/wave/connect/callback`.
3. Enable the OAuth scopes the connector exposes (see below).
4. Capture client_id / secret into `WAVE_CLIENT_ID` / `WAVE_CLIENT_SECRET`.

User: complete OAuth flow.

## Capabilities

| Capability | Description | Required scopes | Params | Destructive |
|---|---|---|---|---|
| `wave.list_businesses` | List the user's businesses | `business:read` | `page`, `page_size`, `is_archived` | n |
| `wave.get_business` | Fetch a business by ID | `business:read` | `business_id` (req) (x-enum-from: list_businesses) | n |
| `wave.list_customers` | List customers in a business | `business:read`, `customer:read` | `business_id` (req) (x-enum-from: list_businesses), `page`, `page_size`, `email`, `modified_at_after`, `modified_at_before`, `sort` | n |
| `wave.create_customer` | Create a customer and return its contact details | `customer:read`, `customer:write` | `business_id` (req) (x-enum-from: list_businesses), `name` (req), `first_name`, `last_name`, `display_id`, `email`, `mobile`, `phone`, `fax`, `toll_free`, `website`, `internal_notes`, `currency`, `address`, `shipping_details` | y |
| `wave.list_invoices` | List invoices for a business | `business:read`, `invoice:read` | `business_id` (req) (x-enum-from: list_businesses), `page`, `page_size`, `status`, `customer_id` (x-enum-from: list_customers), `currency`, `invoice_number`, `invoice_date_start`, `invoice_date_end`, `source_id`, `amount_due`, `modified_at_after`, `modified_at_before`, `sort` | n |
| `wave.create_invoice` | Create a DRAFT or SAVED invoice and return its number and totals | `invoice:read`, `invoice:write` | `business_id` (req) (x-enum-from: list_businesses), `customer_id` (req) (x-enum-from: list_customers), `items` (req), `status`, `invoice_date`, `due_date`, `invoice_number`, `title`, `subhead`, `po_number`, `currency`, `exchange_rate`, `memo`, `footer`, `discounts`, `disable_amex_payments`, `disable_credit_card_payments`, `disable_bank_payments`, `item_title`, `unit_title`, `price_title`, `amount_title`, `hide_name`, `hide_description`, `hide_unit`, `hide_price`, `hide_amount`, `require_terms_of_service_agreement` | y |
| `wave.run_query` | Run a raw GraphQL query or mutation; can change any data the token reaches | `business:read`, `customer:read`, `invoice:read` | `query` (req), `variables` | y |
| `wave.get_me` | Get the signed-in Wave user | `user:read` | - | n |
| `wave.list_currencies` | List currencies Wave supports | `business:read` | - | n |
| `wave.get_currency` | Get one currency | `business:read` | `code` (req) | n |
| `wave.list_countries` | List countries Wave supports | `business:read` | - | n |
| `wave.get_country` | Get a country with its provinces | `business:read` | `code` (req) | n |
| `wave.get_province` | Get a province or state | `business:read` | `code` (req) | n |
| `wave.list_account_types` | List chart of accounts types | `business:read` | - | n |
| `wave.list_account_subtypes` | List chart of accounts subtypes | `business:read` | - | n |
| `wave.get_invoice_estimate_settings` | Get a business's invoice and estimate branding settings | `business:read` | `business_id` (req) (x-enum-from: list_businesses) | n |
| `wave.get_customer` | Get a customer with balances | `business:read`, `customer:read` | `business_id` (req) (x-enum-from: list_businesses), `customer_id` (req) (x-enum-from: list_customers) | n |
| `wave.update_customer` | Change a customer's details; only the fields given are changed | `customer:read`, `customer:write` | `customer_id` (req) (x-enum-from: list_customers), `name`, `first_name`, `last_name`, `display_id`, `email`, `mobile`, `phone`, `fax`, `toll_free`, `website`, `internal_notes`, `currency`, `address`, `shipping_details` | y |
| `wave.delete_customer` | Delete a customer; the API has no way to restore it | `customer:read`, `customer:write` | `customer_id` (req) (x-enum-from: list_customers) | y |
| `wave.list_accounts` | List the chart of accounts | `business:read`, `account:read` | `business_id` (req) (x-enum-from: list_businesses), `page`, `page_size`, `types`, `subtypes`, `excluded_subtypes`, `is_archived` | n |
| `wave.get_account` | Get an account with its balance | `business:read`, `account:read` | `business_id` (req) (x-enum-from: list_businesses), `account_id` (req) (x-enum-from: list_accounts) | n |
| `wave.create_account` | Create an account in the chart of accounts | `account:read`, `account:write` | `business_id` (req) (x-enum-from: list_businesses), `name` (req), `subtype` (req), `currency`, `description`, `display_id` | y |
| `wave.update_account` | Rename or relabel an account | `account:read`, `account:write` | `account_id` (req) (x-enum-from: list_accounts), `sequence` (req), `name`, `description`, `display_id` | y |
| `wave.archive_account` | Archive an account; it then appears only when listing archived accounts | `account:read`, `account:write` | `account_id` (req) (x-enum-from: list_accounts) | y |
| `wave.list_products` | List products and services | `business:read`, `product:read` | `business_id` (req) (x-enum-from: list_businesses), `page`, `page_size`, `is_sold`, `is_bought`, `is_archived`, `modified_at_after`, `modified_at_before`, `sort` | n |
| `wave.get_product` | Get a product or service | `business:read`, `product:read` | `business_id` (req) (x-enum-from: list_businesses), `product_id` (req) (x-enum-from: list_products) | n |
| `wave.create_product` | Create a product or service | `product:read`, `product:write` | `business_id` (req) (x-enum-from: list_businesses), `name` (req), `unit_price` (req), `description`, `default_sales_tax_ids`, `income_account_id` (x-enum-from: list_accounts), `expense_account_id` (x-enum-from: list_accounts) | y |
| `wave.update_product` | Update a product or service | `product:read`, `product:write` | `product_id` (req) (x-enum-from: list_products), `name`, `unit_price`, `description`, `default_sales_tax_ids`, `income_account_id` (x-enum-from: list_accounts), `expense_account_id` (x-enum-from: list_accounts) | y |
| `wave.archive_product` | Archive a product; it then appears only when listing archived products | `product:read`, `product:write` | `product_id` (req) (x-enum-from: list_products) | y |
| `wave.list_sales_taxes` | List sales taxes with their current rate | `business:read`, `sales_tax:read` | `business_id` (req) (x-enum-from: list_businesses), `page`, `page_size`, `is_archived`, `modified_at_after`, `modified_at_before` | n |
| `wave.get_sales_tax` | Get a sales tax with its rate history | `business:read`, `sales_tax:read` | `business_id` (req) (x-enum-from: list_businesses), `sales_tax_id` (req) (x-enum-from: list_sales_taxes) | n |
| `wave.create_sales_tax` | Create a sales tax that products and line items can apply | `sales_tax:read`, `sales_tax:write` | `business_id` (req) (x-enum-from: list_businesses), `name` (req), `abbreviation` (req), `rate` (req), `description`, `tax_number`, `show_tax_number_on_invoices`, `is_compound`, `is_recoverable` | y |
| `wave.update_sales_tax` | Update a sales tax or add rate changes | `sales_tax:read`, `sales_tax:write` | `sales_tax_id` (req) (x-enum-from: list_sales_taxes), `name`, `abbreviation`, `description`, `tax_number`, `show_tax_number_on_invoices`, `rates` | y |
| `wave.archive_sales_tax` | Archive a sales tax; it then appears only when listing archived taxes | `sales_tax:read`, `sales_tax:write` | `sales_tax_id` (req) (x-enum-from: list_sales_taxes) | y |
| `wave.list_vendors` | List vendors with contact details and address | `business:read`, `vendor:read` | `business_id` (req) (x-enum-from: list_businesses), `page`, `page_size`, `email`, `modified_at_after`, `modified_at_before` | n |
| `wave.get_vendor` | Get a vendor with contact details and address | `business:read`, `vendor:read` | `business_id` (req) (x-enum-from: list_businesses), `vendor_id` (req) (x-enum-from: list_vendors) | n |
| `wave.get_invoice` | Get an invoice with line items and payments | `business:read`, `invoice:read` | `business_id` (req) (x-enum-from: list_businesses), `invoice_id` (req) (x-enum-from: list_invoices) | n |
| `wave.update_invoice` | Change an invoice; only the fields given are changed, items are replaced | `invoice:read`, `invoice:write` | `invoice_id` (req) (x-enum-from: list_invoices), `customer_id` (x-enum-from: list_customers), `items`, `status`, `invoice_date`, `due_date`, `invoice_number`, `title`, `subhead`, `po_number`, `currency`, `exchange_rate`, `memo`, `footer`, `discounts`, `disable_amex_payments`, `disable_credit_card_payments`, `disable_bank_payments`, `item_title`, `unit_title`, `price_title`, `amount_title`, `hide_name`, `hide_description`, `hide_unit`, `hide_price`, `hide_amount`, `require_terms_of_service_agreement` | y |
| `wave.clone_invoice` | Copy an invoice into a new draft | `invoice:read`, `invoice:write` | `invoice_id` (req) (x-enum-from: list_invoices) | y |
| `wave.delete_invoice` | Delete an invoice; the API has no way to restore it | `invoice:read`, `invoice:write` | `invoice_id` (req) (x-enum-from: list_invoices) | y |
| `wave.approve_invoice` | Approve a draft invoice | `invoice:read`, `invoice:write` | `invoice_id` (req) (x-enum-from: list_invoices) | y |
| `wave.send_invoice` | Email an invoice; the business must have email sending enabled | `invoice:read`, `invoice:send` | `invoice_id` (req) (x-enum-from: list_invoices), `to` (req), `subject`, `message`, `from_address`, `cc_myself`, `attach_pdf` | y |
| `wave.mark_invoice_sent` | Mark an invoice as sent outside Wave | `invoice:read`, `invoice:write` | `invoice_id` (req) (x-enum-from: list_invoices), `send_method` (req), `sent_at` | y |
| `wave.get_invoice_payment` | Get one invoice payment with its account and invoice | `business:read`, `invoice:read` | `business_id` (req) (x-enum-from: list_businesses), `invoice_payment_id` (req) | n |
| `wave.record_invoice_payment` | Record a payment received outside Wave against an invoice | `invoice:read`, `invoice:write` | `invoice_id` (req) (x-enum-from: list_invoices), `payment_account_id` (req) (x-enum-from: list_accounts), `amount` (req), `payment_date` (req), `payment_method` (req), `exchange_rate` (req), `memo` | y |
| `wave.update_invoice_payment` | Update a recorded invoice payment | `invoice:read`, `invoice:write` | `invoice_payment_id` (req), `payment_account_id` (x-enum-from: list_accounts), `amount`, `payment_date`, `payment_method`, `exchange_rate`, `memo` | y |
| `wave.delete_invoice_payment` | Delete a recorded invoice payment | `invoice:read`, `invoice:write` | `invoice_payment_id` (req) | y |
| `wave.send_invoice_payment_receipt` | Email a payment receipt to the customer | `invoice:read`, `invoice:send` | `invoice_id` (req) (x-enum-from: list_invoices), `invoice_payment_id` (req), `to` (req), `subject`, `message`, `from_address`, `cc_myself`, `attach_pdf` | y |
| `wave.create_money_transaction` | Record a bank or card transaction in the books | `transaction:write` | `business_id` (req) (x-enum-from: list_businesses), `external_id` (req), `date` (req), `description` (req), `notes`, `anchor` (req), `line_items` (req) | y |
| `wave.create_money_transactions` | Record several bank or card transactions in one call | `transaction:write` | `business_id` (req) (x-enum-from: list_businesses), `transactions` (req) | y |
| `wave.list_estimates` | List estimates with status, totals and amount due | `business:read`, `estimate:read` | `business_id` (req) (x-enum-from: list_businesses), `page`, `page_size`, `status`, `customer_id` (x-enum-from: list_customers), `currency`, `estimate_number`, `estimate_date_start`, `estimate_date_end`, `amount_due`, `modified_at_after`, `modified_at_before`, `sort` | n |
| `wave.get_estimate` | Get an estimate with line items and deposits | `business:read`, `estimate:read` | `business_id` (req) (x-enum-from: list_businesses), `estimate_id` (req) (x-enum-from: list_estimates) | n |
| `wave.get_estimate_payment` | Get an estimate deposit payment | `business:read`, `estimate:read` | `business_id` (req) (x-enum-from: list_businesses), `estimate_payment_id` (req) | n |
| `wave.create_estimate` | Create a draft estimate | `estimate:read`, `estimate:write` | `business_id` (req) (x-enum-from: list_businesses), `customer_id` (req) (x-enum-from: list_customers), `items` (req), `estimate_date`, `due_date`, `title`, `subhead`, `po_number`, `currency`, `exchange_rate`, `memo`, `footer`, `discounts`, `disable_amex_payments`, `disable_credit_card_payments`, `disable_bank_payments`, `item_title`, `unit_title`, `price_title`, `amount_title`, `hide_name`, `hide_description`, `hide_unit`, `hide_price`, `hide_amount`, `require_terms_of_service_agreement`, `estimate_number`, `attachment_ids`, `deposit_status`, `deposit_value`, `deposit_unit`, `dont_carry_over_notes_to_invoice` | y |
| `wave.update_estimate` | Update an estimate; Wave needs the core fields on every update | `estimate:read`, `estimate:write` | `estimate_id` (req) (x-enum-from: list_estimates), `customer_id` (req) (x-enum-from: list_customers), `status` (req), `estimate_date` (req), `due_date` (req), `items`, `title` (req), `subhead`, `po_number`, `currency` (req), `exchange_rate` (req), `memo`, `footer`, `discounts`, `disable_amex_payments`, `disable_credit_card_payments`, `disable_bank_payments`, `item_title`, `unit_title`, `price_title`, `amount_title`, `hide_name`, `hide_description`, `hide_unit`, `hide_price`, `hide_amount`, `require_terms_of_service_agreement`, `estimate_number`, `attachment_ids`, `deposit_status`, `deposit_value`, `deposit_unit`, `dont_carry_over_notes_to_invoice` | y |
| `wave.delete_estimate` | Delete an estimate; the API has no way to restore it | `estimate:read`, `estimate:write` | `estimate_id` (req) (x-enum-from: list_estimates) | y |
| `wave.clone_estimate` | Copy an estimate into a new draft | `estimate:read`, `estimate:write` | `estimate_id` (req) (x-enum-from: list_estimates) | y |
| `wave.approve_estimate` | Approve a draft estimate | `estimate:read`, `estimate:write` | `estimate_id` (req) (x-enum-from: list_estimates) | y |
| `wave.convert_estimate_to_invoice` | Turn an estimate into an invoice | `estimate:read`, `invoice:write`, `estimate:write` | `estimate_id` (req) (x-enum-from: list_estimates) | y |
| `wave.mark_estimate_sent` | Mark an estimate as sent outside Wave | `estimate:read`, `estimate:write` | `estimate_id` (req) (x-enum-from: list_estimates), `send_method` (req), `sent_at` | y |
| `wave.mark_estimate_accepted` | Mark an estimate as accepted by the customer | `estimate:read`, `estimate:write` | `estimate_id` (req) (x-enum-from: list_estimates) | y |
| `wave.reset_estimate_acceptance` | Clear the customer's acceptance of an estimate | `estimate:read`, `estimate:write` | `estimate_id` (req) (x-enum-from: list_estimates) | y |
| `wave.send_estimate` | Email an estimate to the customer | `estimate:read`, `estimate:send` | `estimate_id` (req) (x-enum-from: list_estimates), `to` (req), `subject`, `message`, `from_address`, `cc_myself`, `attach_pdf`, `hide_grand_total`, `include_attachments` | y |
| `wave.generate_estimate_pdf` | Generate a PDF of an estimate and return its URL | `estimate:read`, `estimate:write` | `estimate_id` (req) (x-enum-from: list_estimates) | y |
| `wave.send_estimate_acceptance_email` | Email the customer that their estimate acceptance was recorded | `estimate:read`, `estimate:send` | `estimate_id` (req) (x-enum-from: list_estimates) | y |
| `wave.record_estimate_deposit_payment` | Record a deposit received outside Wave against an estimate | `estimate:read`, `estimate:write` | `estimate_id` (req) (x-enum-from: list_estimates), `amount` (req), `payment_date` (req), `payment_method` (req), `payment_account_id` (x-enum-from: list_accounts), `memo` | y |
| `wave.update_estimate_deposit_payment` | Update a recorded estimate deposit | `estimate:read`, `estimate:write` | `estimate_id` (req) (x-enum-from: list_estimates), `estimate_payment_id` (req), `amount`, `payment_date`, `payment_method`, `payment_account_id` (x-enum-from: list_accounts), `memo` | y |
| `wave.delete_estimate_payment` | Delete a recorded estimate deposit | `estimate:read`, `estimate:write` | `estimate_payment_id` (req) | y |
| `wave.send_estimate_deposit_receipt` | Email a deposit receipt to the customer | `estimate:read`, `estimate:send` | `estimate_id` (req) (x-enum-from: list_estimates), `estimate_payment_id` (req), `to` (req), `subject`, `message`, `from_address`, `cc_myself`, `attach_pdf` | y |

## Scope options

| Scope | Default | Label | Capabilities |
|---|---|---|---|
| `business:read` | y | Read your Wave businesses | `list_businesses`, `get_business`, `run_query`, `list_currencies`, `get_currency`, `list_countries`, `get_country`, `get_province`, `list_account_types`, `list_account_subtypes`, `get_invoice_estimate_settings` |
| `customer:read` | y | Read Wave customers | `list_customers`, `run_query`, `get_customer` |
| `invoice:read` | y | Read Wave invoices | `list_invoices`, `run_query`, `get_invoice`, `get_invoice_payment` |
| `customer:write` | n | Create, edit and delete Wave customers | `create_customer`, `update_customer`, `delete_customer` |
| `invoice:write` | n | Create, edit and delete Wave invoices and payments | `create_invoice`, `update_invoice`, `clone_invoice`, `delete_invoice`, `approve_invoice`, `mark_invoice_sent`, `record_invoice_payment`, `update_invoice_payment`, `delete_invoice_payment` |
| `user:read` | y | Identify your Wave user | `get_me` |
| `account:read` | y | Read your Wave chart of accounts | `list_accounts`, `get_account` |
| `product:read` | y | Read Wave products and services | `list_products`, `get_product` |
| `sales_tax:read` | y | Read Wave sales taxes | `list_sales_taxes`, `get_sales_tax` |
| `vendor:read` | y | Read Wave vendors | `list_vendors`, `get_vendor` |
| `estimate:read` | y | Read Wave estimates | `list_estimates`, `get_estimate`, `get_estimate_payment` |
| `account:write` | n | Create, edit and archive Wave accounts | `create_account`, `update_account`, `archive_account` |
| `product:write` | n | Create, edit and archive Wave products | `create_product`, `update_product`, `archive_product` |
| `sales_tax:write` | n | Create, edit and archive Wave sales taxes | `create_sales_tax`, `update_sales_tax`, `archive_sales_tax` |
| `transaction:write` | n | Record Wave money transactions | `create_money_transaction`, `create_money_transactions` |
| `estimate:write` | n | Create, edit, delete and convert Wave estimates and deposits | `create_estimate`, `update_estimate`, `delete_estimate`, `clone_estimate`, `approve_estimate`, `convert_estimate_to_invoice`, `mark_estimate_sent`, `mark_estimate_accepted`, `reset_estimate_acceptance`, `generate_estimate_pdf`, `record_estimate_deposit_payment`, `update_estimate_deposit_payment`, `delete_estimate_payment` |
| `invoice:send` | n | Email Wave invoices and payment receipts to customers | `send_invoice`, `send_invoice_payment_receipt` |
| `estimate:send` | n | Email Wave estimates and deposit receipts to customers | `send_estimate`, `send_estimate_acceptance_email`, `send_estimate_deposit_receipt` |

## Verify method

**Probe:** `verify()` runs `wave.get_me`, GraphQL `query { user { id ... } }` against `https://gql.waveapps.com/graphql/public`. One request, no fallback.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify.

**Status mapping (Wave is GraphQL — must inspect `errors[]` in addition to HTTP status):**
- 200 with no `errors` → `verified=true`.
- 200 with `errors[].extensions.code: "UNAUTHENTICATED"` → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 401 / 403 → `INVALID_TOKEN`.
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Single GraphQL endpoint.** All capabilities POST to
  `https://gql.waveapps.com/graphql/public`. The typed capabilities just
  build queries / mutations; `run_query` is the unfiltered passthrough.
- **Bearer auth.** OAuth access token or a full-access personal token —
  either works.
- **Page-number pagination.** Lists take `page` and `page_size` (capped
  at 50) and return `page_info` with `currentPage`, `totalPages` and
  `totalCount`.
- **Errors come back HTTP 200.** Mutation failures land in
  `data.<mutation>.didSucceed=false` + `inputErrors` and surface as
  `BAD_REQUEST`. Top-level `errors[]` are mapped by `extensions.code`:
  `UNAUTHENTICATED` and `FORBIDDEN` → `INVALID_TOKEN`, `NOT_FOUND` →
  `NOT_FOUND`, anything else → `UPSTREAM_ERROR`. A `get_*` that resolves
  to `null` maps to `NOT_FOUND`.
- **Scopes are resource:operation.** Write does not imply read, and
  sending is its own operation: `send_invoice` and
  `send_invoice_payment_receipt` need `invoice:send`; `send_estimate`,
  `send_estimate_deposit_receipt` and `send_estimate_acceptance_email`
  need `estimate:send`. Wave's scope table does not say which scope the
  receipt and acceptance emails need, so they are gated on the send
  scope with the other customer emails. Capabilities that return the
  record they wrote also list its `:read` scope. Money transactions have
  no read scope.
- **Writes are not retried.** Wave mutations have no idempotency key,
  so a resend after a timeout or 5xx could record a payment or create a
  record twice. Mutations and `run_query` go out once; a network error or
  5xx comes back as non-retryable `UPSTREAM_ERROR` telling the caller to
  check whether the write landed. Reads retry as usual.
- **Money transactions dedupe on `external_id`.** It is required in the
  schema and a UUID4 is generated when omitted, matching the repo's
  idempotency key convention. It is echoed back in the response, and
  because Wave dedupes on it these two mutations do retry.
  `create_money_transactions` returns every `external_id`, with
  `transaction_id: null` for any Wave did not confirm.
- **Payment exchange rate.** `record_invoice_payment` requires
  `exchange_rate`, as Wave does. Pass 1 when the invoice and the payment
  account use the same currency.
- **Patch semantics.** `update_*` sends only the fields given.
  `estimatePatch` is the exception: Wave requires the core fields
  (customer, status, title, dates, currency, exchange rate) on every call,
  so `update_estimate` requires them too. `update_account` needs the
  current `sequence` from `get_account` (optimistic locking).
- **Invoice line taxes.** An empty `taxes` list always means no tax. When
  `taxes` is omitted, `update_invoice`, `create_estimate` and
  `update_estimate` let Wave apply the product's default sales taxes,
  while `create_invoice` keeps its original behaviour and sends no tax.
- **Line item names.** Only estimate lines take `name`; Wave's invoice
  line input has no such field.
- **Estimate deposits.** `get_estimate` asks Wave to embed deposit
  payments, so the `payments` list carries the IDs the deposit
  capabilities need.
- **Payment card details are not selected.** `InvoicePayment.paymentDetails`
  (card brand, last four, expiry) is never queried.
- **`run_query` risk.** It runs any GraphQL document, mutations
  included, so it can reach anything the token allows. It is marked
  destructive so only agents trusted with writes can use it. It is kept
  for compatibility; prefer the typed capabilities.
- **Free-tier deprecation.** Wave removed free-tier API access in 2024;
  the connector surfaces upstream auth/permission errors verbatim for
  free accounts rather than masking them.

## Not covered

- `oAuthApplication`: metadata about the connector's own OAuth app
  (client ID, logo). Not user data.
- `moneyDepositTransactionCreate`: deprecated by Wave in favour of
  `moneyTransactionCreate`.
- Transaction reads: the public API has no query for listing or fetching
  transactions.
- Wave Payments (card and bank processing) and payroll: not part of the
  public API.
