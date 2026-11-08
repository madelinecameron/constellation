# YNAB Connector Spec

**Provider ID:** `ynab`
**Category:** `CategoryFinance`
**Auth flow:** `FlowAPIKey`

## Summary

Read and modify You Need A Budget data. Covers every endpoint in the YNAB
API v1 spec: budgets (plans) and settings, accounts, categories and
groups, monthly assignments, payees and payee locations, months, money
movements, transactions (single, bulk, split, and bank import), and
scheduled transactions. Single Bearer token
covers everything; consent UI splits read vs write for the user's benefit.

## Provider config

```go
"ynab": {
    ID:          "ynab",
    DisplayName: "YNAB",
    Description: "Read and modify your You Need A Budget data",
    Category:    CategoryFinance,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "access_token", DocURL: "https://app.ynab.com/settings/developer"},
    },
},
```

## Auth setup

User-issued. Mint a Personal Access Token at
https://app.ynab.com/settings/developer. Paste into `access_token`. The
adapter accepts either a PAT or an OAuth access token interchangeably (same
`Authorization: Bearer` header).

## Capabilities

| Capability | Description | Required scopes | Params | Destructive |
|---|---|---|---|---|
| `ynab.get_user` | ID of the token's user | `ynab_read` | — | n |
| `ynab.list_budgets` | List budgets | `ynab_read` | `include_accounts` | n |
| `ynab.get_budget` | Full budget (with optional delta) | `ynab_read` | `budget_id` (req — `last-used` accepted), `last_knowledge_of_server` | n |
| `ynab.get_budget_settings` | Date and currency format | `ynab_read` | `budget_id` (req) | n |
| `ynab.list_accounts` | Accounts in a budget | `ynab_read` | `budget_id` (req), `last_knowledge_of_server` | n |
| `ynab.get_account` | Single account | `ynab_read` | `budget_id`+`account_id` (req) | n |
| `ynab.create_account` | Create an unlinked account | `ynab_manage` | `budget_id`+`name`+`type`+`balance` (req, milliunits) | y |
| `ynab.list_categories` | Category groups + categories | `ynab_read` | `budget_id` (req), `last_knowledge_of_server` | n |
| `ynab.get_category` | Single category (current month amounts) | `ynab_read` | `budget_id`+`category_id` (req) | n |
| `ynab.create_category` | Create a category, optionally with a target | `ynab_manage` | `budget_id`+`name`+`category_group_id` (req), `note`, `goal_target`, `goal_target_date`, `goal_needs_whole_amount`, `goal_frequency` | y |
| `ynab.update_category` | Rename, move, or retarget a category | `ynab_manage` | `budget_id`+`category_id` (req), same fields as create, `remove_goal` | y |
| `ynab.get_month_category` | Category amounts for one month | `ynab_read` | `budget_id`+`month`+`category_id` (req) | n |
| `ynab.update_month_category` | Set the amount assigned for a month | `ynab_manage` | `budget_id`+`month`+`category_id`+`budgeted` (req, milliunits) | y |
| `ynab.create_category_group` | Create a category group | `ynab_manage` | `budget_id`+`name` (req) | y |
| `ynab.update_category_group` | Rename a category group | `ynab_manage` | `budget_id`+`category_group_id`+`name` (req) | y |
| `ynab.list_payees` | Payees | `ynab_read` | `budget_id` (req), `last_knowledge_of_server` | n |
| `ynab.get_payee` | Single payee | `ynab_read` | `budget_id`+`payee_id` (req) | n |
| `ynab.create_payee` | Create a payee | `ynab_manage` | `budget_id`+`name` (req) | y |
| `ynab.update_payee` | Rename a payee | `ynab_manage` | `budget_id`+`payee_id`+`name` (req) | y |
| `ynab.list_payee_locations` | GPS locations recorded for payees | `ynab_read` | `budget_id` (req), `payee_id` | n |
| `ynab.get_payee_location` | Single payee location | `ynab_read` | `budget_id`+`payee_location_id` (req) | n |
| `ynab.list_months` | Budget months summary | `ynab_read` | `budget_id` (req), `last_knowledge_of_server` | n |
| `ynab.get_month` | One month with every category | `ynab_read` | `budget_id`+`month` (req) | n |
| `ynab.list_money_movements` | Money moved between categories | `ynab_read` | `budget_id` (req), `month` | n |
| `ynab.list_money_movement_groups` | Groups of money movements | `ynab_read` | `budget_id` (req), `month` | n |
| `ynab.list_transactions` | Transactions w/ filters | `ynab_read` | `budget_id` (req), `account_id`, `category_id`, `payee_id`, `month`, `since_date`, `until_date` (YYYY-MM-DD), `type` (uncategorized/unapproved), `last_knowledge_of_server` | n |
| `ynab.get_transaction` | Single transaction | `ynab_read` | `budget_id`+`transaction_id` (req) | n |
| `ynab.create_transaction` | Create a transaction (milliunits) | `ynab_write` | `budget_id`+`account_id`+`date`+`amount` (req), `payee_id`, `payee_name`, `category_id`, `memo`, `cleared`, `approved`, `flag_color`, `import_id` (idempotency), `subtransactions` (split) | y |
| `ynab.create_transactions` | Create several transactions | `ynab_write` | `budget_id`+`transactions[]` (req; each like create_transaction) | y |
| `ynab.update_transactions` | Update several transactions | `ynab_write` | `budget_id`+`transactions[]` (req; each with `id` or `import_id`) | y |
| `ynab.import_transactions` | Run bank import on linked accounts | `ynab_write` | `budget_id` (req) | y |
| `ynab.update_transaction` | Update fields on a transaction | `ynab_write` | `budget_id`+`transaction_id` (req), plus mutable fields | y |
| `ynab.delete_transaction` | Delete a transaction | `ynab_write` | `budget_id`+`transaction_id` (req) | y |
| `ynab.list_scheduled_transactions` | Scheduled transactions | `ynab_read` | `budget_id` (req), `last_knowledge_of_server` | n |
| `ynab.get_scheduled_transaction` | Single scheduled transaction | `ynab_read` | `budget_id`+`scheduled_transaction_id` (req) | n |
| `ynab.create_scheduled_transaction` | Create a scheduled transaction | `ynab_write` | `budget_id`+`account_id`+`date` (req), `amount`, `payee_id`, `payee_name`, `category_id`, `memo`, `flag_color`, `frequency` | y |
| `ynab.update_scheduled_transaction` | Update a scheduled transaction | `ynab_write` | `budget_id`+`scheduled_transaction_id`+`account_id`+`date` (req), same fields as create | y |
| `ynab.delete_scheduled_transaction` | Delete a scheduled transaction | `ynab_write` | `budget_id`+`scheduled_transaction_id` (req) | y |

## Scope options

YNAB PATs don't have separate scopes — token = full access. The connector
synthesizes a read/write split for the consent UI.

```python
{"scope": "ynab_read",  "label": "Read your YNAB budgets and transactions", "default": True,
 "capabilities": [every read capability]}
{"scope": "ynab_write", "label": "Create, edit, and delete YNAB transactions", "default": False,
 "capabilities": [transaction writes]}
{"scope": "ynab_manage", "label": "Create and edit YNAB accounts, categories, payees, and assigned amounts",
 "default": False, "capabilities": [budget structure writes]}
```

Every capability in the table above appears in exactly one scope option.

## Verify method

**Probe:** `ynab.get_user` (`GET https://api.ynab.com/v1/user`). One read-only call with no params that returns the token owner's user id. No other capability is tried if it fails.

**Credentials exercised:** the stored Personal Access Token in `Authorization: Bearer`.

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (token disabled by the user from `https://app.ynab.com/settings/developer`).
- 429 → `RATE_LIMITED` (transient; YNAB enforces 200 req/hour per access token).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Milliunits.** Amounts are in 1000ths of the budget's currency. $1.23
  → `1230`. Outflows are negative. Adapter passes values through
  unchanged; callers MUST know.
- **Plans, not budgets.** YNAB renamed budgets to "plans" in API v1.79.0.
  Every call uses the documented `/plans/{plan_id}` paths. Capability ids
  and the `budget_id` param keep the budget naming so existing grants work.
  The old `/budgets` paths still answer but are no longer documented.
- **Months** are the first day of the month (`2026-04-01`) or `current`.
  The adapter rejects anything else, including other days of the month,
  before calling YNAB.
- **`last-used`** is a special budget-ID alias YNAB accepts in URLs to mean
  "the user's most-recent budget" — useful for single-budget users.
- **Delta sync.** Most reads accept `last_knowledge_of_server` (returned
  on every list response). Pass it back to fetch only changed records;
  significant bandwidth savings for repeated polling.
- **Rate limit: 200 req/hour.** Shared HTTPClient retries on 429 +
  `Retry-After`. Bursty agents will hit this fast.
- **`import_id` is the only idempotency lever.** Pass a stable key on
  `create_transaction` and on each `create_transactions` entry to dedupe
  retries; YNAB skips duplicates with the same `import_id` per budget.
  A transaction with an `import_id` is treated as imported and can be
  matched against bank imports.
- **Creates without a dedupe key are not retried.** `create_account`,
  `create_category`, `create_category_group`, `create_payee`,
  `create_scheduled_transaction`, and transaction creates missing an
  `import_id` are sent once. A 5xx or network error on these may still
  have committed, so check before retrying them. Updates, deletes, and
  `import_transactions` keep the normal retries.
- **Clearing fields.** `payee_id`, `payee_name`, `category_id`, and `memo`
  accept null, and `flag_color` accepts `""` or null to remove the flag.
  `import_id` cannot be changed on an existing transaction; the adapter
  rejects it on updates.
- **`month` on `list_transactions`** uses the month endpoint and cannot be
  combined with `account_id`, `category_id`, or `payee_id`. Category and
  payee listings return split lines as their own rows with `type` and
  `parent_transaction_id` set.
- **Bulk writes.** `create_transactions` reports skipped duplicates in
  `duplicate_import_ids`. `update_transactions` needs exactly one of `id`
  or `import_id` per entry; the adapter rejects entries with both or neither.
- **Scheduled transactions** take a future `date` (at most 5 years out).
  YNAB does not support creating split scheduled transactions, so
  `subtransactions` is read-only on them.
