# FreshBooks Connector Spec

**Provider ID:** `freshbooks`
**Category:** `CategoryFinance`
**Auth flow:** `FlowGenericOAuth2`

## Summary

Read and write FreshBooks accounting data: identity and team, clients,
invoices and recurring profiles, estimates, credit notes, payments, other
income, expenses and categories, bills, bill vendors and bill payments, taxes,
items, tasks, projects, services, time entries, webhook callbacks, online
payment options, the chart of accounts, manual journal entries and the
financial reports. `get_me` discovers the three IDs the API uses
(`account_id`, `business_id`, `business_uuid`).

## Provider config

```go
"freshbooks": {
    ID:              "freshbooks",
    DisplayName:     "FreshBooks",
    Description:     "Read and write FreshBooks accounting data",
    Category:        CategoryFinance,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://auth.freshbooks.com/oauth/authorize",
    TokenURL:        "https://api.freshbooks.com/auth/oauth/token",
    ClientIDEnv:     "FRESHBOOKS_CLIENT_ID",
    ClientSecretEnv: "FRESHBOOKS_CLIENT_SECRET",
},
```

## Auth setup

Operator:

1. Register an app at https://my.freshbooks.com/#/developer — pick "Server
   side" / authorization code flow.
2. Set redirect URI to `{host}/v1/integrations/freshbooks/connect/callback`.
3. Capture `client_id` / `client_secret` into `FRESHBOOKS_CLIENT_ID` /
   `FRESHBOOKS_CLIENT_SECRET`.

User: complete OAuth flow; the connector calls `get_me` to discover the
`account_id` for the Accounting API endpoints.

## Capabilities

| Capability | Description | Required scopes | Params | Destructive |
|---|---|---|---|---|
| `freshbooks.get_me` | Identity discovery. Returns user and business memberships including account_id. | `user:profile:read` | - | n |
| `freshbooks.list_clients` | List clients (customers) | `user:profile:read`, `user:clients:read` | `account_id`, `page`, `per_page`, `search` | n |
| `freshbooks.get_client` | Fetch a single client | `user:profile:read`, `user:clients:read` | `client_id` (req) (x-enum-from: list_clients), `account_id` | n |
| `freshbooks.create_client` | Create a client | `user:profile:read`, `user:clients:write` | `first_name`, `last_name`, `organization`, `email`, `notes`, `currency_code`, `account_id` | y |
| `freshbooks.list_invoices` | List invoices | `user:profile:read`, `user:invoices:read` | `account_id`, `page`, `per_page`, `status`, `client_id`, `invoice_number`, `currency_code`, `date_min`, `date_max`, `updated_min`, `updated_max` | n |
| `freshbooks.get_invoice` | Fetch a single invoice | `user:profile:read`, `user:invoices:read` | `invoice_id` (req) (x-enum-from: list_invoices), `account_id` | n |
| `freshbooks.create_invoice` | Create an invoice | `user:profile:read`, `user:invoices:write` | `client_id` (req) (x-enum-from: list_clients), `line_items` (req), `create_date`, `due_offset_days`, `po_number`, `currency_code`, `account_id` | y |
| `freshbooks.list_expenses` | List expenses | `user:profile:read`, `user:expenses:read` | `account_id`, `page`, `per_page`, `category_id` (x-enum-from: list_expense_categories), `client_id` (x-enum-from: list_clients), `project_id` (x-enum-from: list_projects), `vendor`, `date_min`, `date_max`, `updated_min`, `updated_max` | n |
| `freshbooks.list_team_members` | List team members of a business | `user:profile:read`, `user:teams:read` | `page`, `per_page`, `active`, `business_id` | n |
| `freshbooks.get_team_member` | Fetch a single team member | `user:profile:read`, `user:teams:read` | `team_member_id` (req) (x-enum-from: list_team_members), `business_id` | n |
| `freshbooks.update_client` | Change fields on a client, or archive, delete or restore it | `user:profile:read`, `user:clients:write` | `client_id` (req) (x-enum-from: list_clients), `first_name`, `last_name`, `organization`, `email`, `notes`, `currency_code`, `language`, `home_phone`, `mobile_phone`, `business_phone`, `street`, `street2`, `city`, `province`, `postal_code`, `country`, `vat_name`, `vat_number`, `contacts`, `vis_state`, `account_id` | y |
| `freshbooks.delete_client` | Delete a client | `user:profile:read`, `user:clients:write` | `client_id` (req) (x-enum-from: list_clients), `account_id` | y |
| `freshbooks.update_invoice` | Change fields on an invoice, or archive, delete or restore it | `user:profile:read`, `user:invoices:write` | `invoice_id` (req) (x-enum-from: list_invoices), `client_id` (x-enum-from: list_clients), `invoice_number`, `due_offset_days`, `create_date`, `currency_code`, `po_number`, `notes`, `terms`, `language`, `discount_value`, `line_items`, `vis_state`, `account_id` | y |
| `freshbooks.delete_invoice` | Delete an invoice | `user:profile:read`, `user:invoices:write` | `invoice_id` (req) (x-enum-from: list_invoices), `account_id` | y |
| `freshbooks.send_invoice` | Email an invoice to the client | `user:profile:read`, `user:invoices:write` | `invoice_id` (req) (x-enum-from: list_invoices), `email_recipients`, `email_subject`, `email_body`, `email_include_pdf`, `account_id` | y |
| `freshbooks.mark_invoice_sent` | Mark an invoice as sent without emailing it | `user:profile:read`, `user:invoices:write` | `invoice_id` (req) (x-enum-from: list_invoices), `account_id` | y |
| `freshbooks.list_invoice_profiles` | List recurring invoice profiles, up to 100 per page | `user:profile:read`, `user:invoices:read` | `page`, `per_page`, `client_id` (x-enum-from: list_clients), `currency_code`, `account_id` | n |
| `freshbooks.get_invoice_profile` | Fetch one recurring invoice profile by ID with all its fields | `user:profile:read`, `user:invoices:read` | `invoice_profile_id` (req) (x-enum-from: list_invoice_profiles), `account_id` | n |
| `freshbooks.create_invoice_profile` | Create a recurring invoice profile | `user:profile:read`, `user:invoices:write` | `client_id` (req) (x-enum-from: list_clients), `frequency` (req), `number_recurring`, `send_email`, `disable`, `due_offset_days`, `include_unbilled_time`, `create_date`, `currency_code`, `po_number`, `notes`, `terms`, `language`, `discount_value`, `line_items` (req), `account_id` | y |
| `freshbooks.update_invoice_profile` | Change fields on a recurring invoice profile, or archive, delete or restore it | `user:profile:read`, `user:invoices:write` | `invoice_profile_id` (req) (x-enum-from: list_invoice_profiles), `client_id` (x-enum-from: list_clients), `frequency`, `number_recurring`, `send_email`, `disable`, `due_offset_days`, `include_unbilled_time`, `create_date`, `currency_code`, `po_number`, `notes`, `terms`, `language`, `discount_value`, `line_items`, `vis_state`, `account_id` | y |
| `freshbooks.delete_invoice_profile` | Delete a recurring invoice profile | `user:profile:read`, `user:invoices:write` | `invoice_profile_id` (req) (x-enum-from: list_invoice_profiles), `account_id` | y |
| `freshbooks.get_invoice_payment_options` | Fetch the online payment options on an invoice | `user:profile:read`, `user:online_payments:read` | `invoice_id` (req) (x-enum-from: list_invoices), `account_id` | n |
| `freshbooks.add_invoice_payment_option` | Enable online payment on an invoice | `user:profile:read`, `user:online_payments:write` | `invoice_id` (req) (x-enum-from: list_invoices), `gateway_name` (req), `has_credit_card`, `has_ach_transfer`, `has_bacs_debit`, `has_sepa_debit`, `has_paypal_smart_checkout`, `allow_partial_payments`, `account_id` | y |
| `freshbooks.get_default_payment_options` | Fetch the default online payment options for new invoices | `user:profile:read`, `user:online_payments:read` | `account_id` | n |
| `freshbooks.list_gateways` | List connected payment gateways, up to 100 per page | `user:profile:read`, `user:online_payments:read` | `page`, `per_page`, `account_id` | n |
| `freshbooks.delete_gateway` | Delete a payment gateway connection | `user:profile:read`, `user:online_payments:write` | `gateway_id` (req) (x-enum-from: list_gateways), `account_id` | y |
| `freshbooks.list_estimates` | List estimates, up to 100 per page | `user:profile:read`, `user:estimates:read` | `page`, `per_page`, `client_id` (x-enum-from: list_clients), `estimate_number`, `date_min`, `date_max`, `account_id` | n |
| `freshbooks.get_estimate` | Fetch one estimate by ID with all its fields | `user:profile:read`, `user:estimates:read` | `estimate_id` (req) (x-enum-from: list_estimates), `account_id` | n |
| `freshbooks.create_estimate` | Create an estimate | `user:profile:read`, `user:estimates:write` | `client_id` (req) (x-enum-from: list_clients), `estimate_number`, `create_date`, `currency_code`, `po_number`, `notes`, `terms`, `language`, `discount_value`, `line_items` (req), `account_id` | y |
| `freshbooks.update_estimate` | Change fields on an estimate, or archive, delete or restore it | `user:profile:read`, `user:estimates:write` | `estimate_id` (req) (x-enum-from: list_estimates), `client_id` (x-enum-from: list_clients), `estimate_number`, `create_date`, `currency_code`, `po_number`, `notes`, `terms`, `language`, `discount_value`, `line_items`, `vis_state`, `account_id` | y |
| `freshbooks.delete_estimate` | Delete an estimate | `user:profile:read`, `user:estimates:write` | `estimate_id` (req) (x-enum-from: list_estimates), `account_id` | y |
| `freshbooks.list_credit_notes` | List credit notes, up to 100 per page | `user:profile:read`, `user:clients:read` | `page`, `per_page`, `account_id` | n |
| `freshbooks.get_credit_note` | Fetch one credit note by ID with all its fields | `user:profile:read`, `user:clients:read` | `credit_note_id` (req) (x-enum-from: list_credit_notes), `account_id` | n |
| `freshbooks.create_credit_note` | Create a credit note | `user:profile:read`, `user:clients:write` | `client_id` (req) (x-enum-from: list_clients), `credit_number`, `credit_type`, `create_date`, `currency_code`, `po_number`, `notes`, `terms`, `language`, `discount_value`, `line_items` (req), `account_id` | y |
| `freshbooks.update_credit_note` | Change fields on a credit note, or archive, delete or restore it | `user:profile:read`, `user:clients:write` | `credit_note_id` (req) (x-enum-from: list_credit_notes), `client_id` (x-enum-from: list_clients), `credit_number`, `credit_type`, `create_date`, `currency_code`, `po_number`, `notes`, `terms`, `language`, `discount_value`, `line_items`, `vis_state`, `account_id` | y |
| `freshbooks.delete_credit_note` | Delete a credit note | `user:profile:read`, `user:clients:write` | `credit_note_id` (req) (x-enum-from: list_credit_notes), `account_id` | y |
| `freshbooks.list_payments` | List payments, up to 100 per page | `user:profile:read`, `user:payments:read` | `page`, `per_page`, `invoice_id` (x-enum-from: list_invoices), `client_id` (x-enum-from: list_clients), `date_min`, `date_max`, `account_id` | n |
| `freshbooks.get_payment` | Fetch one payment by ID with all its fields | `user:profile:read`, `user:payments:read` | `payment_id` (req) (x-enum-from: list_payments), `account_id` | n |
| `freshbooks.create_payment` | Create a payment | `user:profile:read`, `user:payments:write` | `invoice_id` (req) (x-enum-from: list_invoices), `amount` (req), `currency_code`, `date` (req), `type` (req), `note`, `send_client_notification`, `account_id` | y |
| `freshbooks.update_payment` | Change fields on a payment, or archive, delete or restore it | `user:profile:read`, `user:payments:write` | `payment_id` (req) (x-enum-from: list_payments), `invoice_id` (x-enum-from: list_invoices), `amount`, `currency_code`, `date`, `type`, `note`, `send_client_notification`, `vis_state`, `account_id` | y |
| `freshbooks.delete_payment` | Delete a payment | `user:profile:read`, `user:payments:write` | `payment_id` (req) (x-enum-from: list_payments), `account_id` | y |
| `freshbooks.list_other_income` | List other income (sales not from invoices), up to 100 per page | `user:profile:read`, `user:other_income:read` | `page`, `per_page`, `category_name`, `account_id` | n |
| `freshbooks.get_other_income` | Fetch one other income entry by ID with all its fields | `user:profile:read`, `user:other_income:read` | `income_id` (req) (x-enum-from: list_other_income), `account_id` | n |
| `freshbooks.create_other_income` | Create an other income entry | `user:profile:read`, `user:other_income:write` | `amount` (req), `currency_code`, `category_name` (req), `date` (req), `payment_type`, `source`, `note`, `taxes`, `account_id` | y |
| `freshbooks.update_other_income` | Change fields on an other income entry | `user:profile:read`, `user:other_income:write` | `income_id` (req) (x-enum-from: list_other_income), `amount`, `currency_code`, `category_name`, `date`, `payment_type`, `source`, `note`, `taxes`, `account_id` | y |
| `freshbooks.delete_other_income` | Delete an other income entry | `user:profile:read`, `user:other_income:write` | `income_id` (req) (x-enum-from: list_other_income), `account_id` | y |
| `freshbooks.list_taxes` | List tax rates, up to 100 per page | `user:profile:read`, `user:taxes:read` | `page`, `per_page`, `name`, `account_id` | n |
| `freshbooks.get_tax` | Fetch one tax by ID with all its fields | `user:profile:read`, `user:taxes:read` | `tax_id` (req) (x-enum-from: list_taxes), `account_id` | n |
| `freshbooks.create_tax` | Create a tax rate | `user:profile:read`, `user:taxes:write` | `name` (req), `number`, `amount`, `compound`, `account_id` | y |
| `freshbooks.update_tax` | Change fields on a tax rate | `user:profile:read`, `user:taxes:write` | `tax_id` (req) (x-enum-from: list_taxes), `name`, `number`, `amount`, `compound`, `account_id` | y |
| `freshbooks.delete_tax` | Delete a tax rate | `user:profile:read`, `user:taxes:write` | `tax_id` (req) (x-enum-from: list_taxes), `account_id` | y |
| `freshbooks.list_items` | List items, up to 100 per page | `user:profile:read`, `user:billable_items:read` | `page`, `per_page`, `sku`, `description`, `account_id` | n |
| `freshbooks.get_item` | Fetch one item by ID with all its fields | `user:profile:read`, `user:billable_items:read` | `item_id` (req) (x-enum-from: list_items), `account_id` | n |
| `freshbooks.create_item` | Create an item | `user:profile:read`, `user:billable_items:write` | `name` (req), `description`, `qty`, `unit_cost`, `currency_code`, `inventory`, `tax1` (x-enum-from: list_taxes), `tax2` (x-enum-from: list_taxes), `sku`, `account_id` | y |
| `freshbooks.update_item` | Change fields on an item, or archive, delete or restore it | `user:profile:read`, `user:billable_items:write` | `item_id` (req) (x-enum-from: list_items), `name`, `description`, `qty`, `unit_cost`, `currency_code`, `inventory`, `tax1` (x-enum-from: list_taxes), `tax2` (x-enum-from: list_taxes), `sku`, `vis_state`, `account_id` | y |
| `freshbooks.delete_item` | Delete an item | `user:profile:read`, `user:billable_items:write` | `item_id` (req) (x-enum-from: list_items), `account_id` | y |
| `freshbooks.list_tasks` | List tasks, up to 100 per page | `user:profile:read`, `user:billable_items:read` | `page`, `per_page`, `billable`, `account_id` | n |
| `freshbooks.get_task` | Fetch one task by ID with all its fields | `user:profile:read`, `user:billable_items:read` | `task_id` (req) (x-enum-from: list_tasks), `account_id` | n |
| `freshbooks.create_task` | Create a task | `user:profile:read`, `user:billable_items:write` | `name` (req), `description`, `rate`, `currency_code`, `billable`, `tax1` (x-enum-from: list_taxes), `tax2` (x-enum-from: list_taxes), `account_id` | y |
| `freshbooks.update_task` | Change fields on a task, or archive, delete or restore it | `user:profile:read`, `user:billable_items:write` | `task_id` (req) (x-enum-from: list_tasks), `name`, `description`, `rate`, `currency_code`, `billable`, `tax1` (x-enum-from: list_taxes), `tax2` (x-enum-from: list_taxes), `vis_state`, `account_id` | y |
| `freshbooks.delete_task` | Delete a task | `user:profile:read`, `user:billable_items:write` | `task_id` (req) (x-enum-from: list_tasks), `account_id` | y |
| `freshbooks.get_expense` | Fetch one expense by ID with all its fields | `user:profile:read`, `user:expenses:read` | `expense_id` (req) (x-enum-from: list_expenses), `account_id` | n |
| `freshbooks.create_expense` | Create an expense | `user:profile:read`, `user:expenses:write` | `amount` (req), `currency_code`, `category_id` (req) (x-enum-from: list_expense_categories), `staff_id`, `date` (req), `vendor`, `notes`, `client_id` (x-enum-from: list_clients), `project_id` (x-enum-from: list_projects), `markup_percent`, `tax_name1`, `tax_amount1`, `tax_name2`, `tax_amount2`, `account_id` | y |
| `freshbooks.update_expense` | Change fields on an expense, or archive, delete or restore it | `user:profile:read`, `user:expenses:write` | `expense_id` (req) (x-enum-from: list_expenses), `amount`, `currency_code`, `category_id` (x-enum-from: list_expense_categories), `staff_id`, `date`, `vendor`, `notes`, `client_id` (x-enum-from: list_clients), `project_id` (x-enum-from: list_projects), `markup_percent`, `tax_name1`, `tax_amount1`, `tax_name2`, `tax_amount2`, `vis_state`, `account_id` | y |
| `freshbooks.delete_expense` | Delete an expense | `user:profile:read`, `user:expenses:write` | `expense_id` (req) (x-enum-from: list_expenses), `account_id` | y |
| `freshbooks.list_expense_categories` | List expense categories | `user:profile:read`, `user:expenses:read` | `page`, `per_page`, `name`, `parent_id`, `account_id` | n |
| `freshbooks.get_expense_category` | Fetch one expense category by ID with all its fields | `user:profile:read`, `user:expenses:read` | `category_id` (req) (x-enum-from: list_expense_categories), `account_id` | n |
| `freshbooks.list_bills` | List bills, up to 100 per page | `user:profile:read`, `user:bills:read` | `page`, `per_page`, `vendor_id` (x-enum-from: list_bill_vendors), `currency_code`, `account_id` | n |
| `freshbooks.get_bill` | Fetch one bill by ID with all its fields | `user:profile:read`, `user:bills:read` | `bill_id` (req) (x-enum-from: list_bills), `account_id` | n |
| `freshbooks.create_bill` | Create a bill | `user:profile:read`, `user:bills:write` | `vendor_id` (req) (x-enum-from: list_bill_vendors), `issue_date` (req), `due_offset_days`, `currency_code`, `language`, `bill_number`, `line_items` (req), `account_id` | y |
| `freshbooks.update_bill` | Change fields on a bill, or archive, delete or restore it | `user:profile:read`, `user:bills:write` | `bill_id` (req) (x-enum-from: list_bills), `vendor_id` (x-enum-from: list_bill_vendors), `issue_date`, `due_offset_days`, `currency_code`, `language`, `bill_number`, `line_items`, `vis_state`, `account_id` | y |
| `freshbooks.delete_bill` | Delete a bill | `user:profile:read`, `user:bills:write` | `bill_id` (req) (x-enum-from: list_bills), `account_id` | y |
| `freshbooks.list_bill_vendors` | List bill vendors, up to 100 per page | `user:profile:read`, `user:bill_vendors:read` | `page`, `per_page`, `account_id` | n |
| `freshbooks.get_bill_vendor` | Fetch one bill vendor by ID with all its fields | `user:profile:read`, `user:bill_vendors:read` | `vendor_id` (req) (x-enum-from: list_bill_vendors), `account_id` | n |
| `freshbooks.create_bill_vendor` | Create a bill vendor | `user:profile:read`, `user:bill_vendors:write` | `vendor_name` (req), `primary_contact_first_name`, `primary_contact_last_name`, `primary_contact_email`, `phone`, `website`, `account_number`, `street`, `street2`, `city`, `province`, `postal_code`, `country`, `currency_code`, `language`, `note`, `is_1099`, `account_id` | y |
| `freshbooks.update_bill_vendor` | Change fields on a bill vendor, or archive, delete or restore it | `user:profile:read`, `user:bill_vendors:write` | `vendor_id` (req) (x-enum-from: list_bill_vendors), `vendor_name`, `primary_contact_first_name`, `primary_contact_last_name`, `primary_contact_email`, `phone`, `website`, `account_number`, `street`, `street2`, `city`, `province`, `postal_code`, `country`, `currency_code`, `language`, `note`, `is_1099`, `vis_state`, `account_id` | y |
| `freshbooks.delete_bill_vendor` | Delete a bill vendor | `user:profile:read`, `user:bill_vendors:write` | `vendor_id` (req) (x-enum-from: list_bill_vendors), `account_id` | y |
| `freshbooks.list_bill_payments` | List bill payments, up to 100 per page | `user:profile:read`, `user:bill_payments:read` | `page`, `per_page`, `account_id` | n |
| `freshbooks.get_bill_payment` | Fetch one bill payment by ID with all its fields | `user:profile:read`, `user:bill_payments:read` | `bill_payment_id` (req) (x-enum-from: list_bill_payments), `account_id` | n |
| `freshbooks.create_bill_payment` | Create a bill payment | `user:profile:read`, `user:bill_payments:write` | `bill_id` (req) (x-enum-from: list_bills), `amount` (req), `currency_code`, `paid_date` (req), `payment_type` (req), `note`, `account_id` | y |
| `freshbooks.update_bill_payment` | Change fields on a bill payment, or archive, delete or restore it | `user:profile:read`, `user:bill_payments:write` | `bill_payment_id` (req) (x-enum-from: list_bill_payments), `bill_id` (x-enum-from: list_bills), `amount`, `currency_code`, `paid_date`, `payment_type`, `note`, `vis_state`, `account_id` | y |
| `freshbooks.delete_bill_payment` | Delete a bill payment | `user:profile:read`, `user:bill_payments:write` | `bill_payment_id` (req) (x-enum-from: list_bill_payments), `account_id` | y |
| `freshbooks.list_projects` | List projects | `user:profile:read`, `user:projects:read` | `page`, `per_page`, `active`, `complete`, `updated_since`, `sort`, `business_id` | n |
| `freshbooks.get_project` | Fetch a single project | `user:profile:read`, `user:projects:read` | `project_id` (req) (x-enum-from: list_projects), `business_id` | n |
| `freshbooks.create_project` | Create a project | `user:profile:read`, `user:projects:write` | `title` (req), `description`, `due_date`, `client_id` (x-enum-from: list_clients), `internal`, `budget`, `fixed_price`, `rate`, `billing_method`, `project_type`, `business_id` | y |
| `freshbooks.update_project` | Update a project | `user:profile:read`, `user:projects:write` | `project_id` (req) (x-enum-from: list_projects), `title`, `description`, `due_date`, `client_id` (x-enum-from: list_clients), `internal`, `budget`, `fixed_price`, `rate`, `billing_method`, `project_type`, `business_id` | y |
| `freshbooks.delete_project` | Delete a project | `user:profile:read`, `user:projects:write` | `project_id` (req) (x-enum-from: list_projects), `business_id` | y |
| `freshbooks.list_services` | List project services | `user:profile:read`, `user:billable_items:read` | `page`, `per_page`, `business_id` | n |
| `freshbooks.get_service` | Fetch a single service | `user:profile:read`, `user:billable_items:read` | `service_id` (req) (x-enum-from: list_services), `business_id` | n |
| `freshbooks.create_service` | Create a project service | `user:profile:read`, `user:billable_items:write` | `name` (req), `billable`, `business_id` | y |
| `freshbooks.get_service_rate` | Fetch the hourly rate of a service | `user:profile:read`, `user:billable_items:read` | `service_id` (req) (x-enum-from: list_services), `business_id` | n |
| `freshbooks.create_service_rate` | Set the hourly rate on a service that has none | `user:profile:read`, `user:billable_items:write` | `service_id` (req) (x-enum-from: list_services), `rate` (req), `business_id` | y |
| `freshbooks.update_service_rate` | Change the hourly rate of a service | `user:profile:read`, `user:billable_items:write` | `service_id` (req) (x-enum-from: list_services), `rate` (req), `business_id` | y |
| `freshbooks.list_time_entries` | List time entries | `user:profile:read`, `user:time_entries:read` | `page`, `per_page`, `started_from`, `started_to`, `client_id` (x-enum-from: list_clients), `identity_id`, `billable`, `billed`, `team`, `updated_since`, `include_unlogged`, `include_deleted`, `business_id` | n |
| `freshbooks.get_time_entry` | Fetch a single time entry | `user:profile:read`, `user:time_entries:read` | `time_entry_id` (req) (x-enum-from: list_time_entries), `business_id` | n |
| `freshbooks.create_time_entry` | Log a time entry | `user:profile:read`, `user:time_entries:write` | `duration` (req), `started_at` (req), `is_logged`, `client_id` (x-enum-from: list_clients), `project_id` (x-enum-from: list_projects), `service_id` (x-enum-from: list_services), `note`, `billable`, `billed`, `internal`, `identity_id`, `business_id` | y |
| `freshbooks.update_time_entry` | Update a time entry | `user:profile:read`, `user:time_entries:write` | `time_entry_id` (req) (x-enum-from: list_time_entries), `duration`, `started_at`, `is_logged`, `client_id` (x-enum-from: list_clients), `project_id` (x-enum-from: list_projects), `service_id` (x-enum-from: list_services), `note`, `billable`, `billed`, `internal`, `identity_id`, `business_id` | y |
| `freshbooks.delete_time_entry` | Delete a time entry | `user:profile:read`, `user:time_entries:write` | `time_entry_id` (req) (x-enum-from: list_time_entries), `business_id` | y |
| `freshbooks.list_callbacks` | List webhook callbacks | `user:profile:read` | `page`, `per_page`, `account_id` | n |
| `freshbooks.get_callback` | Fetch a single webhook callback | `user:profile:read` | `callback_id` (req) (x-enum-from: list_callbacks), `account_id` | n |
| `freshbooks.create_callback` | Register a webhook callback; FreshBooks then posts a verifier code to the URI | `user:profile:read` | `event` (req), `uri` (req), `account_id` | y |
| `freshbooks.verify_callback` | Verify a webhook callback with the code FreshBooks sent to its URI | `user:profile:read` | `callback_id` (req) (x-enum-from: list_callbacks), `verifier` (req), `account_id` | y |
| `freshbooks.resend_callback_verification` | Ask FreshBooks to resend the verifier code for a callback | `user:profile:read` | `callback_id` (req) (x-enum-from: list_callbacks), `account_id` | y |
| `freshbooks.delete_callback` | Delete a webhook callback | `user:profile:read` | `callback_id` (req) (x-enum-from: list_callbacks), `account_id` | y |
| `freshbooks.get_ledger_account` | Fetch a single chart of accounts entry | `user:profile:read`, `user:journal_entries:read` | `account_uuid` (req), `business_uuid` | n |
| `freshbooks.create_ledger_account` | Add an account to the chart of accounts | `user:profile:read`, `user:journal_entries:write` | `name` (req), `number`, `type` (req), `sub_type`, `parent_account_uuid`, `description`, `state`, `business_uuid` | y |
| `freshbooks.list_journal_entries` | List manual journal entries | `user:profile:read`, `user:journal_entries:read` | `page`, `per_page`, `business_uuid` | n |
| `freshbooks.create_journal_entry` | Create a manual journal entry | `user:profile:read`, `user:journal_entries:write` | `date` (req), `name`, `entry_number`, `description`, `currency_code`, `details` (req), `business_uuid` | y |
| `freshbooks.update_journal_entry` | Update a manual journal entry | `user:profile:read`, `user:journal_entries:write` | `journal_entry_id` (req) (x-enum-from: list_journal_entries), `date`, `name`, `entry_number`, `description`, `currency_code`, `details`, `business_uuid` | y |
| `freshbooks.list_account_entry_details` | List ledger entries posted to an account | `user:profile:read`, `user:journal_entries:read` | `page`, `per_page`, `start_date`, `end_date`, `currency_code`, `account_uuid` (req), `include_children`, `business_uuid` | n |
| `freshbooks.report_profit_and_loss` | Income, expenses and net profit for a date range | `user:profile:read`, `user:reports:read` | `start_date`, `end_date`, `currency_code`, `cash_based`, `resolution`, `business_uuid` | n |
| `freshbooks.report_balance_sheet` | Assets, liabilities and equity as of a date | `user:profile:read`, `user:reports:read` | `as_of_date`, `compare_date`, `currency_code`, `cash_based`, `business_uuid` | n |
| `freshbooks.report_cash_flow` | Cash in and out by operating, investing and financing activity | `user:profile:read`, `user:reports:read` | `start_date`, `end_date`, `currency_code`, `business_uuid` | n |
| `freshbooks.report_general_ledger` | Every ledger transaction by account for a date range | `user:profile:read`, `user:reports:read` | `start_date`, `end_date`, `currency_code`, `ledger_account_id`, `business_uuid` | n |
| `freshbooks.report_trial_balance` | Debit and credit balance of each ledger account | `user:profile:read`, `user:reports:read` | `start_date`, `end_date`, `currency_code`, `business_uuid` | n |
| `freshbooks.report_chart_of_accounts` | Chart of accounts with balances | `user:profile:read`, `user:reports:read` | `start_date`, `end_date`, `currency_code`, `account_type`, `state`, `sort`, `business_uuid` | n |
| `freshbooks.report_expense_details` | Expense lines with totals, grouped by category, client, vendor or author | `user:profile:read`, `user:reports:read` | `start_date`, `end_date`, `currency_code`, `group_by`, `exclude_personal`, `include_project`, `client_id` (x-enum-from: list_clients), `business_uuid` | n |
| `freshbooks.report_manual_journal_entries` | Manual journal entries with their debit and credit lines | `user:profile:read`, `user:reports:read` | `start_date`, `end_date`, `currency_code`, `business_uuid` | n |
| `freshbooks.report_invoice_details` | Invoice lines with amounts, paid and outstanding totals | `user:profile:read`, `user:reports:read` | `start_date`, `end_date`, `currency_code`, `client_ids`, `status_ids`, `date_type`, `account_id` | n |
| `freshbooks.report_payments_collected` | Client payments received, by date and payment method | `user:profile:read`, `user:reports:read` | `start_date`, `end_date`, `currency_code`, `client_ids`, `payment_methods`, `account_id` | n |
| `freshbooks.report_tax_summary` | Tax collected and paid per tax rate for a date range | `user:profile:read`, `user:reports:read` | `start_date`, `end_date`, `currency_code`, `cash_based`, `account_id` | n |
| `freshbooks.report_accounts_aging` | Unpaid client balances bucketed by days overdue | `user:profile:read`, `user:reports:read` | `start_date`, `end_date`, `currency_code`, `account_id` | n |

## Scope options

FreshBooks scopes are granular: `user:<object>:read` and
`user:<object>:write`. `user:profile:read` is added to every app and every
capability requires it. Each capability also requires the granular scope of
the object it touches, and every required scope is a scope option that lists
the capability.

- Default options: `user:profile:read`, `user:clients:read`,
  `user:clients:write`, `user:invoices:read`, `user:invoices:write` and
  `user:expenses:read`. These cover the capabilities the connector shipped
  with. Every other granular option defaults to off, so existing apps do not
  start requesting scopes their FreshBooks app config does not enable.
- `admin:all` is not a documented FreshBooks scope and is no longer
  required. A connection made with only `user:profile:read` and `admin:all`
  must reconnect and grant the granular scopes.
- Webhook callbacks need the read scope of the event's resource (for example
  `user:invoices:read` for `invoice.create`). FreshBooks checks this on
  registration; the capability itself only declares `user:profile:read`.

Mapping where the FreshBooks docs give no per-endpoint scope: items, tasks
and services use `billable_items`; recurring invoice profiles use `invoices`;
expense categories use `expenses`; gateways and payment options use
`online_payments`; ledger accounts and journal entries use `journal_entries`;
all reports use `reports:read`.

Credit notes use `user:clients:read` and `user:clients:write`, as the
FreshBooks credits reference states. The scopes reference also lists a
`credit_notes` object; the two pages disagree and this has not been checked
against a live token.

## Verify method

**Probe:** `freshbooks.get_me` (`GET https://api.freshbooks.com/auth/api/v1/users/me`) with no params, run once through `probe_verify`. No other capability is tried.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify (FreshBooks access tokens are 12h-lived).

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (account suspended).
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** `get_me` is parameterless and works as the default probe. It's also the canonical place to resolve `account_id` for a new connection, so the verify path doubles as account discovery.

## Provider notes

- **Two ID systems.** `account_id` (Accounting API, base
  `/accounting/account/{id}/...`) and `business_id` (Identity API). Run
  `get_me` once after OAuth to discover both; the adapter assumes the
  caller supplies `account_id` per-request or via credentials.
- **`response.result` wrapper.** All JSON responses are nested under
  `response.result.<entity>` — adapter unwraps.
- **OAuth refresh** is handled by the standard refresh sweep
  (`offline_access` not required; FreshBooks always issues refresh tokens).
- **Three ID systems.** Accounting CRUD, webhooks, online payments and the
  older reports (invoice details, payments collected, tax summary, accounts
  aging) use `/accounting/account/{account_id}/...` (or `/events/account/`,
  `/payments/account/`). Projects, services, time entries and team members
  use the numeric `business_id`. Ledger accounts, journal entries and the
  newer reports use `/accounting/businesses/{business_uuid}/...`. Each
  capability takes the ID it needs as a param, falling back to the same key
  in the credentials.
- **Soft deletes.** Most accounting deletes are a PUT with
  `vis_state: 1`; taxes, other income, gateways, projects, time entries and
  callbacks use HTTP DELETE. `update_*` capabilities on soft-delete
  resources accept `vis_state` (0 restore, 2 archive); when set, FreshBooks
  discards other fields, so the adapter sends `vis_state` alone.
- **Report download tokens** (`download_token`) are dropped from report
  responses. They are bearer credentials for the report export.
- **Journal entries** need the `x-api-version: 2023-09-25` header, which
  the adapter sends. Each line's `side` must be `debit` or `credit`.
- **Other income** is listed at `other_incomes/other_incomes`, but the list
  array comes back under `other_income`.
- **Line item currency.** When neither the line `currency` nor
  `currency_code` is given, the adapter leaves out the line currency so
  FreshBooks uses the document or business currency.
- **No retries on creates and emails.** FreshBooks has no idempotency key.
  POST creates, `send_invoice` and `resend_callback_verification` are sent
  once; a 5xx or network error is returned to the caller instead of being
  retried, because a retry could create a duplicate record or email.

## Not covered

- **Uploads** (`/uploads/account/{id}/attachments`, `/images`): multipart
  binary transfer, which the JSON contract cannot carry.
- **Staff** (`/users/staffs`): deprecated FreshBooks Classic resource,
  replaced by team members.
- **Systems** (`/systems/systems/{id}`): the meaning of the path ID is not
  documented.
- **Estimate email / accept**, retainers and notifications: no public
  endpoint reference (the estimates reference has no send action and the
  retainers page does not exist).
- **Invoice PDF and share link**: not in the invoices reference. A PDF is a
  binary download, which the JSON contract cannot carry.
- **Invoice `paid` / `outstanding` list filters**: the reference names their
  filter types but not their accepted values.
- FreshBooks has no idempotency-key mechanism. Payments and bill payments
  record money already moved; they do not move money.
