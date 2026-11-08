# Binance Connector Spec

**Provider ID:** `binance`
**Category:** `CategoryFinance`
**Auth flow:** `FlowAPIKey`

## Summary

Trade and query Binance Spot (market data, orders, order lists, smart order
routing), the Binance wallet (balances, deposits, withdrawals, transfers,
dust), Convert, Simple Earn (flexible, locked, BFUSD, RWUSD), and cross and
isolated margin (account data, borrow and repay, orders and order lists,
special keys), and sub accounts (master, sub account and managed sub account
balances, transfers, futures positions and API keys), and spot and USD-M
futures algo orders (TWAP and volume participation), and staking (ETH and
WBETH, SOL and BNSOL, on-chain yields, soft staking), flexible crypto loans,
Dual Investment, Binance Pool mining (accounts, workers, earnings,
hashrate resale), US equities with tokenized stock mint and redeem, fiat
deposits and withdrawals, C2C and Pay history, spot referral rebates, gift
cards, and the travel rule endpoints of Binance local entities. Spot routes
support three environments via a per-call `environment` param: `live`
(`api.binance.com`), `us` (`api.binance.us`), and `testnet`
(`testnet.binance.vision`).

## Provider config

```go
"binance": {
    ID:          "binance",
    DisplayName: "Binance",
    Description: "Trade on Binance Spot",
    Category:    CategoryFinance,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "api_key", HelpText: "Enable 'Spot & Margin Trading' on the key if you want to place orders; view-only is the default.", DocURL: "https://www.binance.com/en/my/settings/api-management"},
        {Name: "secret_key", DocURL: "https://www.binance.com/en/my/settings/api-management"},
    },
},
```

## Auth setup

User-issued. Steps:

1. Generate an API key + secret at
   https://www.binance.com/en/my/settings/api-management (or `binance.us`).
2. Pick permissions: read-only by default; toggle the permissions listed
   under Scope options for the scopes you grant.
3. Optionally restrict by IP (the egress IP of the connector pod must be
   allowlisted in that case).

No operator setup; no callback URL — API key flow.

## Capabilities

358 capabilities. Spot routes (`/api/v3`) accept `environment`
(`live`, `us`, `testnet`); every other route lives under `/sapi`, exists
only on `api.binance.com` and takes no `environment` param. A `/sapi` call
fails with `BAD_REQUEST` when the connection's `environment` is `us` or
`testnet`, so it never lands on another exchange. Rows with more
than eight params list the first eight; see `capabilities.py` for the full
schema.

| Capability | Description | Scope option | Params | Destructive |
|---|---|---|---|---|
| `binance.get_account` | Account info + balances | `binance_read` | none | n |
| `binance.list_open_orders` | List open orders (optionally filtered by symbol) | `binance_read` | `symbol` | n |
| `binance.list_all_orders` | List historical orders for a symbol | `binance_read` | `symbol` (req), `order_id`, `start_time`, `end_time`, `limit` | n |
| `binance.get_order` | Fetch a single order | `binance_read` | `symbol` (req), `order_id`, `orig_client_order_id` | n |
| `binance.create_order` | Place a spot order | `binance_trade` | `symbol` (req), `side` (req), `type` (req), `time_in_force`, `quantity`, `quote_order_qty`, `price`, `stop_price`, +10 more | y |
| `binance.cancel_order` | Cancel an open order | `binance_trade` | `symbol` (req), `order_id`, `orig_client_order_id`, `new_client_order_id`, `cancel_restrictions` | y |
| `binance.list_my_trades` | List the user's trades for a symbol | `binance_read` | `symbol` (req), `order_id`, `start_time`, `end_time`, `from_id`, `limit` | n |
| `binance.exchange_info` | Public: trading rules and symbol info | `binance_read` | `symbol`, `symbols` | n |
| `binance.get_ticker` | Public: 24hr ticker statistics | `binance_read` | `symbol` | n |
| `binance.get_klines` | Public: candlestick (kline) bars | `binance_read` | `symbol` (req), `interval` (req), `start_time`, `end_time`, `limit` | n |
| `binance.ping` | Public: check connectivity to the Binance API | `binance_read` | none | n |
| `binance.get_server_time` | Public: Binance server time | `binance_read` | none | n |
| `binance.get_execution_rules` | Public: price range execution rules for symbols | `binance_read` | `symbol`, `symbols`, `symbol_status` | n |
| `binance.get_depth` | Public: order book depth for a symbol | `binance_read` | `symbol` (req), `limit`, `symbol_status` | n |
| `binance.get_recent_trades` | Public: most recent trades for a symbol | `binance_read` | `symbol` (req), `limit` | n |
| `binance.get_historical_trades` | Public: older trades for a symbol, paged by trade id | `binance_read` | `symbol` (req), `limit`, `from_id` | n |
| `binance.get_historical_block_trades` | Public: block trades for a symbol, paged by block trade id | `binance_read` | `symbol` (req), `from_id` (req), `limit` | n |
| `binance.get_agg_trades` | Public: aggregated trades for a symbol | `binance_read` | `symbol` (req), `from_id`, `start_time`, `end_time`, `limit` | n |
| `binance.get_ui_klines` | Public: candlestick bars tuned for chart display | `binance_read` | `symbol` (req), `interval` (req), `start_time`, `end_time`, `time_zone`, `limit` | n |
| `binance.get_avg_price` | Public: current average price for a symbol | `binance_read` | `symbol` (req) | n |
| `binance.get_trading_day_ticker` | Public: price change statistics for the current trading day | `binance_read` | `symbol`, `symbols`, `time_zone`, `type`, `symbol_status` | n |
| `binance.get_ticker_price` | Public: latest price for one or more symbols | `binance_read` | `symbol`, `symbols`, `symbol_status` | n |
| `binance.get_book_ticker` | Public: best bid and ask for one or more symbols | `binance_read` | `symbol`, `symbols`, `symbol_status` | n |
| `binance.get_rolling_window_ticker` | Public: price change statistics over a rolling window | `binance_read` | `symbol`, `symbols`, `window_size`, `type`, `symbol_status` | n |
| `binance.get_reference_price` | Public: reference price for a symbol | `binance_read` | `symbol` (req) | n |
| `binance.get_reference_price_calculation` | Public: how the reference price for a symbol is calculated | `binance_read` | `symbol` (req), `symbol_status` | n |
| `binance.get_order_list` | Fetch one order list such as an OCO or OTO | `binance_read` | `order_list_id`, `orig_client_order_id` | n |
| `binance.list_all_order_lists` | List historical order lists | `binance_read` | `from_id`, `start_time`, `end_time`, `limit` | n |
| `binance.list_open_order_lists` | OCO, OTO and OTOCO order lists that still have working orders | `binance_read` | none | n |
| `binance.get_order_rate_limit` | Unfilled order count against each order rate limit | `binance_read` | none | n |
| `binance.list_prevented_matches` | List orders that expired because of self trade prevention | `binance_read` | `symbol` (req), `prevented_match_id`, `order_id`, `from_prevented_match_id`, `limit` | n |
| `binance.list_allocations` | List fills allocated to you by smart order routing | `binance_read` | `symbol` (req), `start_time`, `end_time`, `from_allocation_id`, `limit`, `order_id` | n |
| `binance.get_commission_rates` | Your current commission rates for a symbol | `binance_read` | `symbol` (req) | n |
| `binance.list_order_amendments` | List quantity amendments made to an order | `binance_read` | `symbol` (req), `order_id` (req), `from_execution_id`, `limit` | n |
| `binance.get_symbol_filters` | Filters that apply to your account on a symbol | `binance_read` | `symbol` (req) | n |
| `binance.test_create_order` | Validate a spot order without placing it | `binance_trade` | `symbol` (req), `side` (req), `type` (req), `time_in_force`, `quantity`, `quote_order_qty`, `price`, `stop_price`, +11 more | n |
| `binance.cancel_open_orders` | Cancel all open orders and order lists on a symbol | `binance_trade` | `symbol` (req) | y |
| `binance.cancel_replace_order` | Cancel an open order and place a new one in a single call | `binance_trade` | `symbol` (req), `side` (req), `type` (req), `time_in_force`, `quantity`, `quote_order_qty`, `price`, `stop_price`, +16 more | y |
| `binance.amend_order` | Reduce the quantity of an open order and keep its queue priority | `binance_trade` | `symbol` (req), `order_id`, `orig_client_order_id`, `new_client_order_id`, `new_qty` (req) | y |
| `binance.create_oco_order_list` | Place a one cancels the other order pair | `binance_trade` | `symbol` (req), `list_client_order_id` (req), `new_order_resp_type`, `self_trade_prevention_mode`, `side` (req), `quantity` (req), `above_type` (req), `above_client_order_id`, +22 more | y |
| `binance.create_oto_order_list` | Place a working order that triggers a pending order when filled | `binance_trade` | `symbol` (req), `list_client_order_id` (req), `new_order_resp_type`, `self_trade_prevention_mode`, `working_type` (req), `working_side` (req), `working_client_order_id`, `working_price` (req), +22 more | y |
| `binance.create_otoco_order_list` | Place a working order that triggers a pending OCO pair when filled | `binance_trade` | `symbol` (req), `list_client_order_id` (req), `new_order_resp_type`, `self_trade_prevention_mode`, `working_type` (req), `working_side` (req), `working_client_order_id`, `working_price` (req), +34 more | y |
| `binance.create_opo_order_list` | Place a working order whose pending order takes the filled quantity | `binance_trade` | `symbol` (req), `list_client_order_id` (req), `new_order_resp_type`, `self_trade_prevention_mode`, `working_type` (req), `working_side` (req), `working_client_order_id`, `working_price` (req), +21 more | y |
| `binance.create_opoco_order_list` | Place a working order whose pending OCO pair takes the filled quantity | `binance_trade` | `symbol` (req), `list_client_order_id` (req), `new_order_resp_type`, `self_trade_prevention_mode`, `working_type` (req), `working_side` (req), `working_client_order_id`, `working_price` (req), +33 more | y |
| `binance.cancel_order_list` | Cancel an open order list | `binance_trade` | `symbol` (req), `order_list_id`, `list_client_order_id`, `new_client_order_id` | y |
| `binance.create_sor_order` | Place a spot order through smart order routing | `binance_trade` | `symbol` (req), `side` (req), `type` (req), `time_in_force`, `quantity` (req), `price`, `new_client_order_id` (req), `strategy_id`, +4 more | y |
| `binance.test_create_sor_order` | Validate a smart order routing order without placing it | `binance_trade` | `symbol` (req), `side` (req), `type` (req), `time_in_force`, `quantity` (req), `price`, `new_client_order_id`, `strategy_id`, +5 more | n |
| `binance.get_system_status` | Public: whether Binance is in system maintenance | `binance_read` | none | n |
| `binance.get_delist_schedule` | Public: upcoming spot symbol delistings | `binance_read` | none | n |
| `binance.list_open_symbols` | Public: upcoming spot symbol listings | `binance_read` | none | n |
| `binance.list_asset_tags` | Public: tags such as Monitoring or Seed attached to spot assets | `binance_read` | `tag` | n |
| `binance.get_account_status` | Whether the account is in normal standing | `binance_read` | none | n |
| `binance.get_api_trading_status` | Whether quantitative trading rules have locked the API key | `binance_read` | none | n |
| `binance.get_account_info` | Account VIP level and margin and futures enablement | `binance_read` | none | n |
| `binance.get_api_key_permissions` | Permissions and IP restriction of the API key | `binance_read` | none | n |
| `binance.get_account_snapshot` | Daily account balance snapshots for the last month | `binance_read` | `type` (req), `start_time`, `end_time`, `limit` | n |
| `binance.list_coins` | Coins and networks available for deposit and withdrawal | `binance_read` | none | n |
| `binance.get_deposit_address` | Deposit address for a coin and network | `binance_read` | `coin` (req), `network`, `amount` | n |
| `binance.list_deposit_addresses` | All deposit addresses for a coin | `binance_read` | `coin` (req), `network` | n |
| `binance.get_deposit_history` | Deposit history | `binance_read` | `coin`, `status`, `start_time`, `end_time`, `offset`, `limit`, `tx_id`, `include_source` | n |
| `binance.list_withdraw_addresses` | Saved withdrawal addresses | `binance_read` | none | n |
| `binance.get_withdraw_quota` | Withdrawal quota in USD for the last 24 hours | `binance_read` | none | n |
| `binance.get_withdraw_history` | Withdrawal history | `binance_read` | `coin`, `withdraw_order_id`, `status`, `offset`, `limit`, `id_list`, `start_time`, `end_time` | n |
| `binance.get_asset_detail` | Deposit and withdrawal limits and fees per asset | `binance_read` | `asset` | n |
| `binance.get_trade_fee` | Maker and taker fee rates per symbol | `binance_read` | `symbol` | n |
| `binance.list_asset_dividends` | Distribution records such as airdrops and staking rewards | `binance_read` | `asset`, `start_time`, `end_time`, `limit` | n |
| `binance.list_dust_log` | History of small balances converted to BNB | `binance_read` | `account_type`, `start_time`, `end_time` | n |
| `binance.list_dust_assets` | Small balances that can be converted to BNB | `binance_read` | `account_type` | n |
| `binance.list_dust_convertible_assets` | Small balances that can be converted to a target asset | `binance_read` | `target_asset` (req), `account_type`, `dust_quota_asset_to_target_asset_price` | n |
| `binance.get_funding_assets` | Funding wallet balances | `binance_read` | `asset`, `need_btc_valuation` | n |
| `binance.get_user_asset` | Spot wallet balances with free, locked and frozen amounts | `binance_read` | `asset`, `need_btc_valuation` | n |
| `binance.get_wallet_balance` | Total balance of each wallet such as Spot, Funding and Earn | `binance_read` | `quote_asset`, `need_balance_detail` | n |
| `binance.list_universal_transfers` | History of transfers between your Binance wallets | `binance_read` | `type` (req), `start_time`, `end_time`, `current`, `size`, `from_symbol`, `to_symbol` | n |
| `binance.list_custody_transfers` | Delegation history for a custody sub account email | `binance_read` | `email` (req), `start_time` (req), `end_time` (req), `type`, `asset`, `current`, `size` | n |
| `binance.list_cloud_mining_transfers` | Cloud mining payment and refund history | `binance_read` | `start_time` (req), `end_time` (req), `tran_id`, `client_tran_id`, `asset`, `current`, `size` | n |
| `binance.withdraw` | Withdraw crypto to an external address | `binance_withdraw` | `coin` (req), `address` (req), `amount` (req), `network`, `address_tag`, `withdraw_order_id` (req), `transaction_fee_flag`, `name`, +1 more | y |
| `binance.enable_fast_withdraw` | Turn on fast withdrawals to Binance addresses without on chain fees | `binance_withdraw` | none | y |
| `binance.disable_fast_withdraw` | Turn off fast withdrawals | `binance_withdraw` | none | y |
| `binance.universal_transfer` | Move an asset between your Binance wallets | `binance_transfer` | `type` (req), `asset` (req), `amount` (req), `from_symbol`, `to_symbol` | y |
| `binance.dust_transfer` | Convert small balances to BNB | `binance_trade` | `asset` (req), `account_type` | y |
| `binance.dust_convert` | Convert small balances to a target asset | `binance_trade` | `asset` (req), `target_asset`, `account_type`, `client_id` (req), `third_party_client_id`, `dust_quota_asset_to_target_asset_price` | y |
| `binance.toggle_bnb_burn` | Turn paying spot fees or margin interest with BNB on or off | `binance_wallet_manage` | `spot_bnb_burn`, `interest_bnb_burn` | y |
| `binance.apply_deposit_credit` | Ask Binance to credit a deposit that went to a wrong or missing memo | `binance_wallet_manage` | `deposit_id`, `tx_id`, `sub_account_id`, `sub_user_id` | y |
| `binance.list_convert_pairs` | Public: asset pairs available for Convert with their limits | `binance_read` | `from_asset`, `to_asset` | n |
| `binance.get_convert_asset_precision` | Decimal precision Convert accepts per asset | `binance_read` | none | n |
| `binance.get_convert_order_status` | Status of a Convert order | `binance_read` | `order_id`, `quote_id` | n |
| `binance.list_convert_trades` | Convert trade history within a 30 day window | `binance_read` | `start_time` (req), `end_time` (req), `limit` | n |
| `binance.list_convert_limit_orders` | Open Convert limit orders | `binance_read` | none | n |
| `binance.get_convert_quote` | Request a Convert quote that can be accepted before it expires | `binance_trade` | `from_asset` (req), `to_asset` (req), `from_amount`, `to_amount`, `wallet_type`, `valid_time` | y |
| `binance.accept_convert_quote` | Accept a Convert quote and execute the conversion | `binance_trade` | `quote_id` (req) | y |
| `binance.place_convert_limit_order` | Place a Convert limit order | `binance_trade` | `base_asset` (req), `quote_asset` (req), `limit_price` (req), `side` (req), `expired_type` (req), `base_amount`, `quote_amount`, `wallet_type` | y |
| `binance.cancel_convert_limit_order` | Cancel an open Convert limit order | `binance_trade` | `order_id` (req) | y |
| `binance.get_earn_account` | Simple Earn totals across flexible and locked products | `binance_read` | none | n |
| `binance.list_earn_flexible_products` | Simple Earn flexible products and their rates | `binance_read` | `asset`, `current`, `size` | n |
| `binance.list_earn_locked_products` | Simple Earn locked products and their rates | `binance_read` | `asset`, `current`, `size` | n |
| `binance.list_earn_flexible_positions` | Your Simple Earn flexible positions | `binance_read` | `asset`, `product_id`, `current`, `size` | n |
| `binance.list_earn_locked_positions` | Your Simple Earn locked positions | `binance_read` | `asset`, `position_id`, `project_id`, `current`, `size` | n |
| `binance.get_earn_flexible_quota` | How much more you can subscribe to a flexible product | `binance_read` | `product_id` (req) | n |
| `binance.get_earn_locked_quota` | How much more you can subscribe to a locked product | `binance_read` | `project_id` (req) | n |
| `binance.preview_earn_flexible_subscription` | Preview the rewards of a flexible subscription without subscribing | `binance_read` | `product_id` (req), `amount` (req) | n |
| `binance.preview_earn_locked_subscription` | Preview the rewards of a locked subscription without subscribing | `binance_read` | `project_id` (req), `amount` (req), `auto_subscribe` | n |
| `binance.list_earn_flexible_subscriptions` | Flexible subscription history | `binance_read` | `product_id`, `purchase_id`, `asset`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_earn_locked_subscriptions` | Locked subscription history | `binance_read` | `purchase_id`, `asset`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_earn_flexible_redemptions` | Flexible redemption history | `binance_read` | `product_id`, `redeem_id`, `asset`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_earn_locked_redemptions` | Locked redemption history | `binance_read` | `position_id`, `redeem_id`, `asset`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_earn_flexible_rewards` | Flexible rewards history | `binance_read` | `product_id`, `asset`, `type`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_earn_locked_rewards` | Locked rewards history | `binance_read` | `position_id`, `asset`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_earn_flexible_rate_history` | Past annual rates of a flexible product | `binance_read` | `product_id` (req), `apr_period`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_earn_collateral_records` | Flexible positions pledged as loan collateral | `binance_read` | `product_id`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_earn_arena_activities` | Yield Arena promotional earn activities | `binance_read` | `lang` | n |
| `binance.subscribe_earn_flexible` | Subscribe funds to a Simple Earn flexible product | `binance_earn` | `product_id` (req), `amount` (req), `auto_subscribe`, `source_account` | y |
| `binance.subscribe_earn_locked` | Subscribe funds to a Simple Earn locked product | `binance_earn` | `project_id` (req), `amount` (req), `auto_subscribe`, `source_account`, `redeem_to` | y |
| `binance.redeem_earn_flexible` | Redeem funds from a Simple Earn flexible product | `binance_earn` | `product_id` (req), `redeem_all`, `amount`, `dest_account` | y |
| `binance.redeem_earn_locked` | Redeem a Simple Earn locked position early | `binance_earn` | `position_id` (req) | y |
| `binance.set_earn_flexible_auto_subscribe` | Turn auto subscribe on or off for a flexible product | `binance_earn` | `product_id` (req), `auto_subscribe` (req) | y |
| `binance.set_earn_locked_auto_subscribe` | Turn auto resubscribe on or off for a locked position | `binance_earn` | `position_id` (req), `auto_subscribe` (req) | y |
| `binance.set_earn_locked_redeem_option` | Choose where a locked position pays out when it ends | `binance_earn` | `position_id` (req), `redeem_to` (req) | y |
| `binance.get_bfusd_account` | Your BFUSD balance and rewards | `binance_read` | none | n |
| `binance.get_bfusd_quota` | BFUSD subscription and redemption quotas | `binance_read` | none | n |
| `binance.list_bfusd_subscriptions` | BFUSD subscription history | `binance_read` | `asset`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_bfusd_redemptions` | BFUSD redemption history | `binance_read` | `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_bfusd_rewards` | BFUSD rewards history | `binance_read` | `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_bfusd_rate_history` | BFUSD annual rate history | `binance_read` | `start_time`, `end_time`, `current`, `size` | n |
| `binance.subscribe_bfusd` | Subscribe USDT or USDC to BFUSD | `binance_earn` | `asset` (req), `amount` (req) | y |
| `binance.redeem_bfusd` | Redeem BFUSD back to a stablecoin | `binance_earn` | `amount` (req), `type` (req) | y |
| `binance.get_rwusd_account` | Your RWUSD balance and rewards | `binance_read` | none | n |
| `binance.get_rwusd_quota` | RWUSD subscription and redemption quotas | `binance_read` | none | n |
| `binance.list_rwusd_subscriptions` | RWUSD subscription history | `binance_read` | `asset`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_rwusd_redemptions` | RWUSD redemption history | `binance_read` | `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_rwusd_rewards` | RWUSD rewards history | `binance_read` | `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_rwusd_rate_history` | RWUSD annual rate history | `binance_read` | `start_time`, `end_time`, `current`, `size` | n |
| `binance.subscribe_rwusd` | Subscribe USDT or USDC to RWUSD | `binance_earn` | `asset` (req), `amount` (req) | y |
| `binance.redeem_rwusd` | Redeem RWUSD back to a stablecoin | `binance_earn` | `amount` (req), `type` (req) | y |
| `binance.get_margin_account` | Cross margin account balances, debt and margin level | `binance_read` | none | n |
| `binance.get_margin_summary` | Margin level, collateral and liability summary of your margin account | `binance_read` | none | n |
| `binance.list_margin_capital_flow` | Cross and isolated margin ledger of transfers, borrows, repays and trades | `binance_read` | `asset`, `symbol`, `type`, `start_time`, `end_time`, `from_id`, `limit` | n |
| `binance.list_cross_margin_fee_data` | Cross margin borrow limits and daily interest by VIP level | `binance_read` | `vip_level`, `coin` | n |
| `binance.get_isolated_margin_account_limit` | How many isolated margin accounts you have enabled and may enable | `binance_read` | none | n |
| `binance.get_isolated_margin_account` | Isolated margin balances and risk for each enabled pair | `binance_read` | `symbols` | n |
| `binance.list_isolated_margin_fee_data` | Isolated margin borrow limits and daily interest by VIP level | `binance_read` | `vip_level`, `symbol` | n |
| `binance.get_bnb_burn_status` | Whether spot fees and margin interest are paid with BNB | `binance_read` | none | n |
| `binance.set_margin_max_leverage` | Set the maximum leverage of your cross margin account | `binance_margin` | `max_leverage` (req) | y |
| `binance.enable_isolated_margin_account` | Turn on an isolated margin account for a pair | `binance_margin` | `symbol` (req) | y |
| `binance.disable_isolated_margin_account` | Turn off an isolated margin account that has no balance or debt | `binance_margin` | `symbol` (req) | y |
| `binance.list_margin_next_hourly_rates` | Next hourly borrow interest rate for margin assets | `binance_read` | `assets` (req), `is_isolated` (req) | n |
| `binance.list_margin_interest_history` | Interest charged on your margin loans | `binance_read` | `asset`, `isolated_symbol`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.margin_borrow_repay` | Borrow an asset on margin or repay a margin loan | `binance_margin` | `asset` (req), `is_isolated` (req), `amount` (req), `type` (req), `symbol` | y |
| `binance.list_margin_borrow_repay` | History of margin borrows or repayments | `binance_read` | `type` (req), `asset`, `isolated_symbol`, `tx_id`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_margin_interest_rate_history` | Past daily margin interest rates of an asset | `binance_read` | `asset` (req), `vip_level`, `start_time`, `end_time` | n |
| `binance.get_margin_max_borrowable` | How much of an asset you can still borrow on margin | `binance_read` | `asset` (req), `isolated_symbol` | n |
| `binance.get_cross_margin_collateral_ratio` | Public: collateral ratio of each asset in cross margin | `binance_read` | none | n |
| `binance.list_cross_margin_pairs` | Public: pairs you can trade on cross margin | `binance_read` | `symbol` | n |
| `binance.list_isolated_margin_pairs` | Pairs you can trade on isolated margin | `binance_read` | `symbol` | n |
| `binance.list_margin_assets` | Public: assets you can borrow on margin | `binance_read` | `asset` | n |
| `binance.get_margin_delist_schedule` | Public: upcoming delistings of margin assets and pairs | `binance_read` | none | n |
| `binance.list_margin_limit_price_pairs` | Public: margin pairs with a price limit on new orders | `binance_read` | none | n |
| `binance.get_margin_list_schedule` | Public: upcoming margin listings | `binance_read` | none | n |
| `binance.list_margin_liquidation_ratios` | Public: risk based liquidation ratio of each margin asset | `binance_read` | none | n |
| `binance.list_margin_restricted_assets` | Public: margin assets that are restricted from opening or closing | `binance_read` | none | n |
| `binance.list_isolated_margin_tiers` | Leverage tiers and borrow limits of an isolated margin pair | `binance_read` | `symbol` (req), `tier` | n |
| `binance.list_margin_leverage_brackets` | Public: liability leverage brackets for Cross Margin Pro mode | `binance_read` | none | n |
| `binance.get_margin_available_inventory` | Amount of each asset Binance can still lend on margin | `binance_read` | `type` (req) | n |
| `binance.get_margin_price_index` | Public: margin price index of a pair | `binance_read` | `symbol` (req) | n |
| `binance.list_margin_force_liquidations` | Orders Binance placed to force liquidate your margin positions | `binance_read` | `start_time`, `end_time`, `isolated_symbol`, `current`, `size` | n |
| `binance.list_margin_small_liability_assets` | Small margin debts that can be repaid with BNB | `binance_read` | none | n |
| `binance.list_margin_small_liability_exchanges` | History of small margin debts repaid with BNB | `binance_read` | `current` (req), `size` (req), `start_time`, `end_time` | n |
| `binance.get_margin_order_rate_limit` | How many margin orders you placed in the current rate limit windows | `binance_read` | `is_isolated`, `symbol` | n |
| `binance.get_margin_liquidation_loan` | Outstanding loan left after a margin liquidation | `binance_read` | none | n |
| `binance.list_margin_liquidation_loan_repayments` | Repayments of loans left after margin liquidations | `binance_read` | `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_margin_order_lists` | Your margin OCO order lists | `binance_read` | `is_isolated`, `symbol`, `from_id`, `start_time`, `end_time`, `limit` | n |
| `binance.list_margin_orders` | All margin orders for a pair | `binance_read` | `symbol` (req), `is_isolated`, `order_id`, `start_time`, `end_time`, `limit` | n |
| `binance.get_margin_order_list` | A single margin OCO order list | `binance_read` | `is_isolated`, `symbol`, `order_list_id`, `orig_client_order_id` | n |
| `binance.list_margin_open_order_lists` | Open margin OCO order lists | `binance_read` | `is_isolated`, `symbol` | n |
| `binance.list_margin_open_orders` | Open margin orders | `binance_read` | `symbol`, `is_isolated` | n |
| `binance.list_margin_open_oto_order_lists` | Open margin OTO and OTOCO order lists | `binance_read` | `symbol` | n |
| `binance.get_margin_order` | A single margin order | `binance_read` | `symbol` (req), `is_isolated`, `order_id`, `orig_client_order_id` | n |
| `binance.list_margin_trades` | Your margin trades for a pair | `binance_read` | `symbol` (req), `is_isolated`, `order_id`, `start_time`, `end_time`, `from_id`, `limit` | n |
| `binance.list_margin_prevented_matches` | Margin orders expired by self trade prevention | `binance_read` | `symbol` (req), `prevented_match_id`, `order_id`, `from_prevented_match_id`, `is_isolated` | n |
| `binance.list_margin_transfers` | Transfers into and out of your margin accounts | `binance_read` | `asset`, `type`, `start_time`, `end_time`, `current`, `size`, `isolated_symbol` | n |
| `binance.get_margin_max_transferable` | How much of an asset you can move out of margin | `binance_read` | `asset` (req), `isolated_symbol` | n |
| `binance.create_margin_order` | Place a cross or isolated margin order | `binance_margin` | `symbol` (req), `side` (req), `type` (req), `is_isolated`, `quantity`, `quote_order_qty`, `price`, `stop_price`, +8 more | y |
| `binance.cancel_margin_order` | Cancel an open margin order | `binance_margin` | `symbol` (req), `is_isolated`, `order_id`, `orig_client_order_id`, `new_client_order_id` | y |
| `binance.cancel_margin_open_orders` | Cancel all open margin orders on a pair | `binance_margin` | `symbol` (req), `is_isolated` | y |
| `binance.create_margin_oco_order_list` | Place a margin OCO pair of a limit order and a stop loss order | `binance_margin` | `symbol` (req), `side` (req), `quantity` (req), `price` (req), `stop_price` (req), `is_isolated`, `list_client_order_id` (req), `limit_client_order_id`, +9 more | y |
| `binance.cancel_margin_order_list` | Cancel an open margin OCO order list | `binance_margin` | `symbol` (req), `is_isolated`, `order_list_id`, `list_client_order_id`, `new_client_order_id` | y |
| `binance.create_margin_oto_order_list` | Place a margin working order that triggers a pending order when filled | `binance_margin` | `symbol` (req), `working_type` (req), `working_side` (req), `working_price` (req), `working_quantity` (req), `working_iceberg_qty`, `pending_type` (req), `pending_side` (req), +15 more | y |
| `binance.create_margin_otoco_order_list` | Place a margin working order that triggers a pending OCO pair when filled | `binance_margin` | `symbol` (req), `working_type` (req), `working_side` (req), `working_price` (req), `working_quantity` (req), `pending_side` (req), `pending_quantity` (req), `pending_above_type` (req), +22 more | y |
| `binance.liquidate_margin_account` | Close all positions of a margin account to repay its debt | `binance_margin` | `type` (req), `symbol` | y |
| `binance.repay_margin_liquidation_loan` | Repay a loan left after a margin liquidation | `binance_margin` | `asset` (req), `amount` (req) | y |
| `binance.exchange_margin_small_liability` | Repay small margin debts with BNB | `binance_margin` | `asset_names` (req) | y |
| `binance.get_margin_special_key` | Details of your margin special key | `binance_read` | `api_key` (req), `symbol` | n |
| `binance.list_margin_special_keys` | Margin special keys for low latency trading | `binance_read` | `symbol` | n |
| `binance.create_margin_special_key` | Create an Ed25519 or RSA margin special key for low latency trading | `binance_api_keys` | `api_name` (req), `symbol`, `ip`, `public_key` (req), `permission_mode` | y |
| `binance.delete_margin_special_key` | Delete a margin special key | `binance_api_keys` | `api_key`, `api_name`, `symbol` | y |
| `binance.update_margin_special_key_ip` | Replace the allowed IP addresses of a margin special key | `binance_api_keys` | `api_key` (req), `ip` (req), `symbol` | y |
| `binance.exit_margin_special_key_mode` | Turn off margin special key mode for your account | `binance_api_keys` | none | y |
| `binance.list_sub_accounts` | Sub accounts of this master account | `binance_read` | `email`, `is_freeze`, `page`, `limit` | n |
| `binance.get_sub_account_status` | Whether sub accounts have margin and futures turned on | `binance_read` | `email` | n |
| `binance.get_sub_account_transaction_stats` | Trading volume statistics of a sub account | `binance_read` | `email` | n |
| `binance.get_sub_account_futures_positions` | Open futures positions of a sub account | `binance_read` | `email` (req), `futures_type` (req) | n |
| `binance.create_virtual_sub_account` | Create a sub account with a virtual email | `binance_sub_account` | `sub_account_string` (req) | y |
| `binance.enable_sub_account_futures` | Turn on futures for a sub account | `binance_sub_account` | `email` (req) | y |
| `binance.enable_sub_account_options` | Turn on options for a sub account | `binance_sub_account` | `email` (req) | y |
| `binance.list_sub_account_api_keys` | API keys of a sub account and their permissions | `binance_read` | `email` (req), `sub_account_api_key`, `page`, `size` | n |
| `binance.get_sub_account_api_ip_restriction` | IP restriction of a sub account API key | `binance_read` | `email` (req), `sub_account_api_key` (req) | n |
| `binance.create_sub_account_api_key` | Create an Ed25519 or RSA API key for a sub account | `binance_api_keys` | `email` (req), `api_name` (req), `status` (req), `can_trade`, `can_margin_loan_repay`, `can_futures_trade`, `can_universal_transfer`, `can_vanilla_options`, +5 more | y |
| `binance.update_sub_account_api_permissions` | Change the permissions of a sub account API key | `binance_api_keys` | `email` (req), `sub_account_api_key` (req), `can_trade`, `can_margin_loan_repay`, `can_futures_trade`, `can_universal_transfer`, `can_vanilla_options`, `can_fix_api_trading`, +1 more | y |
| `binance.add_sub_account_api_ip_restriction` | Set the IP restriction of a sub account API key | `binance_api_keys` | `email` (req), `sub_account_api_key` (req), `status` (req), `ip_address` | y |
| `binance.delete_sub_account_api_ips` | Remove trusted IP addresses from a sub account API key | `binance_api_keys` | `email` (req), `sub_account_api_key` (req), `ip_address` (req) | y |
| `binance.delete_sub_account_api_key` | Delete a sub account API key | `binance_api_keys` | `email` (req), `sub_account_api_key` (req) | y |
| `binance.get_sub_account_assets` | Spot balances of a sub account | `binance_read` | `email` (req) | n |
| `binance.get_sub_account_spot_summary` | BTC value of the spot balances of your sub accounts | `binance_read` | `email`, `page`, `size` | n |
| `binance.get_sub_account_futures_account` | Futures balances and positions of a sub account | `binance_read` | `email` (req), `futures_type` (req) | n |
| `binance.get_sub_account_futures_summary` | Futures balance summary across your sub accounts | `binance_read` | `futures_type` (req), `page`, `limit` | n |
| `binance.get_sub_account_margin_account` | Margin balances and debt of a sub account | `binance_read` | `email` (req) | n |
| `binance.get_sub_account_margin_summary` | Margin balance summary across your sub accounts | `binance_read` | none | n |
| `binance.get_sub_account_deposit_address` | Deposit address of a sub account | `binance_read` | `email` (req), `coin` (req), `network`, `amount` | n |
| `binance.list_sub_account_deposits` | Deposit history of a sub account | `binance_read` | `email` (req), `include_source`, `coin`, `status`, `start_time`, `end_time`, `limit`, `offset`, +1 more | n |
| `binance.list_sub_account_position_moves` | History of futures positions moved between your accounts | `binance_read` | `symbol` (req), `page` (req), `rows` (req), `product_type`, `start_time`, `end_time` | n |
| `binance.list_sub_account_futures_transfers` | Futures transfers between your sub accounts | `binance_read` | `email` (req), `futures_type` (req), `start_time`, `end_time`, `page`, `limit` | n |
| `binance.list_sub_account_spot_transfers` | Spot transfers between your sub accounts | `binance_read` | `from_email`, `to_email`, `start_time`, `end_time`, `page`, `limit` | n |
| `binance.list_sub_account_universal_transfers` | Universal transfers made from the master account | `binance_read` | `from_email`, `to_email`, `client_tran_id`, `start_time`, `end_time`, `page`, `limit` | n |
| `binance.list_sub_account_transfer_history` | Transfers into and out of this sub account, called with a sub account key | `binance_read` | `asset`, `type`, `start_time`, `end_time`, `limit`, `return_fail_history` | n |
| `binance.transfer_sub_account_futures` | Move an asset between a sub account's spot and futures wallets | `binance_sub_account_transfer` | `email` (req), `asset` (req), `amount` (req), `type` (req) | y |
| `binance.transfer_sub_account_margin` | Move an asset between a sub account's spot and margin wallets | `binance_sub_account_transfer` | `email` (req), `asset` (req), `amount` (req), `type` (req) | y |
| `binance.transfer_sub_account_futures_internal` | Move a futures asset between two of your accounts | `binance_sub_account_transfer` | `from_email` (req), `to_email` (req), `futures_type` (req), `asset` (req), `amount` (req) | y |
| `binance.move_sub_account_position` | Move futures positions between two of your accounts | `binance_sub_account_transfer` | `from_user_email` (req), `to_user_email` (req), `product_type` (req), `order_args` (req) | y |
| `binance.transfer_sub_to_master` | Move spot funds from this sub account to its master, using a sub account key | `binance_sub_account_transfer` | `asset` (req), `amount` (req) | y |
| `binance.transfer_sub_to_sub` | Move spot funds from this sub account to a sibling, using a sub account key | `binance_sub_account_transfer` | `to_email` (req), `asset` (req), `amount` (req) | y |
| `binance.sub_account_universal_transfer` | Move an asset between any wallets of the master and its sub accounts | `binance_sub_account_transfer` | `from_email`, `to_email`, `from_account_type` (req), `to_account_type` (req), `client_tran_id` (req), `symbol`, `asset` (req), `amount` (req) | y |
| `binance.list_managed_sub_accounts` | Managed sub accounts linked to this investor account | `binance_read` | `email`, `page`, `limit` | n |
| `binance.get_managed_sub_account_assets` | Spot balances of a managed sub account | `binance_read` | `email` (req) | n |
| `binance.get_managed_sub_account_futures_assets` | Futures balances of a managed sub account | `binance_read` | `email` (req), `account_type` | n |
| `binance.get_managed_sub_account_margin_assets` | Margin balances of a managed sub account | `binance_read` | `email` (req), `account_type` | n |
| `binance.get_managed_sub_account_snapshot` | Daily balance snapshots of a managed sub account | `binance_read` | `email` (req), `type` (req), `start_time`, `end_time`, `limit` | n |
| `binance.get_managed_sub_account_deposit_address` | Deposit address of a managed sub account | `binance_read` | `email` (req), `coin` (req), `network`, `amount` | n |
| `binance.list_managed_sub_account_investor_transfers` | Transfer log of a managed sub account, for its investor | `binance_read` | `email` (req), `start_time` (req), `end_time` (req), `page` (req), `limit` (req), `transfers`, `transfer_function_account_type` | n |
| `binance.list_managed_sub_account_team_transfers` | Transfer log of a managed sub account, for its trading team | `binance_read` | `email` (req), `start_time` (req), `end_time` (req), `page` (req), `limit` (req), `transfers`, `transfer_function_account_type` | n |
| `binance.list_managed_sub_account_transfers` | Transfer log of this managed sub account, using its own key | `binance_read` | `start_time` (req), `end_time` (req), `page` (req), `limit` (req), `transfers`, `transfer_function_account_type` | n |
| `binance.deposit_managed_sub_account` | Move an asset from the investor account into a managed sub account | `binance_sub_account_transfer` | `to_email` (req), `asset` (req), `amount` (req) | y |
| `binance.withdraw_managed_sub_account` | Move an asset from a managed sub account back to the investor account | `binance_sub_account_transfer` | `from_email` (req), `asset` (req), `amount` (req), `transfer_date` | y |
| `binance.list_spot_algo_open_orders` | Open spot algo orders | `binance_read` | none | n |
| `binance.list_spot_algo_orders` | Finished spot algo orders | `binance_read` | `symbol`, `side`, `start_time`, `end_time`, `page`, `page_size` | n |
| `binance.list_spot_algo_sub_orders` | Child orders a spot algo order has placed | `binance_read` | `algo_id` (req), `page`, `page_size` | n |
| `binance.create_spot_twap_order` | Place a spot TWAP order that trades evenly over a duration | `binance_algo` | `symbol` (req), `side` (req), `quantity` (req), `duration` (req), `client_algo_id` (req), `limit_price` | y |
| `binance.create_spot_vp_order` | Place a spot volume participation order that follows market volume | `binance_algo` | `symbol` (req), `side` (req), `quantity` (req), `urgency` (req), `client_algo_id` (req), `vp_time_limit` | y |
| `binance.cancel_spot_algo_order` | Cancel an open spot algo order | `binance_algo` | `algo_id`, `client_algo_id` | y |
| `binance.list_futures_algo_open_orders` | Open USD-M futures algo orders | `binance_read` | none | n |
| `binance.list_futures_algo_orders` | Finished USD-M futures algo orders | `binance_read` | `symbol`, `side`, `start_time`, `end_time`, `page`, `page_size` | n |
| `binance.list_futures_algo_sub_orders` | Child orders a USD-M futures algo order has placed | `binance_read` | `algo_id` (req), `page`, `page_size` | n |
| `binance.create_futures_twap_order` | Place a USD-M futures TWAP order that trades evenly over a duration | `binance_futures_algo` | `symbol` (req), `side` (req), `quantity` (req), `duration` (req), `position_side`, `client_algo_id` (req), `reduce_only`, `limit_price` | y |
| `binance.create_futures_vp_order` | Place a USD-M futures volume participation order that follows market volume | `binance_futures_algo` | `symbol` (req), `side` (req), `quantity` (req), `urgency` (req), `position_side`, `client_algo_id` (req), `reduce_only`, `limit_price` | y |
| `binance.cancel_futures_algo_order` | Cancel an open USD-M futures algo order | `binance_futures_algo` | `algo_id`, `client_algo_id` | y |
| `binance.get_eth_staking_account` | Your ETH staking balance and rewards in WBETH | `binance_read` | none | n |
| `binance.get_eth_staking_quota` | How much ETH you can still stake and redeem today | `binance_read` | none | n |
| `binance.list_eth_stakings` | ETH staking history | `binance_read` | `purchase_id`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_eth_redemptions` | ETH redemption history | `binance_read` | `redeem_id`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_wbeth_rate_history` | WBETH to ETH exchange rate history | `binance_read` | `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_wbeth_rewards` | WBETH staking rewards history | `binance_read` | `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_wbeth_wraps` | History of BETH wrapped into WBETH | `binance_read` | `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_wbeth_unwraps` | History of WBETH unwrapped into BETH | `binance_read` | `start_time`, `end_time`, `current`, `size` | n |
| `binance.stake_eth` | Stake ETH and receive WBETH | `binance_staking` | `amount` (req) | y |
| `binance.redeem_eth` | Redeem WBETH or BETH back to ETH | `binance_staking` | `amount` (req), `asset` | y |
| `binance.wrap_beth` | Wrap BETH into WBETH | `binance_staking` | `amount` (req) | y |
| `binance.get_sol_staking_account` | Your SOL staking balance and rewards in BNSOL | `binance_read` | none | n |
| `binance.get_sol_staking_quota` | How much SOL you can still stake and redeem today | `binance_read` | none | n |
| `binance.list_sol_stakings` | SOL staking history | `binance_read` | `purchase_id`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_sol_redemptions` | SOL redemption history | `binance_read` | `redeem_id`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_bnsol_rate_history` | BNSOL to SOL exchange rate history | `binance_read` | `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_bnsol_rewards` | BNSOL staking rewards history | `binance_read` | `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_sol_boost_rewards` | SOL boost rewards claimed or distributed | `binance_read` | `type` (req), `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_sol_unclaimed_rewards` | SOL boost rewards you have not claimed yet | `binance_read` | none | n |
| `binance.stake_sol` | Stake SOL and receive BNSOL | `binance_staking` | `amount` (req) | y |
| `binance.redeem_sol` | Redeem BNSOL back to SOL | `binance_staking` | `amount` (req) | y |
| `binance.claim_sol_boost_rewards` | Claim your unclaimed SOL boost rewards | `binance_staking` | none | y |
| `binance.get_onchain_yields_account` | On-chain yields totals across your positions | `binance_read` | none | n |
| `binance.list_onchain_yields_products` | On-chain yields locked products and their rates | `binance_read` | `asset`, `current`, `size` | n |
| `binance.list_onchain_yields_positions` | Your on-chain yields locked positions | `binance_read` | `asset`, `position_id`, `project_id`, `current`, `size` | n |
| `binance.get_onchain_yields_quota` | How much more you can subscribe to an on-chain yields product | `binance_read` | `project_id` (req) | n |
| `binance.preview_onchain_yields_subscription` | Preview the rewards of an on-chain yields subscription | `binance_read` | `project_id` (req), `amount` (req), `auto_subscribe` | n |
| `binance.list_onchain_yields_subscriptions` | On-chain yields subscription history | `binance_read` | `purchase_id`, `client_id`, `asset`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_onchain_yields_redemptions` | On-chain yields redemption history | `binance_read` | `position_id`, `redeem_id`, `asset`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.list_onchain_yields_rewards` | On-chain yields rewards history | `binance_read` | `position_id`, `asset`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.subscribe_onchain_yields` | Subscribe funds to an on-chain yields locked product | `binance_staking` | `project_id` (req), `amount` (req), `auto_subscribe`, `source_account`, `redeem_to`, `channel_id`, `client_id` | y |
| `binance.redeem_onchain_yields` | Redeem an on-chain yields position early | `binance_staking` | `position_id` (req), `channel_id` | y |
| `binance.set_onchain_yields_auto_subscribe` | Turn auto resubscribe on or off for an on-chain yields position | `binance_staking` | `position_id` (req), `auto_subscribe` (req) | y |
| `binance.set_onchain_yields_redeem_option` | Choose where an on-chain yields position pays out when it ends | `binance_staking` | `position_id` (req), `redeem_to` (req) | y |
| `binance.list_soft_staking_products` | Soft staking products and their rates | `binance_read` | `asset`, `current`, `size` | n |
| `binance.list_soft_staking_rewards` | Soft staking rewards history | `binance_read` | `asset`, `start_time`, `end_time`, `current`, `size` | n |
| `binance.set_soft_staking` | Turn soft staking of your spot balances on or off | `binance_staking` | `soft_staking` (req) | y |
| `binance.list_flexible_loan_assets` | Assets you can borrow with flexible loans and their rates | `binance_read` | `loan_coin` | n |
| `binance.list_flexible_loan_collateral_assets` | Assets you can pledge as flexible loan collateral and their LTVs | `binance_read` | `collateral_coin` | n |
| `binance.list_flexible_loan_orders` | Your open flexible loans | `binance_read` | `loan_coin`, `collateral_coin`, `current`, `limit` | n |
| `binance.list_flexible_loan_borrows` | Flexible loan borrow history | `binance_read` | `loan_coin`, `collateral_coin`, `start_time`, `end_time`, `current`, `limit` | n |
| `binance.list_flexible_loan_repayments` | Flexible loan repayment history | `binance_read` | `loan_coin`, `collateral_coin`, `start_time`, `end_time`, `current`, `limit` | n |
| `binance.list_flexible_loan_ltv_adjustments` | History of collateral added to or removed from flexible loans | `binance_read` | `loan_coin`, `collateral_coin`, `start_time`, `end_time`, `current`, `limit` | n |
| `binance.list_flexible_loan_liquidations` | Flexible loans liquidated for low collateral | `binance_read` | `loan_coin`, `collateral_coin`, `start_time`, `end_time`, `current`, `limit` | n |
| `binance.list_flexible_loan_interest_rates` | Past flexible loan interest rates of an asset | `binance_read` | `coin` (req), `start_time`, `end_time`, `current`, `limit` | n |
| `binance.get_flexible_loan_repay_rate` | Rate for repaying a flexible loan with its collateral | `binance_read` | `loan_coin` (req), `collateral_coin` (req) | n |
| `binance.borrow_flexible_loan` | Borrow an asset against collateral with a flexible loan | `binance_loan` | `loan_coin` (req), `collateral_coin` (req), `loan_amount`, `collateral_amount` | y |
| `binance.repay_flexible_loan` | Repay a flexible loan with the loan asset or its collateral | `binance_loan` | `loan_coin` (req), `collateral_coin` (req), `repay_amount` (req), `collateral_return`, `full_repayment`, `repayment_type` | y |
| `binance.adjust_flexible_loan_ltv` | Add collateral to or remove collateral from a flexible loan | `binance_loan` | `loan_coin` (req), `collateral_coin` (req), `adjustment_amount` (req), `direction` (req) | y |
| `binance.list_dual_investment_products` | Dual Investment products with their strike prices and rates | `binance_read` | `option_type` (req), `exercised_coin` (req), `invest_coin` (req), `page_size`, `page_index` | n |
| `binance.get_dual_investment_accounts` | Total value of your Dual Investment positions | `binance_read` | none | n |
| `binance.list_dual_investment_positions` | Your Dual Investment positions | `binance_read` | `status`, `page_size`, `page_index` | n |
| `binance.subscribe_dual_investment` | Subscribe to a Dual Investment product | `binance_dual_investment` | `id` (req), `order_id` (req), `deposit_amount` (req), `auto_compound_plan` | y |
| `binance.list_mining_algorithms` | Public: mining algorithms Binance Pool supports | `binance_read` | none | n |
| `binance.list_mining_coins` | Public: coins Binance Pool mines | `binance_read` | none | n |
| `binance.list_mining_accounts` | Hashrate of your mining accounts | `binance_read` | `algo` (req), `user_name` (req) | n |
| `binance.get_mining_statistics` | Hashrate, worker counts and earnings of a mining account | `binance_read` | `algo` (req), `user_name` (req) | n |
| `binance.list_mining_workers` | Miners of a mining account | `binance_read` | `algo` (req), `user_name` (req), `page_index`, `sort`, `sort_column`, `worker_status` | n |
| `binance.get_mining_worker` | Hashrate history of one miner | `binance_read` | `algo` (req), `user_name` (req), `worker_name` (req) | n |
| `binance.list_mining_earnings` | Daily mining earnings of a mining account | `binance_read` | `algo` (req), `user_name` (req), `coin`, `start_date`, `end_date`, `page_index`, `page_size` | n |
| `binance.list_mining_bonuses` | Extra bonus payments of a mining account | `binance_read` | `algo` (req), `user_name` (req), `coin`, `start_date`, `end_date`, `page_index`, `page_size` | n |
| `binance.list_mining_account_earnings` | Mining earnings across all your mining accounts | `binance_read` | `algo` (req), `start_date`, `end_date`, `page_index`, `page_size` | n |
| `binance.list_hashrate_resales` | Your hashrate resale configurations | `binance_read` | `page_index`, `page_size` | n |
| `binance.get_hashrate_resale_details` | Daily results of a hashrate resale | `binance_read` | `config_id` (req), `page_index`, `page_size` | n |
| `binance.create_hashrate_resale` | Resell part of your hashrate to another mining account | `binance_mining` | `user_name` (req), `algo` (req), `start_date` (req), `end_date` (req), `to_pool_user` (req), `hash_rate` (req) | y |
| `binance.cancel_hashrate_resale` | Cancel a hashrate resale configuration | `binance_mining` | `config_id` (req), `user_name` (req) | y |
| `binance.get_equity_exchange_info` | Public: tradable US stocks and their trading rules | `binance_read` | `symbol` | n |
| `binance.get_equity_quote` | Public: latest quote of a US stock | `binance_read` | `symbol` (req) | n |
| `binance.list_tokenized_assets` | Public: US stocks that can be minted as tokenized assets | `binance_read` | none | n |
| `binance.list_equity_open_orders` | Your open US stock orders | `binance_read` | none | n |
| `binance.get_equity_order` | A single US stock order | `binance_read` | `order_id`, `client_order_id` | n |
| `binance.list_equity_orders` | Your US stock order history | `binance_read` | `start_time` (req), `end_time` (req), `symbol`, `order_type`, `side`, `order_status`, `current`, `size` | n |
| `binance.list_equity_trades` | Your US stock executions | `binance_read` | `start_time` (req), `end_time` (req), `symbol`, `side`, `order_id`, `current`, `size` | n |
| `binance.list_tokenized_conversions` | History of stock mints and tokenized stock redemptions | `binance_read` | `start_time`, `end_time`, `last_id`, `size` | n |
| `binance.get_tokenized_conversion_status` | Status of a stock mint or tokenized stock redemption | `binance_read` | `issuer_request_id` (req), `convert_type` (req) | n |
| `binance.sign_equity_disclaimer` | Accept the US equity trading disclaimer for your account | `binance_stocks` | none | y |
| `binance.create_equity_order` | Place a US stock order | `binance_stocks` | `symbol` (req), `side` (req), `order_type` (req), `quote_asset`, `price`, `quantity`, `notional`, `time_in_force`, +4 more | y |
| `binance.cancel_equity_order` | Cancel an open US stock order | `binance_stocks` | `order_id` (req) | y |
| `binance.cancel_all_equity_orders` | Cancel all open US stock orders | `binance_stocks` | none | y |
| `binance.mint_tokenized_stock` | Mint tokenized stock from US shares you hold | `binance_stocks` | `underlying_asset` (req), `underlying_asset_amount` (req), `client_order_id` (req) | y |
| `binance.redeem_tokenized_stock` | Redeem tokenized stock back into US shares | `binance_stocks` | `tokenized_asset` (req), `tokenized_asset_amount` (req), `client_order_id` (req) | y |
| `binance.list_c2c_trades` | Your P2P (C2C) trade history | `binance_read` | `trade_type`, `start_timestamp`, `end_timestamp`, `page`, `rows` | n |
| `binance.list_pay_transactions` | Your Binance Pay transactions | `binance_read` | `start_time`, `end_time`, `limit` | n |
| `binance.list_spot_rebates` | Spot referral rebates you earned | `binance_read` | `start_time`, `end_time`, `page` | n |
| `binance.list_fiat_orders` | Fiat deposit or withdrawal history | `binance_read` | `transaction_type` (req), `begin_time`, `end_time`, `page`, `rows` | n |
| `binance.list_fiat_payments` | Crypto bought or sold with fiat | `binance_read` | `transaction_type` (req), `begin_time`, `end_time`, `page`, `rows` | n |
| `binance.get_fiat_order` | Details of a fiat deposit or withdrawal | `binance_read` | `order_no` (req) | n |
| `binance.create_fiat_deposit` | Start a fiat deposit, such as BRL by PIX | `binance_fiat` | `currency` (req), `api_payment_method` (req), `amount` (req) | y |
| `binance.create_fiat_withdrawal` | Withdraw fiat to a bank account, such as BRL by bank transfer | `binance_fiat` | `currency` (req), `api_payment_method` (req), `amount` (req), `account_info` (req) | y |
| `binance.get_gift_card_rsa_key` | RSA public key for encrypting a gift card code before redeeming it | `binance_read` | none | n |
| `binance.get_gift_card_token_limit` | Gift card value limits for a payment token | `binance_read` | `base_token` (req) | n |
| `binance.verify_gift_card` | Check whether a gift card is valid and what it holds | `binance_read` | `reference_no` (req) | n |
| `binance.create_gift_card` | Create a gift card from your funding wallet; the response holds its code | `binance_gift_card` | `token` (req), `amount` (req) | y |
| `binance.create_dual_token_gift_card` | Buy a gift card holding one token, paid in another; the response holds its code | `binance_gift_card` | `base_token` (req), `face_token` (req), `base_token_amount` (req) | y |
| `binance.redeem_gift_card` | Redeem a gift card code into your funding wallet | `binance_gift_card` | `code` (req), `external_uid` | y |
| `binance.get_travel_rule_questionnaire_requirements` | Travel rule questions your Binance entity asks for deposits and withdrawals | `binance_read` | none | n |
| `binance.list_travel_rule_countries` | Countries accepted in travel rule answers | `binance_read` | none | n |
| `binance.list_travel_rule_regions` | Regions of a country accepted in travel rule answers | `binance_read` | `country_code` (req) | n |
| `binance.list_travel_rule_vasps` | Exchanges and custodians you can name as the other side of a transfer | `binance_read` | none | n |
| `binance.list_address_verifications` | Withdrawal addresses you verified for the travel rule | `binance_read` | none | n |
| `binance.list_travel_rule_deposit_records` | Travel rule records of your deposits, filterable by status | `binance_read` | `tr_id`, `tx_id`, `tran_id`, `network`, `coin`, `travel_rule_status`, `pending_questionnaire`, `start_time`, +3 more | n |
| `binance.list_travel_rule_deposits` | Your deposits with their travel rule questionnaires | `binance_read` | `deposit_id`, `tx_id`, `network`, `coin`, `retrieve_questionnaire`, `start_time`, `end_time`, `offset`, +1 more | n |
| `binance.list_travel_rule_withdrawals` | Your withdrawals with their travel rule status | `binance_read` | `tr_id`, `tx_id`, `withdraw_order_id`, `network`, `coin`, `travel_rule_status`, `offset`, `limit`, +2 more | n |
| `binance.submit_travel_rule_deposit_info` | Answer the travel rule questionnaire so a held deposit is credited | `binance_wallet_manage` | `deposit_id` (req), `questionnaire` (req) | y |
| `binance.withdraw_travel_rule` | Withdraw crypto with the travel rule questionnaire your Binance entity requires | `binance_withdraw` | `coin` (req), `address` (req), `amount` (req), `questionnaire` (req), `withdraw_order_id` (req), `network`, `address_tag`, `transaction_fee_flag`, +2 more | y |

## Scope options

Connector-side conventions; Binance API keys don't have OAuth scopes. Every
capability sets `required_scopes: []` and is gated by the scope option that
lists it.

| Scope option | Label | Default | Capabilities |
|---|---|---|---|
| `binance_read` | View Binance account, balances, orders, trades | yes | 250 |
| `binance_trade` | Place and cancel Binance spot orders, use Convert and sweep dust | no | 20 |
| `binance_withdraw` | Withdraw crypto from Binance and change withdrawal settings | no | 4 |
| `binance_transfer` | Move funds between your Binance wallets | no | 1 |
| `binance_earn` | Subscribe to and redeem Binance Simple Earn products | no | 11 |
| `binance_wallet_manage` | Change Binance wallet settings such as BNB fee burn | no | 3 |
| `binance_margin` | Trade, borrow and repay on Binance cross and isolated margin | no | 14 |
| `binance_api_keys` | Create and manage Binance margin special keys and sub account API keys | no | 9 |
| `binance_sub_account` | Create Binance sub accounts and turn on their futures and options | no | 3 |
| `binance_sub_account_transfer` | Move funds and futures positions between Binance master and sub accounts | no | 9 |
| `binance_algo` | Place and cancel Binance spot TWAP and volume participation orders | no | 3 |
| `binance_futures_algo` | Place and cancel Binance USD-M futures TWAP and volume participation orders | no | 3 |
| `binance_staking` | Stake, redeem and wrap ETH and SOL, and use on-chain yields and soft staking | no | 11 |
| `binance_loan` | Borrow, repay and adjust collateral on Binance flexible crypto loans | no | 3 |
| `binance_dual_investment` | Subscribe to Binance Dual Investment products | no | 1 |
| `binance_mining` | Set up and cancel Binance Pool hashrate resale | no | 2 |
| `binance_stocks` | Trade US equities and mint or redeem tokenized stocks on Binance | no | 6 |
| `binance_fiat` | Deposit and withdraw fiat through Binance payment channels | no | 2 |
| `binance_gift_card` | Create and redeem Binance gift cards | no | 3 |

Binance key permissions each scope option needs:

- `binance_read`: "Enable Reading".
- `binance_trade`: "Enable Spot & Margin Trading".
- `binance_withdraw`: "Enable Withdrawals" (Binance also requires an IP
  allowlist on the key for withdrawals).
- `binance_transfer`: "Permits Universal Transfer".
- `binance_margin`: "Enable Spot & Margin Trading" for orders, plus "Enable
  Margin Loan, Repay & Transfer" for borrow, repay and liquidation calls.
- `binance_api_keys`: margin special keys need "Enable Spot & Margin Trading"
  on the calling key; sub account API keys are managed from the master
  account key.
- `binance_sub_account`: a master account key; Binance limits sub accounts
  to corporate and VIP accounts.
- `binance_sub_account_transfer`: "Permits Universal Transfer" on the key
  for universal transfers; the sub to master and sub to sub transfers must
  be called with the sub account's own key.
- `binance_algo`: "Enable Spot & Margin Trading".
- `binance_futures_algo`: "Enable Futures".
- `binance_loan`: "Enable Spot & Margin Trading"; Binance marks flexible
  loan writes as TRADE calls.
- `binance_stocks`: "Enable Spot & Margin Trading"; the account must sign
  the US equity disclaimer once (`binance.sign_equity_disclaimer`).
- `binance_fiat`: "Enable Spot & Margin Trading"; fiat deposit and
  withdrawal only work in regions with a supported channel (BRL by PIX and
  bank transfer today).
- `binance_gift_card`: not verified against a live key; Binance marks the
  gift card endpoints USER_DATA, so "Enable Reading" may be enough.
- `binance_mining`: "Enable Reading" is enough for Binance Pool calls,
  including hashrate resale; not verified against a live key.
- `binance_staking`, `binance_dual_investment`, `binance_earn` and
  `binance_wallet_manage`: not verified against a live key. Binance lists
  no dedicated permission for them; enable reading, and trading if Binance
  rejects the call.

## Dedup tokens

Money-moving calls require a client token and generate a UUID4 when the
caller omits it (max 36 chars, `[.A-Za-z0-9:/_-]`). A caller-supplied
`client_algo_id` or `client_order_id` is also checked against the stricter
format listed below:

| Capability | Token | Binance behaviour |
|---|---|---|
| `binance.create_order`, `binance.create_sor_order`, `binance.cancel_replace_order` | `new_client_order_id` | Rejected while an open order has the same id |
| `binance.create_o*_order_list` | `list_client_order_id` | Rejected while an open order list has the same id |
| `binance.create_margin_order` | `new_client_order_id` | Rejected while an open margin order has the same id |
| `binance.create_margin_o*_order_list` | `list_client_order_id` | Rejected while an open margin order list has the same id |
| `binance.withdraw`, `binance.withdraw_travel_rule` | `withdraw_order_id` | Not deduplicated upstream; find the withdrawal with `binance.get_withdraw_history` |
| `binance.dust_convert` | `client_id` | Identifies the conversion request |
| `binance.create_*_twap_order`, `binance.create_*_vp_order` | `client_algo_id` | Unique among algo orders; generated as 32 hex chars, the length Binance expects |
| `binance.create_equity_order`, `binance.mint_tokenized_stock`, `binance.redeem_tokenized_stock` | `client_order_id` | Idempotency key; Binance wants 32 to 36 of `[a-zA-Z0-9_-]`, which a UUID4 satisfies |
| `binance.sub_account_universal_transfer` | `client_tran_id` | Must be unique; find the transfer with `binance.list_sub_account_universal_transfers` |

These money-moving calls accept no dedup token upstream:

- `binance.universal_transfer` and the other sub account transfers
- Convert limit orders
- Simple Earn, BFUSD and RWUSD subscribe and redeem
- staking subscribe, redeem, wrap and claim calls
- margin borrow, repay and liquidation calls
- flexible loan borrow, repay and collateral adjustments
- Dual Investment subscriptions
- fiat deposits and withdrawals, and gift card create and redeem

`binance.accept_convert_quote` is naturally single-use: each `quote_id`
executes at most once.

## Response scrubbing

`binance.create_margin_special_key` and `binance.create_sub_account_api_key`
require a `public_key` (Ed25519 or RSA) so Binance never mints an HMAC secret
for the agent; the adapter still drops any `secretKey` field from the
response. Both send the public key in a form body, which Binance requires,
and sign the query string followed by the body.

`binance.move_sub_account_position` sends `order_args` in the form body as
indexed fields (`orderArgs[0].symbol`, `orderArgs[0].quantity`,
`orderArgs[0].positionSide`, then `orderArgs[1]...`), the format Binance
documents.

`binance.create_gift_card` and `binance.create_dual_token_gift_card` return
the new card's redeemable `code`. That code is the value of the card, not a
credential for the Binance account, so it is passed through; treat it like
cash.

## Response envelopes

Mining, C2C, Pay, rebate, fiat and gift card routes return
`{code, message, data}` with HTTP 200 even when the call fails. The adapter returns `data` (plus `total` when present) under the
capability's result key and raises `BAD_REQUEST` with Binance's message
when `success` is false or `code` is non-zero.

## Verify method

**Probe:** `binance.get_account` (`GET /api/v3/account`, signed). One call, no fallback. Uses the connection's `environment`.

**Credentials exercised:** the stored `api_key` in the `X-MBX-APIKEY` header AND the `api_secret` used to HMAC-SHA256-sign the `timestamp`/`recvWindow` query string (NOT a Bearer scheme — Binance uses a signed-request scheme).

**Status mapping:**
- 200 → `verified=true` (response carries balances; trim before logging).
- 401 (`-2014` / `-2015` API-key format invalid) → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 (`-1022` invalid signature) → `INVALID_TOKEN` (`api_secret` wrong or clock skew > `recvWindow`).
- 418 (IP banned) → `INVALID_TOKEN` with hint to allowlist the connector host.
- 429 → `RATE_LIMITED` (transient; Binance returns `X-MBX-USED-WEIGHT-1M` + `Retry-After`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **HMAC-SHA256 signing.** Signed requests append a `signature` query
  parameter — HMAC-SHA256 of the alphabetized query+body string, keyed by
  the secret. Adds `timestamp` (ms) automatically.
- **`X-MBX-APIKEY` header** for the API key (not Bearer).
- **`X-MBX-USED-WEIGHT-1m`** header surfaces rate-limit weight consumed —
  adapter exposes it on the response but doesn't throttle locally.
- **Three environments** sharing the same handler; `environment` defaults to
  `live`. `us` and `testnet` use different secrets (a `live` key won't work
  against `binance.us`).
- **`recv_window` cap.** 60000 ms maximum; raise it if you see clock skew
  errors on slow networks.

## Roadmap

- **Futures, options and portfolio margin** (`fapi`, `dapi`, `eapi`,
  `papi` hosts) are out of scope for this connector; a follow-up connector
  may model them separately.
- **Travel rule broker endpoints** (`/sapi/v1/localentity/broker/...`) are
  for brokers of local entities and are left out, as are
  `GET /sapi/v1/localentity/withdraw/history` and
  `PUT /sapi/v1/localentity/deposit/provide-info`, which their v2 versions
  replace.
- **Older sub account versions** (`/sapi/v1/sub-account/futures/account`,
  `positionRisk`, `accountSummary`, `/sapi/v3/sub-account/assets` and
  `POST /sapi/v1/sub-account/subAccountApi`) are left out; the newer
  versions this connector uses return the same data.
- **VIP loans** need VIP or institutional approval, **copy trading lead
  trader** endpoints need lead trader approval, **Binance Alpha** market
  data lives on a separate host, and **Web3 wallet prediction markets** use
  a separate product surface; all are out of scope.
- **Fiat `ext`** (a free-form object on fiat deposit and withdrawal) is not
  exposed; Binance does not document its fields.
- **User data streams** are WebSocket only and out of scope.
