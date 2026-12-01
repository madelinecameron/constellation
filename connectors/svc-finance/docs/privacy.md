# Privacy.com Connector Spec

**Provider ID:** `privacy`
**Category:** `CategoryFinance`
**Auth flow:** `FlowAPIKey`

## Summary

Create and manage Privacy.com virtual cards — list cards and transactions,
fetch single cards, create new cards (single-use, merchant-locked, or
unlocked), and update card state (PAUSE / CLOSE), memo, or spend limit.
Privacy API access requires the Premium or Commercial tier.

## Provider config

```go
"privacy": {
    ID:          "privacy",
    DisplayName: "Privacy.com",
    Description: "Create and manage virtual cards on Privacy.com",
    Category:    CategoryFinance,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "access_token", DocURL: "https://privacy.com/account"},
    },
},
```

## Auth setup

User-issued. Generate an API key from https://privacy.com/account → API
settings. Paste into `access_token`. No operator setup.

## Capabilities

| Capability | Description | Required scopes | Params | Destructive |
|---|---|---|---|---|
| `privacy.list_cards` | List virtual cards | `privacy_read` | `page`, `page_size` (sent as ≤100), `state` (OPEN/PAUSED/CLOSED, filtered locally), `begin`, `end`, `account_token` | n |
| `privacy.get_card` | Single card | `privacy_read` | `token` (req) (x-enum-from: list_cards) | n |
| `privacy.create_card` | Create a virtual card | `privacy_write` | `type` (req: SINGLE_USE/MERCHANT_LOCKED/UNLOCKED/DIGITAL_WALLET), `memo`, `spend_limit` (cents, presence-sensitive), `spend_limit_duration`, `state` (OPEN/PAUSED), `funding_token` (x-enum-from: list_funding_sources), `exp_month`, `exp_year` | y |
| `privacy.update_card` | Update state, limit, memo, or funding source | `privacy_write` | `token` (req) (x-enum-from: list_cards), `memo`, `spend_limit` (presence-sensitive), `spend_limit_duration`, `state` (OPEN/PAUSED/CLOSED), `funding_token` (x-enum-from: list_funding_sources) | y |
| `privacy.share_card` | Email a secure link with full card details | `privacy_share` | `token` (req) (x-enum-from: list_cards), `recipient_email` (req), `theme` (DEFAULT/PRIVACY/CONFETTI) | y |
| `privacy.list_transactions` | List transactions | `privacy_read` | `page`, `page_size` (sent as ≤100), `result` (APPROVED/DECLINED), `approval_status` (legacy), `card_token` (x-enum-from: list_cards), `begin`, `end` | n |
| `privacy.get_transaction` | Single transaction | `privacy_read` | `transaction_token` (req) (x-enum-from: list_transactions) | n |
| `privacy.list_funding_sources` | List funding sources (bank accounts) | `privacy_read` | `page`, `page_size`, `account_token` | n |
| `privacy.list_events` | List webhook events (delivery history) | `privacy_read` | `begin`, `end`, `event_types[]`, `page_size`, `starting_after`, `ending_before` | n |
| `privacy.get_event` | Single webhook event | `privacy_read` | `event_token` (req) (x-enum-from: list_events) | n |
| `privacy.get_status` | API up check (`GET /v1/status`, no auth, does not validate the key) | `privacy_read` | none | n |

Card responses never include `pan` or `cvv`, including the share response.
Path tokens must match `[A-Za-z0-9_-]+`.

`GET /v1/cards` has no `state` filter, so `list_cards` drops other states
from the returned page and `total_entries` still counts every card. The API
reference caps `page_size` at 100 for cards and transactions (the Cards guide
says 1000), so the adapter sends at most 100. `begin`/`end` are ISO 8601
date-times in the reference and `YYYY-MM-DD` dates in the Cards guide; both
are passed through. `account_token` on `list_cards` comes from the Cards
guide only; the reference does not list it.
`funding_token` on `update_card` is also documented only in the Cards
guide; the response's `funding` object shows which source is now set.

## Scope options

```python
{
    "scope": "privacy_read",
    "label": "View Privacy cards, transactions, funding sources, events",
    "default": True,
    "capabilities": [
        "privacy.list_cards",
        "privacy.get_card",
        "privacy.list_transactions",
        "privacy.get_transaction",
        "privacy.list_funding_sources",
        "privacy.list_events",
        "privacy.get_event",
        "privacy.get_status",
    ],
}
{
    "scope": "privacy_write",
    "label": "Create and modify Privacy virtual cards",
    "default": False,
    "capabilities": ["privacy.create_card", "privacy.update_card"],
}
{
    "scope": "privacy_share",
    "label": "Email full card details to another person",
    "default": False,
    "capabilities": ["privacy.share_card"],
}
```

## Verify method

**Probe:** `privacy.list_cards` with `page_size=1` (`GET https://api.privacy.com/v1/cards?page_size=1&page=1`). One read-only call, the cheapest authenticated read. `privacy.get_status` is not used because it does not check the key. No other capability is tried if it fails.

**Credentials exercised:** the stored API key in `Authorization: api-key <key>` (NOT `Bearer` — Privacy.com uses a custom `api-key` scheme).

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (account suspended or production key being used against sandbox).
- 429 → `RATE_LIMITED` (transient; Privacy.com enforces a hard per-second cap).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Lowercase auth scheme.** `Authorization: api-key <key>` — not Bearer,
  and the scheme is lowercase. Easy to get wrong if you read RFCs and not
  Privacy's docs.
- **Tier-gated.** API access requires Privacy Premium or Commercial; free
  / Pro tiers can't mint a key. Surface a friendly error if the user pastes
  a key from a free account.
- **`spend_limit` is in cents** (USD only). Marked
  `x-constellation-presence-sensitive` — including the field in an update is
  itself meaningful; the connector should preserve whether the caller
  passed it.
- **Card states.** Create accepts `OPEN`/`PAUSED`; update accepts
  `OPEN`/`PAUSED`/`CLOSED`. `CLOSED` is terminal (cannot reopen).
- **`type=SINGLE_USE`** cards self-close after the first authorized
  transaction.
- **`share_card` is never retried.** Privacy has no idempotency key, and a
  retry after a 5xx or timeout could email the card details twice. An
  `UPSTREAM_ERROR` from it says the email may already have gone out.

## Roadmap

- **`lower_spend_limit_only` capability** — a guard-rail variant of
  `update_card` that only accepts decreases; revisit when policy UI grows
  primitives for monotonic-update gating.
- **Card PAN retrieval** is intentionally not exposed. Privacy returns `pan`
  and `cvv` on single-card responses; the adapter strips them.

## Not covered

- **Transaction webhooks**: inbound pushes signed with `X-Privacy-HMAC`; the
  URL is set in the Privacy dashboard, not through the API.
- **Sandbox simulate endpoints**: not in the current public reference and
  only served by `sandbox.privacy.com`.

`privacy.get_transaction` (`GET /v1/transactions/{token}`),
`privacy.list_events` (`GET /v1/events`) and `privacy.get_event`
(`GET /v1/events/{token}`) call endpoints that are not in the current public
reference or guides. They are kept for existing grants but have not been
checked against the sandbox.
- **MCP server tools** (`mcp.privacy.com`): OAuth-based MCP, not the REST API.
  Its pause/unpause/close tools map to `update_card` `state`.
