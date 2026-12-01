"""Kraken capability declarations for the ConnectorService contract."""

_BALANCE_SCOPE = {
    "scope": "balance",
    "label": "View account balances",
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
    "default": True,
}

_ORDERS_SCOPE = {
    "scope": "orders",
    "label": "View and manage orders",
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
    "default": True,
}

_TRADES_SCOPE = {
    "scope": "trades",
    "label": "View trade history",
    "capabilities": [
        "kraken.get_trade_history",
        "kraken.query_trades",
        "kraken.get_open_positions",
    ],
    "default": True,
}

_LEDGER_SCOPE = {
    "scope": "ledger",
    "label": "View ledger entries",
    "capabilities": ["kraken.get_ledger", "kraken.query_ledgers"],
    "default": True,
}

_ACCOUNT_SCOPE = {
    "scope": "account",
    "label": "View API key details and wallet accounts",
    "capabilities": ["kraken.get_api_key_info", "kraken.list_wallet_accounts"],
    "default": True,
}

_EXPORT_SCOPE = {
    "scope": "export",
    "label": "Request and manage trade and ledger export reports",
    "capabilities": [
        "kraken.add_export",
        "kraken.get_export_status",
        "kraken.remove_export",
    ],
    "default": False,
}

_EARN_SCOPE = {
    "scope": "earn",
    "label": "Move funds into and out of Kraken Earn strategies",
    "capabilities": ["kraken.allocate_earn_funds", "kraken.deallocate_earn_funds"],
    "default": False,
}

_PAIR = {
    "type": "string",
    "description": "Trading pair (e.g., XBTUSD, ETHUSD)",
}

_FUNDING_SCOPE = {
    "scope": "funding",
    "label": "View deposit and withdrawal methods, limits, addresses and history",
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
    "default": True,
}

_DEPOSIT_SCOPE = {
    "scope": "deposit",
    "label": "Generate new deposit addresses",
    "capabilities": ["kraken.claim_deposit_address"],
    "default": False,
}

_WITHDRAW_SCOPE = {
    "scope": "withdraw",
    "label": "Withdraw funds to saved addresses and cancel pending withdrawals",
    "capabilities": ["kraken.withdraw", "kraken.cancel_withdrawal"],
    "default": False,
}

_WITHDRAWAL_ADDRESSES_SCOPE = {
    "scope": "withdrawal_addresses",
    "label": "Add, rename and delete saved withdrawal addresses",
    "capabilities": [
        "kraken.create_withdrawal_address",
        "kraken.update_withdrawal_address",
        "kraken.delete_withdrawal_address",
    ],
    "default": False,
}

_SUBACCOUNTS_SCOPE = {
    "scope": "subaccounts",
    "label": "Create subaccounts and move funds between master and subaccounts",
    "capabilities": ["kraken.create_subaccount", "kraken.account_transfer"],
    "default": False,
}

_WITH_CURSOR = {
    "type": "boolean",
    "description": "Page with cursors instead of offset; next_cursor comes back when more exist",
}

_CURSOR = {
    "type": "string",
    "description": "next_cursor from a previous call",
}

_FUNDING_CURSOR = {
    "type": "string",
    "description": "next_cursor from a previous call; it keeps the first call's filters, others are ignored",
}

_USERREF_FILTER = {
    "type": "integer",
    "description": "Only return orders placed with this user reference number",
}

_CL_ORD_ID_FILTER = {
    "type": "string",
    "description": "Only return the order placed with this client order ID",
}

_CONSOLIDATE_TAKER = {
    "type": "boolean",
    "description": "Merge fills of one taker trade into a single trade (default true)",
}

_WITHOUT_COUNT = {
    "type": "boolean",
    "description": "Skip the total count for a faster response; count comes back as 0",
}

_ACCOUNT_ID = {
    "type": "string",
    "x-enum-from": "kraken.list_wallet_accounts",
    "description": "Wallet account ID from wallet accounts; omit for the default wallet",
}

_DIRECTION = {
    "type": "string",
    "enum": ["deposit", "withdraw"],
    "description": "Whether to list deposit or withdrawal options",
}

_ASSET_CLASS = {
    "type": "string",
    "enum": ["currency", "tokenized_asset"],
    "description": "Asset class: currency for crypto and fiat, tokenized_asset for xStocks",
}

_FUNDING_ASSET = {
    "type": "string",
    "description": "Asset name as listed in funding assets, e.g. USDC",
}

_METHOD_ID = {
    "type": "string",
    "x-enum-from": "kraken.list_funding_methods",
    "description": "Funding method ID from funding methods",
}

_NETWORK_ID = {
    "type": "string",
    "x-enum-from": "kraken.list_funding_networks",
    "description": "Network ID from funding networks",
}

_NETWORK_GROUP_ID = {
    "type": "string",
    "x-enum-from": "kraken.list_funding_networks",
    "description": "Network group ID from funding networks",
}

_ADDRESS_ID = {
    "type": "string",
    "x-enum-from": "kraken.list_withdrawal_addresses",
    "description": "Saved address ID from withdrawal addresses, e.g. AB7J4FF-BGM7G-V2JMIH",
}

_REBASE_MULTIPLIER = {
    "type": "string",
    "enum": ["rebased", "base"],
    "description": "For xStocks, show amounts in rebased or base units",
}

_FUNDING_LIMIT = {
    "type": "integer",
    "minimum": 1,
    "maximum": 500,
    "description": "Maximum results per page",
}

_FUNDING_TIME = {
    "type": "string",
    "format": "date-time",
}

CAPABILITIES = [
    {
        "capability_id": "kraken.get_account_balance",
        "provider": "kraken",
        "description": "Retrieve account balances for all assets",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["balance"],
        "scope_options": [_BALANCE_SCOPE],
    },
    {
        "capability_id": "kraken.get_trade_balance",
        "provider": "kraken",
        "description": "Retrieve trade balance including equity and margin",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset": {
                    "type": "string",
                    "description": "Base asset for balance calculation (default: ZUSD)",
                },
            },
        },
        "required_scopes": ["balance"],
        "scope_options": [_BALANCE_SCOPE],
    },
    {
        "capability_id": "kraken.get_open_orders",
        "provider": "kraken",
        "description": "Retrieve currently open orders",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "trades": {
                    "type": "boolean",
                    "description": "Include related trades in output",
                },
                "userref": _USERREF_FILTER,
                "cl_ord_id": _CL_ORD_ID_FILTER,
                "consolidate_taker": _CONSOLIDATE_TAKER,
                "with_cursor": _WITH_CURSOR,
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum orders per page when paging with cursors (default 50)",
                },
                "cursor": _CURSOR,
            },
        },
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    {
        "capability_id": "kraken.get_closed_orders",
        "provider": "kraken",
        "description": "Retrieve closed orders with optional date filtering",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start": {
                    "type": "number",
                    "description": "Start unix timestamp or order txid for results",
                },
                "end": {
                    "type": "number",
                    "description": "End unix timestamp or order txid for results",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Offset for pagination",
                },
                "trades": {
                    "type": "boolean",
                    "description": "Include related trade IDs in output",
                },
                "userref": _USERREF_FILTER,
                "cl_ord_id": _CL_ORD_ID_FILTER,
                "closetime": {
                    "type": "string",
                    "enum": ["open", "close", "both"],
                    "description": "Which order time start and end filter on (default both)",
                },
                "consolidate_taker": _CONSOLIDATE_TAKER,
                "without_count": _WITHOUT_COUNT,
                "with_cursor": _WITH_CURSOR,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    {
        "capability_id": "kraken.get_trade_history",
        "provider": "kraken",
        "description": "Retrieve trade history with optional type and date filtering",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": [
                        "all",
                        "any position",
                        "closed position",
                        "closing position",
                        "no position",
                    ],
                    "description": "Type of trade to filter by",
                },
                "start": {
                    "type": "number",
                    "description": "Start unix timestamp for results",
                },
                "end": {
                    "type": "number",
                    "description": "End unix timestamp for results",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Offset for pagination",
                },
                "pair": {
                    "type": "string",
                    "description": "Only return trades on this pair, e.g. XBTUSD",
                },
                "trades": {
                    "type": "boolean",
                    "description": "Include trades related to each position",
                },
                "ledgers": {
                    "type": "boolean",
                    "description": "Include the ledger entry IDs of each trade",
                },
                "consolidate_taker": _CONSOLIDATE_TAKER,
                "without_count": _WITHOUT_COUNT,
                "with_cursor": _WITH_CURSOR,
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum trades per page when paging with cursors",
                },
                "cursor": _CURSOR,
            },
        },
        "required_scopes": ["trades"],
        "scope_options": [_TRADES_SCOPE],
    },
    {
        "capability_id": "kraken.get_ledger",
        "provider": "kraken",
        "description": "Retrieve ledger entries (deposits, withdrawals, trades, fees)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset": {
                    "type": "string",
                    "description": "Comma-delimited list of assets to filter by",
                },
                "type": {
                    "type": "string",
                    "enum": [
                        "all",
                        "deposit",
                        "withdrawal",
                        "trade",
                        "margin",
                        "rollover",
                        "credit",
                        "transfer",
                        "settled",
                        "staking",
                        "sale",
                        "adjustment",
                        "dividend",
                        "nft_rebate",
                    ],
                    "description": "Type of ledger entry to filter by",
                },
                "start": {
                    "type": "number",
                    "description": "Start unix timestamp for results",
                },
                "end": {
                    "type": "number",
                    "description": "End unix timestamp for results",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Offset for pagination",
                },
                "without_count": _WITHOUT_COUNT,
                "with_cursor": _WITH_CURSOR,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": ["ledger"],
        "scope_options": [_LEDGER_SCOPE],
    },
    {
        "capability_id": "kraken.get_ticker",
        "provider": "kraken",
        "description": "Get ticker information for a trading pair",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pair": {
                    "type": "string",
                    "description": "Trading pair (e.g., XBTUSD, ETHUSD)",
                },
            },
            "required": ["pair"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "kraken.get_ohlc",
        "provider": "kraken",
        "description": "Get OHLC (candlestick) data for a trading pair",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pair": {
                    "type": "string",
                    "description": "Trading pair (e.g., XBTUSD, ETHUSD)",
                },
                "interval": {
                    "type": "integer",
                    "enum": [1, 5, 15, 30, 60, 240, 1440, 10080, 21600],
                    "description": "Time frame interval in minutes",
                },
                "since": {
                    "type": "number",
                    "description": "Return data since given unix timestamp",
                },
            },
            "required": ["pair"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "kraken.get_orderbook",
        "provider": "kraken",
        "description": "Get order book (market depth) for a trading pair",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pair": {
                    "type": "string",
                    "description": "Trading pair (e.g., XBTUSD, ETHUSD)",
                },
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "description": "Maximum number of asks/bids to return",
                },
            },
            "required": ["pair"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "kraken.place_order",
        "provider": "kraken",
        "description": "Place a new order (market, limit, stop-loss, take-profit)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pair": {
                    "type": "string",
                    "description": "Trading pair (e.g., XBTUSD, ETHUSD)",
                },
                "type": {
                    "type": "string",
                    "enum": ["buy", "sell"],
                    "description": "Order direction",
                },
                "ordertype": {
                    "type": "string",
                    "enum": [
                        "market",
                        "limit",
                        "stop-loss",
                        "take-profit",
                        "stop-loss-limit",
                        "take-profit-limit",
                    ],
                    "description": "Order type",
                },
                "volume": {
                    "type": "number",
                    "description": "Order volume in base currency",
                },
                "price": {
                    "type": "string",
                    "description": "Limit price (for limit orders) or trigger price (for stop/take-profit)",
                },
                "price2": {
                    "type": "string",
                    "description": "Secondary price (for stop-loss-limit / take-profit-limit)",
                },
                "leverage": {
                    "type": "string",
                    "description": "Leverage amount (e.g., '2:1')",
                },
                "validate": {
                    "type": "boolean",
                    "description": "Validate inputs only, do not submit order",
                },
            },
            "required": ["pair", "type", "ordertype", "volume"],
        },
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    {
        "capability_id": "kraken.cancel_order",
        "provider": "kraken",
        "description": "Cancel an open order by txid or client order ID",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "txid": {
                    "type": "string",
                    "x-enum-from": "kraken.get_open_orders",
                    "description": "Transaction ID of the order to cancel; give this or cl_ord_id",
                },
                "cl_ord_id": {
                    "type": "string",
                    "description": "Client order ID set when the order was placed; give this or txid",
                },
            },
        },
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    # --- Market data ---
    {
        "capability_id": "kraken.get_server_time",
        "provider": "kraken",
        "description": "Get Kraken's unix and RFC1123 time; use it to check clock drift for nonces",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "kraken.get_system_status",
        "provider": "kraken",
        "description": "Get exchange trading status with upcoming maintenance and incidents",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "kraken.get_maintenance_schedule",
        "provider": "kraken",
        "description": "List scheduled maintenance events in the next 7 days",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "kraken.get_asset_info",
        "provider": "kraken",
        "description": "Get metadata for assets available on Kraken",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset": {
                    "type": "string",
                    "description": "Comma-delimited asset codes to look up, e.g. XBT,ETH; omit for all",
                },
                "aclass": {
                    "type": "string",
                    "enum": ["currency", "tokenized_asset"],
                    "description": "Asset class to filter by; tokenized_asset means xStocks",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "kraken.get_asset_pairs",
        "provider": "kraken",
        "description": "Get tradable pairs with precision, minimums, leverage and status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pair": {
                    "type": "string",
                    "description": "Comma-delimited trading pairs, e.g. XBTUSD,ETHUSD; omit for all",
                },
                "info": {
                    "type": "string",
                    "enum": ["info", "leverage", "fees", "margin"],
                    "description": "Subset of pair info to return (default: info)",
                },
                "aclass_base": {
                    "type": "string",
                    "enum": ["currency", "tokenized_asset"],
                    "description": "Asset class of the base asset to filter by",
                },
                "country_code": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 code to list only pairs available there, e.g. US",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "kraken.get_recent_trades",
        "provider": "kraken",
        "description": "Get recent public trades for a trading pair",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pair": _PAIR,
                "since": {
                    "type": "string",
                    "description": "Return trades after this id; use 'last' from a previous call",
                },
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum number of trades to return (default 1000)",
                },
            },
            "required": ["pair"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "kraken.get_recent_spreads",
        "provider": "kraken",
        "description": "Get recent top-of-book bid/ask spreads for a trading pair",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pair": _PAIR,
                "since": {
                    "type": "integer",
                    "description": "Return spreads after this id; use 'last' from a previous call",
                },
            },
            "required": ["pair"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "kraken.get_grouped_orderbook",
        "provider": "kraken",
        "description": "Get order book volume aggregated over grouped price levels",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pair": _PAIR,
                "depth": {
                    "type": "integer",
                    "enum": [10, 25, 100, 250, 1000],
                    "description": "Number of grouped price levels per side",
                },
                "grouping": {
                    "type": "integer",
                    "enum": [1, 5, 10, 25, 50, 100, 250, 500, 1000],
                    "description": "Number of ticks combined into each price level",
                },
            },
            "required": ["pair"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "kraken.get_level3_orderbook",
        "provider": "kraken",
        "description": "Get the level 3 order book with individual orders at each price",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pair": _PAIR,
                "depth": {
                    "type": "integer",
                    "enum": [0, 10, 25, 100, 250, 1000],
                    "description": "Price levels per side; 0 returns the full book",
                },
            },
            "required": ["pair"],
        },
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    {
        "capability_id": "kraken.get_pre_trade",
        "provider": "kraken",
        "description": "Get regulatory pre-trade data: top 10 aggregated price levels",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "symbol": {
                    "type": "string",
                    "description": "Currency pair symbol, e.g. BTC/USD",
                },
            },
            "required": ["symbol"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "kraken.get_post_trade",
        "provider": "kraken",
        "description": "Get regulatory post-trade data: executed trades on the spot exchange",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "symbol": {
                    "type": "string",
                    "description": "Currency pair symbol to filter by, e.g. BTC/USD",
                },
                "from_ts": {
                    "type": "string",
                    "description": "Only trades after this RFC3339 timestamp; use last_ts to page",
                },
                "to_ts": {
                    "type": "string",
                    "description": "Only trades at or before this RFC3339 timestamp",
                },
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum number of trades to return",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    # --- Account data ---
    {
        "capability_id": "kraken.get_extended_balance",
        "provider": "kraken",
        "description": "Retrieve balances per asset including credit and amounts held for trades",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["balance"],
        "scope_options": [_BALANCE_SCOPE],
    },
    {
        "capability_id": "kraken.get_credit_lines",
        "provider": "kraken",
        "description": "Retrieve credit line details for VIP accounts with a credit line",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["balance"],
        "scope_options": [_BALANCE_SCOPE],
    },
    {
        "capability_id": "kraken.get_trade_volume",
        "provider": "kraken",
        "description": "Retrieve 30-day trading volume and the fee tier per pair",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pair": {
                    "type": "string",
                    "description": "Comma-delimited pairs to get fees for, e.g. XBTUSD; omit for volume only",
                },
                "fee_schedule": {
                    "type": "boolean",
                    "description": "Include the full fee schedule per pair",
                },
            },
        },
        "required_scopes": ["balance"],
        "scope_options": [_BALANCE_SCOPE],
    },
    {
        "capability_id": "kraken.query_orders",
        "provider": "kraken",
        "description": "Retrieve specific open or closed orders by transaction ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "txid": {
                    "type": "string",
                    "x-enum-from": "kraken.get_open_orders",
                    "description": "Order ID, or up to 50 comma-delimited IDs, from open or closed orders",
                },
                "trades": {
                    "type": "boolean",
                    "description": "Include related trade IDs in output",
                },
                "userref": {
                    "type": "integer",
                    "description": "Only return orders with this client reference number",
                },
                "cl_ord_id": _CL_ORD_ID_FILTER,
                "consolidate_taker": {
                    "type": "boolean",
                    "description": "Consolidate trades by individual taker trades",
                },
            },
            "required": ["txid"],
        },
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    {
        "capability_id": "kraken.get_order_amends",
        "provider": "kraken",
        "description": "Retrieve the audit trail of amends made to an order",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "x-enum-from": "kraken.get_open_orders",
                    "description": "Order ID of the amended order, from open or closed orders",
                },
            },
            "required": ["order_id"],
        },
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    {
        "capability_id": "kraken.query_trades",
        "provider": "kraken",
        "description": "Retrieve specific trades by trade ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "txid": {
                    "type": "string",
                    "x-enum-from": "kraken.get_trade_history",
                    "description": "Trade ID, or up to 20 comma-delimited IDs, from trade history",
                },
                "trades": {
                    "type": "boolean",
                    "description": "Include trades related to the position in output",
                },
                "ledgers": {
                    "type": "boolean",
                    "description": "Include related ledger entry IDs in output",
                },
            },
            "required": ["txid"],
        },
        "required_scopes": ["trades"],
        "scope_options": [_TRADES_SCOPE],
    },
    {
        "capability_id": "kraken.get_open_positions",
        "provider": "kraken",
        "description": "Retrieve open margin positions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "txid": {
                    "type": "string",
                    "description": "Comma-delimited position trade IDs to limit output to",
                },
                "docalcs": {
                    "type": "boolean",
                    "description": "Include current value and unrealised profit and loss",
                },
                "consolidation": {
                    "type": "string",
                    "enum": ["market"],
                    "description": "Consolidate positions by market",
                },
            },
        },
        "required_scopes": ["trades"],
        "scope_options": [_TRADES_SCOPE],
    },
    {
        "capability_id": "kraken.query_ledgers",
        "provider": "kraken",
        "description": "Retrieve specific ledger entries by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "x-enum-from": "kraken.get_ledger",
                    "description": "Ledger entry ID, or up to 20 comma-delimited IDs, from the ledger",
                },
            },
            "required": ["id"],
        },
        "required_scopes": ["ledger"],
        "scope_options": [_LEDGER_SCOPE],
    },
    {
        "capability_id": "kraken.get_api_key_info",
        "provider": "kraken",
        "description": "Retrieve the connected API key's name, permissions and restrictions",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["account"],
        "scope_options": [_ACCOUNT_SCOPE],
    },
    {
        "capability_id": "kraken.list_wallet_accounts",
        "provider": "kraken",
        "description": "List wallet accounts; their IDs are the account_id used by funding calls",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["account"],
        "scope_options": [_ACCOUNT_SCOPE],
    },
    # --- Data exports ---
    {
        "capability_id": "kraken.add_export",
        "provider": "kraken",
        "description": "Request a trades or ledgers export report",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "report": {
                    "type": "string",
                    "enum": ["trades", "ledgers"],
                    "description": "Type of data to export",
                },
                "description": {
                    "type": "string",
                    "description": "Label for the report, shown in export status",
                },
                "format": {
                    "type": "string",
                    "enum": ["CSV", "TSV"],
                    "description": "File format of the report (default CSV)",
                },
                "fields": {
                    "type": "string",
                    "description": "Comma-delimited fields to include; omit for all",
                },
                "start": {
                    "type": "integer",
                    "description": "Report start unix timestamp (default: first of this month)",
                },
                "end": {
                    "type": "integer",
                    "description": "Report end unix timestamp (default: now)",
                },
            },
            "required": ["report", "description"],
        },
        "required_scopes": ["export"],
        "scope_options": [_EXPORT_SCOPE],
    },
    {
        "capability_id": "kraken.get_export_status",
        "provider": "kraken",
        "description": "List requested export reports and their processing status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "report": {
                    "type": "string",
                    "enum": ["trades", "ledgers"],
                    "description": "Type of reports to list",
                },
            },
            "required": ["report"],
        },
        "required_scopes": ["export"],
        "scope_options": [_EXPORT_SCOPE],
    },
    {
        "capability_id": "kraken.remove_export",
        "provider": "kraken",
        "description": "Cancel a queued export report or delete a processed one",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "x-enum-from": "kraken.get_export_status",
                    "description": "Report ID from export status",
                },
                "type": {
                    "type": "string",
                    "enum": ["cancel", "delete"],
                    "description": "cancel for queued or processing reports, delete for processed ones",
                },
            },
            "required": ["id", "type"],
        },
        "required_scopes": ["export"],
        "scope_options": [_EXPORT_SCOPE],
    },
    # --- Order management ---
    {
        "capability_id": "kraken.amend_order",
        "provider": "kraken",
        "description": "Amend an open order's quantity or prices in place, keeping its IDs",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "txid": {
                    "type": "string",
                    "x-enum-from": "kraken.get_open_orders",
                    "description": "Order ID from open orders; give this or cl_ord_id",
                },
                "cl_ord_id": {
                    "type": "string",
                    "description": "Client order ID set when the order was placed; give this or txid",
                },
                "order_qty": {
                    "type": "string",
                    "description": "New order quantity in the base asset",
                },
                "display_qty": {
                    "type": "string",
                    "description": "New visible quantity for iceberg orders",
                },
                "limit_price": {
                    "type": "string",
                    "description": "New limit price; prefix + or - or suffix % for relative pricing",
                },
                "trigger_price": {
                    "type": "string",
                    "description": "New trigger price for stop and take-profit orders",
                },
                "pair": {
                    "type": "string",
                    "description": "Pair symbol; required only for xStocks orders",
                },
                "post_only": {
                    "type": "boolean",
                    "description": "Reject a limit price change that would take liquidity",
                },
                "deadline": {
                    "type": "string",
                    "description": "RFC3339 time after which the engine rejects the amend",
                },
            },
        },
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    {
        "capability_id": "kraken.edit_order",
        "provider": "kraken",
        "description": "Replace an open order with new volume or prices (new txid)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "txid": {
                    "type": "string",
                    "x-enum-from": "kraken.get_open_orders",
                    "description": "Order ID of the open order to edit, from open orders",
                },
                "pair": _PAIR,
                "asset_class": {
                    "type": "string",
                    "enum": ["tokenized_asset"],
                    "description": "Set to tokenized_asset for xStocks pairs; omit for crypto pairs",
                },
                "volume": {
                    "type": "string",
                    "description": "New order volume in the base asset",
                },
                "displayvol": {
                    "type": "string",
                    "description": "New visible quantity for iceberg orders",
                },
                "price": {
                    "type": "string",
                    "description": "New limit price, or trigger price for stop and take-profit orders",
                },
                "price2": {
                    "type": "string",
                    "description": "New secondary limit price for stop-loss-limit and take-profit-limit",
                },
                "oflags": {
                    "type": "string",
                    "description": "Order flags to set; only post (post-only) can be changed",
                },
                "userref": {
                    "type": "integer",
                    "minimum": -2147483648,
                    "maximum": 2147483647,
                    "description": "Client reference number for the replacement order",
                },
                "deadline": {
                    "type": "string",
                    "description": "RFC3339 time after which the engine rejects the edit",
                },
                "cancel_response": {
                    "type": "boolean",
                    "description": "Return a pending-replace response before the edit completes",
                },
                "validate": {
                    "type": "boolean",
                    "description": "Validate inputs only, do not edit the order",
                },
            },
            "required": ["txid", "pair"],
        },
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    {
        "capability_id": "kraken.cancel_all_orders",
        "provider": "kraken",
        "description": "Cancel every open order on the account",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    {
        "capability_id": "kraken.cancel_all_orders_after",
        "provider": "kraken",
        "description": "Set a dead man's switch that cancels all open orders after a timeout",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "timeout": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 86399,
                    "description": "Seconds until all orders are cancelled; 0 disables the timer",
                },
            },
            "required": ["timeout"],
        },
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    {
        "capability_id": "kraken.add_order_batch",
        "provider": "kraken",
        "description": "Place 2 to 15 orders on one pair in a single request",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pair": _PAIR,
                "orders": {
                    "type": "array",
                    "minItems": 2,
                    "maxItems": 15,
                    "description": "Orders to place; each gets a generated cl_ord_id unless it sets one",
                    "items": {
                        "type": "object",
                        "properties": {
                            "type": {
                                "type": "string",
                                "enum": ["buy", "sell"],
                                "description": "Order direction",
                            },
                            "ordertype": {
                                "type": "string",
                                "enum": [
                                    "market",
                                    "limit",
                                    "iceberg",
                                    "stop-loss",
                                    "take-profit",
                                    "stop-loss-limit",
                                    "take-profit-limit",
                                    "trailing-stop",
                                    "trailing-stop-limit",
                                    "settle-position",
                                ],
                                "description": "Order type",
                            },
                            "volume": {
                                "type": "string",
                                "description": "Order volume in the base asset",
                            },
                            "price": {
                                "type": "string",
                                "description": "Limit price, or trigger price for stop and take-profit orders",
                            },
                            "price2": {
                                "type": "string",
                                "description": "Secondary limit price for *-limit order types",
                            },
                            "displayvol": {
                                "type": "string",
                                "description": "Visible quantity for iceberg orders",
                            },
                            "trigger": {
                                "type": "string",
                                "enum": ["index", "last"],
                                "description": "Price signal that triggers stop and take-profit orders",
                            },
                            "leverage": {
                                "type": "string",
                                "description": "Leverage amount (e.g., '2:1')",
                            },
                            "reduce_only": {
                                "type": "boolean",
                                "description": "Only reduce an existing position",
                            },
                            "stptype": {
                                "type": "string",
                                "enum": [
                                    "cancel-newest",
                                    "cancel-oldest",
                                    "cancel-both",
                                ],
                                "description": "Self trade prevention behaviour",
                            },
                            "oflags": {
                                "type": "string",
                                "description": "Comma-delimited order flags, e.g. post,fciq",
                            },
                            "timeinforce": {
                                "type": "string",
                                "enum": ["GTC", "IOC", "GTD"],
                                "description": "Time in force (default GTC)",
                            },
                            "starttm": {
                                "type": "string",
                                "description": "Scheduled start: unix time, +seconds from now, or 0 for now",
                            },
                            "expiretm": {
                                "type": "string",
                                "description": "Expiry for GTD orders: unix time or +seconds from now",
                            },
                            "userref": {
                                "type": "integer",
                                "minimum": -2147483648,
                                "maximum": 2147483647,
                                "description": "Client reference number; replaces the generated cl_ord_id",
                            },
                            "cl_ord_id": {
                                "type": "string",
                                "description": "Client order ID, unique among open orders; a UUID is generated if omitted",
                            },
                        },
                        "required": ["type", "ordertype", "volume"],
                    },
                },
                "deadline": {
                    "type": "string",
                    "description": "RFC3339 time after which the engine rejects the batch",
                },
                "asset_class": {
                    "type": "string",
                    "enum": ["tokenized_asset"],
                    "description": "Set to tokenized_asset for xStocks pairs",
                },
                "validate": {
                    "type": "boolean",
                    "description": "Validate inputs only, do not submit orders",
                },
            },
            "required": ["pair", "orders"],
        },
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    {
        "capability_id": "kraken.cancel_order_batch",
        "provider": "kraken",
        "description": "Cancel up to 50 open orders by order ID or client order ID",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "txids": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "x-enum-from": "kraken.get_open_orders",
                    },
                    "maxItems": 50,
                    "description": "Order IDs from open orders",
                },
                "cl_ord_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 50,
                    "description": "Client order IDs set when the orders were placed",
                },
            },
        },
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    # --- Algo strategies ---
    {
        "capability_id": "kraken.add_strategy",
        "provider": "kraken",
        "description": "Start a TWAP strategy that buys or sells volume evenly over time",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "strategy_type": {
                    "type": "string",
                    "enum": ["twap"],
                    "description": "Strategy type; twap is the only one supported",
                },
                "symbol": {
                    "type": "string",
                    "description": "Spot pair to trade, e.g. BTC/USD or XBTUSD",
                },
                "asset_class": {
                    "type": "string",
                    "enum": ["forex"],
                    "description": "Asset class of the pair; standard spot pairs are forex",
                },
                "side": {
                    "type": "string",
                    "enum": ["buy", "sell"],
                    "description": "Direction of the strategy",
                },
                "volume": {
                    "type": "string",
                    "description": "Total quantity to execute, in the base asset",
                },
                "ordertype": {
                    "type": "string",
                    "enum": ["market", "limit"],
                    "description": "Order type of the child orders",
                },
                "price": {
                    "type": "string",
                    "description": "Limit price of the child orders; required for limit",
                },
                "starttm": {
                    "type": "string",
                    "description": "Start: 0 for now, +seconds from now, or unix time (max 30 days out)",
                },
                "expiretm": {
                    "type": "string",
                    "description": "End: +seconds from now or unix time; at least 60s after start",
                },
                "validate": {
                    "type": "boolean",
                    "description": "Validate inputs only, do not create the strategy",
                },
            },
            "required": ["symbol", "side", "volume", "ordertype", "expiretm"],
        },
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    {
        "capability_id": "kraken.cancel_strategy",
        "provider": "kraken",
        "description": "Cancel a pending or running algo strategy",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "strategy_id": {
                    "type": "string",
                    "x-enum-from": "kraken.get_open_strategies",
                    "description": "Strategy ID (starts with AS) from open strategies",
                },
            },
            "required": ["strategy_id"],
        },
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    {
        "capability_id": "kraken.get_open_strategies",
        "provider": "kraken",
        "description": "List pending and running algo strategies",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "strategy_type": {
                    "type": "string",
                    "enum": ["twap"],
                    "description": "Only return this strategy type",
                },
            },
        },
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    {
        "capability_id": "kraken.query_strategies",
        "provider": "kraken",
        "description": "Retrieve specific algo strategies by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "strategy_ids": {
                    "type": "string",
                    "description": "Up to 20 comma-delimited strategy IDs from open or closed strategies",
                },
            },
            "required": ["strategy_ids"],
        },
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    {
        "capability_id": "kraken.get_closed_strategies",
        "provider": "kraken",
        "description": "List finished, expired and cancelled algo strategies",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "strategy_type": {
                    "type": "string",
                    "enum": ["twap"],
                    "description": "Only return this strategy type",
                },
                "status": {
                    "type": "string",
                    "enum": ["closed", "expired", "cancelled"],
                    "description": "Only return strategies with this final status",
                },
                "start": {
                    "type": "integer",
                    "description": "Inclusive lower bound unix timestamp",
                },
                "end": {
                    "type": "integer",
                    "description": "Inclusive upper bound unix timestamp",
                },
                "query_time_mode": {
                    "type": "string",
                    "enum": ["open", "close", "both"],
                    "description": "Which timestamps start and end apply to",
                },
                "asset_class": {
                    "type": "string",
                    "enum": ["forex", "tokenized_asset", "synthetic_pair"],
                    "description": "Only return strategies on this asset class; repeat it on cursor pages",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum strategies per page (default 100)",
                },
                "cursor": {
                    "type": "string",
                    "description": "next_cursor from a previous call, with the same filters",
                },
            },
        },
        "required_scopes": ["orders"],
        "scope_options": [_ORDERS_SCOPE],
    },
    # --- Earn ---
    {
        "capability_id": "kraken.list_earn_strategies",
        "provider": "kraken",
        "description": "List Earn strategies available to the account with yields and lock terms",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset": {
                    "type": "string",
                    "description": "Only return strategies for this asset, e.g. DOT",
                },
                "ascending": {
                    "type": "boolean",
                    "description": "Sort ascending instead of descending",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Maximum strategies per page",
                },
                "cursor": {
                    "type": "string",
                    "description": "next_cursor from a previous call",
                },
                "lock_type": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["flex", "bonded", "timed", "instant"],
                    },
                    "description": "Only return strategies with these lock types",
                },
            },
        },
        "required_scopes": ["balance"],
        "scope_options": [_BALANCE_SCOPE],
    },
    {
        "capability_id": "kraken.list_earn_allocations",
        "provider": "kraken",
        "description": "List funds allocated to Earn strategies and rewards earned",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ascending": {
                    "type": "boolean",
                    "description": "Sort ascending instead of descending",
                },
                "converted_asset": {
                    "type": "string",
                    "description": "Asset to also value allocations in (default USD)",
                },
                "hide_zero_allocations": {
                    "type": "boolean",
                    "description": "Omit strategies that no longer hold an allocation",
                },
            },
        },
        "required_scopes": ["balance"],
        "scope_options": [_BALANCE_SCOPE],
    },
    {
        "capability_id": "kraken.allocate_earn_funds",
        "provider": "kraken",
        "description": "Allocate funds to an Earn strategy (async; check allocate status)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "strategy_id": {
                    "type": "string",
                    "x-enum-from": "kraken.list_earn_strategies",
                    "description": "Earn strategy ID from the Earn strategies list",
                },
                "amount": {
                    "type": "string",
                    "description": "Amount of the strategy's asset to allocate",
                },
            },
            "required": ["strategy_id", "amount"],
        },
        "required_scopes": ["earn"],
        "scope_options": [_EARN_SCOPE],
    },
    {
        "capability_id": "kraken.deallocate_earn_funds",
        "provider": "kraken",
        "description": "Deallocate funds from an Earn strategy (async; check deallocate status)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "strategy_id": {
                    "type": "string",
                    "x-enum-from": "kraken.list_earn_allocations",
                    "description": "Earn strategy ID from the Earn allocations list",
                },
                "amount": {
                    "type": "string",
                    "description": "Amount of the strategy's asset to deallocate",
                },
            },
            "required": ["strategy_id", "amount"],
        },
        "required_scopes": ["earn"],
        "scope_options": [_EARN_SCOPE],
    },
    {
        "capability_id": "kraken.get_earn_allocate_status",
        "provider": "kraken",
        "description": "Check whether the last allocation to an Earn strategy is still pending",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "strategy_id": {
                    "type": "string",
                    "x-enum-from": "kraken.list_earn_strategies",
                    "description": "Earn strategy ID from the Earn strategies list",
                },
            },
            "required": ["strategy_id"],
        },
        "required_scopes": ["balance"],
        "scope_options": [_BALANCE_SCOPE],
    },
    {
        "capability_id": "kraken.get_earn_deallocate_status",
        "provider": "kraken",
        "description": "Check whether the last deallocation from an Earn strategy is still pending",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "strategy_id": {
                    "type": "string",
                    "x-enum-from": "kraken.list_earn_allocations",
                    "description": "Earn strategy ID from the Earn allocations list",
                },
            },
            "required": ["strategy_id"],
        },
        "required_scopes": ["balance"],
        "scope_options": [_BALANCE_SCOPE],
    },
    # --- Subaccounts ---
    {
        "capability_id": "kraken.create_subaccount",
        "provider": "kraken",
        "description": "Create a trading subaccount (master account API key only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": {
                    "type": "string",
                    "description": "Username for the new subaccount",
                },
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Email address for the new subaccount",
                },
            },
            "required": ["username", "email"],
        },
        "required_scopes": ["subaccounts"],
        "scope_options": [_SUBACCOUNTS_SCOPE],
    },
    {
        "capability_id": "kraken.account_transfer",
        "provider": "kraken",
        "description": "Move funds between the master account and a subaccount (master key only)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset": {
                    "type": "string",
                    "description": "Asset to transfer, e.g. XBT or USD",
                },
                "asset_class": _ASSET_CLASS,
                "amount": {
                    "type": "string",
                    "description": "Amount of the asset to transfer",
                },
                "from_account": {
                    "type": "string",
                    "description": "Public account ID to send from, e.g. ABCD 1234 EFGH 5678",
                },
                "to_account": {
                    "type": "string",
                    "description": "Public account ID to send to, e.g. ABCD 1234 EFGH 5678",
                },
            },
            "required": ["asset", "amount", "from_account", "to_account"],
        },
        "required_scopes": ["subaccounts"],
        "scope_options": [_SUBACCOUNTS_SCOPE],
    },
    # --- Funding (Beta) ---
    {
        "capability_id": "kraken.list_funding_methods",
        "provider": "kraken",
        "description": "List deposit or withdrawal methods with fees, minimums and networks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "direction": _DIRECTION,
                "asset_class": _ASSET_CLASS,
                "asset": _FUNDING_ASSET,
                "rebase_multiplier": _REBASE_MULTIPLIER,
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "description": "Maximum methods per page",
                },
                "cursor": _FUNDING_CURSOR,
                "account_id": _ACCOUNT_ID,
            },
            "required": ["direction"],
        },
        "required_scopes": ["funding"],
        "scope_options": [_FUNDING_SCOPE],
    },
    {
        "capability_id": "kraken.list_funding_assets",
        "provider": "kraken",
        "description": "List assets that can be deposited or withdrawn",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "direction": _DIRECTION,
                "asset_class": _ASSET_CLASS,
                "account_id": _ACCOUNT_ID,
            },
            "required": ["direction"],
        },
        "required_scopes": ["funding"],
        "scope_options": [_FUNDING_SCOPE],
    },
    {
        "capability_id": "kraken.list_funding_networks",
        "provider": "kraken",
        "description": "List funding networks and the network groups that share address formats",
        "parameter_schema": {
            "type": "object",
            "properties": {"account_id": _ACCOUNT_ID},
        },
        "required_scopes": ["funding"],
        "scope_options": [_FUNDING_SCOPE],
    },
    {
        "capability_id": "kraken.calculate_funding_fees",
        "provider": "kraken",
        "description": "Quote the fee for a funding amount; withdrawals also get a 5 minute fee token",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "method_id": _METHOD_ID,
                "amount": {
                    "type": "string",
                    "description": "Amount to quote, in the method's asset",
                },
                "fee_included": {
                    "type": "boolean",
                    "description": "Treat amount as the total debit including the fee",
                },
                "withdrawal_fee_token": {
                    "type": "string",
                    "description": "Fee token from an earlier quote, to recheck that quote",
                },
                "rebase_multiplier": _REBASE_MULTIPLIER,
                "account_id": _ACCOUNT_ID,
            },
            "required": ["method_id", "amount"],
        },
        "required_scopes": ["funding"],
        "scope_options": [_FUNDING_SCOPE],
    },
    {
        "capability_id": "kraken.get_deposit_limits",
        "provider": "kraken",
        "description": "Get deposit limits per funding method for an asset",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset_class": _ASSET_CLASS,
                "asset": _FUNDING_ASSET,
                "preferred_asset": {
                    "type": "string",
                    "description": "Asset to express limits in, e.g. USD; omit for the method's asset",
                },
                "preferred_asset_class": _ASSET_CLASS,
                "account_id": _ACCOUNT_ID,
            },
            "required": ["asset_class", "asset"],
        },
        "required_scopes": ["funding"],
        "scope_options": [_FUNDING_SCOPE],
    },
    {
        "capability_id": "kraken.get_withdrawal_limits",
        "provider": "kraken",
        "description": "Get the withdrawable balance and withdrawal limits per method for an asset",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset_class": _ASSET_CLASS,
                "asset": _FUNDING_ASSET,
                "preferred_asset": {
                    "type": "string",
                    "description": "Asset to express limits in, e.g. USD; omit for the method's asset",
                },
                "preferred_asset_class": _ASSET_CLASS,
                "account_id": _ACCOUNT_ID,
            },
            "required": ["asset_class", "asset"],
        },
        "required_scopes": ["funding"],
        "scope_options": [_FUNDING_SCOPE],
    },
    {
        "capability_id": "kraken.list_deposits",
        "provider": "kraken",
        "description": "List deposits, newest first",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset_class": _ASSET_CLASS,
                "asset": _FUNDING_ASSET,
                "method_id": dict(
                    _METHOD_ID,
                    description="Only deposits made with this funding method",
                ),
                "network_id": dict(
                    _NETWORK_ID, description="Only deposits on this network"
                ),
                "network_group_id": dict(
                    _NETWORK_GROUP_ID,
                    description="Only deposits on networks in this group",
                ),
                "status": {
                    "type": "string",
                    "enum": ["initial", "pending", "settled", "success", "failure"],
                    "description": "Only deposits in this settlement status",
                },
                "start_time": dict(
                    _FUNDING_TIME,
                    description="Only deposits created at or after this RFC 3339 time",
                ),
                "end_time": dict(
                    _FUNDING_TIME,
                    description="Only deposits created before this RFC 3339 time",
                ),
                "rebase_multiplier": _REBASE_MULTIPLIER,
                "limit": _FUNDING_LIMIT,
                "cursor": _FUNDING_CURSOR,
                "account_id": _ACCOUNT_ID,
            },
        },
        "required_scopes": ["funding"],
        "scope_options": [_FUNDING_SCOPE],
    },
    {
        "capability_id": "kraken.list_withdrawals",
        "provider": "kraken",
        "description": "List withdrawals, newest first",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset_class": _ASSET_CLASS,
                "asset": _FUNDING_ASSET,
                "method_id": dict(
                    _METHOD_ID,
                    description="Only withdrawals made with this funding method",
                ),
                "network_id": dict(
                    _NETWORK_ID, description="Only withdrawals on this network"
                ),
                "network_group_id": dict(
                    _NETWORK_GROUP_ID,
                    description="Only withdrawals on networks in this group",
                ),
                "status": {
                    "type": "string",
                    "enum": ["pending", "success", "failed"],
                    "description": "Only withdrawals in this status",
                },
                "start_time": dict(
                    _FUNDING_TIME,
                    description="Only withdrawals created at or after this RFC 3339 time",
                ),
                "end_time": dict(
                    _FUNDING_TIME,
                    description="Only withdrawals created before this RFC 3339 time",
                ),
                "rebase_multiplier": _REBASE_MULTIPLIER,
                "limit": _FUNDING_LIMIT,
                "cursor": _FUNDING_CURSOR,
                "account_id": _ACCOUNT_ID,
            },
        },
        "required_scopes": ["funding"],
        "scope_options": [_FUNDING_SCOPE],
    },
    {
        "capability_id": "kraken.withdraw",
        "provider": "kraken",
        "description": "Withdraw to a saved address; if approval_request_id comes back, it waits for approval",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "method_id": dict(
                    _METHOD_ID,
                    description="Withdraw method ID from funding methods; give this or network_id",
                ),
                "network_id": dict(
                    _NETWORK_ID,
                    description="Network ID, only when the asset has one method there; or give method_id",
                ),
                "address_id": dict(
                    _ADDRESS_ID,
                    description="Saved address ID from withdrawal addresses listed for the method",
                ),
                "asset_class": _ASSET_CLASS,
                "asset": _FUNDING_ASSET,
                "amount": {
                    "type": "string",
                    "description": "Amount of the asset to withdraw",
                },
                "fee_included": {
                    "type": "boolean",
                    "description": "Treat amount as the total debit including the fee; match the fee quote",
                },
                "withdrawal_fee_token": {
                    "type": "string",
                    "description": "Fee token from calculate funding fees to pin the quoted fee",
                },
                "max_fee": {
                    "type": "string",
                    "description": "Reject the withdrawal if the current fee is above this amount",
                },
                "expected_address": {
                    "type": "string",
                    "description": "On-chain address the saved address must still match",
                },
                "rebase_multiplier": _REBASE_MULTIPLIER,
                "account_id": _ACCOUNT_ID,
            },
            "required": ["address_id", "asset", "amount"],
        },
        "required_scopes": ["withdraw"],
        "scope_options": [_WITHDRAW_SCOPE],
    },
    {
        "capability_id": "kraken.cancel_withdrawal",
        "provider": "kraken",
        "description": "Cancel a recent withdrawal that Kraken has not processed yet",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "withdrawal_id": {
                    "type": "string",
                    "x-enum-from": "kraken.list_withdrawals",
                    "description": "Withdrawal ID from withdraw or withdrawals, e.g. FTVZiTI-e02T84mm87JmibnObWNdnW",
                },
                "asset": {
                    "type": "string",
                    "description": "Asset that was withdrawn, e.g. XBT or USDC",
                },
            },
            "required": ["withdrawal_id", "asset"],
        },
        "required_scopes": ["withdraw"],
        "scope_options": [_WITHDRAW_SCOPE],
    },
    {
        "capability_id": "kraken.list_withdrawal_addresses",
        "provider": "kraken",
        "description": "List saved withdrawal addresses usable for a method, network or group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "method_id": dict(
                    _METHOD_ID, description="Addresses usable with this funding method"
                ),
                "network_id": dict(
                    _NETWORK_ID,
                    description="Addresses saved on this network or its group",
                ),
                "network_group_id": dict(
                    _NETWORK_GROUP_ID,
                    description="Addresses saved on this network group",
                ),
                "limit": _FUNDING_LIMIT,
                "cursor": _FUNDING_CURSOR,
                "account_id": _ACCOUNT_ID,
            },
        },
        "required_scopes": ["funding"],
        "scope_options": [_FUNDING_SCOPE],
    },
    {
        "capability_id": "kraken.create_withdrawal_address",
        "provider": "kraken",
        "description": "Save a crypto withdrawal address; API-saved addresses are verified at once",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "method_id": dict(
                    _METHOD_ID,
                    description="Save for this funding method only; give one of the three scopes",
                ),
                "network_id": dict(
                    _NETWORK_ID, description="Save for every method on this network"
                ),
                "network_group_id": dict(
                    _NETWORK_GROUP_ID,
                    description="Save for every network in this group",
                ),
                "address": {
                    "type": "string",
                    "description": "On-chain address to save",
                },
                "tag": {
                    "type": "string",
                    "description": "Destination tag, for networks that use one",
                },
                "memo": {
                    "type": "string",
                    "description": "Memo, for networks that use one",
                },
                "name": {
                    "type": "string",
                    "description": "Unique name for the address",
                },
                "description": {
                    "type": "string",
                    "description": "Optional note about the address",
                },
                "account_id": _ACCOUNT_ID,
            },
            "required": ["address", "name"],
        },
        "required_scopes": ["withdrawal_addresses"],
        "scope_options": [_WITHDRAWAL_ADDRESSES_SCOPE],
    },
    {
        "capability_id": "kraken.update_withdrawal_address",
        "provider": "kraken",
        "description": "Rename a saved withdrawal address or change its description",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "address_id": _ADDRESS_ID,
                "name": {
                    "type": "string",
                    "description": "New unique name for the address",
                },
                "description": {
                    "type": "string",
                    "description": "New note about the address",
                },
                "account_id": _ACCOUNT_ID,
            },
            "required": ["address_id"],
        },
        "required_scopes": ["withdrawal_addresses"],
        "scope_options": [_WITHDRAWAL_ADDRESSES_SCOPE],
    },
    {
        "capability_id": "kraken.delete_withdrawal_address",
        "provider": "kraken",
        "description": "Remove a saved address so it can no longer be used for withdrawals",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "address_id": _ADDRESS_ID,
                "account_id": _ACCOUNT_ID,
            },
            "required": ["address_id"],
        },
        "required_scopes": ["withdrawal_addresses"],
        "scope_options": [_WITHDRAWAL_ADDRESSES_SCOPE],
    },
    {
        "capability_id": "kraken.claim_deposit_address",
        "provider": "kraken",
        "description": "Claim a deposit address for a funding method; list existing ones first",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "method_id": dict(
                    _METHOD_ID, description="Deposit method ID from funding methods"
                ),
                "account_id": _ACCOUNT_ID,
            },
            "required": ["method_id"],
        },
        "required_scopes": ["deposit"],
        "scope_options": [_DEPOSIT_SCOPE],
    },
    {
        "capability_id": "kraken.list_deposit_addresses",
        "provider": "kraken",
        "description": "List claimed deposit addresses with tags, memos and expiry",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "method_id": dict(
                    _METHOD_ID,
                    description="Deposit method ID from funding methods; preferred filter",
                ),
                "network_id": dict(
                    _NETWORK_ID,
                    description="Only addresses for methods on this network",
                ),
                "asset_class": _ASSET_CLASS,
                "asset": _FUNDING_ASSET,
                "limit": _FUNDING_LIMIT,
                "cursor": _FUNDING_CURSOR,
                "account_id": _ACCOUNT_ID,
            },
        },
        "required_scopes": ["funding"],
        "scope_options": [_FUNDING_SCOPE],
    },
]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
