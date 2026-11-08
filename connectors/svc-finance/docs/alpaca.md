# Alpaca Connector Spec

**Provider ID:** `alpaca`
**Category:** `CategoryFinance`
**Auth flow:** `FlowAPIKey`

## Summary

Trade US equities, options and crypto on Alpaca's Trading API v2 and read
Alpaca's Market Data API. Exposes account inspection and configuration,
activities and portfolio history, order placement / replace / cancel,
position close and options exercise, assets and option contracts,
watchlists, market clocks and calendars, crypto funding (wallets,
transfers, whitelisted withdrawal addresses), short-sale locates, and
stock / option / crypto / fixed income market data, screeners, news and
corporate actions. Paper and live environments are both reachable from
the same credentials; paper is the default for safety.

## Provider config

```go
"alpaca": {
    ID:          "alpaca",
    DisplayName: "Alpaca",
    Description: "Trade stocks and crypto via Alpaca",
    Category:    CategoryFinance,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "api_key", HelpText: "The key and secret must come from the same environment (Paper or Live).", DocURL: "https://app.alpaca.markets/account/profile#key"},
        {Name: "secret_key", DocURL: "https://app.alpaca.markets/account/profile#key"},
    },
},
```

## Auth setup

No operator setup. Users generate an API key + secret at
https://app.alpaca.markets/account/profile#key. Paper and Live keys are
**not** interchangeable — both come from the same UI but the user picks the
environment toggle first. The adapter routes to `paper-api.alpaca.markets`
by default and `api.alpaca.markets` when `environment=live` is passed via
params or credentials.

## Capabilities

| Capability | Endpoint | Description | Scope | Required params | Destructive |
|---|---|---|---|---|---|
| `alpaca.get_account` | `GET /v2/account` | Fetch account details (cash, equity, buying power) | `alpaca_read` | - | n |
| `alpaca.list_positions` | `GET /v2/positions` | List open positions | `alpaca_read` | - | n |
| `alpaca.get_position` | `GET /v2/positions/{symbol}` | Fetch a single position by symbol | `alpaca_read` | `symbol` | n |
| `alpaca.list_orders` | `GET /v2/orders` | List orders | `alpaca_read` | - | n |
| `alpaca.get_order` | `GET /v2/orders/{id}` | Fetch a single order | `alpaca_read` | `order_id` | n |
| `alpaca.place_order` | `POST /v2/orders` | Place an order | `alpaca_trade` | `symbol`, `side` | y |
| `alpaca.cancel_order` | `DELETE /v2/orders/{id}` | Cancel a single open order | `alpaca_trade` | `order_id` | y |
| `alpaca.cancel_all_orders` | `DELETE /v2/orders` | Cancel ALL open orders | `alpaca_trade` | - | y |
| `alpaca.get_clock` | `GET /v2/clock` | Get the market clock (is_open + next open/close) | `alpaca_read` | - | n |
| `alpaca.get_calendar` | `GET /v2/calendar` | Get the trading calendar for a date range | `alpaca_read` | - | n |
| `alpaca.get_account_configurations` | `GET /v2/account/configurations` | Get account configuration flags (shorting, margin, options level) | `alpaca_read` | - | n |
| `alpaca.update_account_configurations` | `PATCH /v2/account/configurations` | Update account configuration flags such as shorting or margin multiplier | `alpaca_account_settings` | `confirm` | y |
| `alpaca.get_account_activities` | `GET /v2/account/activities[/{type}]` | List account activities such as fills, dividends and transfers | `alpaca_read` | - | n |
| `alpaca.get_portfolio_history` | `GET /v2/account/portfolio/history` | Get equity and profit/loss time series for the account | `alpaca_read` | - | n |
| `alpaca.get_order_by_client_order_id` | `GET /v2/orders:by_client_order_id` | Fetch a single order by the client_order_id it was placed with | `alpaca_read` | `client_order_id` | n |
| `alpaca.replace_order` | `PATCH /v2/orders/{id}` | Replace an open order with new quantity, prices or time in force | `alpaca_trade` | `order_id`, `client_order_id` | y |
| `alpaca.place_multi_leg_order` | `POST /v2/orders` (`order_class=mleg`) | Place a multi-leg options order (spread, straddle, condor) that fills as one unit | `alpaca_trade` | `legs`, `qty`, `client_order_id` | y |
| `alpaca.close_position` | `DELETE /v2/positions/{symbol}` | Close all or part of one open position with a market order | `alpaca_trade` | `symbol` | y |
| `alpaca.close_all_positions` | `DELETE /v2/positions` | Liquidate every open position with market orders | `alpaca_trade` | `confirm` | y |
| `alpaca.exercise_option` | `POST /v2/positions/{id}/exercise` | Exercise a held option contract now instead of waiting for expiry | `alpaca_trade` | `symbol_or_contract_id` | y |
| `alpaca.do_not_exercise_option` | `POST /v2/positions/{id}/do-not-exercise` | Opt out of automatic exercise for a held options position | `alpaca_trade` | `symbol_or_contract_id` | y |
| `alpaca.list_assets` | `GET /v2/assets` | List assets available to trade or query | `alpaca_read` | - | n |
| `alpaca.get_asset` | `GET /v2/assets/{id}` | Fetch one asset by symbol or asset ID | `alpaca_read` | `symbol_or_asset_id` | n |
| `alpaca.list_option_contracts` | `GET /v2/options/contracts` | Search option contracts by underlying, expiry, strike and type | `alpaca_read` | - | n |
| `alpaca.get_option_contract` | `GET /v2/options/contracts/{id}` | Fetch one option contract by symbol or contract ID | `alpaca_read` | `symbol_or_id` | n |
| `alpaca.list_watchlists` | `GET /v2/watchlists` | List watchlist names and IDs, without their symbols | `alpaca_read` | - | n |
| `alpaca.get_watchlist` | `GET /v2/watchlists/{id} or :by_name` | Fetch a watchlist and its assets by ID or name | `alpaca_read` | - | n |
| `alpaca.create_watchlist` | `POST /v2/watchlists` | Create a named list of symbols to track, optionally seeded with symbols | `alpaca_trade` | `name` | y |
| `alpaca.update_watchlist` | `PUT /v2/watchlists/{id} or :by_name` | Rename a watchlist or replace its symbols | `alpaca_trade` | - | y |
| `alpaca.add_watchlist_symbol` | `POST /v2/watchlists/{id} or :by_name` | Append a symbol to the end of a watchlist by ID or name | `alpaca_trade` | `symbol` | y |
| `alpaca.remove_watchlist_symbol` | `DELETE /v2/watchlists/{id}/{symbol}` | Remove one symbol from a watchlist | `alpaca_trade` | `watchlist_id`, `symbol` | y |
| `alpaca.delete_watchlist` | `DELETE /v2/watchlists/{id} or :by_name` | Delete a watchlist by ID or name | `alpaca_trade` | - | y |
| `alpaca.get_market_clock` | `GET /v3/clock` | Get current phase and next open/close for one or more markets | `alpaca_read` | - | n |
| `alpaca.get_market_calendar` | `GET /v3/calendar/{market}` | Get trading days and session times for one market | `alpaca_read` | `market` | n |
| `alpaca.list_crypto_wallets` | `GET /v2/wallets` | List existing crypto deposit wallets and their addresses | `alpaca_read` | - | n |
| `alpaca.get_or_create_crypto_wallet` | `GET /v2/wallets?asset=` | Get the deposit wallet for a crypto asset, creating one if none exists | `alpaca_crypto_funding` | `asset` | y |
| `alpaca.list_crypto_transfers` | `GET /v2/wallets/transfers` | List crypto deposits and withdrawals | `alpaca_read` | - | n |
| `alpaca.get_crypto_transfer` | `GET /v2/wallets/transfers/{id}` | Fetch one crypto deposit or withdrawal | `alpaca_read` | `transfer_id` | n |
| `alpaca.list_whitelisted_addresses` | `GET /v2/wallets/whitelists` | List whitelisted crypto withdrawal addresses | `alpaca_read` | - | n |
| `alpaca.create_whitelisted_address` | `POST /v2/wallets/whitelists` | Whitelist a crypto withdrawal address (usable after 24 hours) | `alpaca_crypto_funding` | `address`, `asset` | y |
| `alpaca.delete_whitelisted_address` | `DELETE /v2/wallets/whitelists/{id}` | Remove a whitelisted crypto withdrawal address | `alpaca_crypto_funding` | `whitelisted_address_id` | y |
| `alpaca.update_whitelisted_address_travel_rule` | `PATCH /v2/wallets/whitelists/{id}/travel-rule-info` | Update travel rule details on a whitelisted crypto address | `alpaca_crypto_funding` | `whitelisted_address_id`, `travel_rule_info` | y |
| `alpaca.estimate_crypto_transfer_fee` | `GET /v2/wallets/fees/estimate` | Estimate the network fee for a proposed crypto withdrawal | `alpaca_read` | `asset`, `from_address`, `to_address`, `amount` | n |
| `alpaca.search_vasps` | `GET /v2/wallets/travel-rule/vasps` | Search crypto exchanges (VASPs) for travel rule reporting | `alpaca_read` | - | n |
| `alpaca.list_locates` | `GET /v1/locates` | List short-sale locate requests (live accounts only) | `alpaca_read` | - | n |
| `alpaca.create_locate` | `POST /v1/locates` | Request a short-sale locate and pay its fee (live accounts only) | `alpaca_trade` | `symbol`, `qty`, `idempotency_key` | y |
| `alpaca.get_locate` | `GET /v1/locates/{id}` | Fetch the status, quantity and fee of one short-sale locate | `alpaca_read` | `locate_id` | n |
| `alpaca.get_locate_quotes` | `GET /v1/locates/quotes` | Quote locate availability and fee for symbols (live accounts only) | `alpaca_read` | `symbols` | n |
| `alpaca.get_stock_bars` | `GET /v2/stocks/bars` | Historical OHLCV bars for stocks | `alpaca_market_data` | `symbols`, `timeframe` | n |
| `alpaca.get_stock_quotes` | `GET /v2/stocks/quotes` | Historical bid/ask quotes for stocks | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_stock_trades` | `GET /v2/stocks/trades` | Historical trades for stocks | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_stock_auctions` | `GET /v2/stocks/auctions` | Historical opening and closing auction prints for stocks | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_latest_stock_bar` | `GET /v2/stocks/bars/latest` | Latest minute bar for each stock symbol | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_latest_stock_quote` | `GET /v2/stocks/quotes/latest` | Latest bid/ask quote for each stock symbol | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_latest_stock_trade` | `GET /v2/stocks/trades/latest` | Latest trade for each stock symbol | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_stock_snapshots` | `GET /v2/stocks/snapshots` | Latest trade, quote, minute bar and daily bars for each stock symbol | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_stock_condition_codes` | `GET /v2/stocks/meta/conditions/{ticktype}` | Map of stock trade or quote condition codes to descriptions | `alpaca_market_data` | `ticktype`, `tape` | n |
| `alpaca.get_stock_exchange_codes` | `GET /v2/stocks/meta/exchanges` | Map of stock exchange codes to exchange names | `alpaca_market_data` | - | n |
| `alpaca.get_option_bars` | `GET /v1beta1/options/bars` | Historical OHLCV bars for option contracts | `alpaca_market_data` | `symbols`, `timeframe` | n |
| `alpaca.get_option_trades` | `GET /v1beta1/options/trades` | Historical trades for option contracts | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_latest_option_quote` | `GET /v1beta1/options/quotes/latest` | Latest bid/ask quote for each option contract | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_latest_option_trade` | `GET /v1beta1/options/trades/latest` | Latest trade for each option contract | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_option_snapshots` | `GET /v1beta1/options/snapshots` | Latest trade, quote and greeks for each option contract | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_option_chain` | `GET /v1beta1/options/snapshots/{underlying_symbol}` | Snapshots for every option contract on an underlying symbol | `alpaca_market_data` | `underlying_symbol` | n |
| `alpaca.get_option_condition_codes` | `GET /v1beta1/options/meta/conditions/{ticktype}` | Map of option trade or quote condition codes to descriptions | `alpaca_market_data` | `ticktype` | n |
| `alpaca.get_option_exchange_codes` | `GET /v1beta1/options/meta/exchanges` | Map of option exchange codes to exchange names | `alpaca_market_data` | - | n |
| `alpaca.get_crypto_bars` | `GET /v1beta3/crypto/{loc}/bars` | Historical OHLCV bars for crypto pairs | `alpaca_market_data` | `symbols`, `timeframe` | n |
| `alpaca.get_crypto_quotes` | `GET /v1beta3/crypto/{loc}/quotes` | Historical bid/ask quotes for crypto pairs | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_crypto_trades` | `GET /v1beta3/crypto/{loc}/trades` | Historical trades for crypto pairs | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_latest_crypto_bar` | `GET /v1beta3/crypto/{loc}/latest/bars` | Latest minute bar for each crypto pair | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_latest_crypto_quote` | `GET /v1beta3/crypto/{loc}/latest/quotes` | Latest bid/ask quote for each crypto pair | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_latest_crypto_trade` | `GET /v1beta3/crypto/{loc}/latest/trades` | Latest trade for each crypto pair | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_latest_crypto_orderbook` | `GET /v1beta3/crypto/{loc}/latest/orderbooks` | Latest order book for each crypto pair | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_crypto_snapshots` | `GET /v1beta3/crypto/{loc}/snapshots` | Latest trade, quote, bars and order book for each crypto pair | `alpaca_market_data` | `symbols` | n |
| `alpaca.get_latest_fixed_income_prices` | `GET /v1beta1/fixed_income/latest/prices` | Latest prices for bonds and treasuries by ISIN | `alpaca_market_data` | `isins` | n |
| `alpaca.get_latest_fixed_income_quotes` | `GET /v1beta1/fixed_income/latest/quotes` | Latest bid/ask quotes for bonds and treasuries by ISIN | `alpaca_market_data` | `isins` | n |
| `alpaca.get_most_active_stocks` | `GET /v1beta1/screener/stocks/most-actives` | Most active stocks today by volume or trade count | `alpaca_market_data` | - | n |
| `alpaca.get_top_movers` | `GET /v1beta1/screener/{market_type}/movers` | Top gaining and losing stocks or crypto today | `alpaca_market_data` | `market_type` | n |
| `alpaca.get_news` | `GET /v1beta1/news` | News articles, optionally filtered by symbol | `alpaca_market_data` | - | n |
| `alpaca.list_corporate_actions` | `GET /v1/corporate-actions` | Corporate actions such as splits, dividends and mergers | `alpaca_market_data` | - | n |

Every Trading API capability accepts an `environment` param (`paper`
default, or `live`). Market data capabilities always call
`data.alpaca.markets`, which accepts keys from either environment.

## Scope options

Alpaca uses static API key + secret pairs, so these "scopes" are connector
side consent groups. Alpaca itself doesn't enforce them, and every
capability declares `required_scopes: []`.

| Scope | Default | Covers |
|---|---|---|
| `alpaca_read` | yes | Account, activities, history, orders, positions, assets, option contracts, watchlists, clocks, calendars, crypto funding reads, locate reads |
| `alpaca_trade` | no | Place / replace / cancel orders, multi-leg options orders, close positions, exercise options, watchlist writes, create locates |
| `alpaca_account_settings` | no | `update_account_configurations` |
| `alpaca_crypto_funding` | no | Deposit wallet creation, whitelisted withdrawal address create / delete / travel rule update |
| `alpaca_market_data` | yes | Every `data.alpaca.markets` capability |

## Verify method

**Probe:** `alpaca.get_account` (`GET /v2/account`), run once through `probe_verify` against the stored `environment` (paper by default). No other capability is tried.

**Credentials exercised:** the stored `APCA-API-KEY-ID` and `APCA-API-SECRET-KEY` headers.

**Status mapping:**
- 200 → `verified=true`.
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 429 → `RATE_LIMITED` (transient; Alpaca returns `X-RateLimit-Reset`).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** none. `/v2/account` shows both that the key is valid and that trading is enabled.

## Provider notes

- **Header auth.** `APCA-API-KEY-ID` and `APCA-API-SECRET-KEY` headers, not
  Bearer.
- **Three base URLs**: live `api.alpaca.markets`, paper
  `paper-api.alpaca.markets`, market data `data.alpaca.markets`. The
  trading host is selected by the `environment` param (preferred) or by
  storing `environment` in the credentials blob. Default `paper`.
- **Numeric vs string fields.** Order params accept both (`qty`, `notional`,
  `limit_price`, etc.); prices and quantities are sent as strings.
- **Bracket orders.** Use `order_class=bracket|oco|oto` with `take_profit` /
  `stop_loss` nested objects.
- **Multi-leg options.** `place_multi_leg_order` sends `order_class=mleg`
  with 2 to 4 `legs` and no top-level `symbol` or `side`. Single-leg
  options orders go through `place_order` with `position_intent`.
- **No replay on closes.** `close_position`, `close_all_positions` and
  `exercise_option` have no dedup token, so they run with retries off. A
  5xx or dropped connection comes back as a retryable `UPSTREAM_ERROR`;
  check `list_positions` before calling again.
- **Dedup tokens.** `replace_order` and `place_multi_leg_order` always
  send a `client_order_id` and
  `create_locate` always sends an `Idempotency-Key`. Both are generated
  (UUID4) when the caller omits them. `create_locate` returns the key it
  used so a caller can retry safely.
- **Confirm flags.** `close_all_positions` and
  `update_account_configurations` require `confirm=true`. They have no
  other required param, and the flag keeps a zero-argument probe away
  from them.
- **Watchlists by name.** `get_watchlist`, `update_watchlist`,
  `add_watchlist_symbol` and `delete_watchlist` take `watchlist_id` or
  `watchlist_name` (the `:by_name` endpoints).
- **Wallet creation.** `GET /v2/wallets` with an `asset` that has no
  wallet yet makes Alpaca create a deposit address. That form is
  `get_or_create_crypto_wallet` in the `alpaca_crypto_funding` scope;
  `list_crypto_wallets` never sends `asset`. The deprecated `network`
  param is not exposed; use `chain`.
- **Account activities.** With `activity_type` set the adapter calls
  `/v2/account/activities/{type}` and drops `activity_types`; `category`
  with `activity_type` is rejected as `BAD_REQUEST`.
- **Locates** are live only; paper returns an error.
- **Path safety.** Every path segment built from params is
  percent-encoded, so `BTC/USD` becomes `BTC%2FUSD` and `..` cannot
  climb out of the route.
- **Pagination.** Market data, option contracts, locates, news and
  corporate actions return `next_page_token`; pass it back as
  `page_token`. `get_account_activities` returns the last activity ID as
  `next_page_token` when the page is full.
- **Market data entitlements.** Free plans get IEX stock data and the
  `indicative` options feed. Asking for `sip` or `opra` without a
  subscription returns 403, surfaced as `INVALID_TOKEN`. Auctions only
  accept `sip`.

## Not covered

- **Money movement.** ACH transfers and crypto withdrawals live on
  Alpaca's Broker API (`/v1/accounts/{account_id}/transfers`, ...), which
  requires Broker partner onboarding and a different credential model.
  The Trading API reference documents no withdrawal endpoint.
- **Tokenization** (`/v2/tokenization/*`) is for Authorized Participants
  only.
- **Legacy corporate action announcements**
  (`/v2/corporate_actions/announcements`) are deprecated; use
  `list_corporate_actions`.
- **Single-symbol stock data routes** (`/v2/stocks/{symbol}/...`) return
  the same data as the multi-symbol routes already covered.
- **Logos** (`/v1beta1/logos/{symbol}`) return binary images.
- **SSE and websocket streams** (activity events, corporate action
  events, `trade_updates`, market data streams).
- **OAuth / Connect** (`/v1/oauth2/token`) is a different auth flow.
