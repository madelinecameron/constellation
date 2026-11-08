# Coinbase Connector Spec

**Provider ID:** `coinbase`
**Category:** `CategoryFinance`
**Auth flow:** `FlowAPIKey`

## Summary

Trade on Coinbase Advanced Trade (v3). Covers accounts, products and market
data, orders (place, preview, edit, cancel, close futures positions), fills,
portfolios, US futures (balances, positions, sweeps, intraday margin), fee
summary, converts, payment methods and key permissions. Also covers the
Coinbase App (v2) API on the same host: wallets, receive addresses, crypto
sends, fiat deposits and withdrawals, and the public currency, exchange rate
and price data. Auth uses Coinbase
Developer Platform (CDP) keys: a UUID-shaped key name plus a PEM private
key (Ed25519 or ECDSA P-256), signed into a JWT per-request.

## Provider config

```go
"coinbase": {
    ID:          "coinbase",
    DisplayName: "Coinbase",
    Description: "Trade crypto and view accounts on Coinbase Advanced Trade",
    Category:    CategoryFinance,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "key_name", Label: "Key name", HelpText: "Looks like organizations/<org-id>/apiKeys/<uuid>. Coinbase shows it as 'Key name' when you create the key.", DocURL: "https://portal.cdp.coinbase.com/projects/api-keys"},
        {Name: "private_key", Label: "Private key", HelpText: "Paste the full PEM block including the BEGIN PRIVATE KEY and END PRIVATE KEY lines. Ed25519 or ECDSA P-256.", DocURL: "https://portal.cdp.coinbase.com/projects/api-keys", Secret: true, Multiline: true},
    },
},
```

## Auth setup

User-issued at https://portal.cdp.coinbase.com/projects/api-keys.

1. Create a project key. Coinbase issues both fields:
   `key_name` (e.g. `organizations/<org>/apiKeys/<uuid>`) and a PEM private key.
2. Paste the **entire PEM block** (with `BEGIN`/`END` headers) into
   `private_key`. The adapter auto-detects Ed25519 vs ECDSA P-256 from the
   parsed key and signs with `EdDSA` or `ES256` accordingly.
3. Permissions (view / trade / transfer) are set on the key in the CDP UI.

The legacy HMAC scheme (`CB-ACCESS-KEY` / `CB-ACCESS-SIGN`) is no longer
supported for new keys — every credential issued via CDP today is a JWT-style
key.

## Capabilities

| Capability | Description | Required scopes | Params | Destructive |
|---|---|---|---|---|
| `coinbase.list_accounts` | List Coinbase Advanced Trade accounts | `coinbase_read` | `limit`, `cursor` | n |
| `coinbase.get_account` | Fetch a single account by UUID | `coinbase_read` | `account_uuid` (req) (x-enum-from: list_accounts) | n |
| `coinbase.list_products` | List trading products | `coinbase_read` | `limit`, `offset`, `product_type`, `product_ids[]`, `contract_expiry_type`, `expiring_contract_status`, `get_tradability_status`, `get_all_products`, `products_sort_order`, `futures_underlying_type`, `cursor` | n |
| `coinbase.get_product_book` | Get the order book for a product | `coinbase_read` | `product_id` (req), `limit`, `aggregation_price_increment` | n |
| `coinbase.list_orders` | List historical orders | `coinbase_read` | `product_id` (x-enum-from: list_products), `order_status`, `start_date`, `end_date`, `limit`, `cursor`, `order_ids[]`, `product_ids[]` (x-enum-from: list_products), `product_type`, `order_side`, `order_types[]`, `time_in_forces[]`, `asset_filters[]`, `contract_expiry_type`, `order_placement_source`, `sort_by` | n |
| `coinbase.create_order` | Place an order | `coinbase_trade` | `client_order_id` (req), `product_id` (req) (x-enum-from: list_products), `side` (req), `order_configuration` (req), `leverage`, `margin_type`, `attached_order_configuration`, `cost_basis_method`, `preview_id`, `sor_preference` | y |
| `coinbase.cancel_orders` | Cancel one or more orders | `coinbase_trade` | `order_ids[]` (req) (x-enum-from: list_orders) | y |
| `coinbase.get_product` | Get a product with its current price and 24h stats | `coinbase_read` | `product_id` (req) (x-enum-from: list_products), `get_tradability_status` | n |
| `coinbase.get_best_bid_ask` | Get the best bid and ask for one or more products | `coinbase_read` | `product_ids[]` (x-enum-from: list_products) | n |
| `coinbase.get_product_candles` | Get historical price candles for a product | `coinbase_read` | `product_id` (req) (x-enum-from: list_products), `start` (req), `end` (req), `granularity` (req), `limit` | n |
| `coinbase.get_market_trades` | Get recent market trades and best bid/ask for a product | `coinbase_read` | `product_id` (req) (x-enum-from: list_products), `limit`, `start`, `end` | n |
| `coinbase.get_order` | Get a single order by ID | `coinbase_read` | `order_id` (req) (x-enum-from: list_orders), `client_order_id` | n |
| `coinbase.list_fills` | List fills (executed trades) for your orders | `coinbase_read` | `order_ids[]` (x-enum-from: list_orders), `trade_ids[]`, `product_ids[]` (x-enum-from: list_products), `product_types[]`, `order_types[]`, `order_side`, `asset_filters[]`, `start_sequence_timestamp`, `end_sequence_timestamp`, `sort_by`, `limit`, `cursor` | n |
| `coinbase.preview_order` | Preview an order's fees and size without placing it | `coinbase_read` | `product_id` (req) (x-enum-from: list_products), `side` (req), `order_configuration` (req), `leverage`, `margin_type`, `attached_order_configuration`, `cost_basis_method` | n |
| `coinbase.edit_order` | Change the price and size of an open limit order | `coinbase_trade` | `order_id` (req) (x-enum-from: list_orders), `price` (req), `size` (req), `stop_price`, `attached_order_configuration`, `cancel_attached_order` | y |
| `coinbase.preview_edit_order` | Preview an order edit without applying it | `coinbase_read` | `order_id` (req) (x-enum-from: list_orders), `price` (req), `size` (req), `stop_price`, `attached_order_configuration`, `cancel_attached_order` | n |
| `coinbase.close_position` | Close an open futures position with a market order | `coinbase_trade` | `client_order_id` (req), `product_id` (req) (x-enum-from: list_futures_positions), `size` | y |
| `coinbase.list_portfolios` | List portfolios with their names, types and UUIDs | `coinbase_read` | `portfolio_type` | n |
| `coinbase.create_portfolio` | Create a new empty portfolio with a name | `coinbase_trade` | `name` (req) | y |
| `coinbase.get_portfolio_breakdown` | Get a portfolio's balances and positions | `coinbase_read` | `portfolio_uuid` (req) (x-enum-from: list_portfolios), `currency` | n |
| `coinbase.edit_portfolio` | Rename a portfolio | `coinbase_trade` | `portfolio_uuid` (req) (x-enum-from: list_portfolios), `name` (req) | y |
| `coinbase.delete_portfolio` | Delete a portfolio; it must hold no funds | `coinbase_trade` | `portfolio_uuid` (req) (x-enum-from: list_portfolios) | y |
| `coinbase.move_portfolio_funds` | Move funds between two of your portfolios | `coinbase_transfer` | `value` (req), `currency` (req), `source_portfolio_uuid` (req) (x-enum-from: list_portfolios), `target_portfolio_uuid` (req) (x-enum-from: list_portfolios) | y |
| `coinbase.get_futures_balance_summary` | Get the US futures account balance summary | `coinbase_read` | none | n |
| `coinbase.list_futures_positions` | List open US futures positions | `coinbase_read` | none | n |
| `coinbase.get_futures_position` | Get an open US futures position | `coinbase_read` | `product_id` (req) (x-enum-from: list_futures_positions) | n |
| `coinbase.schedule_futures_sweep` | Schedule a sweep of futures funds to your USD spot wallet | `coinbase_transfer` | `usd_amount` | y |
| `coinbase.list_futures_sweeps` | List pending and processing futures sweeps | `coinbase_read` | none | n |
| `coinbase.cancel_futures_sweep` | Cancel the pending futures sweep | `coinbase_transfer` | none | y |
| `coinbase.get_intraday_margin_setting` | Get the futures intraday margin setting | `coinbase_read` | none | n |
| `coinbase.set_intraday_margin_setting` | Opt in or out of futures intraday margin | `coinbase_trade` | `setting` (req) | y |
| `coinbase.get_current_margin_window` | Get the current futures margin window | `coinbase_read` | `margin_profile_type` | n |
| `coinbase.get_transaction_summary` | Get your fee tier, 30-day volume and total fees | `coinbase_read` | `product_type`, `contract_expiry_type`, `product_venue` | n |
| `coinbase.create_convert_quote` | Get a quote to convert between two of your accounts | `coinbase_trade` | `from_account` (req) (x-enum-from: list_accounts), `to_account` (req) (x-enum-from: list_accounts), `amount` (req), `trade_incentive_metadata` | y |
| `coinbase.get_convert_trade` | Get a convert trade's status, rates and fees | `coinbase_read` | `trade_id` (req), `from_account` (req) (x-enum-from: list_accounts), `to_account` (req) (x-enum-from: list_accounts) | n |
| `coinbase.commit_convert_trade` | Commit a convert quote and execute the conversion | `coinbase_trade` | `trade_id` (req), `from_account` (req) (x-enum-from: list_accounts), `to_account` (req) (x-enum-from: list_accounts) | y |
| `coinbase.list_payment_methods` | List linked payment methods | `coinbase_read` | none | n |
| `coinbase.get_payment_method` | Get a linked payment method | `coinbase_read` | `payment_method_id` (req) (x-enum-from: list_payment_methods) | n |
| `coinbase.get_api_key_permissions` | Get the permissions granted to this API key | `coinbase_read` | none | n |
| `coinbase.get_server_time` | Get the Coinbase server time | `coinbase_read` | none | n |
| `coinbase.get_current_user` | Get the Coinbase user that owns this API key | `coinbase_read` | none | n |
| `coinbase.list_app_accounts` | List Coinbase App wallets and balances | `coinbase_read` | `limit`, `order`, `starting_after`, `ending_before`, `include_available_to_send` | n |
| `coinbase.get_app_account` | Get a Coinbase App wallet | `coinbase_read` | `account_id` (req) (x-enum-from: list_app_accounts) | n |
| `coinbase.create_address` | Create a crypto receive address for a wallet | `coinbase_receive` | `account_id` (req) (x-enum-from: list_app_accounts), `name`, `network` | y |
| `coinbase.list_addresses` | List receive addresses for a wallet | `coinbase_read` | `account_id` (req) (x-enum-from: list_app_accounts), `limit`, `order`, `starting_after`, `ending_before` | n |
| `coinbase.get_address` | Get a receive address with its network and creation time | `coinbase_read` | `account_id` (req) (x-enum-from: list_app_accounts), `address_id` (req) (x-enum-from: list_addresses) | n |
| `coinbase.list_address_transactions` | List transactions received at an address | `coinbase_read` | `account_id` (req) (x-enum-from: list_app_accounts), `address_id` (req) (x-enum-from: list_addresses), `limit`, `order`, `starting_after`, `ending_before` | n |
| `coinbase.send_money` | Send crypto to a blockchain address or email | `coinbase_transfer` | `account_id` (req) (x-enum-from: list_app_accounts), `to` (req), `amount` (req), `currency` (req), `idem` (req), `network`, `destination_tag`, `description`, `skip_notifications`, `travel_rule_data` | y |
| `coinbase.list_transactions` | List transactions for a wallet | `coinbase_read` | `account_id` (req) (x-enum-from: list_app_accounts), `limit`, `order`, `starting_after`, `ending_before` | n |
| `coinbase.get_transaction` | Get a wallet transaction | `coinbase_read` | `account_id` (req) (x-enum-from: list_app_accounts), `transaction_id` (req) (x-enum-from: list_transactions) | n |
| `coinbase.deposit_funds` | Deposit fiat from a linked bank into a wallet | `coinbase_transfer` | `account_id` (req) (x-enum-from: list_app_accounts), `amount` (req), `currency` (req), `payment_method` (req) (x-enum-from: list_payment_methods), `commit` | y |
| `coinbase.commit_deposit` | Complete a deposit created with commit false | `coinbase_transfer` | `account_id` (req) (x-enum-from: list_app_accounts), `deposit_id` (req) (x-enum-from: list_deposits) | y |
| `coinbase.list_deposits` | List fiat deposits for a wallet | `coinbase_read` | `account_id` (req) (x-enum-from: list_app_accounts), `limit`, `order`, `starting_after`, `ending_before` | n |
| `coinbase.get_deposit` | Get a fiat deposit | `coinbase_read` | `account_id` (req) (x-enum-from: list_app_accounts), `deposit_id` (req) (x-enum-from: list_deposits) | n |
| `coinbase.withdraw_funds` | Withdraw fiat from a wallet to a linked bank | `coinbase_transfer` | `account_id` (req) (x-enum-from: list_app_accounts), `amount` (req), `currency` (req), `payment_method` (req) (x-enum-from: list_payment_methods), `commit` | y |
| `coinbase.commit_withdrawal` | Complete a withdrawal created with commit false | `coinbase_transfer` | `account_id` (req) (x-enum-from: list_app_accounts), `withdrawal_id` (req) (x-enum-from: list_withdrawals) | y |
| `coinbase.list_withdrawals` | List fiat withdrawals for a wallet | `coinbase_read` | `account_id` (req) (x-enum-from: list_app_accounts), `limit`, `order`, `starting_after`, `ending_before` | n |
| `coinbase.get_withdrawal` | Get a fiat withdrawal | `coinbase_read` | `account_id` (req) (x-enum-from: list_app_accounts), `withdrawal_id` (req) (x-enum-from: list_withdrawals) | n |
| `coinbase.list_fiat_currencies` | List fiat currencies Coinbase supports | `coinbase_read` | none | n |
| `coinbase.list_crypto_currencies` | List cryptocurrencies Coinbase supports | `coinbase_read` | none | n |
| `coinbase.get_exchange_rates` | Get exchange rates for a base currency | `coinbase_read` | `currency` | n |
| `coinbase.get_buy_price` | Get the price to buy one unit of a currency | `coinbase_read` | `currency_pair` (req) | n |
| `coinbase.get_sell_price` | Get the price to sell one unit of a currency | `coinbase_read` | `currency_pair` (req) | n |
| `coinbase.get_spot_price` | Get the spot price of a currency | `coinbase_read` | `currency_pair` (req), `date` | n |

## Scope options

Connector-side consent groups. Each maps to a CDP key permission set on
Coinbase's side (`view`, `trade`, `transfer`, `receive`); a capability fails with
`INVALID_TOKEN` when the key lacks the matching permission.

- `coinbase_read` (default): View Coinbase accounts, wallets, orders, transfers, portfolios, prices. 45 capabilities.
- `coinbase_trade` (opt-in): Place, edit, cancel orders; convert assets; manage portfolios. 10 capabilities.
- `coinbase_transfer` (opt-in): Move funds: portfolios, futures sweeps, sends, deposits, withdrawals. 8 capabilities.
- `coinbase_receive` (opt-in): Create crypto receive addresses. 1 capability.

## Verify method

**Probe:** `coinbase.list_accounts` with `limit=1`
(`GET /api/v3/brokerage/accounts`), called once via `probe_verify`. No other
capability is tried.

**Credentials exercised:** the stored CDP API key (`key_name` + `private_key`) used to mint a fresh JWT per request (EdDSA for Ed25519 keys, ES256 for P-256 keys), sent as `Authorization: Bearer <jwt>` (NOT a static bearer — the JWT is regenerated each call with a 2-minute exp).

**Status mapping:**
- 200 → `verified=true` (response always contains at least the default fiat wallet for a valid key).
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect" (bad key name/private key, or system clock skew breaking JWT exp validation).
- 403 → `INVALID_TOKEN` (key valid but scope reduced).
- 429 → `RATE_LIMITED` (transient; Coinbase enforces per-second and per-hour quotas).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** `get_api_key_permissions` shows which of view / trade / transfer the key holds. The JWT minting path is the credential-rot canary — bad clock or malformed PEM key surface here before any real call.

## Provider notes

- **JWT-per-request.** Each call mints a fresh JWT with claims
  `{ sub: kid, iss: "cdp", nbf, exp (≤ nbf+120s), uri: "{METHOD} {host}{path}" }`
  and `{ alg, kid, typ: "JWT", nonce }` in the header. `uri` excludes the
  query string.
- **Algorithm autodetect.** Ed25519 → EdDSA, EC P-256 → ES256. PEM gets
  parsed via `cryptography`; bad PEMs raise `INVALID_TOKEN`.
- **`JWT_TTL_SECONDS = 120`** — short-lived; no JWT cache, no risk of stale
  signatures across long-running requests.
- **No batch cancel cap** documented in the schema, but Coinbase's
  `batch_cancel` endpoint accepts up to 100 IDs per call.
- **No off-platform withdrawals on Advanced Trade.** The Advanced Trade
  REST surface has no `withdraw` endpoint. `move_portfolio_funds` is
  portfolio-to-portfolio only and stays inside the account.
- **Idempotency.** `create_order` and `close_position` require
  `client_order_id`; Coinbase returns the first order when an ID repeats.
- **Path segments** built from params are percent-encoded, and values with
  `/`, `?`, `#` or dot segments are rejected before signing.
- **Coinbase App (v2) needs an ECDSA key.** Coinbase App endpoints reject
  Ed25519 CDP keys; Advanced Trade accepts both. v2 lists paginate with
  `limit` (max 100), `order`, `starting_after` and `ending_before`; the
  adapter returns `has_next` and `next_starting_after` parsed from
  `pagination.next_uri`.
- **Sends** require `idem`, a lowercase UUID4 the caller generates and
  reuses on retry. Coinbase returns the first transaction when an `idem`
  repeats; a call without one is rejected with `BAD_REQUEST`.
- **Deposits and withdrawals** default to `commit: false`, so nothing moves
  until `commit_deposit` / `commit_withdrawal` runs. Create and commit
  responses come back under `transfer`; list and show use `data`.
- **No automatic retries on non-idempotent POSTs.** Coinbase has no
  idempotency key for deposits, withdrawals, commits, `create_portfolio` or
  `move_portfolio_funds`, so these are sent once. A 5xx or timeout surfaces
  as `UPSTREAM_ERROR`; check `list_deposits` / `list_withdrawals` or the
  portfolio breakdown before trying again.
- **`list_orders`** sends `product_ids` and `order_status` as repeated
  query keys. `product_id` is folded into `product_ids`; `order_status`
  takes one status or a list.
- **`create_address`** needs the key's `receive` permission, so it sits in
  its own `coinbase_receive` scope option.
- **Not covered:** the Coinbase App watchlist (OAuth-only scopes), personal
  details (OAuth identity scopes), `/v2/time` (same as `get_server_time`),
  the unauthenticated `/market/*` duplicates of the product
  endpoints, INTX perpetuals (`/intx/*`, retired 2026-10-01), the Global
  Derivatives JSON-RPC gateway (separate host and session token), and
  websocket feeds.
