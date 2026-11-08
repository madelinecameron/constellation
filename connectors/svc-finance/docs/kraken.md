# Kraken Connector Spec

**Provider ID:** `kraken`
**Category:** `CategoryFinance`
**Auth flow:** `FlowAPIKey`

## Summary

Trade and inspect on Kraken: account / trade / extended balances, open,
closed and queried orders, trade history, positions, ledger entries, fee tier,
export reports, batch order placement and cancellation, order amends and
edits, TWAP algo strategies, Earn allocations, subaccounts, Funding (Beta)
deposits, withdrawals and saved addresses, plus public market data (ticker,
OHLC, order books, trades, spreads, assets, pairs, system status). Auth is
HMAC-SHA512 over `url_path + SHA256(nonce + urlencoded body)` against the
secret.

## Provider config

```go
"kraken": {
    ID:          "kraken",
    DisplayName: "Kraken",
    Description: "Trade on Kraken",
    Category:    CategoryFinance,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "api_key", DocURL: "https://www.kraken.com/u/security/api"},
        {Name: "secret_key", DocURL: "https://www.kraken.com/u/security/api"},
    },
},
```

## Auth setup

User-issued. Generate an API key + secret at
https://www.kraken.com/u/security/api. Kraken keys carry granular
permissions ("Query Funds", "Query Open Orders", "Modify Orders", etc.) —
toggle them at issuance to match the capabilities you want to expose.

## Capabilities

| Capability | Description | Required scopes | Params | Destructive |
|---|---|---|---|---|
| `kraken.get_account_balance` | Retrieve account balances for all assets | `balance` | - | n |
| `kraken.get_trade_balance` | Retrieve trade balance including equity and margin | `balance` | `asset` | n |
| `kraken.get_open_orders` | Retrieve currently open orders | `orders` | `trades`, `userref`, `cl_ord_id`, `consolidate_taker`, `with_cursor`, `limit`, `cursor` | n |
| `kraken.get_closed_orders` | Retrieve closed orders with optional date filtering | `orders` | `start`, `end`, `offset`, `trades`, `userref`, `cl_ord_id`, `closetime`, `consolidate_taker`, `without_count`, `with_cursor`, `cursor` | n |
| `kraken.get_trade_history` | Retrieve trade history with optional type and date filtering | `trades` | `type`, `start`, `end`, `offset`, `pair`, `trades`, `ledgers`, `consolidate_taker`, `without_count`, `with_cursor`, `limit`, `cursor` | n |
| `kraken.get_ledger` | Retrieve ledger entries (deposits, withdrawals, trades, fees) | `ledger` | `asset`, `type`, `start`, `end`, `offset`, `without_count`, `with_cursor`, `cursor` | n |
| `kraken.get_ticker` | Get ticker information for a trading pair | - | `pair` (req) | n |
| `kraken.get_ohlc` | Get OHLC (candlestick) data for a trading pair | - | `pair` (req), `interval`, `since` | n |
| `kraken.get_orderbook` | Get order book (market depth) for a trading pair | - | `pair` (req), `count` | n |
| `kraken.place_order` | Place a new order (market, limit, stop-loss, take-profit) | `orders` | `pair` (req), `type` (req), `ordertype` (req), `volume` (req), `price`, `price2`, `leverage`, `validate` | y |
| `kraken.cancel_order` | Cancel an open order by txid or client order ID | `orders` | `txid` (x-enum-from: get_open_orders), `cl_ord_id` | y |
| `kraken.get_server_time` | Get Kraken's unix and RFC1123 time; use it to check clock drift for nonces | - | - | n |
| `kraken.get_system_status` | Get exchange trading status with upcoming maintenance and incidents | - | - | n |
| `kraken.get_maintenance_schedule` | List scheduled maintenance events in the next 7 days | - | - | n |
| `kraken.get_asset_info` | Get metadata for assets available on Kraken | - | `asset`, `aclass` | n |
| `kraken.get_asset_pairs` | Get tradable pairs with precision, minimums, leverage and status | - | `pair`, `info`, `aclass_base`, `country_code` | n |
| `kraken.get_recent_trades` | Get recent public trades for a trading pair | - | `pair` (req), `since`, `count` | n |
| `kraken.get_recent_spreads` | Get recent top-of-book bid/ask spreads for a trading pair | - | `pair` (req), `since` | n |
| `kraken.get_grouped_orderbook` | Get order book volume aggregated over grouped price levels | - | `pair` (req), `depth`, `grouping` | n |
| `kraken.get_level3_orderbook` | Get the level 3 order book with individual orders at each price | `orders` | `pair` (req), `depth` | n |
| `kraken.get_pre_trade` | Get regulatory pre-trade data: top 10 aggregated price levels | - | `symbol` (req) | n |
| `kraken.get_post_trade` | Get regulatory post-trade data: executed trades on the spot exchange | - | `symbol`, `from_ts`, `to_ts`, `count` | n |
| `kraken.get_extended_balance` | Retrieve balances per asset including credit and amounts held for trades | `balance` | - | n |
| `kraken.get_credit_lines` | Retrieve credit line details for VIP accounts with a credit line | `balance` | - | n |
| `kraken.get_trade_volume` | Retrieve 30-day trading volume and the fee tier per pair | `balance` | `pair`, `fee_schedule` | n |
| `kraken.query_orders` | Retrieve specific open or closed orders by transaction ID | `orders` | `txid` (req) (x-enum-from: get_open_orders), `trades`, `userref`, `cl_ord_id`, `consolidate_taker` | n |
| `kraken.get_order_amends` | Retrieve the audit trail of amends made to an order | `orders` | `order_id` (req) (x-enum-from: get_open_orders) | n |
| `kraken.query_trades` | Retrieve specific trades by trade ID | `trades` | `txid` (req) (x-enum-from: get_trade_history), `trades`, `ledgers` | n |
| `kraken.get_open_positions` | Retrieve open margin positions | `trades` | `txid`, `docalcs`, `consolidation` | n |
| `kraken.query_ledgers` | Retrieve specific ledger entries by ID | `ledger` | `id` (req) (x-enum-from: get_ledger) | n |
| `kraken.get_api_key_info` | Retrieve the connected API key's name, permissions and restrictions | `account` | - | n |
| `kraken.list_wallet_accounts` | List wallet accounts; their IDs are the account_id used by funding calls | `account` | - | n |
| `kraken.add_export` | Request a trades or ledgers export report | `export` | `report` (req), `description` (req), `format`, `fields`, `start`, `end` | y |
| `kraken.get_export_status` | List requested export reports and their processing status | `export` | `report` (req) | n |
| `kraken.remove_export` | Cancel a queued export report or delete a processed one | `export` | `id` (req) (x-enum-from: get_export_status), `type` (req) | y |
| `kraken.amend_order` | Amend an open order's quantity or prices in place, keeping its IDs | `orders` | `txid` (x-enum-from: get_open_orders), `cl_ord_id`, `order_qty`, `display_qty`, `limit_price`, `trigger_price`, `pair`, `post_only`, `deadline` | y |
| `kraken.edit_order` | Replace an open order with new volume or prices (new txid) | `orders` | `txid` (req) (x-enum-from: get_open_orders), `pair` (req), `asset_class`, `volume`, `displayvol`, `price`, `price2`, `oflags`, `userref`, `deadline`, `cancel_response`, `validate` | y |
| `kraken.cancel_all_orders` | Cancel every open order on the account | `orders` | - | y |
| `kraken.cancel_all_orders_after` | Set a dead man's switch that cancels all open orders after a timeout | `orders` | `timeout` (req) | y |
| `kraken.add_order_batch` | Place 2 to 15 orders on one pair in a single request | `orders` | `pair` (req), `orders` (req), `deadline`, `asset_class`, `validate` | y |
| `kraken.cancel_order_batch` | Cancel up to 50 open orders by order ID or client order ID | `orders` | `txids`, `cl_ord_ids` | y |
| `kraken.add_strategy` | Start a TWAP strategy that buys or sells volume evenly over time | `orders` | `strategy_type`, `symbol` (req), `asset_class`, `side` (req), `volume` (req), `ordertype` (req), `price`, `starttm`, `expiretm` (req), `validate` | y |
| `kraken.cancel_strategy` | Cancel a pending or running algo strategy | `orders` | `strategy_id` (req) (x-enum-from: get_open_strategies) | y |
| `kraken.get_open_strategies` | List pending and running algo strategies | `orders` | `strategy_type` | n |
| `kraken.query_strategies` | Retrieve specific algo strategies by ID | `orders` | `strategy_ids` (req) | n |
| `kraken.get_closed_strategies` | List finished, expired and cancelled algo strategies | `orders` | `strategy_type`, `status`, `start`, `end`, `query_time_mode`, `asset_class`, `limit`, `cursor` | n |
| `kraken.list_earn_strategies` | List Earn strategies available to the account with yields and lock terms | `balance` | `asset`, `ascending`, `limit`, `cursor`, `lock_type` | n |
| `kraken.list_earn_allocations` | List funds allocated to Earn strategies and rewards earned | `balance` | `ascending`, `converted_asset`, `hide_zero_allocations` | n |
| `kraken.allocate_earn_funds` | Allocate funds to an Earn strategy (async; check allocate status) | `earn` | `strategy_id` (req) (x-enum-from: list_earn_strategies), `amount` (req) | y |
| `kraken.deallocate_earn_funds` | Deallocate funds from an Earn strategy (async; check deallocate status) | `earn` | `strategy_id` (req) (x-enum-from: list_earn_allocations), `amount` (req) | y |
| `kraken.get_earn_allocate_status` | Check whether the last allocation to an Earn strategy is still pending | `balance` | `strategy_id` (req) (x-enum-from: list_earn_strategies) | n |
| `kraken.get_earn_deallocate_status` | Check whether the last deallocation from an Earn strategy is still pending | `balance` | `strategy_id` (req) (x-enum-from: list_earn_allocations) | n |
| `kraken.create_subaccount` | Create a trading subaccount (master account API key only) | `subaccounts` | `username` (req), `email` (req) | y |
| `kraken.account_transfer` | Move funds between the master account and a subaccount (master key only) | `subaccounts` | `asset` (req), `asset_class`, `amount` (req), `from_account` (req), `to_account` (req) | y |
| `kraken.list_funding_methods` | List deposit or withdrawal methods with fees, minimums and networks | `funding` | `direction` (req), `asset_class`, `asset`, `rebase_multiplier`, `limit`, `cursor`, `account_id` (x-enum-from: list_wallet_accounts) | n |
| `kraken.list_funding_assets` | List assets that can be deposited or withdrawn | `funding` | `direction` (req), `asset_class`, `account_id` (x-enum-from: list_wallet_accounts) | n |
| `kraken.list_funding_networks` | List funding networks and the network groups that share address formats | `funding` | `account_id` (x-enum-from: list_wallet_accounts) | n |
| `kraken.calculate_funding_fees` | Quote the fee for a funding amount; withdrawals also get a 5 minute fee token | `funding` | `method_id` (req) (x-enum-from: list_funding_methods), `amount` (req), `fee_included`, `withdrawal_fee_token`, `rebase_multiplier`, `account_id` (x-enum-from: list_wallet_accounts) | n |
| `kraken.get_deposit_limits` | Get deposit limits per funding method for an asset | `funding` | `asset_class` (req), `asset` (req), `preferred_asset`, `preferred_asset_class`, `account_id` (x-enum-from: list_wallet_accounts) | n |
| `kraken.get_withdrawal_limits` | Get the withdrawable balance and withdrawal limits per method for an asset | `funding` | `asset_class` (req), `asset` (req), `preferred_asset`, `preferred_asset_class`, `account_id` (x-enum-from: list_wallet_accounts) | n |
| `kraken.list_deposits` | List deposits, newest first | `funding` | `asset_class`, `asset`, `method_id` (x-enum-from: list_funding_methods), `network_id` (x-enum-from: list_funding_networks), `network_group_id` (x-enum-from: list_funding_networks), `status`, `start_time`, `end_time`, `rebase_multiplier`, `limit`, `cursor`, `account_id` (x-enum-from: list_wallet_accounts) | n |
| `kraken.list_withdrawals` | List withdrawals, newest first | `funding` | `asset_class`, `asset`, `method_id` (x-enum-from: list_funding_methods), `network_id` (x-enum-from: list_funding_networks), `network_group_id` (x-enum-from: list_funding_networks), `status`, `start_time`, `end_time`, `rebase_multiplier`, `limit`, `cursor`, `account_id` (x-enum-from: list_wallet_accounts) | n |
| `kraken.withdraw` | Withdraw to a saved address; if approval_request_id comes back, it waits for approval | `withdraw` | `method_id` (x-enum-from: list_funding_methods), `network_id` (x-enum-from: list_funding_networks), `address_id` (req) (x-enum-from: list_withdrawal_addresses), `asset_class`, `asset` (req), `amount` (req), `fee_included`, `withdrawal_fee_token`, `max_fee`, `expected_address`, `rebase_multiplier`, `account_id` (x-enum-from: list_wallet_accounts) | y |
| `kraken.cancel_withdrawal` | Cancel a recent withdrawal that Kraken has not processed yet | `withdraw` | `withdrawal_id` (req) (x-enum-from: list_withdrawals), `asset` (req) | y |
| `kraken.list_withdrawal_addresses` | List saved withdrawal addresses usable for a method, network or group | `funding` | `method_id` (x-enum-from: list_funding_methods), `network_id` (x-enum-from: list_funding_networks), `network_group_id` (x-enum-from: list_funding_networks), `limit`, `cursor`, `account_id` (x-enum-from: list_wallet_accounts) | n |
| `kraken.create_withdrawal_address` | Save a crypto withdrawal address; API-saved addresses are verified at once | `withdrawal_addresses` | `method_id` (x-enum-from: list_funding_methods), `network_id` (x-enum-from: list_funding_networks), `network_group_id` (x-enum-from: list_funding_networks), `address` (req), `tag`, `memo`, `name` (req), `description`, `account_id` (x-enum-from: list_wallet_accounts) | y |
| `kraken.update_withdrawal_address` | Rename a saved withdrawal address or change its description | `withdrawal_addresses` | `address_id` (req) (x-enum-from: list_withdrawal_addresses), `name`, `description`, `account_id` (x-enum-from: list_wallet_accounts) | y |
| `kraken.delete_withdrawal_address` | Remove a saved address so it can no longer be used for withdrawals | `withdrawal_addresses` | `address_id` (req) (x-enum-from: list_withdrawal_addresses), `account_id` (x-enum-from: list_wallet_accounts) | y |
| `kraken.claim_deposit_address` | Claim a deposit address for a funding method; list existing ones first | `deposit` | `method_id` (req) (x-enum-from: list_funding_methods), `account_id` (x-enum-from: list_wallet_accounts) | y |
| `kraken.list_deposit_addresses` | List claimed deposit addresses with tags, memos and expiry | `funding` | `method_id` (x-enum-from: list_funding_methods), `network_id` (x-enum-from: list_funding_networks), `asset_class`, `asset`, `limit`, `cursor`, `account_id` (x-enum-from: list_wallet_accounts) | n |

## Scope options

Scope options live as shared constants in `capabilities.py` (`_BALANCE_SCOPE`,
`_ORDERS_SCOPE`, ...) so every capability in a scope carries the same list.

```python
{
    "scope": "balance",
    "label": "View account balances",
    "default": True,
    "capabilities": [
        "kraken.get_account_balance",
        "kraken.get_trade_balance",
        "kraken.get_extended_balance",
        "kraken.get_credit_lines",
        "kraken.get_trade_volume",
        "kraken.list_earn_strategies",
        "kraken.list_earn_allocations",
        "kraken.get_earn_allocate_status",
        "kraken.get_earn_deallocate_status",
    ],
}
{
    "scope": "orders",
    "label": "View and manage orders",
    "default": True,
    "capabilities": [
        "kraken.get_open_orders",
        "kraken.get_closed_orders",
        "kraken.place_order",
        "kraken.cancel_order",
        "kraken.query_orders",
        "kraken.get_order_amends",
        "kraken.get_level3_orderbook",
        "kraken.amend_order",
        "kraken.edit_order",
        "kraken.cancel_all_orders",
        "kraken.cancel_all_orders_after",
        "kraken.add_order_batch",
        "kraken.cancel_order_batch",
        "kraken.add_strategy",
        "kraken.cancel_strategy",
        "kraken.get_open_strategies",
        "kraken.query_strategies",
        "kraken.get_closed_strategies",
    ],
}
{
    "scope": "trades",
    "label": "View trade history",
    "default": True,
    "capabilities": [
        "kraken.get_trade_history",
        "kraken.query_trades",
        "kraken.get_open_positions",
    ],
}
{
    "scope": "ledger",
    "label": "View ledger entries",
    "default": True,
    "capabilities": [
        "kraken.get_ledger",
        "kraken.query_ledgers",
    ],
}
{
    "scope": "account",
    "label": "View API key details and wallet accounts",
    "default": True,
    "capabilities": [
        "kraken.get_api_key_info",
        "kraken.list_wallet_accounts",
    ],
}
{
    "scope": "export",
    "label": "Request and manage trade and ledger export reports",
    "default": False,
    "capabilities": [
        "kraken.add_export",
        "kraken.get_export_status",
        "kraken.remove_export",
    ],
}
{
    "scope": "earn",
    "label": "Move funds into and out of Kraken Earn strategies",
    "default": False,
    "capabilities": [
        "kraken.allocate_earn_funds",
        "kraken.deallocate_earn_funds",
    ],
}
{
    "scope": "funding",
    "label": "View deposit and withdrawal methods, limits, addresses and history",
    "default": True,
    "capabilities": [
        "kraken.list_funding_methods",
        "kraken.list_funding_assets",
        "kraken.list_funding_networks",
        "kraken.calculate_funding_fees",
        "kraken.get_deposit_limits",
        "kraken.get_withdrawal_limits",
        "kraken.list_deposits",
        "kraken.list_withdrawals",
        "kraken.list_withdrawal_addresses",
        "kraken.list_deposit_addresses",
    ],
}
{
    "scope": "deposit",
    "label": "Generate new deposit addresses",
    "default": False,
    "capabilities": ["kraken.claim_deposit_address"],
}
{
    "scope": "withdraw",
    "label": "Withdraw funds to saved addresses and cancel pending withdrawals",
    "default": False,
    "capabilities": ["kraken.withdraw", "kraken.cancel_withdrawal"],
}
{
    "scope": "withdrawal_addresses",
    "label": "Add, rename and delete saved withdrawal addresses",
    "default": False,
    "capabilities": [
        "kraken.create_withdrawal_address",
        "kraken.update_withdrawal_address",
        "kraken.delete_withdrawal_address",
    ],
}
{
    "scope": "subaccounts",
    "label": "Create subaccounts and move funds between master and subaccounts",
    "default": False,
    "capabilities": [
        "kraken.create_subaccount",
        "kraken.account_transfer",
    ],
}
```

Kraken key permissions each scope needs: `funding` needs "Query Funds";
`deposit` needs "Deposit Funds"; `withdraw` needs "Withdraw Funds";
`withdrawal_addresses` needs "Add withdrawal addresses"; `subaccounts` needs
"Withdraw Funds" on a master account key.

Public endpoints (`get_ticker`, `get_ohlc`, `get_orderbook`, `get_server_time`, `get_system_status`, `get_maintenance_schedule`, `get_asset_info`, `get_asset_pairs`, `get_recent_trades`, `get_recent_spreads`, `get_grouped_orderbook`, `get_pre_trade`, `get_post_trade`) declare no scopes / scope_options.

## Not covered

- **Legacy funding endpoints** (`DepositMethods`, `DepositAddresses`,
  `DepositStatus`, `WithdrawMethods`, `WithdrawAddresses`, `WithdrawInfo`,
  `Withdraw`, `WithdrawStatus`, `WalletTransfer`): marked deprecated in
  Kraken's spec. The Funding (Beta) capabilities replace them. `WithdrawCancel`
  is also deprecated but is wrapped as `cancel_withdrawal`, because Funding
  (Beta) has no other way to stop a withdrawal. Moving funds to a Futures
  wallet (`WalletTransfer`) has no replacement here.
- **`account_id` on `/0/private` endpoints**: Kraken documents it as a query
  parameter, but does not say whether the legacy signature covers the query
  string. Only Funding (Beta) capabilities take `account_id` for now.
- **`place_order` optional fields** (`cl_ord_id`, `oflags`, `timeinforce`,
  `stptype`, `reduce_only`, conditional close, ...): held back until the open
  idempotency key change to `place_order` merges, to avoid conflicting edits.
- **`RetrieveExport`**: returns a binary zip archive the JSON contract can't
  carry. Use `get_export_status` and download from Kraken directly.
- **`GetWebSocketsToken`**: only useful for the WebSocket API, and the token is
  a credential.
- **Futures / NFT / OTC**: separate hosts and API keys.

## Verify method

**Probe:** `kraken.get_account_balance` (`POST https://api.kraken.com/0/private/Balance`, signed). One request, no fallback. It needs the key's Query Funds permission and returns `{}` for empty accounts.

**Credentials exercised:** the stored `api_key` in the `API-Key` header AND the `api_secret` used to HMAC-SHA512-sign the nonce + POST body (NOT a Bearer scheme — Kraken uses a signed-request scheme).

**Status mapping (Kraken returns HTTP 200 with body-level errors — must inspect `error[]` in the JSON envelope, not just HTTP status):**
- 200 with `error: []` → `verified=true`.
- 200 with `error: ["EAPI:Invalid key"]` → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 200 with `error: ["EAPI:Invalid signature"]` → `INVALID_TOKEN` (`api_secret` wrong or clock skew).
- 200 with `error: ["EAPI:Invalid nonce"]` → `BAD_REQUEST` with hint "system clock drift" (nonce must be monotonically increasing).
- 200 with `error: ["EAPI:Rate limit exceeded"]` or 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **HTTP 200 even on errors.** Kraken returns 200 with `{ "error": [...] }`
  in the body. Adapter unwraps and maps documented codes to
  `ExecutionError`.
- **HMAC-SHA512 + nonce.** `API-Sign = base64(HMAC_SHA512(secret, url_path
  + SHA256(nonce + urlencoded body)))`. `API-Key` and `API-Sign` headers
  carry the auth. `AddOrderBatch`, `CancelOrderBatch` and `Earn/Strategies`
  send a JSON body instead, signed the same way over `nonce + json_body`.
- **Batch orders get a client order ID.** `add_order_batch` generates a UUID
  `cl_ord_id` for every order that sets neither `userref` nor `cl_ord_id`, and
  returns the IDs per order. They are for matching results to orders, not for
  idempotency: each call generates new IDs, so retrying a batch places the
  orders again. Before retrying, look the orders up with `get_open_orders` or
  `get_closed_orders`. Callers that want a resend to be rejected can set their
  own stable `cl_ord_id` per order; Kraken only rejects a duplicate while the
  first order is still open, so this does not help for market or IOC orders.
- **`get_api_key_info` masks `api_key`** down to its last 4 characters.
- **Funding (Beta) signing.** `/funding/v1/*` and `/funding/v2/*` take
  GET/POST/PUT/DELETE with a JSON body. `API-Sign = base64(HMAC_SHA512(secret,
  path?query + SHA256(nonce + json_body)))`, with an empty body for GET and
  DELETE, and the nonce goes in an `API-Nonce` header. Nested query filters
  are sent as `asset[class]=currency&asset[name]=USDC`. Responses are plain
  JSON objects without the `error`/`result` envelope; errors come back as
  HTTP status codes.
- **Funding scopes.** Pass one of `method_id`, `network_id` or
  `network_group_id`. The adapter rejects more than one, and checks IDs and
  asset names against Kraken's formats before building the path.
- **`list_deposits` status** is sent as a one-value range
  (`status[range][start]=X&status[range][end]=X`).
- **`withdraw` has no idempotency key.** Kraken's Funding API does not take
  one. A resent request reuses its signed nonce and Kraken rejects it, but a
  new call is a new withdrawal, so check `list_withdrawals` before retrying.
  Pass `withdrawal_fee_token` from `calculate_funding_fees` to pin the fee, or
  `max_fee` to cap it. When the response has an `approval_request_id`, Kraken
  parks the withdrawal until the request is approved and cancels it if it is
  not. `create_withdrawal_address` saves addresses that
  Kraken treats as verified at once, so keep the `withdrawal_addresses` scope
  off unless it is needed.
- **`cancel_withdrawal`** calls the legacy `WithdrawCancel` endpoint with the
  `withdrawal_id` from `withdraw` or `list_withdrawals` as Kraken's `refid`.
  It only works while Kraken has not processed the withdrawal yet, and needs
  the "Withdraw Funds" key permission.
- **`account_transfer` has no idempotency key** either; Kraken returns a
  `transfer_id` and `status` to check.
- **Cursor paging.** `get_open_orders`, `get_closed_orders`,
  `get_trade_history` and `get_ledger` switch to cursor paging when
  `with_cursor` or `cursor` is set and return `next_cursor`. `offset` still
  works when cursors are off.
- **Funding (Beta) cursors carry the filters.** Kraken says not to send other
  parameters with a Funding `cursor`. When `cursor` is set, the Funding list
  capabilities send only `cursor` and `account_id` and drop the other filters,
  including `limit`.
- **`ordertype` controls semantics**: `market` / `limit` / `stop-loss` /
  `take-profit` / `stop-loss-limit` / `take-profit-limit`.
- **`validate=true`** runs Kraken's order validator without submitting —
  safe dry-run for `place_order` previews.
- The "scopes" surfaced here (`balance`, `orders`, `trades`, `ledger`)
  align with Kraken's API-key permission toggles but are connector
  conventions; nothing is sent to Kraken.

## Roadmap

- **Per-pair leverage validation** — `place_order` / `edit_order` accept
  `leverage` but the schema doesn't enforce per-pair caps; relies on Kraken
  rejecting bad values.
