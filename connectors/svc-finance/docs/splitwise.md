# Splitwise Connector Spec

**Provider ID:** `splitwise`
**Category:** `CategoryFinance`
**Auth flow:** `FlowGenericOAuth2`
**Mission-fit (V/E/M):** U=5 A=4 S=5 (M=14) — shared expense state; not derivable
**Status:** Spec draft — 2026-05-29

## Summary
Read the user's Splitwise groups, friends, and shared expenses; create, edit, settle, and delete expenses. Lets the agent reconcile group spending, log shared costs the user describes in conversation, and remind the user of what they owe.

## Provider config

```go
"splitwise": {
    ID:              "splitwise",
    DisplayName:     "Splitwise",
    Description:     "Read groups, friends, and expenses; create, edit, and settle shared expenses",
    Category:        CategoryFinance,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://secure.splitwise.com/oauth/authorize",
    TokenURL:        "https://secure.splitwise.com/oauth/token",
    ClientIDEnv:     "SPLITWISE_CLIENT_ID",
    ClientSecretEnv: "SPLITWISE_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Register an app at https://secure.splitwise.com/apps. Choose "OAuth 2 client".
2. Set callback URL to `https://<constellation-host>/v1/integrations/splitwise/connect/callback`.
3. Populate `SPLITWISE_CLIENT_ID` and `SPLITWISE_CLIENT_SECRET`.
4. Splitwise OAuth 2 has no fine-grained scopes — the token grants full access to the user's data. Personal "API key" tokens also exist (https://secure.splitwise.com/apps), bypass OAuth, and are useful for single-user testing — but defer that flow.
5. Splitwise tokens don't expire and there is no refresh token. The adapter should treat 401 as `INVALID_TOKEN` and prompt re-auth.

## Capabilities

Base URL: `https://secure.splitwise.com/api/v3.0`. JSON responses, simple shapes (no JSON:API).

**USD-only assumption** per platform convention — Splitwise is multi-currency but Constellation is single-currency for v1. Adapter should pass through whatever currency code the user's group uses but document the policy gap.

### `splitwise.get_current_user`
- **Description:** Signed-in user identity + default currency.
- **HTTP:** `GET /get_current_user`
- **Parameter schema:** `{"type": "object"}`
- **Returns:** `{ user: {id, first_name, last_name, email, default_currency, default_group_id, picture: {medium}, registration_status} }`

### `splitwise.get_user`
- **Description:** Another user's public profile.
- **HTTP:** `GET /get_user/{user_id}`
- **Parameter schema:** `{"user_id": integer, required}` (resolver: `splitwise.list_friends`)
- **Returns:** `{ user: {id, first_name, last_name, email, registration_status, picture} }`

### `splitwise.update_user`
- **Description:** Update your own profile, or that of a friend who has not signed up yet. Destructive.
- **HTTP:** `POST /update_user/{user_id}`
- **Parameter schema:** `user_id` (required); optional `first_name`, `last_name`, `email`, `locale`, `default_currency` (enum `["USD"]`). The upstream `password` field is not exposed. `user_id` resolver: `splitwise.list_friends`.
- **Returns:** `{ user: {...}, errors }`

### `splitwise.list_groups`
- **Description:** All groups the user belongs to. Resolver feed for `group_id`.
- **HTTP:** `GET /get_groups`
- **Parameter schema:** `{"type": "object"}`
- **Returns:** `{ groups: [{id, name, group_type, simplify_by_default, members: [{id, first_name, last_name, email, balance: [{currency_code, amount}]}], original_debts: [{from, to, amount, currency_code}], simplified_debts, whiteboard, invite_link}] }`

### `splitwise.get_group`
- **Description:** Single group by ID.
- **HTTP:** `GET /get_group/{group_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "group_id": {
        "type": "integer",
        "x-enum-from": "splitwise.list_groups",
        "x-enum-value-path": "$.groups[*].id",
        "x-enum-label-path": "$.groups[*].name"
      }
    },
    "required": ["group_id"]
  }
  ```
- **Returns:** `{ group: {...} }`

### `splitwise.create_group`
- **Description:** Create a new group.
- **HTTP:** `POST /create_group`. Each `users[i]` entry needs `user_id` or `email` and is sent flattened as `users__{i}__{user_id|first_name|last_name|email}`.
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "name": {"type": "string"},
      "group_type": {"type": "string", "enum": ["home", "apartment", "house", "trip", "couple", "other"], "default": "other"},
      "simplify_by_default": {"type": "boolean", "default": false},
      "users": {"type": "array", "items": {"type": "object", "properties": {"user_id": {"type": "integer"}, "first_name": {"type": "string"}, "last_name": {"type": "string"}, "email": {"type": "string", "format": "email"}}}}
    },
    "required": ["name"]
  }
  ```
- **Returns:** `{ group: {...}, errors }`

### `splitwise.delete_group`
- **Description:** Delete a group (must be empty of expenses or owner).
- **HTTP:** `POST /delete_group/{group_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"group_id": {"type": "integer", "x-enum-from": "splitwise.list_groups", "x-enum-value-path": "$.groups[*].id", "x-enum-label-path": "$.groups[*].name"}}, "required": ["group_id"]}
  ```
- **Returns:** `{ success, errors }`

### `splitwise.undelete_group`
- **Description:** Restore a deleted group. Destructive.
- **HTTP:** `POST /undelete_group/{group_id}`
- **Parameter schema:** `{"group_id": integer, required}` (no resolver: deleted groups are not listed)
- **Returns:** `{ success, errors }`. Upstream sends `errors` as a list of strings here; the adapter wraps it as `{ base: [...] }` so every `{ success, errors }` result has the same shape.

### `splitwise.add_user_to_group`
- **Description:** Invite a user to a group.
- **HTTP:** `POST /add_user_to_group`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"group_id": {"type": "integer"}, "user_id": {"type": "integer"}, "first_name": {"type": "string"}, "last_name": {"type": "string"}, "email": {"type": "string", "format": "email"}}, "required": ["group_id"]}
  ```
- **Returns:** `{ success, user, errors }`

### `splitwise.remove_user_from_group`
- **Description:** Remove a user from a group.
- **HTTP:** `POST /remove_user_from_group`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"group_id": {"type": "integer"}, "user_id": {"type": "integer"}}, "required": ["group_id", "user_id"]}
  ```
- **Returns:** `{ success, errors }`

### `splitwise.list_friends`
- **Description:** The user's Splitwise friends (non-group sharing partners). Resolver for friend-typed `user_id` fields.
- **HTTP:** `GET /get_friends`
- **Parameter schema:** `{"type": "object"}`
- **Returns:** `{ friends: [{id, first_name, last_name, email, balance: [{currency_code, amount}], groups: [{group_id, balance}], updated_at}] }`

### `splitwise.get_friend`
- **Description:** Get one friend's detail + balances.
- **HTTP:** `GET /get_friend/{friend_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"friend_id": {"type": "integer", "x-enum-from": "splitwise.list_friends", "x-enum-value-path": "$.friends[*].id", "x-enum-label-path": "$.friends[*].first_name"}}, "required": ["friend_id"]}
  ```
- **Returns:** `{ friend: {...} }`

### `splitwise.create_friend`
- **Description:** Add a friend by email; Splitwise invites them if they have no account. Destructive.
- **HTTP:** `POST /create_friend`
- **Parameter schema:** `email` (required), `first_name` (needed for new accounts), `last_name`. Sent upstream as `user_email`, `user_first_name`, `user_last_name`.
- **Returns:** `{ friend: {...}, errors }`

### `splitwise.create_friends`
- **Description:** Add several friends in one call. Destructive.
- **HTTP:** `POST /create_friends`
- **Parameter schema:** `users: [{email (required), first_name, last_name}]`, at least one. Flattened to `users__{i}__{field}` upstream.
- **Returns:** `{ users: [...], errors }`

### `splitwise.delete_friend`
- **Description:** End the friendship between the current user and a friend. Destructive.
- **HTTP:** `POST /delete_friend/{friend_id}`
- **Parameter schema:** `{"friend_id": integer, required}` (resolver: `splitwise.list_friends`)
- **Returns:** `{ success, errors }`

### `splitwise.list_expenses`
- **Description:** List expenses (paginated, optionally scoped to one group or friend).
- **HTTP:** `GET /get_expenses`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "group_id": {
        "type": "integer",
        "x-enum-from": "splitwise.list_groups",
        "x-enum-value-path": "$.groups[*].id",
        "x-enum-label-path": "$.groups[*].name"
      },
      "friend_id": {
        "type": "integer",
        "x-enum-from": "splitwise.list_friends",
        "x-enum-value-path": "$.friends[*].id",
        "x-enum-label-path": "$.friends[*].first_name"
      },
      "dated_after": {"type": "string", "format": "date-time"},
      "dated_before": {"type": "string", "format": "date-time"},
      "updated_after": {"type": "string", "format": "date-time"},
      "updated_before": {"type": "string", "format": "date-time"},
      "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
      "offset": {"type": "integer", "minimum": 0, "default": 0}
    }
  }
  ```
- **Returns:** `{ expenses: [{id, group_id, description, payment, cost, currency_code, date, created_at, updated_at, deleted_at, category: {id, name}, users: [{user_id, paid_share, owed_share, net_balance}], repayments, comments_count, receipt: {original, large}}] }`

### `splitwise.get_expense`
- **Description:** Fetch one expense with full split detail.
- **HTTP:** `GET /get_expense/{expense_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"expense_id": {"type": "integer"}}, "required": ["expense_id"]}
  ```
- **Returns:** `{ expense: {...} }`

### `splitwise.create_expense`
- **Description:** Create an expense — either equal-split (`split_equally: true` + `group_id`) or custom (`users[]` with explicit `paid_share`/`owed_share`).
- **HTTP:** `POST /create_expense`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "cost": {"type": "string", "format": "decimal-string", "description": "Total cost as a decimal string, e.g. '23.45'"},
      "description": {"type": "string"},
      "details": {"type": "string", "description": "Long notes"},
      "date": {"type": "string", "format": "date-time"},
      "repeat_interval": {"type": "string", "enum": ["never", "weekly", "fortnightly", "monthly", "yearly"], "default": "never"},
      "currency_code": {"type": "string", "default": "USD"},
      "category_id": {
        "type": "integer",
        "x-enum-from": "splitwise.list_categories",
        "x-enum-value-path": "$.categories[*].id",
        "x-enum-label-path": "$.categories[*].name"
      },
      "group_id": {
        "type": "integer",
        "default": 0,
        "description": "0 = non-group (must use users[] mode)",
        "x-enum-from": "splitwise.list_groups",
        "x-enum-value-path": "$.groups[*].id",
        "x-enum-label-path": "$.groups[*].name",
        "x-enum-extra-values": [{"value": 0, "label": "No group (friends only)"}]
      },
      "split_equally": {"type": "boolean", "default": false, "description": "If true, evenly split among all members of group_id (group required)"},
      "users": {
        "type": "array",
        "description": "Custom split — required when split_equally is false. Sum of paid_share must equal cost; sum of owed_share must equal cost.",
        "items": {
          "type": "object",
          "properties": {
            "user_id": {"type": "integer"},
            "first_name": {"type": "string"},
            "last_name": {"type": "string"},
            "email": {"type": "string", "format": "email"},
            "paid_share": {"type": "string", "format": "decimal-string"},
            "owed_share": {"type": "string", "format": "decimal-string"}
          }
        }
      }
    },
    "required": ["cost", "description"]
  }
  ```
- **Returns:** `{ expenses: [{...}], errors: {} }`

### `splitwise.update_expense`
- **Description:** Edit an existing expense (same params as create plus `expense_id`).
- **HTTP:** `POST /update_expense/{expense_id}`
- **Parameter schema:** add `expense_id` (required); all create fields optional.
- **Returns:** `{ expenses: [...], errors }`

### `splitwise.delete_expense`
- **Description:** Delete an expense. Destructive.
- **HTTP:** `POST /delete_expense/{expense_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"expense_id": {"type": "integer"}}, "required": ["expense_id"]}
  ```
- **Returns:** `{ success, errors }`

### `splitwise.undelete_expense`
- **Description:** Restore a deleted expense.
- **HTTP:** `POST /undelete_expense/{expense_id}`
- **Parameter schema:** `{"expense_id": integer, required}`
- **Returns:** `{ success, errors }`

### `splitwise.list_comments`
- **Description:** Read comments on an expense.
- **HTTP:** `GET /get_comments?expense_id={id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"expense_id": {"type": "integer"}}, "required": ["expense_id"]}
  ```
- **Returns:** `{ comments: [{id, content, user: {id, first_name}, comment_type, relation_type, relation_id, created_at, deleted_at}] }`

### `splitwise.create_comment`
- **Description:** Add a comment to an expense.
- **HTTP:** `POST /create_comment`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"expense_id": {"type": "integer"}, "content": {"type": "string"}}, "required": ["expense_id", "content"]}
  ```
- **Returns:** `{ comment: {...} }`

### `splitwise.delete_comment`
- **Description:** Delete a comment from an expense. Destructive.
- **HTTP:** `POST /delete_comment/{comment_id}`
- **Parameter schema:** `{"comment_id": integer, required}` (from `splitwise.list_comments`)
- **Returns:** `{ comment: {...}, errors }`

### `splitwise.list_categories`
- **Description:** Splitwise's category taxonomy (Food, Transport, Utilities, etc.). Resolver feed for `category_id`.
- **HTTP:** `GET /get_categories`
- **Parameter schema:** `{"type": "object"}`
- **Returns:** `{ categories: [{id, name, icon, icon_types, subcategories: [{id, name, icon}]}] }`

### `splitwise.list_currencies`
- **Description:** Currency codes Splitwise supports.
- **HTTP:** `GET /get_currencies`
- **Parameter schema:** `{"type": "object"}`
- **Returns:** `{ currencies: [{currency_code, unit}] }`

### `splitwise.get_notifications`
- **Description:** Recent notifications (new expense, comment, settle-up, etc.).
- **HTTP:** `GET /get_notifications?updated_after={iso}&limit={n}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"updated_after": {"type": "string", "format": "date-time"}, "limit": {"type": "integer", "default": 20, "maximum": 100}}}
  ```
- **Returns:** `{ notifications: [{id, type, created_at, created_by, source: {type, id, url}, image_url, image_shape, content}] }`

## Scope options (OAuth only)

Splitwise OAuth has no scopes. Declare a single virtual:

| Scope | Label | Enables |
|---|---|---|
| `splitwise:full` | Full access (Splitwise does not offer scopes) | all `splitwise.*` capabilities |

## Verify method

**Probe:** `splitwise.get_current_user` (`GET https://secure.splitwise.com/api/v3.0/get_current_user`). Called once via `probe_verify`; no other capability is tried.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify.

**Status mapping:**
- 200 → `verified=true`.
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Two custodian APIs.** `secure.splitwise.com/api/v3.0` is the modern v3. Older v1/v2 endpoints exist but are deprecated; do not use.
- **Currency:** strings, ISO 4217. Per platform convention USD-only is the policy v1 stance, but the API itself supports multi-currency. Document the gap; the agent may surface "your group is in EUR; constellation is configured for USD" in messages.
- **Cost / share decimal format:** strings, not numbers. `"23.45"` not `23.45`. The schema uses `decimal-string` per conventions.
- **Split sums.** When `split_equally: false`, the sum of `users[].paid_share` and the sum of `users[].owed_share` MUST each equal `cost` exactly (string compare). Splitwise validates server-side; the adapter should NOT auto-balance.
- **`group_id: 0`** is the magic value for "non-group friend expense". The resolver UX above surfaces it as an extra value.
- **Receipts.** Attaching a receipt requires `multipart/form-data` upload with a `receipt` file part. Out of scope for v1; agents pass a URL via `details` instead.
- **Rate limits:** undocumented but generous (~1000/hour observed). 429 with `Retry-After`.
- **No refresh tokens.** Long-lived bearer; treat 401 as terminal.
- **Categories are nested.** `list_categories` returns top-level categories with `subcategories[]`. The resolver should flatten with `parent / child` labels for clarity (adapter merges in postprocessing).
- **Notifications are HTML-rendered** in the `content` field. Strip if the agent wants plain text.
- **No webhooks.** Polling `get_notifications` is the only push surrogate.
- **No idempotency keys.** Splitwise has no idempotency header or field on writes, so `create_expense` and `record_payment` cannot be deduplicated server-side. These calls only record debts; they do not move money.
- **Not exposed:** the `password` field of `update_user` (credential write), and receipt upload on `create_expense`/`update_expense` (multipart file part).

## Roadmap

- **`splitwise.record_payment` wrapper** around `create_expense` with `payment: true` — most common write the agent will do; ergonomics win.
