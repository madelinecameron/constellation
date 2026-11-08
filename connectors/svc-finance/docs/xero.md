# Xero Connector Spec

**Provider ID:** `xero`
**Category:** `CategoryFinance`
**Auth flow:** `FlowGenericOAuth2`

## Summary

Read and write Xero Accounting API data: tenants (connected orgs),
organisation settings, contacts and contact groups, invoices, credit notes,
quotes, purchase orders, repeating invoices, linked transactions, payments
(single, batch, over- and prepayments), bank transactions and transfers,
manual journals, the chart of accounts, items, tax rates, tracking
categories, users, budgets, attachment metadata, record history and
notes, conversion balances and the standard reports. The same token also
reaches the Assets API (fixed assets and asset types), the Projects API
(projects, tasks and time entries), the Files API (file library
details, folders and file links) and the Payroll AU, UK and NZ APIs
(employees, leave, timesheets, pay templates, pay runs, payslips and
payroll settings).
Scopes are split the granular way (`accounting.invoices.read`,
`accounting.payments`, `accounting.reports.profitandloss.read`, ...) rather
than the broad `accounting.transactions` / `accounting.reports.read`
umbrellas, which Xero no longer issues to apps created after 2 March 2026.

## Provider config

```go
"xero": {
    ID:              "xero",
    DisplayName:     "Xero",
    Description:     "Read and write Xero accounting data",
    Category:        CategoryFinance,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://login.xero.com/identity/connect/authorize",
    TokenURL:        "https://identity.xero.com/connect/token",
    ClientIDEnv:     "XERO_CLIENT_ID",
    ClientSecretEnv: "XERO_CLIENT_SECRET",
},
```

## Auth setup

Operator:

1. Register an app at https://developer.xero.com/myapps. Pick "Web app".
2. Set redirect URI to `{host}/v1/integrations/xero/connect/callback`.
3. On the app's "Configuration" tab, enable the granular scopes the
   capabilities you plan to grant need (see the capability table):
   `offline_access`, `accounting.contacts(.read)`,
   `accounting.invoices(.read)`, `accounting.payments(.read)`,
   `accounting.banktransactions(.read)`, `accounting.manualjournals(.read)`,
   `accounting.settings(.read)`, `accounting.budgets.read`,
   `accounting.attachments.read`, the `accounting.reports.*.read` set,
   `assets(.read)`, `projects(.read)` and `files(.read)` for the
   Assets, Projects and Files APIs, and `payroll.employees(.read)`,
   `payroll.payruns(.read)`, `payroll.payslip(.read)`,
   `payroll.settings(.read)` and `payroll.timesheets(.read)` for payroll.
   **`accounting.transactions` is intentionally not used**.
4. Capture client_id / secret into `XERO_CLIENT_ID` / `XERO_CLIENT_SECRET`.

User: complete OAuth flow + PKCE.

## Capabilities

| Capability | Description | Required scopes | Params | Destructive |
|---|---|---|---|---|
| `xero.list_tenants` | List the tenants (orgs) the access token can act on | `offline_access` | - | n |
| `xero.list_contacts` | List contacts in a tenant | `offline_access`, `accounting.contacts.read` | `tenant_id`, `page`, `where`, `order`, `include_archived`, `if_modified_since`, `page_size`, `search_term`, `summary_only` | n |
| `xero.get_contact` | Fetch a contact by ID | `offline_access`, `accounting.contacts.read` | `contact_id` (req) (x-enum-from: list_contacts), `tenant_id` | n |
| `xero.create_contact` | Create a contact | `offline_access`, `accounting.contacts` | `name` (req), `email`, `first_name`, `last_name`, `contact_status` (ACTIVE/ARCHIVED), `tenant_id` | y |
| `xero.list_invoices` | List invoices in a tenant | `offline_access`, `accounting.invoices.read` | `tenant_id`, `page`, `where`, `status`, `order`, `page_size`, `search_term`, `summary_only` | n |
| `xero.get_invoice` | Fetch an invoice by ID | `offline_access`, `accounting.invoices.read` | `invoice_id` (req) (x-enum-from: list_invoices), `tenant_id` | n |
| `xero.create_invoice` | Create an invoice | `offline_access`, `accounting.invoices` | `contact_id` (req) (x-enum-from: list_contacts), `type` (ACCREC/ACCPAY), `line_items` (req), `date`, `due_date`, `reference`, `status`, `tenant_id` | y |
| `xero.list_accounts` | List the chart of accounts | `offline_access`, `accounting.settings.read` | `tenant_id`, `where` | n |
| `xero.list_bank_transactions` | List bank transactions | `offline_access`, `accounting.banktransactions.read` | `tenant_id`, `page`, `where` | n |
| `xero.disconnect_tenant` | Disconnect a Xero organisation from this app | `offline_access` | `connection_id` (req) (x-enum-from: list_tenants) | y |
| `xero.list_organisations` | Fetch the organisation details | `offline_access`, `accounting.settings.read` | `tenant_id` | n |
| `xero.list_organisation_actions` | List which API actions the organisation allows | `offline_access`, `accounting.settings.read` | `tenant_id` | n |
| `xero.get_organisation_cis_settings` | Fetch UK Construction Industry Scheme settings for the organisation | `offline_access`, `accounting.settings.read` | `organisation_id` (req) (x-enum-from: list_organisations), `tenant_id` | n |
| `xero.get_invoice_reminder_settings` | Fetch whether invoice reminders are on | `offline_access`, `accounting.settings.read` | `tenant_id` | n |
| `xero.get_account` | Fetch an account by ID | `offline_access`, `accounting.settings.read` | `account_id` (req) (x-enum-from: list_accounts), `tenant_id` | n |
| `xero.create_account` | Add an account to the chart of accounts | `offline_access`, `accounting.settings` | `code`, `name` (req), `type` (req), `description`, `tax_type`, `bank_account_number`, `bank_account_type` (BANK/CREDITCARD/PAYPAL), `currency_code`, `enable_payments_to_account`, `show_in_expense_claims`, `add_to_watchlist`, `reporting_code`, `idempotency_key`, `tenant_id` | y |
| `xero.update_account` | Update or archive an account | `offline_access`, `accounting.settings` | `account_id` (req) (x-enum-from: list_accounts), `code`, `name`, `type`, `description`, `tax_type`, `bank_account_number`, `bank_account_type` (BANK/CREDITCARD/PAYPAL), `currency_code`, `enable_payments_to_account`, `show_in_expense_claims`, `add_to_watchlist`, `reporting_code`, `idempotency_key`, `status` (ACTIVE/ARCHIVED), `tenant_id` | y |
| `xero.delete_account` | Delete an unused account | `offline_access`, `accounting.settings` | `account_id` (req) (x-enum-from: list_accounts), `tenant_id` | y |
| `xero.list_branding_themes` | List invoice branding themes | `offline_access`, `accounting.settings.read` | `tenant_id` | n |
| `xero.get_branding_theme` | Fetch a branding theme by ID | `offline_access`, `accounting.settings.read` | `branding_theme_id` (req) (x-enum-from: list_branding_themes), `tenant_id` | n |
| `xero.list_currencies` | List currencies enabled for the organisation | `offline_access`, `accounting.settings.read` | `where`, `order`, `tenant_id` | n |
| `xero.create_currency` | Enable a currency for the organisation | `offline_access`, `accounting.settings` | `code` (req), `idempotency_key`, `tenant_id` | y |
| `xero.list_items` | List items | `offline_access`, `accounting.settings.read` | `where`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.get_item` | Fetch an item by ID | `offline_access`, `accounting.settings.read` | `item_id` (req) (x-enum-from: list_items), `tenant_id` | n |
| `xero.create_item` | Create an item | `offline_access`, `accounting.settings` | `code` (req), `name`, `description`, `purchase_description`, `is_sold`, `is_purchased`, `inventory_asset_account_code`, `sales_unit_price`, `sales_account_code`, `sales_tax_type`, `purchase_unit_price`, `purchase_account_code`, `purchase_cogs_account_code`, `purchase_tax_type`, `idempotency_key`, `tenant_id` | y |
| `xero.update_item` | Update an item | `offline_access`, `accounting.settings` | `item_id` (req) (x-enum-from: list_items), `code`, `name`, `description`, `purchase_description`, `is_sold`, `is_purchased`, `inventory_asset_account_code`, `sales_unit_price`, `sales_account_code`, `sales_tax_type`, `purchase_unit_price`, `purchase_account_code`, `purchase_cogs_account_code`, `purchase_tax_type`, `idempotency_key`, `tenant_id` | y |
| `xero.delete_item` | Delete an item | `offline_access`, `accounting.settings` | `item_id` (req) (x-enum-from: list_items), `tenant_id` | y |
| `xero.list_tax_rates` | List tax rates | `offline_access`, `accounting.settings.read` | `where`, `order`, `tenant_id` | n |
| `xero.get_tax_rate` | Fetch a tax rate by tax type | `offline_access`, `accounting.settings.read` | `tax_type` (req) (x-enum-from: list_tax_rates), `tenant_id` | n |
| `xero.create_tax_rate` | Create a tax rate | `offline_access`, `accounting.settings` | `name` (req), `report_tax_type`, `status` (ACTIVE/DELETED/ARCHIVED), `tax_components` (req), `idempotency_key`, `tenant_id` | y |
| `xero.update_tax_rate` | Update a tax rate | `offline_access`, `accounting.settings` | `tax_type` (req) (x-enum-from: list_tax_rates), `name`, `report_tax_type`, `status` (ACTIVE/DELETED/ARCHIVED), `tax_components`, `idempotency_key`, `tenant_id` | y |
| `xero.list_tracking_categories` | List tracking categories and their options | `offline_access`, `accounting.settings.read` | `where`, `order`, `include_archived`, `tenant_id` | n |
| `xero.get_tracking_category` | Fetch a tracking category by ID | `offline_access`, `accounting.settings.read` | `tracking_category_id` (req) (x-enum-from: list_tracking_categories), `tenant_id` | n |
| `xero.create_tracking_category` | Create a tracking category | `offline_access`, `accounting.settings` | `name` (req), `status` (ACTIVE/ARCHIVED), `idempotency_key`, `tenant_id` | y |
| `xero.update_tracking_category` | Rename or archive a tracking category | `offline_access`, `accounting.settings` | `tracking_category_id` (req) (x-enum-from: list_tracking_categories), `name`, `status` (ACTIVE/ARCHIVED), `idempotency_key`, `tenant_id` | y |
| `xero.delete_tracking_category` | Delete a tracking category | `offline_access`, `accounting.settings` | `tracking_category_id` (req) (x-enum-from: list_tracking_categories), `tenant_id` | y |
| `xero.create_tracking_option` | Add an option to a tracking category | `offline_access`, `accounting.settings` | `tracking_category_id` (req) (x-enum-from: list_tracking_categories), `name` (req), `status` (ACTIVE/ARCHIVED), `idempotency_key`, `tenant_id` | y |
| `xero.update_tracking_option` | Rename or archive a tracking option | `offline_access`, `accounting.settings` | `tracking_category_id` (req) (x-enum-from: list_tracking_categories), `tracking_option_id` (req), `name`, `status` (ACTIVE/ARCHIVED), `idempotency_key`, `tenant_id` | y |
| `xero.delete_tracking_option` | Delete a tracking option | `offline_access`, `accounting.settings` | `tracking_category_id` (req) (x-enum-from: list_tracking_categories), `tracking_option_id` (req), `tenant_id` | y |
| `xero.list_users` | List users in the organisation | `offline_access`, `accounting.settings.read` | `where`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.get_user` | Fetch a user by ID | `offline_access`, `accounting.settings.read` | `user_id` (req) (x-enum-from: list_users), `tenant_id` | n |
| `xero.update_contact` | Update a contact | `offline_access`, `accounting.contacts` | `contact_id` (req) (x-enum-from: list_contacts), `name`, `email`, `first_name`, `last_name`, `contact_status` (ACTIVE/ARCHIVED), `contact_number`, `account_number`, `tax_number`, `default_currency`, `idempotency_key`, `tenant_id` | y |
| `xero.get_contact_cis_settings` | Fetch UK Construction Industry Scheme settings for a contact | `offline_access`, `accounting.settings.read` | `contact_id` (req) (x-enum-from: list_contacts), `tenant_id` | n |
| `xero.list_contact_groups` | List contact groups | `offline_access`, `accounting.contacts.read` | `where`, `order`, `tenant_id` | n |
| `xero.get_contact_group` | Fetch a contact group and its contacts | `offline_access`, `accounting.contacts.read` | `contact_group_id` (req) (x-enum-from: list_contact_groups), `tenant_id` | n |
| `xero.create_contact_group` | Create a contact group | `offline_access`, `accounting.contacts` | `name` (req), `status` (ACTIVE/DELETED), `idempotency_key`, `tenant_id` | y |
| `xero.update_contact_group` | Rename or delete a contact group | `offline_access`, `accounting.contacts` | `contact_group_id` (req) (x-enum-from: list_contact_groups), `name`, `status` (ACTIVE/DELETED), `idempotency_key`, `tenant_id` | y |
| `xero.add_contacts_to_group` | Add contacts to a contact group | `offline_access`, `accounting.contacts` | `contact_group_id` (req) (x-enum-from: list_contact_groups), `contact_ids` (req), `tenant_id` | y |
| `xero.remove_contact_from_group` | Remove one contact from a contact group | `offline_access`, `accounting.contacts` | `contact_group_id` (req) (x-enum-from: list_contact_groups), `contact_id` (req) (x-enum-from: list_contacts), `tenant_id` | y |
| `xero.remove_all_contacts_from_group` | Remove every contact from a contact group | `offline_access`, `accounting.contacts` | `contact_group_id` (req) (x-enum-from: list_contact_groups), `tenant_id` | y |
| `xero.update_invoice` | Update, approve or void an invoice | `offline_access`, `accounting.invoices` | `invoice_id` (req) (x-enum-from: list_invoices), `contact_id` (x-enum-from: list_contacts), `line_items`, `date`, `reference`, `status`, `currency_code`, `line_amount_types` (Exclusive/Inclusive/NoTax), `branding_theme_id` (x-enum-from: list_branding_themes), `due_date`, `invoice_number`, `sent_to_contact`, `expected_payment_date`, `planned_payment_date`, `idempotency_key`, `tenant_id` | y |
| `xero.email_invoice` | Email an approved sales invoice to its contact | `offline_access`, `accounting.invoices` | `invoice_id` (req) (x-enum-from: list_invoices), `tenant_id` | y |
| `xero.get_online_invoice_url` | Fetch the public online link for a sales invoice | `offline_access`, `accounting.invoices.read` | `invoice_id` (req) (x-enum-from: list_invoices), `tenant_id` | n |
| `xero.list_credit_notes` | List credit notes | `offline_access`, `accounting.invoices.read` | `page`, `page_size`, `where`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.get_credit_note` | Fetch a credit note by ID | `offline_access`, `accounting.invoices.read` | `credit_note_id` (req) (x-enum-from: list_credit_notes), `tenant_id` | n |
| `xero.create_credit_note` | Create a credit note | `offline_access`, `accounting.invoices` | `type` (req) (ACCRECCREDIT/ACCPAYCREDIT), `contact_id` (req) (x-enum-from: list_contacts), `line_items` (req), `date`, `reference`, `status`, `currency_code`, `line_amount_types` (Exclusive/Inclusive/NoTax), `branding_theme_id` (x-enum-from: list_branding_themes), `credit_note_number`, `sent_to_contact`, `idempotency_key`, `tenant_id` | y |
| `xero.update_credit_note` | Update a credit note | `offline_access`, `accounting.invoices` | `credit_note_id` (req) (x-enum-from: list_credit_notes), `type` (ACCRECCREDIT/ACCPAYCREDIT), `contact_id` (x-enum-from: list_contacts), `line_items`, `date`, `reference`, `status`, `currency_code`, `line_amount_types` (Exclusive/Inclusive/NoTax), `branding_theme_id` (x-enum-from: list_branding_themes), `credit_note_number`, `sent_to_contact`, `idempotency_key`, `tenant_id` | y |
| `xero.allocate_credit_note` | Allocate a credit note to an outstanding invoice | `offline_access`, `accounting.invoices` | `credit_note_id` (req) (x-enum-from: list_credit_notes), `invoice_id` (req) (x-enum-from: list_invoices), `amount` (req), `date` (req), `idempotency_key` (req), `tenant_id` | y |
| `xero.delete_credit_note_allocation` | Remove an allocation from a credit note | `offline_access`, `accounting.invoices` | `credit_note_id` (req) (x-enum-from: list_credit_notes), `allocation_id` (req), `tenant_id` | y |
| `xero.list_purchase_orders` | List purchase orders | `offline_access`, `accounting.invoices.read` | `page`, `page_size`, `status`, `date_from`, `date_to`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.get_purchase_order` | Fetch a purchase order by ID | `offline_access`, `accounting.invoices.read` | `purchase_order_id` (req) (x-enum-from: list_purchase_orders), `tenant_id` | n |
| `xero.create_purchase_order` | Create a purchase order | `offline_access`, `accounting.invoices` | `contact_id` (req) (x-enum-from: list_contacts), `line_items` (req), `date`, `reference`, `status`, `currency_code`, `line_amount_types` (Exclusive/Inclusive/NoTax), `branding_theme_id` (x-enum-from: list_branding_themes), `purchase_order_number`, `delivery_date`, `expected_arrival_date`, `delivery_address`, `attention_to`, `telephone`, `delivery_instructions`, `sent_to_contact`, `idempotency_key`, `tenant_id` | y |
| `xero.update_purchase_order` | Update a purchase order | `offline_access`, `accounting.invoices` | `purchase_order_id` (req) (x-enum-from: list_purchase_orders), `contact_id` (x-enum-from: list_contacts), `line_items`, `date`, `reference`, `status`, `currency_code`, `line_amount_types` (Exclusive/Inclusive/NoTax), `branding_theme_id` (x-enum-from: list_branding_themes), `purchase_order_number`, `delivery_date`, `expected_arrival_date`, `delivery_address`, `attention_to`, `telephone`, `delivery_instructions`, `sent_to_contact`, `idempotency_key`, `tenant_id` | y |
| `xero.list_quotes` | List quotes | `offline_access`, `accounting.invoices.read` | `page`, `contact_id` (x-enum-from: list_contacts), `status`, `quote_number`, `date_from`, `date_to`, `expiry_date_from`, `expiry_date_to`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.get_quote` | Fetch a quote by ID | `offline_access`, `accounting.invoices.read` | `quote_id` (req) (x-enum-from: list_quotes), `tenant_id` | n |
| `xero.create_quote` | Create a quote | `offline_access`, `accounting.invoices` | `contact_id` (req) (x-enum-from: list_contacts), `line_items` (req), `date` (req), `reference`, `status`, `currency_code`, `line_amount_types` (Exclusive/Inclusive/NoTax), `branding_theme_id` (x-enum-from: list_branding_themes), `expiry_date`, `quote_number`, `title`, `summary`, `terms`, `idempotency_key`, `tenant_id` | y |
| `xero.update_quote` | Update a quote | `offline_access`, `accounting.invoices` | `quote_id` (req) (x-enum-from: list_quotes), `contact_id` (x-enum-from: list_contacts), `line_items`, `date`, `reference`, `status`, `currency_code`, `line_amount_types` (Exclusive/Inclusive/NoTax), `branding_theme_id` (x-enum-from: list_branding_themes), `expiry_date`, `quote_number`, `title`, `summary`, `terms`, `idempotency_key`, `tenant_id` | y |
| `xero.list_repeating_invoices` | List repeating invoices | `offline_access`, `accounting.invoices.read` | `where`, `order`, `tenant_id` | n |
| `xero.get_repeating_invoice` | Fetch a repeating invoice by ID | `offline_access`, `accounting.invoices.read` | `repeating_invoice_id` (req) (x-enum-from: list_repeating_invoices), `tenant_id` | n |
| `xero.create_repeating_invoice` | Create a repeating invoice | `offline_access`, `accounting.invoices` | `type` (req) (ACCREC/ACCPAY), `contact_id` (req) (x-enum-from: list_contacts), `line_items` (req), `schedule_period` (req), `schedule_unit` (req) (WEEKLY/MONTHLY), `start_date` (req), `end_date`, `due_date`, `due_date_type`, `reference`, `status` (DRAFT/AUTHORISED/DELETED), `currency_code`, `line_amount_types` (Exclusive/Inclusive/NoTax), `branding_theme_id` (x-enum-from: list_branding_themes), `approved_for_sending`, `send_copy`, `mark_as_sent`, `include_pdf`, `idempotency_key`, `tenant_id` | y |
| `xero.update_repeating_invoice` | Update a repeating invoice | `offline_access`, `accounting.invoices` | `repeating_invoice_id` (req) (x-enum-from: list_repeating_invoices), `type` (ACCREC/ACCPAY), `contact_id` (x-enum-from: list_contacts), `line_items`, `schedule_period`, `schedule_unit` (WEEKLY/MONTHLY), `start_date`, `end_date`, `due_date`, `due_date_type`, `reference`, `status` (DRAFT/AUTHORISED/DELETED), `currency_code`, `line_amount_types` (Exclusive/Inclusive/NoTax), `branding_theme_id` (x-enum-from: list_branding_themes), `approved_for_sending`, `send_copy`, `mark_as_sent`, `include_pdf`, `idempotency_key`, `tenant_id` | y |
| `xero.list_linked_transactions` | List linked transactions | `offline_access`, `accounting.invoices.read` | `page`, `source_transaction_id`, `target_transaction_id`, `contact_id` (x-enum-from: list_contacts), `status`, `tenant_id` | n |
| `xero.get_linked_transaction` | Fetch a linked transaction by ID | `offline_access`, `accounting.invoices.read` | `linked_transaction_id` (req) (x-enum-from: list_linked_transactions), `tenant_id` | n |
| `xero.create_linked_transaction` | Create a linked transaction | `offline_access`, `accounting.invoices` | `source_transaction_id` (req), `source_line_item_id` (req), `contact_id` (x-enum-from: list_contacts), `target_transaction_id`, `target_line_item_id`, `idempotency_key`, `tenant_id` | y |
| `xero.update_linked_transaction` | Update a linked transaction | `offline_access`, `accounting.invoices` | `linked_transaction_id` (req) (x-enum-from: list_linked_transactions), `source_transaction_id`, `source_line_item_id`, `contact_id` (x-enum-from: list_contacts), `target_transaction_id`, `target_line_item_id`, `idempotency_key`, `tenant_id` | y |
| `xero.delete_linked_transaction` | Delete a linked transaction | `offline_access`, `accounting.invoices` | `linked_transaction_id` (req) (x-enum-from: list_linked_transactions), `tenant_id` | y |
| `xero.list_payments` | List payments | `offline_access`, `accounting.payments.read` | `page`, `page_size`, `where`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.get_payment` | Fetch a payment by ID | `offline_access`, `accounting.payments.read` | `payment_id` (req) (x-enum-from: list_payments), `tenant_id` | n |
| `xero.create_payment` | Create a payment | `offline_access`, `accounting.payments` | `invoice_id` (x-enum-from: list_invoices), `credit_note_id` (x-enum-from: list_credit_notes), `prepayment_id` (x-enum-from: list_prepayments), `overpayment_id` (x-enum-from: list_overpayments), `account_id` (x-enum-from: list_accounts), `account_code`, `date` (req), `amount` (req), `currency_rate`, `reference`, `is_reconciled`, `idempotency_key` (req), `tenant_id` | y |
| `xero.delete_payment` | Delete a payment so the invoice is unpaid again | `offline_access`, `accounting.payments` | `payment_id` (req) (x-enum-from: list_payments), `tenant_id` | y |
| `xero.list_batch_payments` | List batch payments | `offline_access`, `accounting.payments.read` | `where`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.get_batch_payment` | Fetch a batch payment by ID | `offline_access`, `accounting.payments.read` | `batch_payment_id` (req) (x-enum-from: list_batch_payments), `tenant_id` | n |
| `xero.create_batch_payment` | Create a batch payment | `offline_access`, `accounting.payments` | `account_id` (req) (x-enum-from: list_accounts), `date` (req), `reference`, `particulars`, `code`, `details`, `narrative`, `payments` (req), `idempotency_key` (req), `tenant_id` | y |
| `xero.delete_batch_payment` | Delete a batch payment | `offline_access`, `accounting.payments` | `batch_payment_id` (req) (x-enum-from: list_batch_payments), `tenant_id` | y |
| `xero.list_overpayments` | List overpayments | `offline_access`, `accounting.payments.read` | `page`, `page_size`, `where`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.get_overpayment` | Fetch an overpayment by ID | `offline_access`, `accounting.payments.read` | `overpayment_id` (req) (x-enum-from: list_overpayments), `tenant_id` | n |
| `xero.allocate_overpayment` | Allocate an overpayment to an outstanding invoice | `offline_access`, `accounting.payments` | `overpayment_id` (req) (x-enum-from: list_overpayments), `invoice_id` (req) (x-enum-from: list_invoices), `amount` (req), `date` (req), `idempotency_key` (req), `tenant_id` | y |
| `xero.delete_overpayment_allocation` | Remove an allocation from an overpayment | `offline_access`, `accounting.payments` | `overpayment_id` (req) (x-enum-from: list_overpayments), `allocation_id` (req), `tenant_id` | y |
| `xero.list_prepayments` | List prepayments | `offline_access`, `accounting.payments.read` | `page`, `page_size`, `where`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.get_prepayment` | Fetch a prepayment by ID | `offline_access`, `accounting.payments.read` | `prepayment_id` (req) (x-enum-from: list_prepayments), `tenant_id` | n |
| `xero.allocate_prepayment` | Allocate a prepayment to an outstanding invoice | `offline_access`, `accounting.payments` | `prepayment_id` (req) (x-enum-from: list_prepayments), `invoice_id` (req) (x-enum-from: list_invoices), `amount` (req), `date` (req), `idempotency_key` (req), `tenant_id` | y |
| `xero.delete_prepayment_allocation` | Remove an allocation from a prepayment | `offline_access`, `accounting.payments` | `prepayment_id` (req) (x-enum-from: list_prepayments), `allocation_id` (req), `tenant_id` | y |
| `xero.get_bank_transaction` | Fetch a bank transaction by ID | `offline_access`, `accounting.banktransactions.read` | `bank_transaction_id` (req) (x-enum-from: list_bank_transactions), `tenant_id` | n |
| `xero.create_bank_transaction` | Create a bank transaction | `offline_access`, `accounting.banktransactions` | `type` (req), `bank_account_id` (req) (x-enum-from: list_accounts), `contact_id` (req) (x-enum-from: list_contacts), `line_items` (req), `date`, `reference`, `status` (AUTHORISED/DELETED), `currency_code`, `line_amount_types` (Exclusive/Inclusive/NoTax), `idempotency_key` (req), `currency_rate`, `is_reconciled`, `url`, `tenant_id` | y |
| `xero.update_bank_transaction` | Update a bank transaction | `offline_access`, `accounting.banktransactions` | `bank_transaction_id` (req) (x-enum-from: list_bank_transactions), `type`, `bank_account_id` (x-enum-from: list_accounts), `contact_id` (x-enum-from: list_contacts), `line_items`, `date`, `reference`, `status` (AUTHORISED/DELETED), `currency_code`, `line_amount_types` (Exclusive/Inclusive/NoTax), `idempotency_key`, `currency_rate`, `is_reconciled`, `url`, `tenant_id` | y |
| `xero.list_bank_transfers` | List bank transfers | `offline_access`, `accounting.banktransactions.read` | `where`, `order`, `if_modified_since`, `include_deleted`, `tenant_id` | n |
| `xero.get_bank_transfer` | Fetch a bank transfer by ID | `offline_access`, `accounting.banktransactions.read` | `bank_transfer_id` (req) (x-enum-from: list_bank_transfers), `tenant_id` | n |
| `xero.create_bank_transfer` | Create a bank transfer | `offline_access`, `accounting.banktransactions` | `from_bank_account_id` (req) (x-enum-from: list_accounts), `to_bank_account_id` (req) (x-enum-from: list_accounts), `amount` (req), `date`, `reference`, `currency_rate`, `idempotency_key` (req), `tenant_id` | y |
| `xero.delete_bank_transfer` | Delete a bank transfer | `offline_access`, `accounting.banktransactions` | `bank_transfer_id` (req) (x-enum-from: list_bank_transfers), `tenant_id` | y |
| `xero.list_manual_journals` | List manual journals | `offline_access`, `accounting.manualjournals.read` | `page`, `page_size`, `where`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.get_manual_journal` | Fetch a manual journal by ID | `offline_access`, `accounting.manualjournals.read` | `manual_journal_id` (req) (x-enum-from: list_manual_journals), `tenant_id` | n |
| `xero.create_manual_journal` | Create a manual journal | `offline_access`, `accounting.manualjournals` | `narration` (req), `journal_lines` (req), `date`, `status` (DRAFT/POSTED/DELETED/VOIDED), `line_amount_types` (Exclusive/Inclusive/NoTax), `show_on_cash_basis_reports`, `url`, `idempotency_key`, `tenant_id` | y |
| `xero.update_manual_journal` | Update a manual journal | `offline_access`, `accounting.manualjournals` | `manual_journal_id` (req) (x-enum-from: list_manual_journals), `narration`, `journal_lines`, `date`, `status` (DRAFT/POSTED/DELETED/VOIDED), `line_amount_types` (Exclusive/Inclusive/NoTax), `show_on_cash_basis_reports`, `url`, `idempotency_key`, `tenant_id` | y |
| `xero.list_budgets` | List budgets | `offline_access`, `accounting.budgets.read` | `budget_ids`, `date_from`, `date_to`, `tenant_id` | n |
| `xero.get_budget` | Fetch a budget with its lines | `offline_access`, `accounting.budgets.read` | `budget_id` (req) (x-enum-from: list_budgets), `date_from`, `date_to`, `tenant_id` | n |
| `xero.list_attachments` | List file attachments on a record (names, sizes and types, not content) | `offline_access`, `accounting.attachments.read` | `entity` (req), `record_id` (req), `tenant_id` | n |
| `xero.report_aged_payables` | Aged payables for one supplier | `offline_access`, `accounting.reports.aged.read` | `contact_id` (req) (x-enum-from: list_contacts), `date`, `from_date`, `to_date`, `tenant_id` | n |
| `xero.report_aged_receivables` | Aged receivables for one customer | `offline_access`, `accounting.reports.aged.read` | `contact_id` (req) (x-enum-from: list_contacts), `date`, `from_date`, `to_date`, `tenant_id` | n |
| `xero.report_balance_sheet` | Balance sheet report | `offline_access`, `accounting.reports.balancesheet.read` | `date`, `periods`, `timeframe` (MONTH/QUARTER/YEAR), `tracking_option_id_1`, `tracking_option_id_2`, `standard_layout`, `payments_only`, `tenant_id` | n |
| `xero.report_bank_summary` | Bank summary report: opening, cash in, cash out and closing balances | `offline_access`, `accounting.reports.banksummary.read` | `from_date`, `to_date`, `tenant_id` | n |
| `xero.report_executive_summary` | Executive summary report for a month | `offline_access`, `accounting.reports.executivesummary.read` | `date`, `tenant_id` | n |
| `xero.report_profit_and_loss` | Profit and loss report | `offline_access`, `accounting.reports.profitandloss.read` | `from_date`, `to_date`, `periods`, `timeframe` (MONTH/QUARTER/YEAR), `tracking_category_id`, `tracking_option_id`, `tracking_category_id_2`, `tracking_option_id_2`, `standard_layout`, `payments_only`, `tenant_id` | n |
| `xero.report_trial_balance` | Trial balance report | `offline_access`, `accounting.reports.trialbalance.read` | `date`, `payments_only`, `tenant_id` | n |
| `xero.report_ten_ninety_nine` | US 1099 report for a tax year | `offline_access`, `accounting.reports.tenninetynine.read` | `report_year`, `tenant_id` | n |
| `xero.list_tax_reports` | List published GST and BAS reports (AU and NZ) | `offline_access`, `accounting.reports.taxreports.read` | `tenant_id` | n |
| `xero.get_tax_report` | Fetch a published GST or BAS report | `offline_access`, `accounting.reports.taxreports.read` | `report_id` (req) (x-enum-from: list_tax_reports), `tenant_id` | n |
| `xero.list_bank_transaction_history` | List the change history and notes on a bank transaction | `offline_access`, `accounting.banktransactions.read` | `bank_transaction_id` (req) (x-enum-from: list_bank_transactions), `tenant_id` | n |
| `xero.add_bank_transaction_note` | Add a note to the history of a bank transaction | `offline_access`, `accounting.banktransactions` | `bank_transaction_id` (req) (x-enum-from: list_bank_transactions), `details` (req), `idempotency_key`, `tenant_id` | y |
| `xero.list_bank_transfer_history` | List the change history and notes on a bank transfer | `offline_access`, `accounting.banktransactions.read` | `bank_transfer_id` (req) (x-enum-from: list_bank_transfers), `tenant_id` | n |
| `xero.add_bank_transfer_note` | Add a note to the history of a bank transfer | `offline_access`, `accounting.banktransactions` | `bank_transfer_id` (req) (x-enum-from: list_bank_transfers), `details` (req), `idempotency_key`, `tenant_id` | y |
| `xero.list_batch_payment_history` | List the change history and notes on a batch payment | `offline_access`, `accounting.payments.read` | `batch_payment_id` (req) (x-enum-from: list_batch_payments), `tenant_id` | n |
| `xero.add_batch_payment_note` | Add a note to the history of a batch payment | `offline_access`, `accounting.payments` | `batch_payment_id` (req) (x-enum-from: list_batch_payments), `details` (req), `idempotency_key`, `tenant_id` | y |
| `xero.list_contact_history` | List the change history and notes on a contact | `offline_access`, `accounting.contacts.read` | `contact_id` (req) (x-enum-from: list_contacts), `tenant_id` | n |
| `xero.add_contact_note` | Add a note to the history of a contact | `offline_access`, `accounting.contacts` | `contact_id` (req) (x-enum-from: list_contacts), `details` (req), `idempotency_key`, `tenant_id` | y |
| `xero.list_credit_note_history` | List the change history and notes on a credit note | `offline_access`, `accounting.invoices.read` | `credit_note_id` (req) (x-enum-from: list_credit_notes), `tenant_id` | n |
| `xero.add_credit_note_note` | Add a note to the history of a credit note | `offline_access`, `accounting.invoices` | `credit_note_id` (req) (x-enum-from: list_credit_notes), `details` (req), `idempotency_key`, `tenant_id` | y |
| `xero.list_invoice_history` | List the change history and notes on an invoice | `offline_access`, `accounting.invoices.read` | `invoice_id` (req) (x-enum-from: list_invoices), `tenant_id` | n |
| `xero.add_invoice_note` | Add a note to the history of an invoice | `offline_access`, `accounting.invoices` | `invoice_id` (req) (x-enum-from: list_invoices), `details` (req), `idempotency_key`, `tenant_id` | y |
| `xero.list_item_history` | List the change history and notes on an item | `offline_access`, `accounting.settings.read` | `item_id` (req) (x-enum-from: list_items), `tenant_id` | n |
| `xero.add_item_note` | Add a note to the history of an item | `offline_access`, `accounting.settings` | `item_id` (req) (x-enum-from: list_items), `details` (req), `idempotency_key`, `tenant_id` | y |
| `xero.list_manual_journal_history` | List the change history and notes on a manual journal | `offline_access`, `accounting.manualjournals.read` | `manual_journal_id` (req) (x-enum-from: list_manual_journals), `tenant_id` | n |
| `xero.add_manual_journal_note` | Add a note to the history of a manual journal | `offline_access`, `accounting.manualjournals` | `manual_journal_id` (req) (x-enum-from: list_manual_journals), `details` (req), `idempotency_key`, `tenant_id` | y |
| `xero.list_overpayment_history` | List the change history and notes on an overpayment | `offline_access`, `accounting.payments.read` | `overpayment_id` (req) (x-enum-from: list_overpayments), `tenant_id` | n |
| `xero.add_overpayment_note` | Add a note to the history of an overpayment | `offline_access`, `accounting.payments` | `overpayment_id` (req) (x-enum-from: list_overpayments), `details` (req), `idempotency_key`, `tenant_id` | y |
| `xero.list_payment_history` | List the change history and notes on a payment | `offline_access`, `accounting.payments.read` | `payment_id` (req) (x-enum-from: list_payments), `tenant_id` | n |
| `xero.add_payment_note` | Add a note to the history of a payment | `offline_access`, `accounting.payments` | `payment_id` (req) (x-enum-from: list_payments), `details` (req), `idempotency_key`, `tenant_id` | y |
| `xero.list_prepayment_history` | List the change history and notes on a prepayment | `offline_access`, `accounting.payments.read` | `prepayment_id` (req) (x-enum-from: list_prepayments), `tenant_id` | n |
| `xero.add_prepayment_note` | Add a note to the history of a prepayment | `offline_access`, `accounting.payments` | `prepayment_id` (req) (x-enum-from: list_prepayments), `details` (req), `idempotency_key`, `tenant_id` | y |
| `xero.list_purchase_order_history` | List the change history and notes on a purchase order | `offline_access`, `accounting.invoices.read` | `purchase_order_id` (req) (x-enum-from: list_purchase_orders), `tenant_id` | n |
| `xero.add_purchase_order_note` | Add a note to the history of a purchase order | `offline_access`, `accounting.invoices` | `purchase_order_id` (req) (x-enum-from: list_purchase_orders), `details` (req), `idempotency_key`, `tenant_id` | y |
| `xero.list_quote_history` | List the change history and notes on a quote | `offline_access`, `accounting.invoices.read` | `quote_id` (req) (x-enum-from: list_quotes), `tenant_id` | n |
| `xero.add_quote_note` | Add a note to the history of a quote | `offline_access`, `accounting.invoices` | `quote_id` (req) (x-enum-from: list_quotes), `details` (req), `idempotency_key`, `tenant_id` | y |
| `xero.list_repeating_invoice_history` | List the change history and notes on a repeating invoice | `offline_access`, `accounting.invoices.read` | `repeating_invoice_id` (req) (x-enum-from: list_repeating_invoices), `tenant_id` | n |
| `xero.add_repeating_invoice_note` | Add a note to the history of a repeating invoice | `offline_access`, `accounting.invoices` | `repeating_invoice_id` (req) (x-enum-from: list_repeating_invoices), `details` (req), `idempotency_key`, `tenant_id` | y |
| `xero.update_setup` | Set the conversion date, opening balances and starting accounts | `offline_access`, `accounting.settings` | `conversion_month`, `conversion_year`, `conversion_balances`, `accounts`, `idempotency_key`, `tenant_id` | y |
| `xero.list_assets` | List fixed assets | `offline_access`, `assets.read` | `status` (req) (DRAFT/REGISTERED/DISPOSED), `page`, `page_size`, `order_by`, `sort_direction` (asc/desc), `filter_by`, `tenant_id` | n |
| `xero.get_asset` | Fetch a fixed asset by ID | `offline_access`, `assets.read` | `asset_id` (req) (x-enum-from: list_assets), `tenant_id` | n |
| `xero.create_asset` | Create a draft or registered fixed asset | `offline_access`, `assets` | `asset_name` (req), `asset_number`, `asset_type_id` (x-enum-from: list_asset_types), `asset_status` (Draft/Registered), `purchase_date`, `purchase_price`, `serial_number`, `warranty_expiry_date`, `depreciation_method`, `averaging_method` (FullMonth/ActualDays), `depreciation_rate`, `effective_life_years`, `depreciation_calculation_method` (Rate/Life/None), `depreciation_start_date`, `cost_limit`, `residual_value`, `idempotency_key`, `tenant_id` | y |
| `xero.list_asset_types` | List fixed asset types | `offline_access`, `assets.read` | `tenant_id` | n |
| `xero.create_asset_type` | Create a fixed asset type with default depreciation | `offline_access`, `assets` | `asset_type_name` (req), `fixed_asset_account_id` (x-enum-from: list_accounts), `depreciation_expense_account_id` (x-enum-from: list_accounts), `accumulated_depreciation_account_id` (x-enum-from: list_accounts), `depreciation_method` (req), `averaging_method` (req) (FullMonth/ActualDays), `depreciation_rate`, `effective_life_years`, `depreciation_calculation_method` (Rate/Life/None), `idempotency_key`, `tenant_id` | y |
| `xero.get_asset_settings` | Fetch fixed asset settings such as numbering and start date | `offline_access`, `assets.read` | `tenant_id` | n |
| `xero.list_projects` | List projects | `offline_access`, `projects.read` | `project_ids`, `contact_id` (x-enum-from: list_contacts), `states` (INPROGRESS/CLOSED), `page`, `page_size`, `tenant_id` | n |
| `xero.get_project` | Fetch a project with its totals | `offline_access`, `projects.read` | `project_id` (req) (x-enum-from: list_projects), `tenant_id` | n |
| `xero.create_project` | Create a project | `offline_access`, `projects` | `name` (req), `contact_id` (x-enum-from: list_contacts), `estimate_amount`, `deadline_utc`, `idempotency_key`, `tenant_id` | y |
| `xero.update_project` | Replace a project's name, contact, estimate and deadline | `offline_access`, `projects` | `project_id` (req) (x-enum-from: list_projects), `name` (req), `contact_id` (x-enum-from: list_contacts), `estimate_amount`, `deadline_utc`, `idempotency_key`, `tenant_id` | y |
| `xero.update_project_status` | Close or reopen a project | `offline_access`, `projects` | `project_id` (req) (x-enum-from: list_projects), `status` (req) (INPROGRESS/CLOSED), `idempotency_key`, `tenant_id` | y |
| `xero.list_project_users` | List users who can be assigned project time | `offline_access`, `projects.read` | `page`, `page_size`, `tenant_id` | n |
| `xero.list_project_tasks` | List the tasks on a project | `offline_access`, `projects.read` | `project_id` (req) (x-enum-from: list_projects), `task_ids`, `charge_type` (TIME/FIXED/NON_CHARGEABLE), `page`, `page_size`, `tenant_id` | n |
| `xero.get_project_task` | Fetch a project task by ID | `offline_access`, `projects.read` | `project_id` (req) (x-enum-from: list_projects), `task_id` (req) (x-enum-from: list_project_tasks), `tenant_id` | n |
| `xero.create_project_task` | Add a task to a project | `offline_access`, `projects` | `project_id` (req) (x-enum-from: list_projects), `name` (req), `rate_value` (req), `rate_currency` (req), `charge_type` (req) (TIME/FIXED/NON_CHARGEABLE), `estimate_minutes`, `idempotency_key`, `tenant_id` | y |
| `xero.update_project_task` | Replace a project task's name, rate and estimate | `offline_access`, `projects` | `project_id` (req) (x-enum-from: list_projects), `task_id` (req) (x-enum-from: list_project_tasks), `name` (req), `rate_value` (req), `rate_currency` (req), `charge_type` (req) (TIME/FIXED/NON_CHARGEABLE), `estimate_minutes`, `idempotency_key`, `tenant_id` | y |
| `xero.delete_project_task` | Delete a project task with no time logged | `offline_access`, `projects` | `project_id` (req) (x-enum-from: list_projects), `task_id` (req) (x-enum-from: list_project_tasks), `tenant_id` | y |
| `xero.list_time_entries` | List time logged on a project | `offline_access`, `projects.read` | `project_id` (req) (x-enum-from: list_projects), `user_id` (x-enum-from: list_project_users), `task_id` (x-enum-from: list_project_tasks), `invoice_id` (x-enum-from: list_invoices), `contact_id` (x-enum-from: list_contacts), `states` (ACTIVE/LOCKED/INVOICED), `is_chargeable`, `date_after_utc`, `date_before_utc`, `page`, `page_size`, `tenant_id` | n |
| `xero.get_time_entry` | Fetch a time entry by ID | `offline_access`, `projects.read` | `project_id` (req) (x-enum-from: list_projects), `time_entry_id` (req) (x-enum-from: list_time_entries), `tenant_id` | n |
| `xero.create_time_entry` | Log time against a project task | `offline_access`, `projects` | `project_id` (req) (x-enum-from: list_projects), `user_id` (req) (x-enum-from: list_project_users), `task_id` (req) (x-enum-from: list_project_tasks), `date_utc` (req), `duration` (req), `description`, `idempotency_key`, `tenant_id` | y |
| `xero.update_time_entry` | Replace a time entry that is not yet invoiced | `offline_access`, `projects` | `project_id` (req) (x-enum-from: list_projects), `time_entry_id` (req) (x-enum-from: list_time_entries), `user_id` (req) (x-enum-from: list_project_users), `task_id` (req) (x-enum-from: list_project_tasks), `date_utc` (req), `duration` (req), `description`, `idempotency_key`, `tenant_id` | y |
| `xero.delete_time_entry` | Delete a time entry that is not yet invoiced | `offline_access`, `projects` | `project_id` (req) (x-enum-from: list_projects), `time_entry_id` (req) (x-enum-from: list_time_entries), `tenant_id` | y |
| `xero.list_files` | List files in the Xero file library (details, not content) | `offline_access`, `files.read` | `page`, `page_size`, `sort` (Name/Size/CreatedDateUTC), `direction` (ASC/DESC), `tenant_id` | n |
| `xero.get_file` | Fetch a file's details by ID | `offline_access`, `files.read` | `file_id` (req) (x-enum-from: list_files), `tenant_id` | n |
| `xero.update_file` | Rename a file or move it to another folder | `offline_access`, `files` | `file_id` (req) (x-enum-from: list_files), `name`, `folder_id` (x-enum-from: list_folders), `idempotency_key`, `tenant_id` | y |
| `xero.delete_file` | Delete a file from the library | `offline_access`, `files` | `file_id` (req) (x-enum-from: list_files), `tenant_id` | y |
| `xero.list_file_associations` | List the records a file is linked to | `offline_access`, `files.read` | `file_id` (req) (x-enum-from: list_files), `tenant_id` | n |
| `xero.create_file_association` | Link a file to a Xero record | `offline_access`, `files` | `file_id` (req) (x-enum-from: list_files), `object_id` (req), `object_group` (req), `object_type`, `send_with_object`, `idempotency_key`, `tenant_id` | y |
| `xero.delete_file_association` | Unlink a file from a Xero record | `offline_access`, `files` | `file_id` (req) (x-enum-from: list_files), `object_id` (req), `tenant_id` | y |
| `xero.list_object_associations` | List the files linked to a Xero record | `offline_access`, `files.read` | `object_id` (req), `page`, `page_size`, `sort` (Name/Size/CreatedDateUtc/AssociationDateUtc), `direction` (ASC/DESC), `tenant_id` | n |
| `xero.count_associations` | Count the files linked to each of several Xero records | `offline_access`, `files.read` | `object_ids` (req), `tenant_id` | n |
| `xero.list_folders` | List file library folders | `offline_access`, `files.read` | `sort` (Name/Size/CreatedDateUTC), `tenant_id` | n |
| `xero.get_folder` | Fetch a folder by ID | `offline_access`, `files.read` | `folder_id` (req) (x-enum-from: list_folders), `tenant_id` | n |
| `xero.create_folder` | Create a folder in the file library | `offline_access`, `files` | `name` (req), `idempotency_key`, `tenant_id` | y |
| `xero.update_folder` | Rename a folder | `offline_access`, `files` | `folder_id` (req) (x-enum-from: list_folders), `name` (req), `idempotency_key`, `tenant_id` | y |
| `xero.delete_folder` | Delete a folder. The inbox cannot be deleted | `offline_access`, `files` | `folder_id` (req) (x-enum-from: list_folders), `tenant_id` | y |
| `xero.get_inbox` | Fetch the file inbox folder and its email-in address | `offline_access`, `files.read` | `tenant_id` | n |
| `xero.list_payroll_au_employees` | List AU payroll employees | `offline_access`, `payroll.employees.read` | `page`, `where`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.get_payroll_au_employee` | Fetch an AU payroll employee with tax, bank and pay template details | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_au_employees), `tenant_id` | n |
| `xero.create_payroll_au_employee` | Add an employee to AU payroll | `offline_access`, `payroll.employees` | `first_name` (req), `last_name` (req), `date_of_birth` (req), `title`, `middle_names`, `email`, `gender` (N/M/F/I), `phone`, `mobile`, `start_date`, `job_title`, `classification`, `ordinary_earnings_rate_id`, `payroll_calendar_id` (x-enum-from: list_payroll_au_payroll_calendars), `employee_group_name`, `is_authorised_to_approve_leave`, `is_authorised_to_approve_timesheets`, `termination_date`, `termination_reason` (V/I/D/R/F/C/T), `income_type` (SALARYANDWAGES/WORKINGHOLIDAYMAKER/NONEMPLOYEE/CLOSELYHELDPAYEES/LABOURHIRE), `employment_type` (EMPLOYEE/CONTRACTOR), `country_of_residence`, `status` (ACTIVE/TERMINATED), `address_line1`, `address_line2`, `city`, `region` (ACT/NSW/NT/QLD/SA/TAS/VIC/WA), `postal_code`, `country`, `tax_declaration`, `bank_accounts`, `super_memberships`, `pay_template`, `opening_balances`, `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_au_employee` | Update an AU payroll employee | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_au_employees), `first_name`, `last_name`, `date_of_birth`, `title`, `middle_names`, `email`, `gender` (N/M/F/I), `phone`, `mobile`, `start_date`, `job_title`, `classification`, `ordinary_earnings_rate_id`, `payroll_calendar_id` (x-enum-from: list_payroll_au_payroll_calendars), `employee_group_name`, `is_authorised_to_approve_leave`, `is_authorised_to_approve_timesheets`, `termination_date`, `termination_reason` (V/I/D/R/F/C/T), `income_type` (SALARYANDWAGES/WORKINGHOLIDAYMAKER/NONEMPLOYEE/CLOSELYHELDPAYEES/LABOURHIRE), `employment_type` (EMPLOYEE/CONTRACTOR), `country_of_residence`, `status` (ACTIVE/TERMINATED), `address_line1`, `address_line2`, `city`, `region` (ACT/NSW/NT/QLD/SA/TAS/VIC/WA), `postal_code`, `country`, `tax_declaration`, `bank_accounts`, `super_memberships`, `pay_template`, `opening_balances`, `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_au_leave_applications` | List AU leave applications | `offline_access`, `payroll.employees.read` | `page`, `where`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.list_payroll_au_leave_applications_with_periods` | List AU leave applications with every pay period, including processed ones | `offline_access`, `payroll.employees.read` | `page`, `where`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.get_payroll_au_leave_application` | Fetch an AU leave application by ID | `offline_access`, `payroll.employees.read` | `leave_application_id` (req) (x-enum-from: list_payroll_au_leave_applications), `tenant_id` | n |
| `xero.create_payroll_au_leave_application` | Create an AU leave application | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_au_employees), `leave_type_id` (req), `title` (req), `start_date` (req), `end_date` (req), `description`, `pay_out_type` (DEFAULT/CASHED_OUT), `leave_periods`, `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_au_leave_application` | Update an AU leave application | `offline_access`, `payroll.employees` | `leave_application_id` (req) (x-enum-from: list_payroll_au_leave_applications), `employee_id` (x-enum-from: list_payroll_au_employees), `leave_type_id`, `title`, `start_date`, `end_date`, `description`, `pay_out_type` (DEFAULT/CASHED_OUT), `leave_periods`, `idempotency_key`, `tenant_id` | y |
| `xero.approve_payroll_au_leave_application` | Approve a requested AU leave application | `offline_access`, `payroll.employees` | `leave_application_id` (req) (x-enum-from: list_payroll_au_leave_applications), `tenant_id` | y |
| `xero.reject_payroll_au_leave_application` | Reject a requested AU leave application | `offline_access`, `payroll.employees` | `leave_application_id` (req) (x-enum-from: list_payroll_au_leave_applications), `tenant_id` | y |
| `xero.list_payroll_au_pay_items` | List AU earnings rates, deduction, leave and reimbursement types | `offline_access`, `payroll.settings.read` | `where`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.update_payroll_au_pay_items` | Add or change AU earnings rates, deduction, leave and reimbursement types | `offline_access`, `payroll.settings` | `earnings_rates`, `deduction_types`, `leave_types`, `reimbursement_types`, `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_au_payroll_calendars` | List AU pay calendars | `offline_access`, `payroll.settings.read` | `page`, `where`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.get_payroll_au_payroll_calendar` | Fetch an AU pay calendar by ID | `offline_access`, `payroll.settings.read` | `payroll_calendar_id` (req) (x-enum-from: list_payroll_au_payroll_calendars), `tenant_id` | n |
| `xero.create_payroll_au_payroll_calendar` | Create an AU pay calendar | `offline_access`, `payroll.settings` | `name` (req), `calendar_type` (req) (WEEKLY/FORTNIGHTLY/FOURWEEKLY/MONTHLY/TWICEMONTHLY/QUARTERLY), `start_date` (req), `payment_date` (req), `reference_date`, `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_au_pay_runs` | List AU pay runs | `offline_access`, `payroll.payruns.read` | `page`, `where`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.get_payroll_au_pay_run` | Fetch an AU pay run with its payslip summaries | `offline_access`, `payroll.payruns.read` | `pay_run_id` (req) (x-enum-from: list_payroll_au_pay_runs), `tenant_id` | n |
| `xero.create_payroll_au_pay_run` | Start a draft AU pay run for the next period of a pay calendar | `offline_access`, `payroll.payruns` | `payroll_calendar_id` (req) (x-enum-from: list_payroll_au_payroll_calendars), `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_au_pay_run` | Post an AU pay run or change its payslip message. Posting cannot be undone | `offline_access`, `payroll.payruns` | `pay_run_id` (req) (x-enum-from: list_payroll_au_pay_runs), `pay_run_status` (POSTED), `payslip_message`, `idempotency_key` (req), `tenant_id` | y |
| `xero.get_payroll_au_payslip` | Fetch an AU payslip with all its lines | `offline_access`, `payroll.payslip.read` | `payslip_id` (req), `tenant_id` | n |
| `xero.update_payroll_au_payslip` | Replace lines on an AU payslip in a draft pay run | `offline_access`, `payroll.payslip` | `payslip_id` (req), `earnings_lines`, `leave_earnings_lines`, `timesheet_earnings_lines`, `deduction_lines`, `leave_accrual_lines`, `reimbursement_lines`, `superannuation_lines`, `tax_lines`, `idempotency_key`, `tenant_id` | y |
| `xero.get_payroll_au_settings` | Fetch AU payroll settings: accounts, tracking and employee groups | `offline_access`, `payroll.settings.read` | `tenant_id` | n |
| `xero.list_payroll_au_superfunds` | List AU super funds | `offline_access`, `payroll.settings.read` | `page`, `where`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.get_payroll_au_superfund` | Fetch an AU super fund by ID | `offline_access`, `payroll.settings.read` | `superfund_id` (req) (x-enum-from: list_payroll_au_superfunds), `tenant_id` | n |
| `xero.create_payroll_au_superfund` | Add a regulated fund or SMSF to AU payroll | `offline_access`, `payroll.settings` | `type` (req) (REGULATED/SMSF), `name`, `abn`, `bsb`, `account_number`, `account_name`, `electronic_service_address`, `employer_number`, `spin`, `usi`, `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_au_superfund` | Update an AU super fund | `offline_access`, `payroll.settings` | `superfund_id` (req) (x-enum-from: list_payroll_au_superfunds), `type` (REGULATED/SMSF), `name`, `abn`, `bsb`, `account_number`, `account_name`, `electronic_service_address`, `employer_number`, `spin`, `usi`, `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_au_superfund_products` | Look up regulated super fund products by ABN or USI | `offline_access`, `payroll.settings.read` | `abn`, `usi`, `tenant_id` | n |
| `xero.list_payroll_au_timesheets` | List AU timesheets | `offline_access`, `payroll.timesheets.read` | `page`, `where`, `order`, `if_modified_since`, `tenant_id` | n |
| `xero.get_payroll_au_timesheet` | Fetch an AU timesheet by ID | `offline_access`, `payroll.timesheets.read` | `timesheet_id` (req) (x-enum-from: list_payroll_au_timesheets), `tenant_id` | n |
| `xero.create_payroll_au_timesheet` | Create an AU timesheet for one employee and pay period | `offline_access`, `payroll.timesheets` | `employee_id` (req) (x-enum-from: list_payroll_au_employees), `start_date` (req), `end_date` (req), `status` (DRAFT/APPROVED), `timesheet_lines`, `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_au_timesheet` | Update or approve an AU timesheet | `offline_access`, `payroll.timesheets` | `timesheet_id` (req) (x-enum-from: list_payroll_au_timesheets), `employee_id` (x-enum-from: list_payroll_au_employees), `start_date`, `end_date`, `status` (DRAFT/APPROVED), `timesheet_lines`, `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_uk_employees` | List UK payroll employees | `offline_access`, `payroll.employees.read` | `page`, `filter`, `tenant_id` | n |
| `xero.get_payroll_uk_employee` | Fetch a UK payroll employee | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `tenant_id` | n |
| `xero.create_payroll_uk_employee` | Add an employee to UK payroll | `offline_access`, `payroll.employees` | `title` (req), `first_name` (req), `last_name` (req), `date_of_birth` (req), `gender` (req) (M/F), `email`, `phone_number`, `start_date`, `end_date`, `payroll_calendar_id` (x-enum-from: list_payroll_uk_pay_run_calendars), `address_line1` (req), `address_line2`, `city` (req), `post_code` (req), `country_name`, `national_insurance_number`, `is_off_payroll_worker`, `ni_categories`, `contracts`, `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_uk_employee` | Replace a UK payroll employee's details. Send every required field | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `title` (req), `first_name` (req), `last_name` (req), `date_of_birth` (req), `gender` (req) (M/F), `email`, `phone_number`, `start_date`, `end_date`, `payroll_calendar_id` (x-enum-from: list_payroll_uk_pay_run_calendars), `address_line1` (req), `address_line2`, `city` (req), `post_code` (req), `country_name`, `national_insurance_number`, `is_off_payroll_worker`, `ni_categories`, `contracts`, `idempotency_key`, `tenant_id` | y |
| `xero.create_payroll_uk_employment` | Start employment for a UK payroll employee | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `payroll_calendar_id` (req) (x-enum-from: list_payroll_uk_pay_run_calendars), `start_date` (req), `employee_number` (req), `ni_categories` (req), `contracts`, `idempotency_key`, `tenant_id` | y |
| `xero.get_payroll_uk_employee_tax` | Fetch a UK employee's tax details | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `tenant_id` | n |
| `xero.list_payroll_uk_employee_leave` | List a UK employee's leave | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `tenant_id` | n |
| `xero.create_payroll_uk_employee_leave` | Record leave for a UK employee | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `leave_type_id` (req) (x-enum-from: list_payroll_uk_leave_types), `description` (req), `start_date` (req), `end_date` (req), `periods`, `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_uk_employee_leave` | Replace a UK employee's leave record | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `leave_id` (req) (x-enum-from: list_payroll_uk_employee_leave), `leave_type_id` (req) (x-enum-from: list_payroll_uk_leave_types), `description` (req), `start_date` (req), `end_date` (req), `periods`, `idempotency_key`, `tenant_id` | y |
| `xero.delete_payroll_uk_employee_leave` | Delete a UK employee's leave record | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `leave_id` (req) (x-enum-from: list_payroll_uk_employee_leave), `tenant_id` | y |
| `xero.list_payroll_uk_leave_balances` | List a UK employee's leave balances | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `tenant_id` | n |
| `xero.list_payroll_uk_leave_periods` | List a UK employee's pay periods for booking leave | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `start_date` (req), `end_date` (req), `tenant_id` | n |
| `xero.list_payroll_uk_employee_leave_types` | List the leave types set up for a UK employee | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `tenant_id` | n |
| `xero.create_payroll_uk_employee_leave_type` | Set up a leave type for a UK employee | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `leave_type_id` (req) (x-enum-from: list_payroll_uk_leave_types), `schedule_of_accrual` (req) (BeginningOfCalendarYear/OnAnniversaryDate/EachPayPeriod/OnHourWorked), `maximum_to_accrue`, `opening_balance`, `rate_accrued_hourly`, `schedule_of_accrual_date`, `hours_accrued_annually`, `idempotency_key`, `tenant_id` | y |
| `xero.get_payroll_uk_payment_method` | Fetch how a UK employee is paid | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `tenant_id` | n |
| `xero.create_payroll_uk_payment_method` | Set how a UK employee is paid and to which bank accounts | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `payment_method` (req) (Cheque/Electronically/Manual), `bank_accounts`, `idempotency_key`, `tenant_id` | y |
| `xero.get_payroll_uk_pay_template` | Fetch a UK employee's pay template | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `tenant_id` | n |
| `xero.create_payroll_uk_earnings_template` | Add an earnings line to a UK employee's pay template | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `earnings_rate_id` (req) (x-enum-from: list_payroll_uk_earnings_rates), `rate_per_unit`, `number_of_units`, `fixed_amount`, `name`, `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_uk_earnings_template` | Change an earnings line on a UK employee's pay template | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `pay_template_earning_id` (req), `earnings_rate_id` (req) (x-enum-from: list_payroll_uk_earnings_rates), `rate_per_unit`, `number_of_units`, `fixed_amount`, `name`, `idempotency_key`, `tenant_id` | y |
| `xero.delete_payroll_uk_earnings_template` | Remove an earnings line from a UK employee's pay template | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `pay_template_earning_id` (req), `tenant_id` | y |
| `xero.create_payroll_uk_earnings_templates` | Add several earnings lines to a UK employee's pay template | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `earnings_templates` (req), `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_uk_timesheets` | List UK payroll timesheets | `offline_access`, `payroll.timesheets.read` | `page`, `filter`, `status` (Draft/Approved/Completed), `start_date`, `end_date`, `sort`, `tenant_id` | n |
| `xero.get_payroll_uk_timesheet` | Fetch a UK payroll timesheet | `offline_access`, `payroll.timesheets.read` | `timesheet_id` (req) (x-enum-from: list_payroll_uk_timesheets), `tenant_id` | n |
| `xero.create_payroll_uk_timesheet` | Create a draft UK payroll timesheet | `offline_access`, `payroll.timesheets` | `payroll_calendar_id` (req) (x-enum-from: list_payroll_uk_pay_run_calendars), `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `start_date` (req), `end_date` (req), `timesheet_lines`, `idempotency_key`, `tenant_id` | y |
| `xero.delete_payroll_uk_timesheet` | Delete a UK payroll timesheet | `offline_access`, `payroll.timesheets` | `timesheet_id` (req) (x-enum-from: list_payroll_uk_timesheets), `tenant_id` | y |
| `xero.approve_payroll_uk_timesheet` | Approve a UK payroll timesheet | `offline_access`, `payroll.timesheets` | `timesheet_id` (req) (x-enum-from: list_payroll_uk_timesheets), `idempotency_key`, `tenant_id` | y |
| `xero.revert_payroll_uk_timesheet` | Move an approved UK payroll timesheet back to draft | `offline_access`, `payroll.timesheets` | `timesheet_id` (req) (x-enum-from: list_payroll_uk_timesheets), `idempotency_key`, `tenant_id` | y |
| `xero.create_payroll_uk_timesheet_line` | Add a line to a UK payroll timesheet | `offline_access`, `payroll.timesheets` | `timesheet_id` (req) (x-enum-from: list_payroll_uk_timesheets), `date` (req), `earnings_rate_id` (req) (x-enum-from: list_payroll_uk_earnings_rates), `tracking_item_id`, `number_of_units` (req), `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_uk_timesheet_line` | Change a line on a UK payroll timesheet | `offline_access`, `payroll.timesheets` | `timesheet_id` (req) (x-enum-from: list_payroll_uk_timesheets), `timesheet_line_id` (req), `date` (req), `earnings_rate_id` (req) (x-enum-from: list_payroll_uk_earnings_rates), `tracking_item_id`, `number_of_units` (req), `idempotency_key`, `tenant_id` | y |
| `xero.delete_payroll_uk_timesheet_line` | Delete a line from a UK payroll timesheet | `offline_access`, `payroll.timesheets` | `timesheet_id` (req) (x-enum-from: list_payroll_uk_timesheets), `timesheet_line_id` (req), `tenant_id` | y |
| `xero.list_payroll_uk_salary_and_wages` | List a UK employee's salary and wage records | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `page`, `tenant_id` | n |
| `xero.get_payroll_uk_salary_and_wage` | Fetch a UK employee's salary and wage record | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `salary_and_wages_id` (req) (x-enum-from: list_payroll_uk_salary_and_wages), `tenant_id` | n |
| `xero.create_payroll_uk_salary_and_wage` | Add a salary or hourly wage record for a UK employee | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `earnings_rate_id` (req) (x-enum-from: list_payroll_uk_earnings_rates), `number_of_units_per_week` (req), `rate_per_unit`, `number_of_units_per_day`, `effective_from` (req), `annual_salary` (req), `status` (req) (Active/Pending/History), `payment_type` (req) (Salary/Hourly), `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_uk_salary_and_wage` | Replace a UK employee's salary and wage record | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `salary_and_wages_id` (req) (x-enum-from: list_payroll_uk_salary_and_wages), `earnings_rate_id` (req) (x-enum-from: list_payroll_uk_earnings_rates), `number_of_units_per_week` (req), `rate_per_unit`, `number_of_units_per_day`, `effective_from` (req), `annual_salary` (req), `status` (req) (Active/Pending/History), `payment_type` (req) (Salary/Hourly), `idempotency_key`, `tenant_id` | y |
| `xero.delete_payroll_uk_salary_and_wage` | Delete a UK employee's salary and wage record | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `salary_and_wages_id` (req) (x-enum-from: list_payroll_uk_salary_and_wages), `tenant_id` | y |
| `xero.list_payroll_uk_pay_runs` | List UK pay runs | `offline_access`, `payroll.payruns.read` | `page`, `status` (Draft/Posted), `tenant_id` | n |
| `xero.get_payroll_uk_pay_run` | Fetch a UK pay run | `offline_access`, `payroll.payruns.read` | `pay_run_id` (req) (x-enum-from: list_payroll_uk_pay_runs), `tenant_id` | n |
| `xero.list_payroll_uk_payslips` | List the payslips in a UK pay run | `offline_access`, `payroll.payslip.read` | `pay_run_id` (req) (x-enum-from: list_payroll_uk_pay_runs), `page`, `tenant_id` | n |
| `xero.get_payroll_uk_payslip` | Fetch a UK payslip with all its lines | `offline_access`, `payroll.payslip.read` | `payslip_id` (req) (x-enum-from: list_payroll_uk_payslips), `tenant_id` | n |
| `xero.get_payroll_uk_settings` | Fetch UK payroll account settings | `offline_access`, `payroll.settings.read` | `tenant_id` | n |
| `xero.get_payroll_uk_tracking_categories` | Fetch the tracking categories UK payroll uses | `offline_access`, `payroll.settings.read` | `tenant_id` | n |
| `xero.list_payroll_uk_deductions` | List UK payroll deductions | `offline_access`, `payroll.settings.read` | `page`, `tenant_id` | n |
| `xero.get_payroll_uk_deduction` | Fetch a UK payroll deduction by ID | `offline_access`, `payroll.settings.read` | `deduction_id` (req) (x-enum-from: list_payroll_uk_deductions), `tenant_id` | n |
| `xero.create_payroll_uk_deduction` | Create a UK payroll deduction | `offline_access`, `payroll.settings` | `deduction_name` (req), `deduction_category`, `liability_account_id` (req) (x-enum-from: list_accounts), `standard_amount`, `current_record`, `calculation_type` (FixedAmount/PercentageOfGross), `percentage`, `reduces_super_liability`, `reduces_tax_liability`, `subject_to_nic`, `subject_to_tax`, `is_reduced_by_basic_rate`, `apply_to_pension_calculations`, `is_calculating_on_qualifying_earnings`, `is_pension`, `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_uk_earnings_rates` | List UK payroll earnings rates | `offline_access`, `payroll.settings.read` | `page`, `tenant_id` | n |
| `xero.get_payroll_uk_earnings_rate` | Fetch a UK payroll earnings rate by ID | `offline_access`, `payroll.settings.read` | `earnings_rate_id` (req) (x-enum-from: list_payroll_uk_earnings_rates), `tenant_id` | n |
| `xero.create_payroll_uk_earnings_rate` | Create a UK payroll earnings rate | `offline_access`, `payroll.settings` | `name` (req), `earnings_type` (req), `rate_type` (req) (RatePerUnit/MultipleOfOrdinaryEarningsRate/FixedAmount), `type_of_units` (req), `expense_account_id` (req) (x-enum-from: list_accounts), `rate_per_unit`, `multiple_of_ordinary_earnings_rate`, `fixed_amount`, `current_record`, `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_uk_leave_types` | List UK payroll leave types | `offline_access`, `payroll.settings.read` | `page`, `active_only`, `tenant_id` | n |
| `xero.get_payroll_uk_leave_type` | Fetch a UK payroll leave type by ID | `offline_access`, `payroll.settings.read` | `leave_type_id` (req) (x-enum-from: list_payroll_uk_leave_types), `tenant_id` | n |
| `xero.create_payroll_uk_leave_type` | Create a UK payroll leave type | `offline_access`, `payroll.settings` | `name` (req), `is_paid_leave` (req), `show_on_payslip` (req), `is_active`, `is_statutory_leave`, `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_uk_reimbursements` | List UK payroll reimbursements | `offline_access`, `payroll.settings.read` | `page`, `tenant_id` | n |
| `xero.get_payroll_uk_reimbursement` | Fetch a UK payroll reimbursement by ID | `offline_access`, `payroll.settings.read` | `reimbursement_id` (req) (x-enum-from: list_payroll_uk_reimbursements), `tenant_id` | n |
| `xero.create_payroll_uk_reimbursement` | Create a UK payroll reimbursement | `offline_access`, `payroll.settings` | `name` (req), `account_id` (req) (x-enum-from: list_accounts), `current_record`, `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_uk_pay_run_calendars` | List UK payroll pay calendars | `offline_access`, `payroll.settings.read` | `page`, `tenant_id` | n |
| `xero.get_payroll_uk_pay_run_calendar` | Fetch a UK payroll pay calendar by ID | `offline_access`, `payroll.settings.read` | `pay_run_calendar_id` (req) (x-enum-from: list_payroll_uk_pay_run_calendars), `tenant_id` | n |
| `xero.create_payroll_uk_pay_run_calendar` | Create a UK payroll pay calendar | `offline_access`, `payroll.settings` | `name` (req), `calendar_type` (req) (Weekly/Fortnightly/FourWeekly/Monthly/Annual/Quarterly), `period_start_date` (req), `payment_date` (req), `idempotency_key`, `tenant_id` | y |
| `xero.get_payroll_uk_opening_balances` | Fetch a UK employee's statutory pay opening balances | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `tenant_id` | n |
| `xero.create_payroll_uk_opening_balances` | Set a UK employee's statutory pay opening balances | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `statutory_adoption_pay`, `statutory_maternity_pay`, `statutory_paternity_pay`, `statutory_shared_parental_pay`, `statutory_sick_pay`, `prior_employee_number`, `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_uk_opening_balances` | Change a UK employee's statutory pay opening balances | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `statutory_adoption_pay`, `statutory_maternity_pay`, `statutory_paternity_pay`, `statutory_shared_parental_pay`, `statutory_sick_pay`, `prior_employee_number`, `idempotency_key`, `tenant_id` | y |
| `xero.get_payroll_uk_employee_leave` | Fetch one leave record for a UK employee | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `leave_id` (req) (x-enum-from: list_payroll_uk_employee_leave), `tenant_id` | n |
| `xero.get_payroll_uk_statutory_leave_balance` | Fetch a UK employee's statutory leave balance | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `leave_type` (Sick/Adoption/Maternity/Paternity/Sharedparental), `as_of_date`, `tenant_id` | n |
| `xero.list_payroll_uk_statutory_leaves` | List a UK employee's statutory leave, such as sick or maternity leave | `offline_access`, `payroll.settings.read` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `active_only`, `tenant_id` | n |
| `xero.create_payroll_uk_statutory_sick_leave` | Record statutory sick leave for a UK employee | `offline_access`, `payroll.settings` | `employee_id` (req) (x-enum-from: list_payroll_uk_employees), `leave_type_id` (req) (x-enum-from: list_payroll_uk_leave_types), `start_date` (req), `end_date` (req), `work_pattern` (req), `is_pregnancy_related` (req), `sufficient_notice` (req), `idempotency_key`, `tenant_id` | y |
| `xero.get_payroll_uk_statutory_sick_leave` | Fetch a UK statutory sick leave record and entitlement | `offline_access`, `payroll.settings.read` | `statutory_sick_leave_id` (req), `tenant_id` | n |
| `xero.list_payroll_uk_benefits` | List UK payroll benefits such as pensions | `offline_access`, `payroll.settings.read` | `page`, `tenant_id` | n |
| `xero.get_payroll_uk_benefit` | Fetch a UK payroll benefit by ID | `offline_access`, `payroll.settings.read` | `benefit_id` (req) (x-enum-from: list_payroll_uk_benefits), `tenant_id` | n |
| `xero.create_payroll_uk_benefit` | Create a UK payroll benefit such as a pension scheme | `offline_access`, `payroll.settings` | `name` (req), `category` (req) (StakeholderPension/Other), `liability_account_id` (req) (x-enum-from: list_accounts), `expense_account_id` (req) (x-enum-from: list_accounts), `calculation_type` (req) (FixedAmount/PercentageOfGross), `percentage` (req), `standard_amount`, `subject_to_nic`, `subject_to_pension`, `subject_to_tax`, `is_calculating_on_qualifying_earnings`, `show_balance_to_employee`, `current_record`, `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_uk_earnings_orders` | List UK earnings orders such as attachment of earnings | `offline_access`, `payroll.settings.read` | `page`, `tenant_id` | n |
| `xero.get_payroll_uk_earnings_order` | Fetch a UK earnings order by ID | `offline_access`, `payroll.settings.read` | `earnings_order_id` (req) (x-enum-from: list_payroll_uk_earnings_orders), `tenant_id` | n |
| `xero.list_payroll_nz_employees` | List NZ payroll employees | `offline_access`, `payroll.employees.read` | `page`, `filter`, `tenant_id` | n |
| `xero.get_payroll_nz_employee` | Fetch a NZ payroll employee | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `tenant_id` | n |
| `xero.create_payroll_nz_employee` | Add an employee to NZ payroll | `offline_access`, `payroll.employees` | `title`, `first_name` (req), `last_name` (req), `date_of_birth` (req), `gender` (M/F), `email`, `phone_number`, `start_date`, `end_date`, `payroll_calendar_id` (x-enum-from: list_payroll_nz_pay_run_calendars), `address_line1` (req), `address_line2`, `city` (req), `post_code` (req), `country_name`, `address_suburb`, `job_title`, `engagement_type`, `fixed_term_end_date`, `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_nz_employee` | Replace a NZ payroll employee's details. Send every required field | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `title`, `first_name` (req), `last_name` (req), `date_of_birth` (req), `gender` (M/F), `email`, `phone_number`, `start_date`, `end_date`, `payroll_calendar_id` (x-enum-from: list_payroll_nz_pay_run_calendars), `address_line1` (req), `address_line2`, `city` (req), `post_code` (req), `country_name`, `address_suburb`, `job_title`, `engagement_type`, `fixed_term_end_date`, `idempotency_key`, `tenant_id` | y |
| `xero.create_payroll_nz_employment` | Start employment for a NZ payroll employee | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `payroll_calendar_id` (req) (x-enum-from: list_payroll_nz_pay_run_calendars), `start_date` (req), `engagement_type` (req), `fixed_term_end_date`, `idempotency_key`, `tenant_id` | y |
| `xero.get_payroll_nz_employee_tax` | Fetch a NZ employee's tax details | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `tenant_id` | n |
| `xero.list_payroll_nz_employee_leave` | List a NZ employee's leave | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `tenant_id` | n |
| `xero.create_payroll_nz_employee_leave` | Record leave for a NZ employee | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `leave_type_id` (req) (x-enum-from: list_payroll_nz_leave_types), `description` (req), `start_date` (req), `end_date` (req), `periods`, `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_nz_employee_leave` | Replace a NZ employee's leave record | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `leave_id` (req) (x-enum-from: list_payroll_nz_employee_leave), `leave_type_id` (req) (x-enum-from: list_payroll_nz_leave_types), `description` (req), `start_date` (req), `end_date` (req), `periods`, `idempotency_key`, `tenant_id` | y |
| `xero.delete_payroll_nz_employee_leave` | Delete a NZ employee's leave record | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `leave_id` (req) (x-enum-from: list_payroll_nz_employee_leave), `tenant_id` | y |
| `xero.list_payroll_nz_leave_balances` | List a NZ employee's leave balances | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `tenant_id` | n |
| `xero.list_payroll_nz_leave_periods` | List a NZ employee's pay periods for booking leave | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `start_date` (req), `end_date` (req), `tenant_id` | n |
| `xero.list_payroll_nz_employee_leave_types` | List the leave types set up for a NZ employee | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `tenant_id` | n |
| `xero.create_payroll_nz_employee_leave_type` | Set up a leave type for a NZ employee | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `leave_type_id` (req) (x-enum-from: list_payroll_nz_leave_types), `schedule_of_accrual` (req) (AnnuallyAfter6Months/OnAnniversaryDate/PercentageOfGrossEarnings/NoAccruals), `maximum_to_accrue`, `opening_balance`, `rate_accrued_hourly`, `schedule_of_accrual_date`, `units_accrued_annually`, `type_of_units_to_accrue`, `opening_balance_type_of_units`, `percentage_of_gross_earnings`, `include_holiday_pay_every_pay`, `show_annual_leave_in_advance`, `annual_leave_total_amount_paid`, `idempotency_key`, `tenant_id` | y |
| `xero.get_payroll_nz_payment_method` | Fetch how a NZ employee is paid | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `tenant_id` | n |
| `xero.create_payroll_nz_payment_method` | Set how a NZ employee is paid and to which bank accounts | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `payment_method` (req) (Cheque/Electronically/Manual), `bank_accounts`, `idempotency_key`, `tenant_id` | y |
| `xero.get_payroll_nz_pay_template` | Fetch a NZ employee's pay template | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `tenant_id` | n |
| `xero.create_payroll_nz_earnings_template` | Add an earnings line to a NZ employee's pay template | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `earnings_rate_id` (req) (x-enum-from: list_payroll_nz_earnings_rates), `rate_per_unit`, `number_of_units`, `fixed_amount`, `name`, `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_nz_earnings_template` | Change an earnings line on a NZ employee's pay template | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `pay_template_earning_id` (req), `earnings_rate_id` (req) (x-enum-from: list_payroll_nz_earnings_rates), `rate_per_unit`, `number_of_units`, `fixed_amount`, `name`, `idempotency_key`, `tenant_id` | y |
| `xero.delete_payroll_nz_earnings_template` | Remove an earnings line from a NZ employee's pay template | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `pay_template_earning_id` (req), `tenant_id` | y |
| `xero.create_payroll_nz_earnings_templates` | Add several earnings lines to a NZ employee's pay template | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `earnings_templates` (req), `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_nz_timesheets` | List NZ payroll timesheets | `offline_access`, `payroll.timesheets.read` | `page`, `filter`, `status` (Draft/Approved/Completed), `start_date`, `end_date`, `sort`, `tenant_id` | n |
| `xero.get_payroll_nz_timesheet` | Fetch a NZ payroll timesheet | `offline_access`, `payroll.timesheets.read` | `timesheet_id` (req) (x-enum-from: list_payroll_nz_timesheets), `tenant_id` | n |
| `xero.create_payroll_nz_timesheet` | Create a draft NZ payroll timesheet | `offline_access`, `payroll.timesheets` | `payroll_calendar_id` (req) (x-enum-from: list_payroll_nz_pay_run_calendars), `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `start_date` (req), `end_date` (req), `timesheet_lines`, `idempotency_key`, `tenant_id` | y |
| `xero.delete_payroll_nz_timesheet` | Delete a NZ payroll timesheet | `offline_access`, `payroll.timesheets` | `timesheet_id` (req) (x-enum-from: list_payroll_nz_timesheets), `tenant_id` | y |
| `xero.approve_payroll_nz_timesheet` | Approve a NZ payroll timesheet | `offline_access`, `payroll.timesheets` | `timesheet_id` (req) (x-enum-from: list_payroll_nz_timesheets), `idempotency_key`, `tenant_id` | y |
| `xero.revert_payroll_nz_timesheet` | Move an approved NZ payroll timesheet back to draft | `offline_access`, `payroll.timesheets` | `timesheet_id` (req) (x-enum-from: list_payroll_nz_timesheets), `idempotency_key`, `tenant_id` | y |
| `xero.create_payroll_nz_timesheet_line` | Add a line to a NZ payroll timesheet | `offline_access`, `payroll.timesheets` | `timesheet_id` (req) (x-enum-from: list_payroll_nz_timesheets), `date` (req), `earnings_rate_id` (req) (x-enum-from: list_payroll_nz_earnings_rates), `tracking_item_id`, `number_of_units` (req), `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_nz_timesheet_line` | Change a line on a NZ payroll timesheet | `offline_access`, `payroll.timesheets` | `timesheet_id` (req) (x-enum-from: list_payroll_nz_timesheets), `timesheet_line_id` (req), `date` (req), `earnings_rate_id` (req) (x-enum-from: list_payroll_nz_earnings_rates), `tracking_item_id`, `number_of_units` (req), `idempotency_key`, `tenant_id` | y |
| `xero.delete_payroll_nz_timesheet_line` | Delete a line from a NZ payroll timesheet | `offline_access`, `payroll.timesheets` | `timesheet_id` (req) (x-enum-from: list_payroll_nz_timesheets), `timesheet_line_id` (req), `tenant_id` | y |
| `xero.list_payroll_nz_salary_and_wages` | List a NZ employee's salary and wage records | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `page`, `tenant_id` | n |
| `xero.get_payroll_nz_salary_and_wage` | Fetch a NZ employee's salary and wage record | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `salary_and_wages_id` (req) (x-enum-from: list_payroll_nz_salary_and_wages), `tenant_id` | n |
| `xero.create_payroll_nz_salary_and_wage` | Add a salary or hourly wage record for a NZ employee | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `earnings_rate_id` (req) (x-enum-from: list_payroll_nz_earnings_rates), `number_of_units_per_week` (req), `rate_per_unit`, `number_of_units_per_day` (req), `effective_from` (req), `annual_salary` (req), `status` (req) (Active/Pending/History), `payment_type` (req) (Salary/Hourly), `days_per_week`, `work_pattern_type` (DaysAndHours/RegularWeek), `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_nz_salary_and_wage` | Replace a NZ employee's salary and wage record | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `salary_and_wages_id` (req) (x-enum-from: list_payroll_nz_salary_and_wages), `earnings_rate_id` (req) (x-enum-from: list_payroll_nz_earnings_rates), `number_of_units_per_week` (req), `rate_per_unit`, `number_of_units_per_day` (req), `effective_from` (req), `annual_salary` (req), `status` (req) (Active/Pending/History), `payment_type` (req) (Salary/Hourly), `days_per_week`, `work_pattern_type` (DaysAndHours/RegularWeek), `idempotency_key`, `tenant_id` | y |
| `xero.delete_payroll_nz_salary_and_wage` | Delete a NZ employee's salary and wage record | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `salary_and_wages_id` (req) (x-enum-from: list_payroll_nz_salary_and_wages), `tenant_id` | y |
| `xero.list_payroll_nz_pay_runs` | List NZ pay runs | `offline_access`, `payroll.payruns.read` | `page`, `status` (Draft/Posted), `tenant_id` | n |
| `xero.get_payroll_nz_pay_run` | Fetch a NZ pay run | `offline_access`, `payroll.payruns.read` | `pay_run_id` (req) (x-enum-from: list_payroll_nz_pay_runs), `tenant_id` | n |
| `xero.list_payroll_nz_payslips` | List the payslips in a NZ pay run | `offline_access`, `payroll.payslip.read` | `pay_run_id` (req) (x-enum-from: list_payroll_nz_pay_runs), `page`, `tenant_id` | n |
| `xero.get_payroll_nz_payslip` | Fetch a NZ payslip with all its lines | `offline_access`, `payroll.payslip.read` | `payslip_id` (req) (x-enum-from: list_payroll_nz_payslips), `tenant_id` | n |
| `xero.get_payroll_nz_settings` | Fetch NZ payroll account settings | `offline_access`, `payroll.settings.read` | `tenant_id` | n |
| `xero.get_payroll_nz_tracking_categories` | Fetch the tracking categories NZ payroll uses | `offline_access`, `payroll.settings.read` | `tenant_id` | n |
| `xero.list_payroll_nz_deductions` | List NZ payroll deductions | `offline_access`, `payroll.settings.read` | `page`, `tenant_id` | n |
| `xero.get_payroll_nz_deduction` | Fetch a NZ payroll deduction by ID | `offline_access`, `payroll.settings.read` | `deduction_id` (req) (x-enum-from: list_payroll_nz_deductions), `tenant_id` | n |
| `xero.create_payroll_nz_deduction` | Create a NZ payroll deduction | `offline_access`, `payroll.settings` | `deduction_name` (req), `deduction_category` (req) (PayrollGiving/KiwiSaverVoluntaryContributions/Superannuation/NzOther), `liability_account_id` (req) (x-enum-from: list_accounts), `standard_amount`, `current_record`, `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_nz_earnings_rates` | List NZ payroll earnings rates | `offline_access`, `payroll.settings.read` | `page`, `tenant_id` | n |
| `xero.get_payroll_nz_earnings_rate` | Fetch a NZ payroll earnings rate by ID | `offline_access`, `payroll.settings.read` | `earnings_rate_id` (req) (x-enum-from: list_payroll_nz_earnings_rates), `tenant_id` | n |
| `xero.create_payroll_nz_earnings_rate` | Create a NZ payroll earnings rate | `offline_access`, `payroll.settings` | `name` (req), `earnings_type` (req), `rate_type` (req) (RatePerUnit/MultipleOfOrdinaryEarningsRate/FixedAmount), `type_of_units` (req), `expense_account_id` (req) (x-enum-from: list_accounts), `rate_per_unit`, `multiple_of_ordinary_earnings_rate`, `fixed_amount`, `current_record`, `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_nz_leave_types` | List NZ payroll leave types | `offline_access`, `payroll.settings.read` | `page`, `active_only`, `tenant_id` | n |
| `xero.get_payroll_nz_leave_type` | Fetch a NZ payroll leave type by ID | `offline_access`, `payroll.settings.read` | `leave_type_id` (req) (x-enum-from: list_payroll_nz_leave_types), `tenant_id` | n |
| `xero.create_payroll_nz_leave_type` | Create a NZ payroll leave type | `offline_access`, `payroll.settings` | `name` (req), `is_paid_leave` (req), `show_on_payslip` (req), `is_active`, `type_of_units`, `type_of_units_to_accrue`, `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_nz_reimbursements` | List NZ payroll reimbursements | `offline_access`, `payroll.settings.read` | `page`, `tenant_id` | n |
| `xero.get_payroll_nz_reimbursement` | Fetch a NZ payroll reimbursement by ID | `offline_access`, `payroll.settings.read` | `reimbursement_id` (req) (x-enum-from: list_payroll_nz_reimbursements), `tenant_id` | n |
| `xero.create_payroll_nz_reimbursement` | Create a NZ payroll reimbursement | `offline_access`, `payroll.settings` | `name` (req), `account_id` (req) (x-enum-from: list_accounts), `current_record`, `reimbursement_category` (GST/NoGST/GSTInclusive), `calculation_type` (Unknown/FixedAmount/RatePerUnit), `standard_amount`, `standard_type_of_units` (Hours/km), `standard_rate_per_unit`, `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_nz_pay_run_calendars` | List NZ payroll pay calendars | `offline_access`, `payroll.settings.read` | `page`, `tenant_id` | n |
| `xero.get_payroll_nz_pay_run_calendar` | Fetch a NZ payroll pay calendar by ID | `offline_access`, `payroll.settings.read` | `pay_run_calendar_id` (req) (x-enum-from: list_payroll_nz_pay_run_calendars), `tenant_id` | n |
| `xero.create_payroll_nz_pay_run_calendar` | Create a NZ payroll pay calendar | `offline_access`, `payroll.settings` | `name` (req), `calendar_type` (req) (Weekly/Fortnightly/FourWeekly/Monthly/Annual/Quarterly/TwiceMonthly), `period_start_date` (req), `payment_date` (req), `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_nz_employee_tax` | Update a NZ employee's tax code, KiwiSaver and student loan details | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `ird_number`, `tax_code`, `special_tax_rate_percentage`, `has_special_student_loan_rate`, `special_student_loan_rate_percentage`, `is_eligible_for_kiwi_saver`, `esct_rate_percentage`, `kiwi_saver_contributions`, `kiwi_saver_employee_contribution_rate_percentage`, `kiwi_saver_employer_contribution_rate_percentage`, `kiwi_saver_opt_out_date`, `has_student_loan_balance`, `student_loan_balance`, `student_loan_as_at`, `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_nz_opening_balances` | List a NZ employee's opening balances | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `tenant_id` | n |
| `xero.create_payroll_nz_opening_balances` | Set a NZ employee's opening balances for earlier pay periods | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `opening_balances` (req), `idempotency_key`, `tenant_id` | y |
| `xero.create_payroll_nz_leave_setup` | Set up holiday pay and sick leave balances for a new NZ employee | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `include_holiday_pay`, `holiday_pay_opening_balance`, `annual_leave_opening_balance`, `negative_annual_leave_balance_paid_amount`, `sick_leave_to_accrue_annually`, `sick_leave_maximum_to_accrue`, `sick_leave_opening_balance`, `sick_leave_schedule_of_accrual`, `sick_leave_anniversary_date`, `annual_leave_anniversary_date`, `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_nz_statutory_deductions` | List NZ statutory deductions such as child support | `offline_access`, `payroll.settings.read` | `page`, `tenant_id` | n |
| `xero.get_payroll_nz_statutory_deduction` | Fetch a NZ statutory deduction by ID | `offline_access`, `payroll.settings.read` | `statutory_deduction_id` (req) (x-enum-from: list_payroll_nz_statutory_deductions), `tenant_id` | n |
| `xero.list_payroll_nz_superannuations` | List NZ superannuation schemes such as KiwiSaver | `offline_access`, `payroll.settings.read` | `page`, `tenant_id` | n |
| `xero.get_payroll_nz_superannuation` | Fetch a NZ superannuation scheme by ID | `offline_access`, `payroll.settings.read` | `superannuation_id` (req) (x-enum-from: list_payroll_nz_superannuations), `tenant_id` | n |
| `xero.create_payroll_nz_superannuation` | Create a NZ superannuation scheme | `offline_access`, `payroll.settings` | `name` (req), `category` (req) (KiwiSaver/ComplyingFund/Other), `liability_account_id` (req) (x-enum-from: list_accounts), `expense_account_id` (req) (x-enum-from: list_accounts), `calculation_type` (FixedAmount/PercentageOfTaxableEarnings), `standard_amount`, `percentage`, `company_max`, `current_record`, `idempotency_key`, `tenant_id` | y |
| `xero.create_payroll_nz_pay_run` | Start a draft NZ pay run for a pay calendar | `offline_access`, `payroll.payruns` | `payroll_calendar_id` (req) (x-enum-from: list_payroll_nz_pay_run_calendars), `period_start_date`, `period_end_date`, `payment_date`, `pay_run_type` (Scheduled/Unscheduled/EarlierYearUpdate), `idempotency_key`, `tenant_id` | y |
| `xero.update_payroll_nz_payslip` | Replace lines on a NZ payslip in a draft pay run | `offline_access`, `payroll.payslip` | `payslip_id` (req) (x-enum-from: list_payroll_nz_payslips), `earnings_lines`, `leave_earnings_lines`, `timesheet_earnings_lines`, `deduction_lines`, `reimbursement_lines`, `superannuation_lines`, `statutory_deduction_lines`, `idempotency_key`, `tenant_id` | y |
| `xero.list_payroll_nz_working_patterns` | List a NZ employee's working patterns | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `tenant_id` | n |
| `xero.get_payroll_nz_working_pattern` | Fetch a NZ working pattern with its weekly hours | `offline_access`, `payroll.employees.read` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `working_pattern_id` (req), `tenant_id` | n |
| `xero.create_payroll_nz_working_pattern` | Add a working pattern for a NZ employee | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `effective_from` (req), `working_weeks` (req), `idempotency_key`, `tenant_id` | y |
| `xero.delete_payroll_nz_working_pattern` | Delete a NZ employee's working pattern | `offline_access`, `payroll.employees` | `employee_id` (req) (x-enum-from: list_payroll_nz_employees), `working_pattern_id` (req), `tenant_id` | y |

Responses for the original nine capabilities keep their hand-picked
fields. Everything else returns Xero's record converted to snake_case
(`InvoiceID` -> `invoice_id`) with an added `id` holding the record's
primary key. Paged lists return `page` and, when Xero sends it,
`pagination`. Projects, Assets, Files and Payroll records are converted
the same way (`projectId` -> `project_id`, `FileId` -> `file_id`,
`EmployeeID` -> `employee_id`); payroll calls return the record under
a singular key (`employee`, `pay_run`) or a plural list (`employees`).
`xero.count_associations` returns Xero's `{record_id: count}` map with
the IDs left as they came. Projects updates and all Projects, Files
deletes return `204`; the adapter answers with `{"updated": true}` or
`{"deleted": true}` plus the path IDs.

## Scope options

```python
{"scope": "offline_access", "default": True, "label": "Stay connected (refresh tokens)"}
{
    "scope": "accounting.contacts.read",
    "default": True,
    "label": "Read your Xero contacts",
}
{
    "scope": "accounting.contacts",
    "default": False,
    "label": "Create and edit Xero contacts",
}
{
    "scope": "accounting.invoices.read",
    "default": True,
    "label": "Read your Xero invoices",
}
{
    "scope": "accounting.invoices",
    "default": False,
    "label": "Create and edit Xero invoices",
}
{
    "scope": "accounting.settings.read",
    "default": True,
    "label": "Read Xero settings: accounts, organisation, users, items, tax rates, tracking",
}
{
    "scope": "accounting.banktransactions.read",
    "default": True,
    "label": "Read Xero bank transactions",
}
{
    "scope": "accounting.banktransactions",
    "default": False,
    "label": "Create Xero bank transactions and transfers",
}
{
    "scope": "accounting.settings",
    "default": False,
    "label": "Edit Xero accounts, items, tax rates and tracking",
}
{
    "scope": "accounting.payments.read",
    "default": False,
    "label": "Read Xero payments, overpayments and prepayments",
}
{
    "scope": "accounting.payments",
    "default": False,
    "label": "Record and remove Xero payments",
}
{
    "scope": "accounting.manualjournals.read",
    "default": False,
    "label": "Read Xero manual journals",
}
{
    "scope": "accounting.manualjournals",
    "default": False,
    "label": "Create and edit Xero manual journals",
}
{"scope": "accounting.budgets.read", "default": False, "label": "Read Xero budgets"}
{
    "scope": "accounting.attachments.read",
    "default": False,
    "label": "Read Xero attachment details",
}
{
    "scope": "accounting.reports.aged.read",
    "default": False,
    "label": "Read Xero aged payables and receivables",
}
{
    "scope": "accounting.reports.balancesheet.read",
    "default": False,
    "label": "Read the Xero balance sheet",
}
{
    "scope": "accounting.reports.banksummary.read",
    "default": False,
    "label": "Read the Xero bank summary",
}
{
    "scope": "accounting.reports.executivesummary.read",
    "default": False,
    "label": "Read the Xero executive summary",
}
{
    "scope": "accounting.reports.profitandloss.read",
    "default": False,
    "label": "Read the Xero profit and loss report",
}
{
    "scope": "accounting.reports.trialbalance.read",
    "default": False,
    "label": "Read the Xero trial balance",
}
{
    "scope": "accounting.reports.taxreports.read",
    "default": False,
    "label": "Read published Xero GST and BAS reports",
}
{
    "scope": "accounting.reports.tenninetynine.read",
    "default": False,
    "label": "Read the Xero 1099 report",
}
{"scope": "assets.read", "default": False, "label": "Read Xero fixed assets"}
{
    "scope": "assets",
    "default": False,
    "label": "Create Xero fixed assets and asset types",
}
{
    "scope": "projects.read",
    "default": False,
    "label": "Read Xero projects, tasks and time",
}
{
    "scope": "projects",
    "default": False,
    "label": "Create and edit Xero projects, tasks and time",
}
{
    "scope": "files.read",
    "default": False,
    "label": "Read Xero files, folders and file links",
}
{"scope": "files", "default": False, "label": "Organise, link and delete Xero files"}
{
    "scope": "payroll.employees.read",
    "default": False,
    "label": "Read Xero payroll employees and leave",
}
{
    "scope": "payroll.employees",
    "default": False,
    "label": "Add and edit Xero payroll employees and leave",
}
{"scope": "payroll.payruns.read", "default": False, "label": "Read Xero pay runs"}
{"scope": "payroll.payruns", "default": False, "label": "Create and post Xero pay runs"}
{"scope": "payroll.payslip.read", "default": False, "label": "Read Xero payslips"}
{"scope": "payroll.payslip", "default": False, "label": "Edit Xero payslip lines"}
{
    "scope": "payroll.settings.read",
    "default": False,
    "label": "Read Xero payroll settings and pay items",
}
{
    "scope": "payroll.settings",
    "default": False,
    "label": "Create Xero payroll calendars, pay items and funds",
}
{
    "scope": "payroll.timesheets.read",
    "default": False,
    "label": "Read Xero payroll timesheets",
}
{
    "scope": "payroll.timesheets",
    "default": False,
    "label": "Create, approve and delete Xero payroll timesheets",
}
```

Scopes added after the first nine capabilities default to off so the
consent screen for existing connections asks for the same set. Each
capability is listed under every scope in its `required_scopes`.

`offline_access` is included in every per-capability scope set so the
platform can always refresh tokens.

## Verify method

**Probe:** `xero.list_tenants` (`GET https://api.xero.com/connections`), run once with no params. It hits a different host than the rest of the API and requires only `offline_access`. A failed probe is the verify result; nothing else is tried.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify (Xero access tokens are 30-minute-lived; refresh tokens are 60-day with use-or-lose semantics — high refresh frequency makes verify-during-sweep the canonical place to catch silent expiry).

**Status mapping:**
- 200 with non-empty array → `verified=true` (cache `tenantId`s — every other call needs `Xero-tenant-id` header).
- 200 with empty array → `INVALID_TOKEN` with hint "no Xero organisations authorized for this token" — operator disconnected the app from their Xero org.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 429 → `RATE_LIMITED` (transient; Xero enforces 60 req/min and 5000 req/day per tenant).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** `list_tenants` is also the canonical place to discover `tenantId`, which every other Xero capability needs.

## Provider notes

- **`Xero-tenant-id` header.** Every accounting API call requires this
  header naming the connected org. Adapter pulls `tenant_id` from params
  or credentials.
- **Multi-tenant tokens.** One Xero token can authorize many orgs;
  `list_tenants` enumerates them. Bind agent grants to a `tenant_id`.
- **Two hosts.** `api.xero.com/connections` for tenant discovery vs
  `api.xero.com/api.xro/2.0/...` for everything else.
- **Page numbers are 1-based**, default page size 100.
- **Granular vs umbrella scope.** The connector deliberately uses
  `accounting.contacts(.read)` + `accounting.invoices(.read)` rather than
  the broader `accounting.transactions` so consent surfaces are honest
  about what the agent will touch. The umbrella scope isn't enabled on
  the platform app key today.
- **Idempotency.** Xero honours an `Idempotency-Key` header (max 128
  chars) on writes. Money movers (`create_payment`,
  `create_batch_payment`, `create_bank_transaction`,
  `create_bank_transfer`, `allocate_*`) require `idempotency_key` and the
  adapter generates a UUID4 when it is missing. Other writes forward a
  caller-supplied key.
- **Path segments** built from params are percent-escaped; `.` and `..`
  are rejected.
- **Deletes by status.** Payments, batch payments and bank transfers are
  removed by POSTing `{"Status": "DELETED"}` to the record. Contact
  groups are deleted with `xero.update_contact_group` and
  `status: DELETED`; they cannot be archived.
- **Bare request bodies.** Most writes send Xero's plural envelope
  (`{"Invoices": [...]}`). Creating accounts, currencies, tracking
  categories and linked transactions, and updating tracking categories,
  send the single object, as Xero's spec defines for those calls.
- **Bad values.** A value that cannot be converted (a non-numeric
  amount, a non-object line row, a non-integer page) returns
  `BAD_REQUEST` naming the parameter.
- **Item updates need `code`.** Xero rejects an item update without it.
- **History and notes.** `xero.list_<record>_history` and
  `xero.add_<record>_note` use the same granular scope as the record
  (`accounting.invoices` for invoices, quotes, credit notes, purchase
  orders and repeating invoices; `accounting.payments` for payments,
  batch payments, over- and prepayments; and so on).
- **Projects replaces on update.** `PUT` on projects, tasks and time
  entries replaces the record, so their update capabilities require the
  same fields as create. `xero.update_project_status` uses `PATCH`.
- **Three more API paths.** Assets live under `/assets.xro/1.0`,
  Projects under `/projects.xro/2.0` and Files under `/files.xro/1.0`,
  all on `api.xero.com` with the same `Xero-tenant-id` header.
- **Payroll is per region.** `xero.*_payroll_au_*` calls
  `/payroll.xro/1.0`; `*_payroll_uk_*` and `*_payroll_nz_*` both call
  `/payroll.xro/2.0`, and Xero answers with the payroll of the org's own
  country. Use the capabilities that match the org's region; the others
  return an error from Xero.
- **Payroll AU shapes.** AU writes are sent as a one-element array and
  AU updates (`POST /{Resource}/{id}`) only send the fields given. AU
  responses drop Xero's `Id`/`Status`/`ProviderName`/`DateTimeUTC`
  envelope. `xero.update_payroll_au_pay_run` can post a pay run, which
  cannot be undone, so it requires `idempotency_key` and always sends
  an `Idempotency-Key` header.
- **Payroll UK and NZ shapes.** `PUT` updates (employees, leave, salary
  and wages, earnings templates, timesheet lines) replace the record, so
  they require the same fields as create. List calls return Xero's
  `pagination` block. Deletes return `{"deleted": true}` plus the path
  IDs, and the record Xero sends back when the response has a body.
- **Payroll scopes.** UK statutory leave summaries and sick leave use
  `payroll.settings(.read)`, as Xero's spec declares, not
  `payroll.employees`.

## Not covered

- **Journals** (`accounting.journals.read`): Advanced tier plus a Xero
  security assessment and use-case approval.
- **Expense claims and receipts**: deprecated classic expenses.
- **Payment services** (`paymentservices`): restricted to Xero payment
  partners.
- **PDFs and attachment content/uploads** (`GET /{Entity}/{id}/pdf`,
  `GET`/`PUT`/`POST /{Entity}/{id}/Attachments/{FileName}`): raw binary
  bodies of several MB. The connector has no base64 transport and such
  payloads can exceed the gRPC message limit. Attachment metadata is
  covered by `xero.list_attachments`.
- **Files API upload and content download** (`POST /Files`,
  `POST /Files/{FolderId}`, `GET /Files/{FileId}/Content`): multipart
  and binary payloads the JSON contract cannot carry.
- **Budget summary report** (`GET /Reports/BudgetSummary`): only the
  `accounting.reports.read` umbrella grants it. Xero publishes no
  granular scope for it and does not issue the umbrella to apps created
  after 2 March 2026.
- **History on expense claims and receipts**: deprecated classic
  expenses (`accounting.classicexpenses`).
- **Finance API, App Store billing, Bank Feeds**: need partner approval,
  app-store membership or bank-feed certification.

## Roadmap

- None. Remaining gaps are listed under Not covered.
