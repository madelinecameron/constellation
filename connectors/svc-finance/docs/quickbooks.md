# QuickBooks Online Connector Spec

**Provider ID:** `quickbooks`
**Category:** `CategoryFinance`
**Auth flow:** `FlowGenericOAuth2`

## Summary

Read and write QuickBooks Online accounting data: customers, vendors,
employees, items, the chart of accounts, every sales and purchase
transaction type, journal entries, time tracking, tax setup, company
settings, standard reports, change data capture, recurring transaction
templates, company entitlements, inventory adjustments, and card and eCheck
payments through the QuickBooks Payments API. Also exposes QBO's SQL-like query
language directly via `run_query` for anything the typed capabilities don't
cover. Both sandbox and production are reachable from the same OAuth
credentials via a per-call `environment` param.

## Provider config

```go
"quickbooks": {
    ID:              "quickbooks",
    DisplayName:     "QuickBooks Online",
    Description:     "Read and write QuickBooks Online accounting data",
    Category:        CategoryFinance,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://appcenter.intuit.com/connect/oauth2",
    TokenURL:        "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer",
    ClientIDEnv:     "QBO_CLIENT_ID",
    ClientSecretEnv: "QBO_CLIENT_SECRET",
},
```

## Auth setup

Operator:

1. Register an Intuit Developer app at https://developer.intuit.com.
2. Set redirect URI to `{host}/v1/integrations/quickbooks/connect/callback`.
3. Enable the `Accounting` API for the app, and `Payments` if the payment
   capabilities are used.
4. Capture client_id / secret into `QBO_CLIENT_ID` / `QBO_CLIENT_SECRET`.

User: complete OAuth flow. Intuit issues a `realmId` (company ID) on the
callback — every QBO API request needs it in the URL path. The adapter
accepts `realm_id` per-request, with `credentials.realm_id` as fallback.

## Capabilities

Entity capabilities follow one pattern: `list_<plural>` (QBO query with
`where`, `order_by`, `max_results`, `start_position`), `get_<name>`,
`create_<name>`, `update_<name>` (sparse; needs `sync_token`),
`delete_<name>`, `void_<name>` and `send_<name>` where QBO supports them.
Name-list entities (customers, vendors, employees, items, accounts, classes,
locations, terms, payment methods) cannot be deleted; deactivate them with
`update_<name>` and `active: false`.

| Capability | Description | Required scopes | Params | Destructive |
|---|---|---|---|---|
| `quickbooks.list_customers` | List customers (optionally filtered) | `com.intuit.quickbooks.accounting` | `where`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_customer` | Fetch a single customer by ID | `com.intuit.quickbooks.accounting` | `customer_id` (req) (x-enum-from: list_customers), `realm_id`, `environment` | n |
| `quickbooks.create_customer` | Create a new customer | `com.intuit.quickbooks.accounting` | `display_name` (req), `primary_email`, `primary_phone`, `company_name`, `notes`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_invoices` | List invoices | `com.intuit.quickbooks.accounting` | `where`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_invoice` | Fetch a single invoice | `com.intuit.quickbooks.accounting` | `invoice_id` (req) (x-enum-from: list_invoices), `realm_id`, `environment` | n |
| `quickbooks.create_invoice` | Create an invoice | `com.intuit.quickbooks.accounting` | `customer_id` (req) (x-enum-from: list_customers), `line_items` (req), `txn_date`, `due_date`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_accounts` | List accounts (chart of accounts) | `com.intuit.quickbooks.accounting` | `where`, `realm_id`, `environment` | n |
| `quickbooks.get_company_info` | Get company metadata | `com.intuit.quickbooks.accounting` | `realm_id`, `environment` | n |
| `quickbooks.run_query` | Run a raw QBO SQL-like query | `com.intuit.quickbooks.accounting` | `query` (req), `realm_id`, `environment` | n |
| `quickbooks.update_customer` | Sparse-update a customer; only the fields you pass change | `com.intuit.quickbooks.accounting` | `customer_id` (req) (x-enum-from: list_customers), `sync_token` (req), `display_name`, `company_name`, `given_name`, `family_name`, `primary_email`, `primary_phone`, `mobile_phone`, `web_addr`, `active`, `notes`, `bill_address`, `ship_address`, `term_id` (x-enum-from: list_terms), `payment_method_id` (x-enum-from: list_payment_methods), `taxable`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_invoice` | Sparse-update an invoice; only the fields you pass change | `com.intuit.quickbooks.accounting` | `invoice_id` (req) (x-enum-from: list_invoices), `sync_token` (req), `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `customer_id` (x-enum-from: list_customers), `line_items`, `customer_memo`, `bill_email`, `class_id` (x-enum-from: list_classes), `department_id` (x-enum-from: list_departments), `due_date`, `term_id` (x-enum-from: list_terms), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_invoice` | Permanently delete an invoice | `com.intuit.quickbooks.accounting` | `invoice_id` (req) (x-enum-from: list_invoices), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.void_invoice` | Void an invoice, zeroing its amounts but keeping the record | `com.intuit.quickbooks.accounting` | `invoice_id` (req) (x-enum-from: list_invoices), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.send_invoice` | Email an invoice to its recipient | `com.intuit.quickbooks.accounting` | `invoice_id` (req) (x-enum-from: list_invoices), `email_to`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.get_account` | Fetch a chart-of-accounts entry by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `account_id` (req) (x-enum-from: list_accounts), `realm_id`, `environment` | n |
| `quickbooks.create_account` | Create a chart-of-accounts entry; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `name` (req), `account_type` (req), `account_sub_type`, `description`, `acct_num`, `parent_id` (x-enum-from: list_accounts), `currency`, `tax_code_id` (x-enum-from: list_tax_codes), `active`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_account` | Sparse-update a chart-of-accounts entry; only the fields you pass change | `com.intuit.quickbooks.accounting` | `account_id` (req) (x-enum-from: list_accounts), `sync_token` (req), `name`, `account_type`, `account_sub_type`, `description`, `acct_num`, `parent_id` (x-enum-from: list_accounts), `currency`, `tax_code_id` (x-enum-from: list_tax_codes), `active`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_vendors` | Query vendors with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_vendor` | Fetch a vendor by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `vendor_id` (req) (x-enum-from: list_vendors), `realm_id`, `environment` | n |
| `quickbooks.create_vendor` | Create a vendor; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `display_name` (req), `company_name`, `given_name`, `family_name`, `primary_email`, `primary_phone`, `mobile_phone`, `web_addr`, `active`, `bill_address`, `term_id` (x-enum-from: list_terms), `acct_num`, `vendor_1099`, `currency`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_vendor` | Sparse-update a vendor; only the fields you pass change | `com.intuit.quickbooks.accounting` | `vendor_id` (req) (x-enum-from: list_vendors), `sync_token` (req), `display_name`, `company_name`, `given_name`, `family_name`, `primary_email`, `primary_phone`, `mobile_phone`, `web_addr`, `active`, `bill_address`, `term_id` (x-enum-from: list_terms), `acct_num`, `vendor_1099`, `currency`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_employees` | Query employees with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_employee` | Fetch an employee by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `employee_id` (req) (x-enum-from: list_employees), `realm_id`, `environment` | n |
| `quickbooks.create_employee` | Create an employee; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `display_name`, `given_name` (req), `family_name`, `primary_email`, `primary_phone`, `mobile_phone`, `active`, `primary_address`, `employee_number`, `hired_date`, `released_date`, `billable_time`, `bill_rate`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_employee` | Sparse-update an employee; only the fields you pass change | `com.intuit.quickbooks.accounting` | `employee_id` (req) (x-enum-from: list_employees), `sync_token` (req), `display_name`, `given_name`, `family_name`, `primary_email`, `primary_phone`, `mobile_phone`, `active`, `primary_address`, `employee_number`, `hired_date`, `released_date`, `billable_time`, `bill_rate`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_items` | Query products and services with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_item` | Fetch a product or service by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `item_id` (req) (x-enum-from: list_items), `realm_id`, `environment` | n |
| `quickbooks.create_item` | Create a product or service; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `name` (req), `type` (req), `description`, `purchase_description`, `unit_price`, `purchase_cost`, `sku`, `income_account_id` (x-enum-from: list_accounts), `expense_account_id` (x-enum-from: list_accounts), `asset_account_id` (x-enum-from: list_accounts), `track_qty_on_hand`, `qty_on_hand`, `inv_start_date`, `taxable`, `parent_id` (x-enum-from: list_items), `active`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_item` | Sparse-update a product or service; only the fields you pass change | `com.intuit.quickbooks.accounting` | `item_id` (req) (x-enum-from: list_items), `sync_token` (req), `name`, `type`, `description`, `purchase_description`, `unit_price`, `purchase_cost`, `sku`, `income_account_id` (x-enum-from: list_accounts), `expense_account_id` (x-enum-from: list_accounts), `asset_account_id` (x-enum-from: list_accounts), `track_qty_on_hand`, `qty_on_hand`, `inv_start_date`, `taxable`, `parent_id` (x-enum-from: list_items), `active`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_classes` | Query classes with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_class` | Fetch a class by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `class_id` (req) (x-enum-from: list_classes), `realm_id`, `environment` | n |
| `quickbooks.create_class` | Create a class; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `name` (req), `parent_id` (x-enum-from: list_classes), `active`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_class` | Sparse-update a class; only the fields you pass change | `com.intuit.quickbooks.accounting` | `class_id` (req) (x-enum-from: list_classes), `sync_token` (req), `name`, `parent_id` (x-enum-from: list_classes), `active`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_departments` | Query locations (departments) with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_department` | Fetch a location (department) by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `department_id` (req) (x-enum-from: list_departments), `realm_id`, `environment` | n |
| `quickbooks.create_department` | Create a location (department); a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `name` (req), `parent_id` (x-enum-from: list_departments), `active`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_department` | Sparse-update a location (department); only the fields you pass change | `com.intuit.quickbooks.accounting` | `department_id` (req) (x-enum-from: list_departments), `sync_token` (req), `name`, `parent_id` (x-enum-from: list_departments), `active`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_terms` | Query payment terms with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_term` | Fetch a payment term by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `term_id` (req) (x-enum-from: list_terms), `realm_id`, `environment` | n |
| `quickbooks.create_term` | Create a payment term; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `name` (req), `due_days`, `discount_percent`, `discount_days`, `active`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_term` | Sparse-update a payment term; only the fields you pass change | `com.intuit.quickbooks.accounting` | `term_id` (req) (x-enum-from: list_terms), `sync_token` (req), `name`, `due_days`, `discount_percent`, `discount_days`, `active`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_payment_methods` | Query payment methods with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_payment_method` | Fetch a payment method by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `payment_method_id` (req) (x-enum-from: list_payment_methods), `realm_id`, `environment` | n |
| `quickbooks.create_payment_method` | Create a payment method; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `name` (req), `type`, `active`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_payment_method` | Sparse-update a payment method; only the fields you pass change | `com.intuit.quickbooks.accounting` | `payment_method_id` (req) (x-enum-from: list_payment_methods), `sync_token` (req), `name`, `type`, `active`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_tax_agencies` | Query tax agencies with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_tax_agency` | Fetch a tax agency by ID with its full record | `com.intuit.quickbooks.accounting` | `tax_agency_id` (req) (x-enum-from: list_tax_agencies), `realm_id`, `environment` | n |
| `quickbooks.create_tax_agency` | Create a tax agency; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `display_name` (req), `tax_tracked_on_sales`, `tax_tracked_on_purchases`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_tax_codes` | Query tax codes with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_tax_code` | Fetch a tax code by ID with its full record | `com.intuit.quickbooks.accounting` | `tax_code_id` (req) (x-enum-from: list_tax_codes), `realm_id`, `environment` | n |
| `quickbooks.list_tax_rates` | Query tax rates with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_tax_rate` | Fetch a tax rate by ID with its full record | `com.intuit.quickbooks.accounting` | `tax_rate_id` (req) (x-enum-from: list_tax_rates), `realm_id`, `environment` | n |
| `quickbooks.list_tax_classifications` | Query tax classifications with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.list_tax_payments` | Query sales tax payments with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_tax_payment` | Fetch a sales tax payment by ID with its full record | `com.intuit.quickbooks.accounting` | `tax_payment_id` (req) (x-enum-from: list_tax_payments), `realm_id`, `environment` | n |
| `quickbooks.list_company_currencies` | Query company currencies with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_company_currency` | Fetch a company currency by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `company_currency_id` (req) (x-enum-from: list_company_currencies), `realm_id`, `environment` | n |
| `quickbooks.create_company_currency` | Create a company currency; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `code` (req), `active`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_company_currency` | Sparse-update a company currency; only the fields you pass change | `com.intuit.quickbooks.accounting` | `company_currency_id` (req) (x-enum-from: list_company_currencies), `sync_token` (req), `code`, `active`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_customer_types` | Query customer types with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_customer_type` | Fetch a customer type by ID with its full record | `com.intuit.quickbooks.accounting` | `customer_type_id` (req) (x-enum-from: list_customer_types), `realm_id`, `environment` | n |
| `quickbooks.list_budgets` | Query budgets with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.list_reimburse_charges` | Query reimbursable charges with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_reimburse_charge` | Fetch a reimbursable charge by ID with its full record | `com.intuit.quickbooks.accounting` | `reimburse_charge_id` (req) (x-enum-from: list_reimburse_charges), `realm_id`, `environment` | n |
| `quickbooks.list_journal_codes` | Query journal codes (France) with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_journal_code` | Fetch a journal code (France) by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `journal_code_id` (req) (x-enum-from: list_journal_codes), `realm_id`, `environment` | n |
| `quickbooks.create_journal_code` | Create a journal code (France); a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `name` (req), `type` (req), `description`, `active`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_journal_code` | Sparse-update a journal code (France); only the fields you pass change | `com.intuit.quickbooks.accounting` | `journal_code_id` (req) (x-enum-from: list_journal_codes), `sync_token` (req), `name`, `type`, `description`, `active`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_recurring_transactions` | Query recurring transaction templates with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_recurring_transaction` | Fetch a recurring transaction template by ID with its full record | `com.intuit.quickbooks.accounting` | `recurring_transaction_id` (req) (x-enum-from: list_recurring_transactions), `realm_id`, `environment` | n |
| `quickbooks.list_exchange_rates` | Query exchange rates with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.list_attachables` | Query attachments with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_attachable` | Fetch an attachment note by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `attachable_id` (req) (x-enum-from: list_attachables), `realm_id`, `environment` | n |
| `quickbooks.create_attachable` | Create an attachment note; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `note` (req), `file_name`, `category`, `entity_type`, `entity_id`, `include_on_send`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_attachable` | Sparse-update an attachment note; only the fields you pass change | `com.intuit.quickbooks.accounting` | `attachable_id` (req) (x-enum-from: list_attachables), `sync_token` (req), `note`, `file_name`, `category`, `entity_type`, `entity_id`, `include_on_send`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_attachable` | Permanently delete an attachment note | `com.intuit.quickbooks.accounting` | `attachable_id` (req) (x-enum-from: list_attachables), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_estimates` | Query estimates with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_estimate` | Fetch an estimate by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `estimate_id` (req) (x-enum-from: list_estimates), `realm_id`, `environment` | n |
| `quickbooks.create_estimate` | Create an estimate; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `customer_id` (req) (x-enum-from: list_customers), `line_items` (req), `customer_memo`, `bill_email`, `class_id` (x-enum-from: list_classes), `department_id` (x-enum-from: list_departments), `expiration_date`, `txn_status`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_estimate` | Sparse-update an estimate; only the fields you pass change | `com.intuit.quickbooks.accounting` | `estimate_id` (req) (x-enum-from: list_estimates), `sync_token` (req), `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `customer_id` (x-enum-from: list_customers), `line_items`, `customer_memo`, `bill_email`, `class_id` (x-enum-from: list_classes), `department_id` (x-enum-from: list_departments), `expiration_date`, `txn_status`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_estimate` | Permanently delete an estimate | `com.intuit.quickbooks.accounting` | `estimate_id` (req) (x-enum-from: list_estimates), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.send_estimate` | Email an estimate to its recipient | `com.intuit.quickbooks.accounting` | `estimate_id` (req) (x-enum-from: list_estimates), `email_to`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_sales_receipts` | Query sales receipts with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_sales_receipt` | Fetch a sales receipt by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `sales_receipt_id` (req) (x-enum-from: list_sales_receipts), `realm_id`, `environment` | n |
| `quickbooks.create_sales_receipt` | Create a sales receipt; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `customer_id` (x-enum-from: list_customers), `line_items` (req), `customer_memo`, `bill_email`, `class_id` (x-enum-from: list_classes), `department_id` (x-enum-from: list_departments), `deposit_to_account_id` (x-enum-from: list_accounts), `payment_method_id` (x-enum-from: list_payment_methods), `payment_ref_num`, `idempotency_key` (req), `realm_id`, `environment` | y |
| `quickbooks.update_sales_receipt` | Sparse-update a sales receipt; only the fields you pass change | `com.intuit.quickbooks.accounting` | `sales_receipt_id` (req) (x-enum-from: list_sales_receipts), `sync_token` (req), `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `customer_id` (x-enum-from: list_customers), `line_items`, `customer_memo`, `bill_email`, `class_id` (x-enum-from: list_classes), `department_id` (x-enum-from: list_departments), `deposit_to_account_id` (x-enum-from: list_accounts), `payment_method_id` (x-enum-from: list_payment_methods), `payment_ref_num`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_sales_receipt` | Permanently delete a sales receipt | `com.intuit.quickbooks.accounting` | `sales_receipt_id` (req) (x-enum-from: list_sales_receipts), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.void_sales_receipt` | Void a sales receipt, zeroing its amounts but keeping the record | `com.intuit.quickbooks.accounting` | `sales_receipt_id` (req) (x-enum-from: list_sales_receipts), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.send_sales_receipt` | Email a sales receipt to its recipient | `com.intuit.quickbooks.accounting` | `sales_receipt_id` (req) (x-enum-from: list_sales_receipts), `email_to`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_credit_memos` | Query credit memos with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_credit_memo` | Fetch a credit memo by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `credit_memo_id` (req) (x-enum-from: list_credit_memos), `realm_id`, `environment` | n |
| `quickbooks.create_credit_memo` | Create a credit memo; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `customer_id` (req) (x-enum-from: list_customers), `line_items` (req), `customer_memo`, `bill_email`, `class_id` (x-enum-from: list_classes), `department_id` (x-enum-from: list_departments), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_credit_memo` | Sparse-update a credit memo; only the fields you pass change | `com.intuit.quickbooks.accounting` | `credit_memo_id` (req) (x-enum-from: list_credit_memos), `sync_token` (req), `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `customer_id` (x-enum-from: list_customers), `line_items`, `customer_memo`, `bill_email`, `class_id` (x-enum-from: list_classes), `department_id` (x-enum-from: list_departments), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_credit_memo` | Permanently delete a credit memo | `com.intuit.quickbooks.accounting` | `credit_memo_id` (req) (x-enum-from: list_credit_memos), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.send_credit_memo` | Email a credit memo to its recipient | `com.intuit.quickbooks.accounting` | `credit_memo_id` (req) (x-enum-from: list_credit_memos), `email_to`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_refund_receipts` | Query refund receipts with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_refund_receipt` | Fetch a refund receipt by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `refund_receipt_id` (req) (x-enum-from: list_refund_receipts), `realm_id`, `environment` | n |
| `quickbooks.create_refund_receipt` | Create a refund receipt; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `customer_id` (x-enum-from: list_customers), `line_items` (req), `customer_memo`, `bill_email`, `class_id` (x-enum-from: list_classes), `department_id` (x-enum-from: list_departments), `deposit_to_account_id` (req) (x-enum-from: list_accounts), `payment_method_id` (x-enum-from: list_payment_methods), `payment_ref_num`, `idempotency_key` (req), `realm_id`, `environment` | y |
| `quickbooks.update_refund_receipt` | Sparse-update a refund receipt; only the fields you pass change | `com.intuit.quickbooks.accounting` | `refund_receipt_id` (req) (x-enum-from: list_refund_receipts), `sync_token` (req), `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `customer_id` (x-enum-from: list_customers), `line_items`, `customer_memo`, `bill_email`, `class_id` (x-enum-from: list_classes), `department_id` (x-enum-from: list_departments), `deposit_to_account_id` (x-enum-from: list_accounts), `payment_method_id` (x-enum-from: list_payment_methods), `payment_ref_num`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_refund_receipt` | Permanently delete a refund receipt | `com.intuit.quickbooks.accounting` | `refund_receipt_id` (req) (x-enum-from: list_refund_receipts), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.send_refund_receipt` | Email a refund receipt to its recipient | `com.intuit.quickbooks.accounting` | `refund_receipt_id` (req) (x-enum-from: list_refund_receipts), `email_to`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_payments` | Query customer payments with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_payment` | Fetch a customer payment by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `payment_id` (req) (x-enum-from: list_payments), `realm_id`, `environment` | n |
| `quickbooks.create_payment` | Create a customer payment; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `customer_id` (req) (x-enum-from: list_customers), `total_amount` (req), `line_items`, `payment_method_id` (x-enum-from: list_payment_methods), `deposit_to_account_id` (x-enum-from: list_accounts), `payment_ref_num`, `idempotency_key` (req), `realm_id`, `environment` | y |
| `quickbooks.update_payment` | Sparse-update a customer payment; only the fields you pass change | `com.intuit.quickbooks.accounting` | `payment_id` (req) (x-enum-from: list_payments), `sync_token` (req), `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `customer_id` (x-enum-from: list_customers), `total_amount`, `line_items`, `payment_method_id` (x-enum-from: list_payment_methods), `deposit_to_account_id` (x-enum-from: list_accounts), `payment_ref_num`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_payment` | Permanently delete a customer payment | `com.intuit.quickbooks.accounting` | `payment_id` (req) (x-enum-from: list_payments), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.void_payment` | Void a customer payment, zeroing its amounts but keeping the record | `com.intuit.quickbooks.accounting` | `payment_id` (req) (x-enum-from: list_payments), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.send_payment` | Email a customer payment to its recipient | `com.intuit.quickbooks.accounting` | `payment_id` (req) (x-enum-from: list_payments), `email_to`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_deposits` | Query bank deposits with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_deposit` | Fetch a bank deposit by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `deposit_id` (req) (x-enum-from: list_deposits), `realm_id`, `environment` | n |
| `quickbooks.create_deposit` | Create a bank deposit; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `deposit_to_account_id` (req) (x-enum-from: list_accounts), `line_items` (req), `department_id` (x-enum-from: list_departments), `idempotency_key` (req), `realm_id`, `environment` | y |
| `quickbooks.update_deposit` | Sparse-update a bank deposit; only the fields you pass change | `com.intuit.quickbooks.accounting` | `deposit_id` (req) (x-enum-from: list_deposits), `sync_token` (req), `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `deposit_to_account_id` (x-enum-from: list_accounts), `line_items`, `department_id` (x-enum-from: list_departments), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_deposit` | Permanently delete a bank deposit | `com.intuit.quickbooks.accounting` | `deposit_id` (req) (x-enum-from: list_deposits), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_transfers` | Query transfers between accounts with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_transfer` | Fetch a transfer between accounts by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `transfer_id` (req) (x-enum-from: list_transfers), `realm_id`, `environment` | n |
| `quickbooks.create_transfer` | Create a transfer between accounts; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `from_account_id` (req) (x-enum-from: list_accounts), `to_account_id` (req) (x-enum-from: list_accounts), `amount` (req), `txn_date`, `private_note`, `idempotency_key` (req), `realm_id`, `environment` | y |
| `quickbooks.update_transfer` | Sparse-update a transfer between accounts; only the fields you pass change | `com.intuit.quickbooks.accounting` | `transfer_id` (req) (x-enum-from: list_transfers), `sync_token` (req), `from_account_id` (x-enum-from: list_accounts), `to_account_id` (x-enum-from: list_accounts), `amount`, `txn_date`, `private_note`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_transfer` | Permanently delete a transfer between accounts | `com.intuit.quickbooks.accounting` | `transfer_id` (req) (x-enum-from: list_transfers), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_bills` | Query bills with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_bill` | Fetch a bill by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `bill_id` (req) (x-enum-from: list_bills), `realm_id`, `environment` | n |
| `quickbooks.create_bill` | Create a bill; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `vendor_id` (req) (x-enum-from: list_vendors), `line_items` (req), `ap_account_id` (x-enum-from: list_accounts), `department_id` (x-enum-from: list_departments), `due_date`, `term_id` (x-enum-from: list_terms), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_bill` | Sparse-update a bill; only the fields you pass change | `com.intuit.quickbooks.accounting` | `bill_id` (req) (x-enum-from: list_bills), `sync_token` (req), `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `vendor_id` (x-enum-from: list_vendors), `line_items`, `ap_account_id` (x-enum-from: list_accounts), `department_id` (x-enum-from: list_departments), `due_date`, `term_id` (x-enum-from: list_terms), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_bill` | Permanently delete a bill | `com.intuit.quickbooks.accounting` | `bill_id` (req) (x-enum-from: list_bills), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_bill_payments` | Query bill payments with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_bill_payment` | Fetch a bill payment by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `bill_payment_id` (req) (x-enum-from: list_bill_payments), `realm_id`, `environment` | n |
| `quickbooks.create_bill_payment` | Create a bill payment; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `vendor_id` (req) (x-enum-from: list_vendors), `total_amount` (req), `pay_type` (req), `line_items` (req), `ap_account_id` (x-enum-from: list_accounts), `bank_account_id` (x-enum-from: list_accounts), `credit_card_account_id` (x-enum-from: list_accounts), `idempotency_key` (req), `realm_id`, `environment` | y |
| `quickbooks.update_bill_payment` | Sparse-update a bill payment; only the fields you pass change | `com.intuit.quickbooks.accounting` | `bill_payment_id` (req) (x-enum-from: list_bill_payments), `sync_token` (req), `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `vendor_id` (x-enum-from: list_vendors), `total_amount`, `pay_type`, `line_items`, `ap_account_id` (x-enum-from: list_accounts), `bank_account_id` (x-enum-from: list_accounts), `credit_card_account_id` (x-enum-from: list_accounts), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_bill_payment` | Permanently delete a bill payment | `com.intuit.quickbooks.accounting` | `bill_payment_id` (req) (x-enum-from: list_bill_payments), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.void_bill_payment` | Void a bill payment, zeroing its amounts but keeping the record | `com.intuit.quickbooks.accounting` | `bill_payment_id` (req) (x-enum-from: list_bill_payments), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_vendor_credits` | Query vendor credits with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_vendor_credit` | Fetch a vendor credit by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `vendor_credit_id` (req) (x-enum-from: list_vendor_credits), `realm_id`, `environment` | n |
| `quickbooks.create_vendor_credit` | Create a vendor credit; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `vendor_id` (req) (x-enum-from: list_vendors), `line_items` (req), `ap_account_id` (x-enum-from: list_accounts), `department_id` (x-enum-from: list_departments), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_vendor_credit` | Sparse-update a vendor credit; only the fields you pass change | `com.intuit.quickbooks.accounting` | `vendor_credit_id` (req) (x-enum-from: list_vendor_credits), `sync_token` (req), `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `vendor_id` (x-enum-from: list_vendors), `line_items`, `ap_account_id` (x-enum-from: list_accounts), `department_id` (x-enum-from: list_departments), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_vendor_credit` | Permanently delete a vendor credit | `com.intuit.quickbooks.accounting` | `vendor_credit_id` (req) (x-enum-from: list_vendor_credits), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_expenses` | Query expenses (purchases) with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_expense` | Fetch an expense (purchase) by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `expense_id` (req) (x-enum-from: list_expenses), `realm_id`, `environment` | n |
| `quickbooks.create_expense` | Create an expense (purchase); a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `account_id` (req) (x-enum-from: list_accounts), `payment_type` (req), `line_items` (req), `payment_method_id` (x-enum-from: list_payment_methods), `credit`, `department_id` (x-enum-from: list_departments), `payee_id`, `payee_type`, `idempotency_key` (req), `realm_id`, `environment` | y |
| `quickbooks.update_expense` | Sparse-update an expense (purchase); only the fields you pass change | `com.intuit.quickbooks.accounting` | `expense_id` (req) (x-enum-from: list_expenses), `sync_token` (req), `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `account_id` (x-enum-from: list_accounts), `payment_type`, `line_items`, `payment_method_id` (x-enum-from: list_payment_methods), `credit`, `department_id` (x-enum-from: list_departments), `payee_id`, `payee_type`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_expense` | Permanently delete an expense (purchase) | `com.intuit.quickbooks.accounting` | `expense_id` (req) (x-enum-from: list_expenses), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_purchase_orders` | Query purchase orders with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_purchase_order` | Fetch a purchase order by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `purchase_order_id` (req) (x-enum-from: list_purchase_orders), `realm_id`, `environment` | n |
| `quickbooks.create_purchase_order` | Create a purchase order; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `vendor_id` (req) (x-enum-from: list_vendors), `line_items` (req), `ap_account_id` (x-enum-from: list_accounts), `department_id` (x-enum-from: list_departments), `due_date`, `po_email`, `po_status`, `memo`, `ship_address`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_purchase_order` | Sparse-update a purchase order; only the fields you pass change | `com.intuit.quickbooks.accounting` | `purchase_order_id` (req) (x-enum-from: list_purchase_orders), `sync_token` (req), `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `vendor_id` (x-enum-from: list_vendors), `line_items`, `ap_account_id` (x-enum-from: list_accounts), `department_id` (x-enum-from: list_departments), `due_date`, `po_email`, `po_status`, `memo`, `ship_address`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_purchase_order` | Permanently delete a purchase order | `com.intuit.quickbooks.accounting` | `purchase_order_id` (req) (x-enum-from: list_purchase_orders), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.send_purchase_order` | Email a purchase order to its recipient | `com.intuit.quickbooks.accounting` | `purchase_order_id` (req) (x-enum-from: list_purchase_orders), `email_to`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_journal_entries` | Query journal entries with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_journal_entry` | Fetch a journal entry by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `journal_entry_id` (req) (x-enum-from: list_journal_entries), `realm_id`, `environment` | n |
| `quickbooks.create_journal_entry` | Create a journal entry; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `line_items` (req), `adjustment`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_journal_entry` | Sparse-update a journal entry; only the fields you pass change | `com.intuit.quickbooks.accounting` | `journal_entry_id` (req) (x-enum-from: list_journal_entries), `sync_token` (req), `txn_date`, `doc_number`, `private_note`, `currency`, `exchange_rate`, `line_items`, `adjustment`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_journal_entry` | Permanently delete a journal entry | `com.intuit.quickbooks.accounting` | `journal_entry_id` (req) (x-enum-from: list_journal_entries), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_time_activities` | Query time activities with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_time_activity` | Fetch a time activity by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `time_activity_id` (req) (x-enum-from: list_time_activities), `realm_id`, `environment` | n |
| `quickbooks.create_time_activity` | Create a time activity; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `employee_id` (x-enum-from: list_employees), `vendor_id` (x-enum-from: list_vendors), `customer_id` (x-enum-from: list_customers), `item_id` (x-enum-from: list_items), `class_id` (x-enum-from: list_classes), `txn_date`, `hours`, `minutes`, `start_time`, `end_time`, `description`, `billable_status`, `hourly_rate`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_time_activity` | Sparse-update a time activity; only the fields you pass change | `com.intuit.quickbooks.accounting` | `time_activity_id` (req) (x-enum-from: list_time_activities), `sync_token` (req), `employee_id` (x-enum-from: list_employees), `vendor_id` (x-enum-from: list_vendors), `customer_id` (x-enum-from: list_customers), `item_id` (x-enum-from: list_items), `class_id` (x-enum-from: list_classes), `txn_date`, `hours`, `minutes`, `start_time`, `end_time`, `description`, `billable_status`, `hourly_rate`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_time_activity` | Permanently delete a time activity | `com.intuit.quickbooks.accounting` | `time_activity_id` (req) (x-enum-from: list_time_activities), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_credit_card_payments` | Query credit card payments with an optional WHERE and ORDERBY, up to 1000 per page | `com.intuit.quickbooks.accounting` | `where`, `order_by`, `max_results`, `start_position`, `realm_id`, `environment` | n |
| `quickbooks.get_credit_card_payment` | Fetch a credit card payment by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `credit_card_payment_id` (req) (x-enum-from: list_credit_card_payments), `realm_id`, `environment` | n |
| `quickbooks.create_credit_card_payment` | Create a credit card payment; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `credit_card_account_id` (req) (x-enum-from: list_accounts), `bank_account_id` (req) (x-enum-from: list_accounts), `amount` (req), `vendor_id` (x-enum-from: list_vendors), `txn_date`, `private_note`, `memo`, `idempotency_key` (req), `realm_id`, `environment` | y |
| `quickbooks.update_credit_card_payment` | Sparse-update a credit card payment; only the fields you pass change | `com.intuit.quickbooks.accounting` | `credit_card_payment_id` (req) (x-enum-from: list_credit_card_payments), `sync_token` (req), `credit_card_account_id` (x-enum-from: list_accounts), `bank_account_id` (x-enum-from: list_accounts), `amount`, `vendor_id` (x-enum-from: list_vendors), `txn_date`, `private_note`, `memo`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_credit_card_payment` | Permanently delete a credit card payment | `com.intuit.quickbooks.accounting` | `credit_card_payment_id` (req) (x-enum-from: list_credit_card_payments), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.report_profit_and_loss` | Profit and loss report | `com.intuit.quickbooks.accounting` | `start_date`, `end_date`, `date_macro`, `accounting_method`, `summarize_column_by`, `customer_ids`, `vendor_ids`, `item_ids`, `class_ids`, `department_ids`, `account_ids`, `aging_method`, `report_date`, `columns`, `group_by`, `sort_by`, `sort_order`, `source_account_ids`, `source_account_type`, `journal_codes`, `attachment_type`, `with_qbo_identifier`, `add_due_date`, `realm_id`, `environment` | n |
| `quickbooks.report_balance_sheet` | Balance sheet report | `com.intuit.quickbooks.accounting` | `start_date`, `end_date`, `date_macro`, `accounting_method`, `summarize_column_by`, `customer_ids`, `vendor_ids`, `item_ids`, `class_ids`, `department_ids`, `account_ids`, `aging_method`, `report_date`, `columns`, `group_by`, `sort_by`, `sort_order`, `source_account_ids`, `source_account_type`, `journal_codes`, `attachment_type`, `with_qbo_identifier`, `add_due_date`, `realm_id`, `environment` | n |
| `quickbooks.report_cash_flow` | Cash flow statement | `com.intuit.quickbooks.accounting` | `start_date`, `end_date`, `date_macro`, `accounting_method`, `summarize_column_by`, `customer_ids`, `vendor_ids`, `item_ids`, `class_ids`, `department_ids`, `account_ids`, `aging_method`, `report_date`, `columns`, `group_by`, `sort_by`, `sort_order`, `source_account_ids`, `source_account_type`, `journal_codes`, `attachment_type`, `with_qbo_identifier`, `add_due_date`, `realm_id`, `environment` | n |
| `quickbooks.run_report` | Run any standard QuickBooks report by name | `com.intuit.quickbooks.accounting` | `report` (req), `start_date`, `end_date`, `date_macro`, `accounting_method`, `summarize_column_by`, `customer_ids`, `vendor_ids`, `item_ids`, `class_ids`, `department_ids`, `account_ids`, `aging_method`, `report_date`, `columns`, `group_by`, `sort_by`, `sort_order`, `source_account_ids`, `source_account_type`, `journal_codes`, `attachment_type`, `with_qbo_identifier`, `add_due_date`, `realm_id`, `environment` | n |
| `quickbooks.update_company_info` | Sparse-update company name, addresses and contact details | `com.intuit.quickbooks.accounting` | `sync_token` (req), `company_name`, `legal_name`, `company_address`, `legal_address`, `customer_communication_address`, `email`, `customer_communication_email`, `primary_phone`, `web_addr`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.get_preferences` | Get company preferences | `com.intuit.quickbooks.accounting` | `realm_id`, `environment` | n |
| `quickbooks.update_preferences` | Sparse-update company preference sections | `com.intuit.quickbooks.accounting` | `sync_token` (req), `accounting_info_prefs`, `product_and_services_prefs`, `sales_forms_prefs`, `email_messages_prefs`, `vendor_and_purchases_prefs`, `time_tracking_prefs`, `tax_prefs`, `currency_prefs`, `report_prefs`, `other_prefs`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.get_exchange_rate` | Get the exchange rate for a currency on a date | `com.intuit.quickbooks.accounting` | `source_currency_code` (req), `as_of_date`, `realm_id`, `environment` | n |
| `quickbooks.update_exchange_rate` | Set the exchange rate for a currency on a date | `com.intuit.quickbooks.accounting` | `source_currency_code` (req), `target_currency_code`, `rate` (req), `as_of_date` (req), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.create_tax_code` | Create a sales tax code with new or existing tax rates | `com.intuit.quickbooks.accounting` | `name` (req), `tax_rate_details` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.list_changes` | List records changed since a time (change data capture, up to 30 days) | `com.intuit.quickbooks.accounting` | `entities` (req), `changed_since` (req), `realm_id`, `environment` | n |
| `quickbooks.get_user_info` | Get the signed-in Intuit user's ID, email and name | `openid`, `email`, `profile` | `environment` | n |
| `quickbooks.get_inventory_adjustment` | Fetch an inventory quantity adjustment by ID, including the SyncToken needed to update it | `com.intuit.quickbooks.accounting` | `inventory_adjustment_id` (req), `realm_id`, `environment` | n |
| `quickbooks.create_inventory_adjustment` | Create an inventory quantity adjustment; a retry with the same idempotency_key returns the original | `com.intuit.quickbooks.accounting` | `adjust_account_id` (req) (x-enum-from: list_accounts), `line_items` (req), `txn_date`, `doc_number`, `private_note`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.update_inventory_adjustment` | Sparse-update an inventory quantity adjustment; only the fields you pass change | `com.intuit.quickbooks.accounting` | `inventory_adjustment_id` (req), `sync_token` (req), `adjust_account_id` (x-enum-from: list_accounts), `line_items`, `txn_date`, `doc_number`, `private_note`, `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_inventory_adjustment` | Permanently delete an inventory quantity adjustment | `com.intuit.quickbooks.accounting` | `inventory_adjustment_id` (req), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.get_entitlements` | Get the company's plan, enabled features and usage limits | `com.intuit.quickbooks.accounting` | `realm_id`, `environment` | n |
| `quickbooks.create_recurring_transaction` | Create a recurring template for an invoice, bill or other transaction | `com.intuit.quickbooks.accounting` | `txn_type` (req), `name` (req), `recur_type`, `active`, `schedule`, `transaction` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.delete_recurring_transaction` | Permanently delete a recurring transaction template | `com.intuit.quickbooks.accounting` | `recurring_transaction_id` (req) (x-enum-from: list_recurring_transactions), `txn_type` (req), `sync_token` (req), `idempotency_key`, `realm_id`, `environment` | y |
| `quickbooks.create_charge` | Charge a card token or saved card through QuickBooks Payments | `com.intuit.quickbooks.payment` | `amount` (req), `description`, `currency`, `token`, `card_id`, `capture`, `is_ecommerce`, `is_mobile`, `recurring`, `tax`, `idempotency_key` (req), `environment` | y |
| `quickbooks.get_charge` | Get a card charge and its status | `com.intuit.quickbooks.payment` | `charge_id` (req), `environment` | n |
| `quickbooks.capture_charge` | Capture an authorized card charge | `com.intuit.quickbooks.payment` | `charge_id` (req), `amount` (req), `description`, `is_ecommerce`, `is_mobile`, `recurring`, `tax`, `idempotency_key` (req), `environment` | y |
| `quickbooks.refund_charge` | Refund all or part of a captured card charge | `com.intuit.quickbooks.payment` | `charge_id` (req), `amount` (req), `description`, `is_ecommerce`, `is_mobile`, `recurring`, `tax`, `idempotency_key` (req), `environment` | y |
| `quickbooks.get_charge_refund` | Get a refund issued against a card charge | `com.intuit.quickbooks.payment` | `charge_id` (req), `refund_id` (req), `environment` | n |
| `quickbooks.void_charge` | Void a card charge before it settles, by its original Request-Id | `com.intuit.quickbooks.payment` | `charge_request_id` (req), `idempotency_key` (req), `environment` | y |
| `quickbooks.create_echeck` | Debit a bank account token or saved bank account by eCheck | `com.intuit.quickbooks.payment` | `amount` (req), `description`, `token`, `bank_account_id`, `payment_mode`, `check_number`, `idempotency_key` (req), `environment` | y |
| `quickbooks.get_echeck` | Get an eCheck debit and its status | `com.intuit.quickbooks.payment` | `echeck_id` (req), `environment` | n |
| `quickbooks.refund_echeck` | Refund or void an eCheck debit | `com.intuit.quickbooks.payment` | `echeck_id` (req), `amount` (req), `description`, `idempotency_key` (req), `environment` | y |
| `quickbooks.get_echeck_refund` | Get a refund issued against an eCheck debit | `com.intuit.quickbooks.payment` | `echeck_id` (req), `refund_id` (req), `environment` | n |
| `quickbooks.list_customer_cards` | List a customer's saved cards | `com.intuit.quickbooks.payment` | `customer_id` (req), `count`, `environment` | n |
| `quickbooks.get_customer_card` | Get one of a customer's saved cards | `com.intuit.quickbooks.payment` | `customer_id` (req), `card_id` (req), `environment` | n |
| `quickbooks.create_customer_card` | Save a card token to a customer's wallet | `com.intuit.quickbooks.payment` | `customer_id` (req), `token` (req), `idempotency_key`, `environment` | y |
| `quickbooks.delete_customer_card` | Remove a saved card from a customer's wallet | `com.intuit.quickbooks.payment` | `customer_id` (req), `card_id` (req), `idempotency_key`, `environment` | y |
| `quickbooks.list_customer_bank_accounts` | List a customer's saved bank accounts | `com.intuit.quickbooks.payment` | `customer_id` (req), `count`, `environment` | n |
| `quickbooks.get_customer_bank_account` | Get one of a customer's saved bank accounts | `com.intuit.quickbooks.payment` | `customer_id` (req), `bank_account_id` (req), `environment` | n |
| `quickbooks.create_customer_bank_account` | Save a bank account token to a customer's wallet | `com.intuit.quickbooks.payment` | `customer_id` (req), `token` (req), `idempotency_key`, `environment` | y |
| `quickbooks.delete_customer_bank_account` | Remove a saved bank account from a customer's wallet | `com.intuit.quickbooks.payment` | `customer_id` (req), `bank_account_id` (req), `idempotency_key`, `environment` | y |

## Scope options

QBO scopes are coarse: `com.intuit.quickbooks.accounting` covers
read+write across the whole accounting surface, and
`com.intuit.quickbooks.payment` covers every Payments API call.

```python
{"scope": "com.intuit.quickbooks.accounting",
 "label": "Read and write QuickBooks Online accounting data", "default": True,
 "capabilities": [every capability except get_user_info and Payments]}
{"scope": "openid",
 "label": "Read the signed-in Intuit user's identity", "default": False,
 "capabilities": ["quickbooks.get_user_info"]}
{"scope": "email",
 "label": "Read the signed-in Intuit user's email address", "default": False,
 "capabilities": ["quickbooks.get_user_info"]}
{"scope": "profile",
 "label": "Read the signed-in Intuit user's name", "default": False,
 "capabilities": ["quickbooks.get_user_info"]}
{"scope": "com.intuit.quickbooks.payment",
 "label": "Take card and eCheck payments with QuickBooks Payments",
 "default": False,
 "capabilities": [charges, eChecks, customer_cards, customer_bank_accounts]}
```

`get_user_info` needs all three identity scopes: `openid` gives `sub`,
`email` gives `email` and `email_verified`, and `profile` gives
`given_name` and `family_name`.

## Verify method

**Probe:** `quickbooks.get_company_info` (`GET /v3/company/{realm_id}/companyinfo/{realm_id}`), run once through `probe_verify` with the stored `realm_id`. No other capability is tried. Needs only the `accounting` scope.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer` AND the stored `realm_id` (Intuit's per-company identifier — verify is the canonical check that the OAuth token still has authorization for the stored realm). Standard `FlowGenericOAuth2` refresh runs before verify (QuickBooks access tokens are 1h-lived; refresh tokens rotate every 24h).

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (token valid but realm grant revoked — the user removed the app from their QuickBooks company).
- 429 → `RATE_LIMITED` (transient; QuickBooks returns `Retry-After`).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** the 24h refresh-token rotation is a frequent failure mode. The verify sweep is where refresh-token expiry gets caught before the operator notices.

## Provider notes

- **`realmId` in every URL.** Every QBO call is
  `/v3/company/{realm_id}/...`. Adapter pulls `realm_id` from params or
  credentials and 400s if missing.
- **Token lifetime: 1 hour.** Refresh tokens last 100 days from last use.
  Standard refresh sweep handles renewal via `OAuth2Client`.
- **Sandbox base** is `https://sandbox-quickbooks.api.intuit.com`; production
  is `https://quickbooks.api.intuit.com`. Adapter picks via
  `environment` (no default in schema — caller / credentials must supply,
  but if you read the schema the `_env()` helper defaults to `sandbox`).
- **`run_query` is unfiltered.** QBO's query language is SQL-like; injecting
  raw operator strings is the caller's problem. Used for anything the typed
  capabilities don't cover (e.g. `SELECT * FROM Item`).
- **List endpoints are queries.** `list_customers` / `list_invoices` /
  `list_accounts` all compile to `query?query=SELECT * FROM ...` — they
  share the same query endpoint as `run_query`.
- **Idempotency via `requestid`.** Every write sends QBO's `requestid`
  query param (max 50 chars of letters, digits, `.`, `-` and `_`, the same
  set as path segments, so a Payments key can later be passed to
  `void_charge`). A retried request with the same id returns the
  original response instead of creating a duplicate. Callers pass
  `idempotency_key`; a UUID4 is generated when omitted. Money movers
  (`create_payment`, `create_sales_receipt`, `create_refund_receipt`,
  `create_deposit`, `create_transfer`, `create_bill_payment`,
  `create_expense`, `create_credit_card_payment`) list it as required.
- **Path segments are validated.** `realm_id` and every `<name>_id` must
  match `[A-Za-z0-9._-]+`; anything else is rejected before a request is sent.
- **Voids differ by entity.** Invoices use `operation=void`; payments, sales
  receipts and bill payments use a sparse update with `include=void`.
- **Line items are replaced, not merged,** when `line_items` is passed to an
  update.
- **Recurring templates wrap a transaction.** `create_recurring_transaction`
  takes `txn_type` (Bill, Purchase, Invoice and nine more) and a
  `transaction` object with the same fields as that type's create
  capability; fields that do not belong to the type are rejected.
  `RecurringInfo` is built from `name`, `recur_type`, `active` and
  `schedule`. Delete needs `txn_type` because QBO keys the body by it.
- **Entitlements are XML only.** `GET /manage/entitlements/v3/{realm}`
  rejects `application/json`; the adapter parses the XML into plain fields.
- **Change data capture skips some entities.** Intuit does not support CDC
  for JournalCode, TaxAgency, TimeActivity, TaxCode or TaxRate, so
  `list_changes` rejects them. TaxClassification, ExchangeRate and
  InventoryAdjustment are not queryable lists and are left out too.
- **Minor version 75.** Every Accounting call sends `minorversion=75`.
  Intuit ignores lower values and serves 75 anyway.
- **Inventory adjustments** are not queryable, so there is no
  `list_inventory_adjustments`.
- **Payments API host.** Payments calls go to
  `https://api.intuit.com/quickbooks/v4` (sandbox:
  `https://sandbox.api.intuit.com/quickbooks/v4`) and do not use `realm_id`.
  Every call sends a `Request-Id` header. Money movers (`create_charge`,
  `capture_charge`, `refund_charge`, `void_charge`, `create_echeck`,
  `refund_echeck`) list `idempotency_key` as required; a UUID4 is generated
  when omitted. `void_charge` takes the `Request-Id` the charge was created
  with, not the charge ID.
- **No raw card or bank numbers.** Charges, eChecks and wallet saves accept
  only a single-use token or a saved wallet ID. The `tokens` endpoint and the
  raw-number forms of `cards` and `bank-accounts` are not exposed because
  they would put card and account numbers through the agent. The `token`
  field is dropped from charge and eCheck responses.
- **Sparse updates everywhere.** Mutating endpoints all require
  `sync_token` for optimistic concurrency; missing or stale tokens 400.
  Callers must read-then-write.

## Roadmap

- **Payroll, Projects, Time and custom fields** are GraphQL APIs that need
  Intuit partner approval and are out of scope.
- **Binary transfers** (attachment uploads, form PDFs) and the batch
  endpoint are not exposed; batch would let one grant run any operation.
- **Payments tokenization** (`POST /quickbooks/v4/payments/tokens`) and raw
  card or bank account creation are left to client-side code so card data
  never reaches the connector.
