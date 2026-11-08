# Revolut Connector Spec

**Provider ID:** `revolut`
**Category:** `CategoryFinance`
**Auth flow:** `FlowGenericOAuth2` (per connector capabilities — **not yet wired into `providers.go`**)

> **Status:** Not in catalog (intentional). Microservice ships; provider entry not registered in `providers.go`. See [`_status.md`](./_status.md) for the full availability matrix and the move-in/move-out procedure.

## Summary

Revolut Business: accounts and bank details, counterparties and payee
checks, payments, transfers and FX, transactions, cards and card invitations,
expenses, payment drafts, payout links, team members and departments,
accounting categories, labels, tax rates, and webhooks.

## Provider config

**No entry in `src/backend/internal/integrations/providers.go`.** The
connector service exists at `/Users/mads/code/nullfern/clawband/svc-finance/connector-revolut/`
with full capabilities, but the backend provider registry doesn't list
`revolut` yet — connecting it from the integrations UI is currently
impossible without adding the entry.

Expected shape (based on adapter and Revolut Business OAuth docs):

```go
"revolut": {
    ID:              "revolut",
    DisplayName:     "Revolut Business",
    Description:     "Read Revolut Business accounts and execute payments, transfers, and FX",
    Category:        CategoryFinance,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://business.revolut.com/app-confirm",
    TokenURL:        "https://b2b.revolut.com/api/1.0/auth/token",
    ClientIDEnv:     "REVOLUT_CLIENT_ID",
    ClientSecretEnv: "REVOLUT_CLIENT_SECRET",
},
```

Token URL and authorize URL must be confirmed against current Revolut
Business API docs — Revolut Business OAuth historically uses JWT
client-assertion, not a simple client_secret.

## Auth setup

Operator: register a Revolut Business API app at
https://business.revolut.com → Settings → API. Revolut's developer flow
requires uploading an X.509 certificate so the platform can sign a JWT
client-assertion when redeeming the auth code — confirm before wiring.

User: complete OAuth flow; the access token is short-lived (40 min) and
refreshed via the standard sweep.

## Capabilities

Endpoints are relative to `https://b2b.revolut.com/api/1.0`, except webhooks,
which Revolut serves from `/api/2.0` on the same host. Source of truth: the
`business.json` spec in `revolut-engineering/revolut-openapi`.

| Capability | Endpoint | Required scopes | Destructive |
|---|---|---|---|
| `revolut.list_accounts` | `GET /accounts` | `accounts:read` | n |
| `revolut.get_account` | `GET /accounts/{id}` | `accounts:read` | n |
| `revolut.list_counterparties` | `GET /counterparties` | `counterparties:read` | n |
| `revolut.create_counterparty` | `POST /counterparty` | `counterparties:write` | y |
| `revolut.create_payment` | `POST /pay` | `payments:write` | y |
| `revolut.create_transfer` | `POST /transfer` | `transfers:write` | y |
| `revolut.get_exchange_rate` | `GET /rate` | `exchange:read` | n |
| `revolut.exchange_currency` | `POST /exchange` | `exchange:write` | y |
| `revolut.list_transactions` | `GET /transactions` | `transactions:read` | n |
| `revolut.get_transaction` | `GET /transaction/{id}` | `transactions:read` | n |
| `revolut.get_account_bank_details` | `GET /accounts/{account_id}/bank-details` | `READ` | n |
| `revolut.get_counterparty` | `GET /counterparty/{counterparty_id}` | `READ` | n |
| `revolut.delete_counterparty` | `DELETE /counterparty/{counterparty_id}` | `READ`, `WRITE` | y |
| `revolut.list_counterparty_countries` | `GET /counterparties/countries` | `READ` | n |
| `revolut.get_counterparty_fields` | `GET /counterparties/fields` | `READ` | n |
| `revolut.update_counterparty_payment_method` | `PATCH /counterparties/{counterparty_id}/payment-methods/{payment_method_id}` | `WRITE` | y |
| `revolut.validate_account_name` | `POST /account-name-validation` | `WRITE` | n |
| `revolut.get_transfer_quote` | `POST /pay/indicative-quote` | `READ`, `PAY` | n |
| `revolut.get_transfer_fields` | `POST /pay/fields` | `READ`, `PAY` | n |
| `revolut.list_transfer_reasons` | `GET /transfer-reasons` | `READ` | n |
| `revolut.list_exchange_reasons` | `GET /exchange-reasons` | `READ` | n |
| `revolut.list_cards` | `GET /cards` | `READ` | n |
| `revolut.get_card` | `GET /cards/{card_id}` | `READ` | n |
| `revolut.create_card` | `POST /cards` | `WRITE` | y |
| `revolut.update_card` | `PATCH /cards/{card_id}` | `WRITE` | y |
| `revolut.terminate_card` | `DELETE /cards/{card_id}` | `WRITE` | y |
| `revolut.freeze_card` | `POST /cards/{card_id}/freeze` | `WRITE` | y |
| `revolut.unfreeze_card` | `POST /cards/{card_id}/unfreeze` | `WRITE` | y |
| `revolut.lock_card` | `POST /cards/{card_id}/lock` | `WRITE` | y |
| `revolut.unlock_card` | `POST /cards/{card_id}/unlock` | `WRITE` | y |
| `revolut.update_card_contacts` | `PUT /cards/{card_id}/contacts` | `WRITE` | y |
| `revolut.update_card_references` | `PUT /cards/{card_id}/references` | `WRITE` | y |
| `revolut.list_card_invitations` | `GET /card-invitations` | `READ` | n |
| `revolut.get_card_invitation` | `GET /card-invitations/{card_invitation_id}` | `READ` | n |
| `revolut.create_card_invitation` | `POST /card-invitations` | `WRITE` | y |
| `revolut.update_card_invitation` | `PATCH /card-invitations/{card_invitation_id}` | `WRITE` | y |
| `revolut.cancel_card_invitation` | `POST /card-invitations/{card_invitation_id}/cancel` | `WRITE` | y |
| `revolut.list_expenses` | `GET /expenses` | `READ` | n |
| `revolut.get_expense` | `GET /expenses/{expense_id}` | `READ` | n |
| `revolut.list_payment_drafts` | `GET /payment-drafts` | `READ` | n |
| `revolut.get_payment_draft` | `GET /payment-drafts/{payment_draft_id}` | `READ` | n |
| `revolut.create_payment_draft` | `POST /payment-drafts` | `READ`, `WRITE` | y |
| `revolut.update_payment_draft` | `PATCH /payment-drafts/{payment_draft_id}` | `READ`, `WRITE` | y |
| `revolut.delete_payment_draft` | `DELETE /payment-drafts/{payment_draft_id}` | `READ`, `WRITE` | y |
| `revolut.add_payment_draft_payment` | `POST /payment-drafts/{payment_draft_id}/payments` | `READ`, `WRITE` | y |
| `revolut.update_payment_draft_payment` | `PATCH /payment-drafts/{payment_draft_id}/payments/{payment_id}` | `READ`, `WRITE` | y |
| `revolut.delete_payment_draft_payment` | `DELETE /payment-drafts/{payment_draft_id}/payments/{payment_id}` | `READ`, `WRITE` | y |
| `revolut.list_payout_links` | `GET /payout-links` | `READ` | n |
| `revolut.get_payout_link` | `GET /payout-links/{payout_link_id}` | `READ` | n |
| `revolut.create_payout_link` | `POST /payout-links` | `PAY`, `WRITE` | y |
| `revolut.cancel_payout_link` | `POST /payout-links/{payout_link_id}/cancel` | `READ`, `WRITE` | y |
| `revolut.list_team_members` | `GET /team-members` | `READ` | n |
| `revolut.get_team_member` | `GET /team-members/{team_member_id}` | `READ` | n |
| `revolut.invite_team_member` | `POST /team-members` | `WRITE` | y |
| `revolut.delete_team_member` | `DELETE /team-members/{team_member_id}` | `WRITE` | y |
| `revolut.assign_team_member_department` | `PUT /team-members/{team_member_id}/department` | `WRITE` | y |
| `revolut.remove_team_member_department` | `DELETE /team-members/{team_member_id}/department` | `WRITE` | y |
| `revolut.assign_team_member_manager` | `PUT /team-members/{team_member_id}/manager` | `WRITE` | y |
| `revolut.remove_team_member_manager` | `DELETE /team-members/{team_member_id}/manager` | `WRITE` | y |
| `revolut.update_team_member_role` | `PUT /team-members/{team_member_id}/role` | `WRITE` | y |
| `revolut.suspend_team_member` | `POST /team-members/{team_member_id}/suspend` | `WRITE` | y |
| `revolut.unsuspend_team_member` | `POST /team-members/{team_member_id}/unsuspend` | `WRITE` | y |
| `revolut.list_roles` | `GET /roles` | `READ` | n |
| `revolut.list_departments` | `GET /departments` | `READ` | n |
| `revolut.get_department` | `GET /departments/{department_id}` | `READ` | n |
| `revolut.create_department` | `POST /departments` | `WRITE` | y |
| `revolut.update_department` | `PATCH /departments/{department_id}` | `WRITE` | y |
| `revolut.delete_department` | `DELETE /departments/{department_id}` | `WRITE` | y |
| `revolut.list_accounting_categories` | `GET /accounting-categories` | `READ` | n |
| `revolut.get_accounting_category` | `GET /accounting-categories/{accounting_category_id}` | `READ` | n |
| `revolut.create_accounting_category` | `POST /accounting-categories` | `WRITE` | y |
| `revolut.update_accounting_category` | `PATCH /accounting-categories/{accounting_category_id}` | `WRITE` | y |
| `revolut.delete_accounting_category` | `DELETE /accounting-categories/{accounting_category_id}` | `WRITE` | y |
| `revolut.list_label_groups` | `GET /label-groups` | `READ` | n |
| `revolut.get_label_group` | `GET /label-groups/{group_id}` | `READ` | n |
| `revolut.create_label_group` | `POST /label-groups` | `WRITE` | y |
| `revolut.update_label_group` | `PATCH /label-groups/{group_id}` | `WRITE` | y |
| `revolut.delete_label_group` | `DELETE /label-groups/{group_id}` | `WRITE` | y |
| `revolut.list_labels` | `GET /label-groups/{group_id}/labels` | `READ` | n |
| `revolut.create_label` | `POST /label-groups/{group_id}/labels` | `WRITE` | y |
| `revolut.update_label` | `PATCH /label-groups/{group_id}/labels/{label_id}` | `WRITE` | y |
| `revolut.delete_label` | `DELETE /label-groups/{group_id}/labels/{label_id}` | `WRITE` | y |
| `revolut.list_tax_rates` | `GET /tax-rates` | `READ` | n |
| `revolut.get_tax_rate` | `GET /tax-rates/{tax_rate_id}` | `READ` | n |
| `revolut.create_tax_rate` | `POST /tax-rates` | `WRITE` | y |
| `revolut.update_tax_rate` | `PATCH /tax-rates/{tax_rate_id}` | `WRITE` | y |
| `revolut.delete_tax_rate` | `DELETE /tax-rates/{tax_rate_id}` | `WRITE` | y |
| `revolut.list_webhooks` | `GET /api/2.0/webhooks` | `READ` | n |
| `revolut.get_webhook` | `GET /api/2.0/webhooks/{webhook_id}` | `READ` | n |
| `revolut.create_webhook` | `POST /api/2.0/webhooks` | `WRITE` | y |
| `revolut.update_webhook` | `PATCH /api/2.0/webhooks/{webhook_id}` | `WRITE` | y |
| `revolut.delete_webhook` | `DELETE /api/2.0/webhooks/{webhook_id}` | `WRITE` | y |
| `revolut.rotate_webhook_signing_secret` | `POST /api/2.0/webhooks/{webhook_id}/rotate-signing-secret` | `WRITE` | y |
| `revolut.list_webhook_failed_events` | `GET /api/2.0/webhooks/{webhook_id}/failed-events` | `READ` | n |

Notes on behaviour:

- **Money movers** (`create_payment`, `create_transfer`, `exchange_currency`,
  `create_payout_link`) always send a `request_id`; a UUID4 is generated when
  the caller omits one. Card and card-invitation creation do the same.
  Their schemas list `request_id` as required (max 40 characters) so callers
  pass a stable key they can retry with.
- **Scheduled payments.** `POST /pay` runs immediately and has no
  `schedule_for`. `create_payment` rejects `schedule_for`; use
  `create_payment_draft` to schedule.
- **Payments** send the recipient as `receiver: {counterparty_id, account_id,
  card_id}`. Use `receiver_account_id` or `receiver_card_id` when the
  counterparty has several payment methods.
- **Webhook signing secrets** are dropped from every webhook response
  (`create_webhook`, `get_webhook`, `rotate_webhook_signing_secret`). Read the
  secret in the Revolut Business app.
- **Pagination.** List calls pass the provider cursor through: `created_before`
  + `limit` for time-ordered lists, `from_date`/`to_date` + `count` for
  transactions and expenses, `page_token` + `limit` (with `next_page_token` in
  the result) for departments, accounting categories, labels and tax rates.
- **`create_counterparty`** follows `POST /counterparty`: add a Revolut user
  with `revtag` + `name` + `profile_type`, or a bank account with
  `company_name` or `individual_name` plus the routing fields that
  `get_counterparty_fields` lists for the country. Only one of `name`,
  `company_name` and `individual_name` may be set. Revolut has no `email`
  field here, so it is not sent.
- **`create_card`** takes exactly one of `holder_id` (team member card) or
  `contact_ids` (company card). Auto-issued cards need `product`, which is
  limited to Revolut's travel program (see Not covered).
- **`list_card_invitations`** sends `state` comma-separated, as Revolut
  declares it with `explode=false`.
- **`list_transactions` by counterparty.** `GET /transactions` has no
  counterparty filter. `counterparty_id` is applied to the fetched page by
  matching `legs[].counterparty.id`, so a page can come back shorter than
  `count`. Page with `to_date` as usual.
- **Path IDs** are checked against `[A-Za-z0-9_-]{1,64}` before they reach a URL.

### Not covered

| Endpoint | Reason |
|---|---|
| `GET /cards/{id}/sensitive-details` | Needs `READ_SENSITIVE_CARD_DATA` and an IP allowlist; returns full PAN and CVV. |
| `GET /expenses/{id}/receipts/{receipt_id}/content` | Binary file download. |
| `GET/POST/DELETE /webhook` | Webhooks v1, deprecated by Revolut. |
| `POST /sandbox/topup`, `POST /sandbox/transactions/{id}/{action}` | Sandbox only; the adapter targets live. |
| `product` on `POST /cards` | Travel-intermediary program; needs Revolut approval. |

## Scope options

Revolut Business tokens carry the scopes `READ`, `WRITE`, `PAY` and
`READ_SENSITIVE_CARD_DATA`. New capabilities declare the real scopes; when the
spec lists two (for example `READ` + `PAY` on `/pay/indicative-quote`), both are
required.

```python
{
    "scope": "READ",
    "default": True,
    "label": "Read accounts, cards, team, expenses and settings",
}
{
    "scope": "WRITE",
    "default": False,
    "label": "Manage cards, counterparties, drafts, team, accounting and webhooks",
}
{
    "scope": "PAY",
    "default": False,
    "label": "Quote transfers and send money with payout links",
}
```

The original ten capabilities keep their granular labels below so existing
grants stay valid. They do not match Revolut's scope names; see Open questions.

```python
{
    "scope": "accounts:read",
    "default": True,
    "label": "View business accounts and balances",
}
{"scope": "counterparties:read", "default": True, "label": "View counterparties"}
{
    "scope": "counterparties:write",
    "default": False,
    "label": "Create and manage counterparties",
}
{"scope": "payments:write", "default": False, "label": "Create payments"}
{"scope": "transfers:write", "default": False, "label": "Transfer between own accounts"}
{"scope": "exchange:read", "default": True, "label": "View exchange rates"}
{"scope": "exchange:write", "default": False, "label": "Execute currency exchanges"}
{"scope": "transactions:read", "default": True, "label": "View transaction history"}
```

## Verify method

**Probe:** `revolut.list_accounts` (`GET https://b2b.revolut.com/api/1.0/accounts`). One call, no fallback.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify (Revolut Business access tokens are 40-minute-lived; refresh tokens are 90-day with use-or-lose semantics — high refresh frequency makes verify-during-sweep the canonical place to catch silent expiry).

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (scope reduced or business consent revoked).
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** the 90-day refresh-token expiry deserves a proactive UI nudge — surface the refresh-token issued-at on verify so the platform can warn before it dies.

## Provider notes

- **403 → INVALID_TOKEN.** Revolut returns 403 for both insufficient
  permission *and* expired-scope-drift; adapter maps it to `INVALID_TOKEN`
  so the platform triggers re-auth instead of treating it as a hard
  authorization failure.
- **Base URL:** `https://b2b.revolut.com/api/1.0` for live; sandbox is
  `https://sandbox-b2b.revolut.com/api/1.0` (not currently wired into the
  adapter — only the live constructor default is exposed).
- **Idempotency.** Mutating calls take `request_id` in the body; the
  adapter additionally mirrors it into the `Idempotency-Key` header for
  safety. Callers should always pass a stable `request_id`.
- **`get_transaction` by `request_id`.** Pass `id_type=request_id` to look
  up a transaction by the idempotency key — useful for retry verification.

## Open questions

- **Provider entry missing.** `revolut` is absent from `providers.go`; the
  connector cannot be connected via the integrations UI until it's added.
  Confirm the OAuth grammar (Revolut Business uses JWT client-assertion +
  a sandboxed cert) before wiring.
- Sandbox base URL is hardcoded out of the adapter — should match the
  paypal/wise pattern of an `environment` param.
- No declared `verify` — formalize `list_accounts`.
- The original ten capabilities declare invented scopes (`accounts:read`,
  `payments:write`, ...). Revolut issues `READ`, `WRITE` and `PAY`. Moving them
  to the real scopes changes grants, so it needs a migration decision.
