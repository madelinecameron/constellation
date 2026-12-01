"""Coinbase capability declarations."""

_SCOPE_OPTIONS = [
    {
        "scope": "coinbase_read",
        "label": "View Coinbase accounts, wallets, orders, transfers, portfolios, prices",
        "capabilities": [
            "coinbase.list_accounts",
            "coinbase.get_account",
            "coinbase.list_products",
            "coinbase.get_product_book",
            "coinbase.list_orders",
            "coinbase.get_product",
            "coinbase.get_best_bid_ask",
            "coinbase.get_product_candles",
            "coinbase.get_market_trades",
            "coinbase.get_order",
            "coinbase.list_fills",
            "coinbase.preview_order",
            "coinbase.preview_edit_order",
            "coinbase.list_portfolios",
            "coinbase.get_portfolio_breakdown",
            "coinbase.get_futures_balance_summary",
            "coinbase.list_futures_positions",
            "coinbase.get_futures_position",
            "coinbase.list_futures_sweeps",
            "coinbase.get_intraday_margin_setting",
            "coinbase.get_current_margin_window",
            "coinbase.get_transaction_summary",
            "coinbase.get_convert_trade",
            "coinbase.list_payment_methods",
            "coinbase.get_payment_method",
            "coinbase.get_api_key_permissions",
            "coinbase.get_server_time",
            "coinbase.get_current_user",
            "coinbase.list_app_accounts",
            "coinbase.get_app_account",
            "coinbase.list_addresses",
            "coinbase.get_address",
            "coinbase.list_address_transactions",
            "coinbase.list_transactions",
            "coinbase.get_transaction",
            "coinbase.list_deposits",
            "coinbase.get_deposit",
            "coinbase.list_withdrawals",
            "coinbase.get_withdrawal",
            "coinbase.list_fiat_currencies",
            "coinbase.list_crypto_currencies",
            "coinbase.get_exchange_rates",
            "coinbase.get_buy_price",
            "coinbase.get_sell_price",
            "coinbase.get_spot_price",
        ],
        "default": True,
    },
    {
        "scope": "coinbase_trade",
        "label": "Place, edit, cancel orders; convert assets; manage portfolios",
        "capabilities": [
            "coinbase.create_order",
            "coinbase.cancel_orders",
            "coinbase.edit_order",
            "coinbase.close_position",
            "coinbase.create_portfolio",
            "coinbase.edit_portfolio",
            "coinbase.delete_portfolio",
            "coinbase.set_intraday_margin_setting",
            "coinbase.create_convert_quote",
            "coinbase.commit_convert_trade",
        ],
        "default": False,
    },
    {
        "scope": "coinbase_transfer",
        "label": "Move funds: portfolios, futures sweeps, sends, deposits, withdrawals",
        "capabilities": [
            "coinbase.move_portfolio_funds",
            "coinbase.schedule_futures_sweep",
            "coinbase.cancel_futures_sweep",
            "coinbase.send_money",
            "coinbase.deposit_funds",
            "coinbase.commit_deposit",
            "coinbase.withdraw_funds",
            "coinbase.commit_withdrawal",
        ],
        "default": False,
    },
    {
        "scope": "coinbase_receive",
        "label": "Create crypto receive addresses",
        "capabilities": ["coinbase.create_address"],
        "default": False,
    },
]

_ORDER_STATUSES = [
    "PENDING",
    "OPEN",
    "FILLED",
    "CANCELLED",
    "EXPIRED",
    "FAILED",
    "UNKNOWN_ORDER_STATUS",
    "QUEUED",
    "CANCEL_QUEUED",
    "EDIT_QUEUED",
]

_ORDER_TYPES = [
    "MARKET",
    "LIMIT",
    "STOP",
    "STOP_LIMIT",
    "BRACKET",
    "TWAP",
    "ROLL_OPEN",
    "ROLL_CLOSE",
    "LIQUIDATION",
    "SCALED",
]

_TIME_IN_FORCES = [
    "GOOD_UNTIL_DATE_TIME",
    "GOOD_UNTIL_CANCELLED",
    "IMMEDIATE_OR_CANCEL",
    "FILL_OR_KILL",
]


CAPABILITIES = [
    {
        "capability_id": "coinbase.list_accounts",
        "provider": "coinbase",
        "description": "List Coinbase Advanced Trade accounts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 49,
                },
                "cursor": {"type": "string"},
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_account",
        "provider": "coinbase",
        "description": "Fetch a single account by UUID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_uuid": {
                    "type": "string",
                    "x-enum-from": "coinbase.list_accounts",
                }
            },
            "required": ["account_uuid"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.list_products",
        "provider": "coinbase",
        "description": "List trading products",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer"},
                "offset": {"type": "integer"},
                "product_type": {"type": "string"},
                "product_ids": {"type": "array", "items": {"type": "string"}},
                "contract_expiry_type": {
                    "type": "string",
                    "description": "Only futures with this expiry type.",
                    "enum": ["EXPIRING", "PERPETUAL"],
                },
                "expiring_contract_status": {
                    "type": "string",
                    "description": (
                        "Only futures with this status. Defaults to unexpired."
                    ),
                    "enum": ["STATUS_UNEXPIRED", "STATUS_EXPIRED", "STATUS_ALL"],
                },
                "get_tradability_status": {
                    "type": "boolean",
                    "description": (
                        "Include whether each spot product is view only for this "
                        "account."
                    ),
                },
                "get_all_products": {
                    "type": "boolean",
                    "description": (
                        "Return every product type, including expired futures."
                    ),
                },
                "products_sort_order": {
                    "type": "string",
                    "description": "Sort order. Defaults to 24h volume descending.",
                    "enum": [
                        "PRODUCTS_SORT_ORDER_VOLUME_24H_DESCENDING",
                        "PRODUCTS_SORT_ORDER_LIST_TIME_DESCENDING",
                    ],
                },
                "futures_underlying_type": {
                    "type": "string",
                    "description": (
                        "Only futures with this underlying type, such as "
                        "FUTURES_UNDERLYING_TYPE_SPOT."
                    ),
                },
                "cursor": {
                    "type": "string",
                    "description": (
                        "Cursor from the previous list_products pagination object."
                    ),
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_product_book",
        "provider": "coinbase",
        "description": "Get the order book for a product",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": {"type": "string"},
                "limit": {"type": "integer"},
                "aggregation_price_increment": {
                    "type": "string",
                    "description": (
                        "Price step used to group book levels, such as 0.01."
                    ),
                },
            },
            "required": ["product_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.list_orders",
        "provider": "coinbase",
        "description": "List historical orders",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": {
                    "type": "string",
                    "description": (
                        "One trading pair from list_products; added to product_ids."
                    ),
                    "x-enum-from": "coinbase.list_products",
                },
                "order_status": {
                    "type": ["string", "array"],
                    "items": {"type": "string", "enum": _ORDER_STATUSES},
                    "description": (
                        "One status or a list, such as OPEN or [OPEN, PENDING]."
                    ),
                },
                "start_date": {"type": "string"},
                "end_date": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
                "cursor": {"type": "string"},
                "order_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": (
                        "Only these orders, from earlier list_orders results."
                    ),
                },
                "product_ids": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "x-enum-from": "coinbase.list_products",
                    },
                    "description": (
                        "Only orders for these trading pairs, from list_products."
                    ),
                },
                "product_type": {
                    "type": "string",
                    "description": "Only orders for this product type.",
                    "enum": [
                        "SPOT",
                        "FUTURE",
                        "EQUITY",
                        "OPTION_GROUP",
                        "FUTURE_GROUP",
                    ],
                },
                "order_side": {
                    "type": "string",
                    "description": "Only orders on this side.",
                    "enum": ["BUY", "SELL"],
                },
                "order_types": {
                    "type": "array",
                    "items": {"type": "string", "enum": _ORDER_TYPES},
                    "description": "Only these order types, such as MARKET or LIMIT.",
                },
                "time_in_forces": {
                    "type": "array",
                    "items": {"type": "string", "enum": _TIME_IN_FORCES},
                    "description": (
                        "Only these time in force values, such as GOOD_UNTIL_CANCELLED."
                    ),
                },
                "asset_filters": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": (
                        "Only orders whose base, quote or underlying asset matches, "
                        "such as BTC."
                    ),
                },
                "contract_expiry_type": {
                    "type": "string",
                    "description": "Only futures orders with this expiry type.",
                    "enum": ["EXPIRING", "PERPETUAL"],
                },
                "order_placement_source": {
                    "type": "string",
                    "description": (
                        "Only orders from this source. Defaults to RETAIL_ADVANCED."
                    ),
                    "enum": ["RETAIL_SIMPLE", "RETAIL_ADVANCED"],
                },
                "sort_by": {
                    "type": "string",
                    "description": "Sort field. Defaults to creation time.",
                    "enum": ["LIMIT_PRICE", "LAST_FILL_TIME", "LAST_UPDATE_TIME"],
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.create_order",
        "provider": "coinbase",
        "description": "Place an order",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_order_id": {"type": "string"},
                "product_id": {
                    "type": "string",
                    "x-enum-from": "coinbase.list_products",
                },
                "side": {"type": "string", "enum": ["BUY", "SELL"]},
                "order_configuration": {"type": "object"},
                "leverage": {
                    "type": "string",
                    "description": (
                        "Leverage for futures orders, such as 2.0. Defaults to 1.0."
                    ),
                },
                "margin_type": {
                    "type": "string",
                    "description": "Margin type for futures orders.",
                    "enum": ["CROSS", "ISOLATED"],
                },
                "attached_order_configuration": {
                    "type": "object",
                    "description": (
                        "Optional take profit or stop loss bracket attached to the "
                        "order."
                    ),
                },
                "cost_basis_method": {
                    "type": "string",
                    "description": "Cost basis method for the order.",
                    "enum": [
                        "COST_BASIS_METHOD_HIFO",
                        "COST_BASIS_METHOD_LIFO",
                        "COST_BASIS_METHOD_FIFO",
                        "COST_BASIS_METHOD_SPEC_ID",
                    ],
                },
                "preview_id": {
                    "type": "string",
                    "description": (
                        "Preview ID from preview_order to link this order to that "
                        "preview."
                    ),
                },
                "sor_preference": {
                    "type": "string",
                    "description": "Smart order routing preference.",
                    "enum": ["SOR_ENABLED", "SOR_DISABLED"],
                },
            },
            "required": [
                "client_order_id",
                "product_id",
                "side",
                "order_configuration",
            ],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.cancel_orders",
        "provider": "coinbase",
        "description": "Cancel one or more orders",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_ids": {
                    "type": "array",
                    "items": {"type": "string", "x-enum-from": "coinbase.list_orders"},
                    "minItems": 1,
                }
            },
            "required": ["order_ids"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_product",
        "provider": "coinbase",
        "description": "Get a product with its current price and 24h stats",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": {
                    "type": "string",
                    "description": "Trading pair such as BTC-USD, from list_products.",
                    "x-enum-from": "coinbase.list_products",
                },
                "get_tradability_status": {
                    "type": "boolean",
                    "description": (
                        "Include whether the product is view only for this account."
                    ),
                },
            },
            "required": ["product_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_best_bid_ask",
        "provider": "coinbase",
        "description": "Get the best bid and ask for one or more products",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_ids": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "x-enum-from": "coinbase.list_products",
                    },
                    "description": (
                        "Trading pairs to quote, from list_products. Omit for all."
                    ),
                }
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_product_candles",
        "provider": "coinbase",
        "description": "Get historical price candles for a product",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": {
                    "type": "string",
                    "description": "Trading pair such as BTC-USD, from list_products.",
                    "x-enum-from": "coinbase.list_products",
                },
                "start": {
                    "type": "string",
                    "description": "Start of the range as a UNIX timestamp in seconds.",
                },
                "end": {
                    "type": "string",
                    "description": "End of the range as a UNIX timestamp in seconds.",
                },
                "granularity": {
                    "type": "string",
                    "description": "Time span of each candle.",
                    "enum": [
                        "ONE_MINUTE",
                        "FIVE_MINUTE",
                        "FIFTEEN_MINUTE",
                        "THIRTY_MINUTE",
                        "ONE_HOUR",
                        "TWO_HOUR",
                        "FOUR_HOUR",
                        "SIX_HOUR",
                        "ONE_DAY",
                    ],
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 350,
                    "description": "Number of candles to return. Max 350.",
                },
            },
            "required": ["product_id", "start", "end", "granularity"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_market_trades",
        "provider": "coinbase",
        "description": "Get recent market trades and best bid/ask for a product",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": {
                    "type": "string",
                    "description": "Trading pair such as BTC-USD, from list_products.",
                    "x-enum-from": "coinbase.list_products",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                    "description": "Number of trades to return. Max 1000.",
                },
                "start": {
                    "type": "string",
                    "description": "Only trades after this UNIX timestamp in seconds.",
                },
                "end": {
                    "type": "string",
                    "description": "Only trades before this UNIX timestamp in seconds.",
                },
            },
            "required": ["product_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_order",
        "provider": "coinbase",
        "description": "Get a single order by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "Order to fetch, from list_orders.",
                    "x-enum-from": "coinbase.list_orders",
                },
                "client_order_id": {
                    "type": "string",
                    "description": (
                        "Client order ID the order was placed with, from create_order."
                    ),
                },
            },
            "required": ["order_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.list_fills",
        "provider": "coinbase",
        "description": "List fills (executed trades) for your orders",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_ids": {
                    "type": "array",
                    "items": {"type": "string", "x-enum-from": "coinbase.list_orders"},
                    "description": "Only fills for these orders, from list_orders.",
                },
                "trade_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": (
                        "Only fills with these trade IDs, from earlier list_fills "
                        "results."
                    ),
                },
                "product_ids": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "x-enum-from": "coinbase.list_products",
                    },
                    "description": (
                        "Only fills for these trading pairs, from list_products."
                    ),
                },
                "product_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "SPOT",
                            "FUTURE",
                            "EQUITY",
                            "OPTION_GROUP",
                            "FUTURE_GROUP",
                        ],
                    },
                    "description": "Only fills for these product types.",
                },
                "order_types": {
                    "type": "array",
                    "items": {"type": "string", "enum": _ORDER_TYPES},
                    "description": (
                        "Only fills for these order types, such as MARKET or LIMIT."
                    ),
                },
                "order_side": {
                    "type": "string",
                    "description": "Only fills on this side.",
                    "enum": ["BUY", "SELL"],
                },
                "asset_filters": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": (
                        "Only fills whose base, quote or underlying asset matches, "
                        "such as BTC."
                    ),
                },
                "start_sequence_timestamp": {
                    "type": "string",
                    "description": "Only fills after this RFC3339 time.",
                },
                "end_sequence_timestamp": {
                    "type": "string",
                    "description": "Only fills before this RFC3339 time.",
                },
                "sort_by": {
                    "type": "string",
                    "description": "Sort field. Defaults to creation time.",
                    "enum": ["PRICE", "TRADE_TIME"],
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                    "description": "Number of fills per page.",
                },
                "cursor": {
                    "type": "string",
                    "description": "Cursor from the previous list_fills response.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.preview_order",
        "provider": "coinbase",
        "description": "Preview an order's fees and size without placing it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": {
                    "type": "string",
                    "description": "Trading pair such as BTC-USD, from list_products.",
                    "x-enum-from": "coinbase.list_products",
                },
                "side": {
                    "type": "string",
                    "description": "Order side.",
                    "enum": ["BUY", "SELL"],
                },
                "order_configuration": {
                    "type": "object",
                    "description": (
                        'Order type and size, such as {"market_market_ioc": '
                        '{"quote_size": "10"}}.'
                    ),
                },
                "leverage": {
                    "type": "string",
                    "description": (
                        "Leverage for futures orders, such as 2.0. Defaults to 1.0."
                    ),
                },
                "margin_type": {
                    "type": "string",
                    "description": "Margin type for futures orders.",
                    "enum": ["CROSS", "ISOLATED"],
                },
                "attached_order_configuration": {
                    "type": "object",
                    "description": (
                        "Optional take profit or stop loss bracket attached to the "
                        "order."
                    ),
                },
                "cost_basis_method": {
                    "type": "string",
                    "description": "Cost basis method for the order.",
                    "enum": [
                        "COST_BASIS_METHOD_HIFO",
                        "COST_BASIS_METHOD_LIFO",
                        "COST_BASIS_METHOD_FIFO",
                        "COST_BASIS_METHOD_SPEC_ID",
                    ],
                },
            },
            "required": ["product_id", "side", "order_configuration"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.edit_order",
        "provider": "coinbase",
        "description": "Change the price and size of an open limit order",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "Open order to edit, from list_orders.",
                    "x-enum-from": "coinbase.list_orders",
                },
                "price": {
                    "type": "string",
                    "description": "New limit price for the order.",
                },
                "size": {
                    "type": "string",
                    "description": "New size of the order in base currency.",
                },
                "stop_price": {
                    "type": "string",
                    "description": (
                        "New stop price. Only for stop limit or bracket orders."
                    ),
                },
                "attached_order_configuration": {
                    "type": "object",
                    "description": (
                        "New take profit or stop loss bracket for the order."
                    ),
                },
                "cancel_attached_order": {
                    "type": "boolean",
                    "description": (
                        "Drop the attached bracket so the order becomes a plain limit "
                        "order."
                    ),
                },
            },
            "required": ["order_id", "price", "size"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.preview_edit_order",
        "provider": "coinbase",
        "description": "Preview an order edit without applying it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "Open order to edit, from list_orders.",
                    "x-enum-from": "coinbase.list_orders",
                },
                "price": {
                    "type": "string",
                    "description": "New limit price for the order.",
                },
                "size": {
                    "type": "string",
                    "description": "New size of the order in base currency.",
                },
                "stop_price": {
                    "type": "string",
                    "description": (
                        "New stop price. Only for stop limit or bracket orders."
                    ),
                },
                "attached_order_configuration": {
                    "type": "object",
                    "description": (
                        "New take profit or stop loss bracket for the order."
                    ),
                },
                "cancel_attached_order": {
                    "type": "boolean",
                    "description": (
                        "Drop the attached bracket so the order becomes a plain limit "
                        "order."
                    ),
                },
            },
            "required": ["order_id", "price", "size"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.close_position",
        "provider": "coinbase",
        "description": "Close an open futures position with a market order",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_order_id": {
                    "type": "string",
                    "description": (
                        "Your unique ID for the closing order. Reusing one returns the"
                        " first order."
                    ),
                },
                "product_id": {
                    "type": "string",
                    "description": (
                        "Futures contract to close, from list_futures_positions."
                    ),
                    "x-enum-from": "coinbase.list_futures_positions",
                },
                "size": {
                    "type": "string",
                    "description": (
                        "Number of contracts to close. Omit to close the whole "
                        "position."
                    ),
                },
            },
            "required": ["client_order_id", "product_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.list_portfolios",
        "provider": "coinbase",
        "description": "List portfolios with their names, types and UUIDs",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "portfolio_type": {
                    "type": "string",
                    "description": "Only portfolios of this type.",
                    "enum": ["DEFAULT", "CONSUMER", "INTX"],
                }
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.create_portfolio",
        "provider": "coinbase",
        "description": "Create a new empty portfolio with a name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name for the new portfolio."}
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_portfolio_breakdown",
        "provider": "coinbase",
        "description": "Get a portfolio's balances and positions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "portfolio_uuid": {
                    "type": "string",
                    "description": "Portfolio to break down, from list_portfolios.",
                    "x-enum-from": "coinbase.list_portfolios",
                },
                "currency": {
                    "type": "string",
                    "description": "Currency to value the breakdown in, such as USD.",
                },
            },
            "required": ["portfolio_uuid"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.edit_portfolio",
        "provider": "coinbase",
        "description": "Rename a portfolio",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "portfolio_uuid": {
                    "type": "string",
                    "description": "Portfolio to rename, from list_portfolios.",
                    "x-enum-from": "coinbase.list_portfolios",
                },
                "name": {
                    "type": "string",
                    "description": "New name for the portfolio.",
                },
            },
            "required": ["portfolio_uuid", "name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.delete_portfolio",
        "provider": "coinbase",
        "description": "Delete a portfolio; it must hold no funds",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "portfolio_uuid": {
                    "type": "string",
                    "description": "Portfolio to delete, from list_portfolios.",
                    "x-enum-from": "coinbase.list_portfolios",
                }
            },
            "required": ["portfolio_uuid"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.move_portfolio_funds",
        "provider": "coinbase",
        "description": "Move funds between two of your portfolios",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "value": {
                    "type": "string",
                    "description": "Amount to move, such as 100.00.",
                },
                "currency": {
                    "type": "string",
                    "description": "Currency of the amount, such as USD or BTC.",
                },
                "source_portfolio_uuid": {
                    "type": "string",
                    "description": (
                        "Portfolio to move funds from, from list_portfolios."
                    ),
                    "x-enum-from": "coinbase.list_portfolios",
                },
                "target_portfolio_uuid": {
                    "type": "string",
                    "description": "Portfolio to move funds to, from list_portfolios.",
                    "x-enum-from": "coinbase.list_portfolios",
                },
            },
            "required": [
                "value",
                "currency",
                "source_portfolio_uuid",
                "target_portfolio_uuid",
            ],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_futures_balance_summary",
        "provider": "coinbase",
        "description": "Get the US futures account balance summary",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.list_futures_positions",
        "provider": "coinbase",
        "description": "List open US futures positions",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_futures_position",
        "provider": "coinbase",
        "description": "Get an open US futures position",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": {
                    "type": "string",
                    "description": "Futures contract, from list_futures_positions.",
                    "x-enum-from": "coinbase.list_futures_positions",
                }
            },
            "required": ["product_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.schedule_futures_sweep",
        "provider": "coinbase",
        "description": "Schedule a sweep of futures funds to your USD spot wallet",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "usd_amount": {
                    "type": "string",
                    "description": (
                        "USD amount to sweep. Omit to sweep all excess funds."
                    ),
                }
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.list_futures_sweeps",
        "provider": "coinbase",
        "description": "List pending and processing futures sweeps",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.cancel_futures_sweep",
        "provider": "coinbase",
        "description": "Cancel the pending futures sweep",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_intraday_margin_setting",
        "provider": "coinbase",
        "description": "Get the futures intraday margin setting",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.set_intraday_margin_setting",
        "provider": "coinbase",
        "description": "Opt in or out of futures intraday margin",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "setting": {
                    "type": "string",
                    "description": "Margin setting to apply.",
                    "enum": [
                        "INTRADAY_MARGIN_SETTING_STANDARD",
                        "INTRADAY_MARGIN_SETTING_INTRADAY",
                    ],
                }
            },
            "required": ["setting"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_current_margin_window",
        "provider": "coinbase",
        "description": "Get the current futures margin window",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "margin_profile_type": {
                    "type": "string",
                    "description": "Margin profile to check.",
                    "enum": [
                        "MARGIN_PROFILE_TYPE_RETAIL_REGULAR",
                        "MARGIN_PROFILE_TYPE_RETAIL_INTRADAY_MARGIN_1",
                    ],
                }
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_transaction_summary",
        "provider": "coinbase",
        "description": "Get your fee tier, 30-day volume and total fees",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_type": {
                    "type": "string",
                    "description": "Only count this product type.",
                    "enum": [
                        "SPOT",
                        "FUTURE",
                        "EQUITY",
                        "OPTION_GROUP",
                        "FUTURE_GROUP",
                    ],
                },
                "contract_expiry_type": {
                    "type": "string",
                    "description": "Only count futures with this expiry type.",
                    "enum": ["EXPIRING", "PERPETUAL"],
                },
                "product_venue": {
                    "type": "string",
                    "description": "Only count this venue.",
                    "enum": ["CBE", "FCM", "INTX"],
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.create_convert_quote",
        "provider": "coinbase",
        "description": "Get a quote to convert between two of your accounts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from_account": {
                    "type": "string",
                    "description": "Account to convert from, from list_accounts.",
                    "x-enum-from": "coinbase.list_accounts",
                },
                "to_account": {
                    "type": "string",
                    "description": "Account to convert to, from list_accounts.",
                    "x-enum-from": "coinbase.list_accounts",
                },
                "amount": {
                    "type": "string",
                    "description": "Amount to convert, in the from_account currency.",
                },
                "trade_incentive_metadata": {
                    "type": "object",
                    "description": (
                        "Optional incentive object to waive fees, as Coinbase provides"
                        " it."
                    ),
                },
            },
            "required": ["from_account", "to_account", "amount"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_convert_trade",
        "provider": "coinbase",
        "description": "Get a convert trade's status, rates and fees",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "trade_id": {
                    "type": "string",
                    "description": "Convert trade ID, from create_convert_quote.",
                },
                "from_account": {
                    "type": "string",
                    "description": "Account converted from, from list_accounts.",
                    "x-enum-from": "coinbase.list_accounts",
                },
                "to_account": {
                    "type": "string",
                    "description": "Account converted to, from list_accounts.",
                    "x-enum-from": "coinbase.list_accounts",
                },
            },
            "required": ["trade_id", "from_account", "to_account"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.commit_convert_trade",
        "provider": "coinbase",
        "description": "Commit a convert quote and execute the conversion",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "trade_id": {
                    "type": "string",
                    "description": "Convert trade ID, from create_convert_quote.",
                },
                "from_account": {
                    "type": "string",
                    "description": "Account to convert from, from list_accounts.",
                    "x-enum-from": "coinbase.list_accounts",
                },
                "to_account": {
                    "type": "string",
                    "description": "Account to convert to, from list_accounts.",
                    "x-enum-from": "coinbase.list_accounts",
                },
            },
            "required": ["trade_id", "from_account", "to_account"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.list_payment_methods",
        "provider": "coinbase",
        "description": "List linked payment methods",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_payment_method",
        "provider": "coinbase",
        "description": "Get a linked payment method",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "payment_method_id": {
                    "type": "string",
                    "description": "Payment method, from list_payment_methods.",
                    "x-enum-from": "coinbase.list_payment_methods",
                }
            },
            "required": ["payment_method_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_api_key_permissions",
        "provider": "coinbase",
        "description": "Get the permissions granted to this API key",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_server_time",
        "provider": "coinbase",
        "description": "Get the Coinbase server time",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_current_user",
        "provider": "coinbase",
        "description": "Get the Coinbase user that owns this API key",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.list_app_accounts",
        "provider": "coinbase",
        "description": "List Coinbase App wallets and balances",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                    "description": "Results per page. Max 100.",
                },
                "order": {
                    "type": "string",
                    "description": "Sort order by creation time. Defaults to desc.",
                    "enum": ["asc", "desc"],
                },
                "starting_after": {
                    "type": "string",
                    "description": (
                        "Cursor: next_starting_after from the previous page."
                    ),
                },
                "ending_before": {
                    "type": "string",
                    "description": (
                        "Cursor: ID of the first item on the current page, to page "
                        "backwards."
                    ),
                },
                "include_available_to_send": {
                    "type": "boolean",
                    "description": "Include available_to_send on eligible accounts.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_app_account",
        "provider": "coinbase",
        "description": "Get a Coinbase App wallet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Coinbase App account, from list_app_accounts.",
                    "x-enum-from": "coinbase.list_app_accounts",
                }
            },
            "required": ["account_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.create_address",
        "provider": "coinbase",
        "description": "Create a crypto receive address for a wallet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": (
                        "Crypto wallet to receive into, from list_app_accounts."
                    ),
                    "x-enum-from": "coinbase.list_app_accounts",
                },
                "name": {"type": "string", "description": "Label for the address."},
                "network": {
                    "type": "string",
                    "description": (
                        "Blockchain network such as ethereum or base. Defaults to the "
                        "asset's network."
                    ),
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.list_addresses",
        "provider": "coinbase",
        "description": "List receive addresses for a wallet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Coinbase App account, from list_app_accounts.",
                    "x-enum-from": "coinbase.list_app_accounts",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                    "description": "Results per page. Max 100.",
                },
                "order": {
                    "type": "string",
                    "description": "Sort order by creation time. Defaults to desc.",
                    "enum": ["asc", "desc"],
                },
                "starting_after": {
                    "type": "string",
                    "description": (
                        "Cursor: next_starting_after from the previous page."
                    ),
                },
                "ending_before": {
                    "type": "string",
                    "description": (
                        "Cursor: ID of the first item on the current page, to page "
                        "backwards."
                    ),
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_address",
        "provider": "coinbase",
        "description": "Get a receive address with its network and creation time",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Coinbase App account, from list_app_accounts.",
                    "x-enum-from": "coinbase.list_app_accounts",
                },
                "address_id": {
                    "type": "string",
                    "description": "Address ID, from list_addresses.",
                    "x-enum-from": "coinbase.list_addresses",
                },
            },
            "required": ["account_id", "address_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.list_address_transactions",
        "provider": "coinbase",
        "description": "List transactions received at an address",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Coinbase App account, from list_app_accounts.",
                    "x-enum-from": "coinbase.list_app_accounts",
                },
                "address_id": {
                    "type": "string",
                    "description": "Address ID, from list_addresses.",
                    "x-enum-from": "coinbase.list_addresses",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                    "description": "Results per page. Max 100.",
                },
                "order": {
                    "type": "string",
                    "description": "Sort order by creation time. Defaults to desc.",
                    "enum": ["asc", "desc"],
                },
                "starting_after": {
                    "type": "string",
                    "description": (
                        "Cursor: next_starting_after from the previous page."
                    ),
                },
                "ending_before": {
                    "type": "string",
                    "description": (
                        "Cursor: ID of the first item on the current page, to page "
                        "backwards."
                    ),
                },
            },
            "required": ["account_id", "address_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.send_money",
        "provider": "coinbase",
        "description": "Send crypto to a blockchain address or email",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Wallet to send from, from list_app_accounts.",
                    "x-enum-from": "coinbase.list_app_accounts",
                },
                "to": {
                    "type": "string",
                    "description": "Destination blockchain address or recipient email.",
                },
                "amount": {
                    "type": "string",
                    "description": "Amount to send, such as 0.01.",
                },
                "currency": {
                    "type": "string",
                    "description": "Currency of the amount, such as BTC or USD.",
                },
                "idem": {
                    "type": "string",
                    "description": (
                        "Lowercase UUID4 you generate. A repeat with the same token "
                        "returns the first send."
                    ),
                },
                "network": {
                    "type": "string",
                    "description": (
                        "Network for an address send, such as ethereum or base. "
                        "Defaults to the asset's."
                    ),
                },
                "destination_tag": {
                    "type": "string",
                    "description": (
                        "Destination tag or memo, for currencies that need one."
                    ),
                },
                "description": {
                    "type": "string",
                    "description": "Note included in the email to the recipient.",
                },
                "skip_notifications": {
                    "type": "boolean",
                    "description": "Skip notification emails for small sends.",
                },
                "travel_rule_data": {
                    "type": "object",
                    "description": (
                        "Travel rule beneficiary details, when Coinbase asks for them."
                    ),
                },
            },
            "required": ["account_id", "to", "amount", "currency", "idem"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.list_transactions",
        "provider": "coinbase",
        "description": "List transactions for a wallet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Coinbase App account, from list_app_accounts.",
                    "x-enum-from": "coinbase.list_app_accounts",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                    "description": "Results per page. Max 100.",
                },
                "order": {
                    "type": "string",
                    "description": "Sort order by creation time. Defaults to desc.",
                    "enum": ["asc", "desc"],
                },
                "starting_after": {
                    "type": "string",
                    "description": (
                        "Cursor: next_starting_after from the previous page."
                    ),
                },
                "ending_before": {
                    "type": "string",
                    "description": (
                        "Cursor: ID of the first item on the current page, to page "
                        "backwards."
                    ),
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_transaction",
        "provider": "coinbase",
        "description": "Get a wallet transaction",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Coinbase App account, from list_app_accounts.",
                    "x-enum-from": "coinbase.list_app_accounts",
                },
                "transaction_id": {
                    "type": "string",
                    "description": "Transaction ID, from list_transactions.",
                    "x-enum-from": "coinbase.list_transactions",
                },
            },
            "required": ["account_id", "transaction_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.deposit_funds",
        "provider": "coinbase",
        "description": "Deposit fiat from a linked bank into a wallet",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Fiat account to use, from list_app_accounts.",
                    "x-enum-from": "coinbase.list_app_accounts",
                },
                "amount": {
                    "type": "string",
                    "description": "Amount to move, such as 10.00.",
                },
                "currency": {
                    "type": "string",
                    "description": "Currency of the amount, such as USD.",
                },
                "payment_method": {
                    "type": "string",
                    "description": "Bank or payment method, from list_payment_methods.",
                    "x-enum-from": "coinbase.list_payment_methods",
                },
                "commit": {
                    "type": "boolean",
                    "default": False,
                    "description": (
                        "Complete now. When false, call the matching commit capability"
                        " later."
                    ),
                },
            },
            "required": ["account_id", "amount", "currency", "payment_method"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.commit_deposit",
        "provider": "coinbase",
        "description": "Complete a deposit created with commit false",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": (
                        "Fiat account that holds the deposit, from list_app_accounts."
                    ),
                    "x-enum-from": "coinbase.list_app_accounts",
                },
                "deposit_id": {
                    "type": "string",
                    "description": "Deposit ID, from deposit_funds or list_deposits.",
                    "x-enum-from": "coinbase.list_deposits",
                },
            },
            "required": ["account_id", "deposit_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.list_deposits",
        "provider": "coinbase",
        "description": "List fiat deposits for a wallet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Coinbase App account, from list_app_accounts.",
                    "x-enum-from": "coinbase.list_app_accounts",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                    "description": "Results per page. Max 100.",
                },
                "order": {
                    "type": "string",
                    "description": "Sort order by creation time. Defaults to desc.",
                    "enum": ["asc", "desc"],
                },
                "starting_after": {
                    "type": "string",
                    "description": (
                        "Cursor: next_starting_after from the previous page."
                    ),
                },
                "ending_before": {
                    "type": "string",
                    "description": (
                        "Cursor: ID of the first item on the current page, to page "
                        "backwards."
                    ),
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_deposit",
        "provider": "coinbase",
        "description": "Get a fiat deposit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Coinbase App account, from list_app_accounts.",
                    "x-enum-from": "coinbase.list_app_accounts",
                },
                "deposit_id": {
                    "type": "string",
                    "description": "Deposit ID, from list_deposits.",
                    "x-enum-from": "coinbase.list_deposits",
                },
            },
            "required": ["account_id", "deposit_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.withdraw_funds",
        "provider": "coinbase",
        "description": "Withdraw fiat from a wallet to a linked bank",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Fiat account to use, from list_app_accounts.",
                    "x-enum-from": "coinbase.list_app_accounts",
                },
                "amount": {
                    "type": "string",
                    "description": "Amount to move, such as 10.00.",
                },
                "currency": {
                    "type": "string",
                    "description": "Currency of the amount, such as USD.",
                },
                "payment_method": {
                    "type": "string",
                    "description": "Bank or payment method, from list_payment_methods.",
                    "x-enum-from": "coinbase.list_payment_methods",
                },
                "commit": {
                    "type": "boolean",
                    "default": False,
                    "description": (
                        "Complete now. When false, call the matching commit capability"
                        " later."
                    ),
                },
            },
            "required": ["account_id", "amount", "currency", "payment_method"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.commit_withdrawal",
        "provider": "coinbase",
        "description": "Complete a withdrawal created with commit false",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": (
                        "Fiat account that holds the withdrawal, from "
                        "list_app_accounts."
                    ),
                    "x-enum-from": "coinbase.list_app_accounts",
                },
                "withdrawal_id": {
                    "type": "string",
                    "description": (
                        "Withdrawal ID, from withdraw_funds or list_withdrawals."
                    ),
                    "x-enum-from": "coinbase.list_withdrawals",
                },
            },
            "required": ["account_id", "withdrawal_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.list_withdrawals",
        "provider": "coinbase",
        "description": "List fiat withdrawals for a wallet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Coinbase App account, from list_app_accounts.",
                    "x-enum-from": "coinbase.list_app_accounts",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                    "description": "Results per page. Max 100.",
                },
                "order": {
                    "type": "string",
                    "description": "Sort order by creation time. Defaults to desc.",
                    "enum": ["asc", "desc"],
                },
                "starting_after": {
                    "type": "string",
                    "description": (
                        "Cursor: next_starting_after from the previous page."
                    ),
                },
                "ending_before": {
                    "type": "string",
                    "description": (
                        "Cursor: ID of the first item on the current page, to page "
                        "backwards."
                    ),
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_withdrawal",
        "provider": "coinbase",
        "description": "Get a fiat withdrawal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Coinbase App account, from list_app_accounts.",
                    "x-enum-from": "coinbase.list_app_accounts",
                },
                "withdrawal_id": {
                    "type": "string",
                    "description": "Withdrawal ID, from list_withdrawals.",
                    "x-enum-from": "coinbase.list_withdrawals",
                },
            },
            "required": ["account_id", "withdrawal_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.list_fiat_currencies",
        "provider": "coinbase",
        "description": "List fiat currencies Coinbase supports",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.list_crypto_currencies",
        "provider": "coinbase",
        "description": "List cryptocurrencies Coinbase supports",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_exchange_rates",
        "provider": "coinbase",
        "description": "Get exchange rates for a base currency",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "currency": {
                    "type": "string",
                    "description": "Base currency such as USD or BTC. Defaults to USD.",
                }
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_buy_price",
        "provider": "coinbase",
        "description": "Get the price to buy one unit of a currency",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "currency_pair": {
                    "type": "string",
                    "description": "Currency pair such as BTC-USD.",
                }
            },
            "required": ["currency_pair"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_sell_price",
        "provider": "coinbase",
        "description": "Get the price to sell one unit of a currency",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "currency_pair": {
                    "type": "string",
                    "description": "Currency pair such as BTC-USD.",
                }
            },
            "required": ["currency_pair"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "coinbase.get_spot_price",
        "provider": "coinbase",
        "description": "Get the spot price of a currency",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "currency_pair": {
                    "type": "string",
                    "description": "Currency pair such as BTC-USD.",
                },
                "date": {
                    "type": "string",
                    "description": (
                        "Historic date as YYYY-MM-DD in UTC. Omit for the current "
                        "price."
                    ),
                },
            },
            "required": ["currency_pair"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
