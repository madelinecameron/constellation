"""Binance Spot capability declarations."""

_SCOPE_OPTIONS = [
    {
        "scope": "binance_read",
        "label": "View Binance account, balances, orders, trades",
        "capabilities": [
            "binance.get_account",
            "binance.list_open_orders",
            "binance.list_all_orders",
            "binance.get_order",
            "binance.list_my_trades",
            "binance.exchange_info",
            "binance.get_ticker",
            "binance.get_klines",
        ],
        "default": True,
    },
    {
        "scope": "binance_trade",
        "label": "Place and cancel Binance spot orders, use Convert and sweep dust",
        "capabilities": ["binance.create_order", "binance.cancel_order"],
        "default": False,
    },
]


def _env():
    return {
        "type": "string",
        "enum": ["live", "us", "testnet"],
        "default": "live",
    }


CAPABILITIES = [
    {
        "capability_id": "binance.get_account",
        "provider": "binance",
        "description": "Account info + balances",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "environment": _env(),
                "recv_window": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 60000,
                    "default": 5000,
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "binance.list_open_orders",
        "provider": "binance",
        "description": "List open orders (optionally filtered by symbol)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string"},
                "environment": _env(),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "binance.list_all_orders",
        "provider": "binance",
        "description": "List historical orders for a symbol",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string"},
                "order_id": {"type": "integer"},
                "start_time": {"type": "integer"},
                "end_time": {"type": "integer"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 500,
                },
                "environment": _env(),
            },
            "required": ["symbol"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "binance.get_order",
        "provider": "binance",
        "description": "Fetch a single order",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string"},
                "order_id": {"type": "integer"},
                "orig_client_order_id": {"type": "string"},
                "environment": _env(),
            },
            "required": ["symbol"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "binance.create_order",
        "provider": "binance",
        "description": "Place a spot order",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string"},
                "side": {"type": "string", "enum": ["BUY", "SELL"]},
                "type": {
                    "type": "string",
                    "enum": [
                        "LIMIT",
                        "MARKET",
                        "STOP_LOSS",
                        "STOP_LOSS_LIMIT",
                        "TAKE_PROFIT",
                        "TAKE_PROFIT_LIMIT",
                        "LIMIT_MAKER",
                    ],
                },
                "time_in_force": {"type": "string", "enum": ["GTC", "IOC", "FOK"]},
                "quantity": {"type": ["number", "string"]},
                "quote_order_qty": {"type": ["number", "string"]},
                "price": {"type": ["number", "string"]},
                "stop_price": {"type": ["number", "string"]},
                "trailing_delta": {"type": ["number", "string"]},
                "iceberg_qty": {"type": ["number", "string"]},
                "new_client_order_id": {"type": "string"},
                "new_order_resp_type": {
                    "type": "string",
                    "enum": ["ACK", "RESULT", "FULL"],
                },
                "strategy_id": {
                    "type": "integer",
                    "description": "Your own numeric id for grouping orders into a strategy.",
                },
                "strategy_type": {
                    "type": "integer",
                    "minimum": 1000000,
                    "description": "Your own numeric strategy type, 1000000 or greater.",
                },
                "self_trade_prevention_mode": {
                    "type": "string",
                    "enum": [
                        "NONE",
                        "EXPIRE_MAKER",
                        "EXPIRE_TAKER",
                        "EXPIRE_BOTH",
                        "DECREMENT",
                        "TRANSFER",
                    ],
                    "description": "Self trade prevention mode; allowed values depend on the symbol.",
                },
                "peg_price_type": {
                    "type": "string",
                    "enum": ["PRIMARY_PEG", "MARKET_PEG"],
                    "description": "Peg the price to the PRIMARY_PEG or MARKET_PEG side.",
                },
                "peg_offset_value": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100,
                    "description": "Number of price levels to offset the peg, up to 100.",
                },
                "peg_offset_type": {
                    "type": "string",
                    "enum": ["PRICE_LEVEL"],
                    "description": "How the peg offset is measured; only PRICE_LEVEL.",
                },
                "environment": _env(),
            },
            "required": ["symbol", "side", "type"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "binance.cancel_order",
        "provider": "binance",
        "description": "Cancel an open order",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string"},
                "order_id": {
                    "type": "integer",
                    "x-enum-from": "binance.list_open_orders",
                },
                "orig_client_order_id": {"type": "string"},
                "new_client_order_id": {
                    "type": "string",
                    "description": "Your own id for the cancel itself. Max 36 chars.",
                    "maxLength": 36,
                    "pattern": r"^[.A-Za-z0-9:/_-]+$",
                },
                "cancel_restrictions": {
                    "type": "string",
                    "enum": ["ONLY_NEW", "ONLY_PARTIALLY_FILLED"],
                    "description": "Only cancel if the order is NEW or PARTIALLY_FILLED.",
                },
                "environment": _env(),
            },
            "required": ["symbol"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "binance.list_my_trades",
        "provider": "binance",
        "description": "List the user's trades for a symbol",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string"},
                "order_id": {"type": "integer"},
                "start_time": {"type": "integer"},
                "end_time": {"type": "integer"},
                "from_id": {"type": "integer"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 500,
                },
                "environment": _env(),
            },
            "required": ["symbol"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "binance.exchange_info",
        "provider": "binance",
        "description": "Public: trading rules and symbol info",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string"},
                "symbols": {"type": "array", "items": {"type": "string"}},
                "environment": _env(),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "binance.get_ticker",
        "provider": "binance",
        "description": "Public: 24hr ticker statistics",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string"},
                "environment": _env(),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "binance.get_klines",
        "provider": "binance",
        "description": "Public: candlestick (kline) bars",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string"},
                "interval": {
                    "type": "string",
                    "enum": [
                        "1s",
                        "1m",
                        "3m",
                        "5m",
                        "15m",
                        "30m",
                        "1h",
                        "2h",
                        "4h",
                        "6h",
                        "8h",
                        "12h",
                        "1d",
                        "3d",
                        "1w",
                        "1M",
                    ],
                },
                "start_time": {"type": "integer"},
                "end_time": {"type": "integer"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 500,
                },
                "environment": _env(),
            },
            "required": ["symbol", "interval"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
]


# ---- Shared parameter fragments ---------------------------------------------

_SCOPE_OPTIONS += [
    {
        "scope": "binance_withdraw",
        "label": "Withdraw crypto from Binance and change withdrawal settings",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "binance_transfer",
        "label": "Move funds between your Binance wallets",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "binance_earn",
        "label": "Subscribe to and redeem Binance Simple Earn products",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "binance_wallet_manage",
        "label": "Change Binance wallet settings such as BNB fee burn",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "binance_margin",
        "label": "Trade, borrow and repay on Binance cross and isolated margin",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "binance_api_keys",
        "label": "Create and manage Binance margin special keys and sub account API keys",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "binance_sub_account",
        "label": "Create Binance sub accounts and turn on their futures and options",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "binance_sub_account_transfer",
        "label": "Move funds and futures positions between Binance master and sub accounts",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "binance_algo",
        "label": "Place and cancel Binance spot TWAP and volume participation orders",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "binance_futures_algo",
        "label": "Place and cancel Binance USD-M futures TWAP and volume participation orders",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "binance_staking",
        "label": "Stake, redeem and wrap ETH and SOL, and use on-chain yields and soft staking",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "binance_loan",
        "label": "Borrow, repay and adjust collateral on Binance flexible crypto loans",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "binance_dual_investment",
        "label": "Subscribe to Binance Dual Investment products",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "binance_mining",
        "label": "Set up and cancel Binance Pool hashrate resale",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "binance_stocks",
        "label": "Trade US equities and mint or redeem tokenized stocks on Binance",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "binance_fiat",
        "label": "Deposit and withdraw fiat through Binance payment channels",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "binance_gift_card",
        "label": "Create and redeem Binance gift cards",
        "capabilities": [],
        "default": False,
    },
]
_SCOPE_BY_NAME = {s["scope"]: s for s in _SCOPE_OPTIONS}

_ORDER_TYPES = [
    "LIMIT",
    "MARKET",
    "STOP_LOSS",
    "STOP_LOSS_LIMIT",
    "TAKE_PROFIT",
    "TAKE_PROFIT_LIMIT",
    "LIMIT_MAKER",
]
_ABOVE_TYPES = [
    "STOP_LOSS_LIMIT",
    "STOP_LOSS",
    "LIMIT_MAKER",
    "TAKE_PROFIT",
    "TAKE_PROFIT_LIMIT",
]
_BELOW_TYPES = ["STOP_LOSS", "STOP_LOSS_LIMIT", "TAKE_PROFIT", "TAKE_PROFIT_LIMIT"]
_SYMBOL_STATUSES = ["TRADING", "END_OF_DAY", "HALT", "BREAK", "CANCEL_ONLY"]
_STP_MODES = [
    "NONE",
    "EXPIRE_MAKER",
    "EXPIRE_TAKER",
    "EXPIRE_BOTH",
    "DECREMENT",
    "TRANSFER",
]
_CLIENT_ID_PATTERN = r"^[.A-Za-z0-9:/_-]+$"


def _str(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _int(description: str, **extra) -> dict:
    return {"type": "integer", "description": description, **extra}


def _bool(description: str) -> dict:
    return {"type": "boolean", "description": description}


def _num(description: str) -> dict:
    return {"type": ["number", "string"], "description": description}


def _enum(description: str, values: list) -> dict:
    return {"type": "string", "enum": values, "description": description}


def _limit(maximum: int, default: int, description: str = "") -> dict:
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": maximum,
        "default": default,
        "description": description or f"Maximum rows to return, up to {maximum}.",
    }


def _client_id(description: str) -> dict:
    return _str(description, maxLength=36, pattern=_CLIENT_ID_PATTERN)


_SYMBOL = _str("Trading pair such as BTCUSDT, from binance.exchange_info.")
_SYMBOLS = {
    "type": "array",
    "items": {"type": "string"},
    "minItems": 1,
    "description": "Trading pairs such as BTCUSDT, from binance.exchange_info.",
}
_SYMBOL_STATUS = _enum(
    "Only include symbols with this trading status.", _SYMBOL_STATUSES
)
_START = _int("Start of the time range, in Unix milliseconds.")
_END = _int("End of the time range, in Unix milliseconds.")
_INTERVAL = _enum(
    "Candle width, for example 1m, 1h or 1d.",
    [
        "1s",
        "1m",
        "3m",
        "5m",
        "15m",
        "30m",
        "1h",
        "2h",
        "4h",
        "6h",
        "8h",
        "12h",
        "1d",
        "3d",
        "1w",
        "1M",
    ],
)
_TIME_ZONE = _str(
    "UTC offset for candle boundaries, such as 0, 8 or -1:30. Defaults to UTC."
)
_TICKER_TYPE = _enum(
    "FULL for all fields or MINI for a compact payload.", ["FULL", "MINI"]
)
_ORDER_ID = _int(
    "Binance order id from binance.list_all_orders.",
    **{"x-enum-from": "binance.list_all_orders"},
)
_OPEN_ORDER_ID = _int(
    "Binance order id from binance.list_open_orders.",
    **{"x-enum-from": "binance.list_open_orders"},
)
_ORIG_CLIENT_ORDER_ID = _str("Client order id you set when placing the order.")
_ORDER_LIST_ID = _int(
    "Order list id from binance.list_all_order_lists.",
    **{"x-enum-from": "binance.list_all_order_lists"},
)
_OPEN_ORDER_LIST_ID = _int(
    "Order list id from binance.list_open_order_lists.",
    **{"x-enum-from": "binance.list_open_order_lists"},
)
_SIDE = _enum("BUY or SELL.", ["BUY", "SELL"])
_TIF = _enum("How long the order stays active: GTC, IOC or FOK.", ["GTC", "IOC", "FOK"])
_RESP_TYPE = _enum(
    "Response detail level: ACK, RESULT or FULL.", ["ACK", "RESULT", "FULL"]
)
_STP = _enum(
    "Self trade prevention mode; allowed values depend on the symbol.", _STP_MODES
)
_STRATEGY_ID = _int("Your own numeric id for grouping orders into a strategy.")
_STRATEGY_TYPE = _int(
    "Your own numeric strategy type, 1000000 or greater.", minimum=1000000
)
_PEG_PRICE = _enum(
    "Peg the price to the PRIMARY_PEG or MARKET_PEG side.",
    ["PRIMARY_PEG", "MARKET_PEG"],
)
_PEG_OFFSET_TYPE = _enum(
    "How the peg offset is measured; only PRICE_LEVEL.", ["PRICE_LEVEL"]
)
_PEG_OFFSET_VALUE = _int(
    "Number of price levels to offset the peg, up to 100.", minimum=0, maximum=100
)
_NEW_CLIENT_ORDER_ID = _client_id(
    "Dedup token for the new order; UUID4 generated when omitted. Max 36 chars."
)
_COIN = _str(
    "Coin symbol such as BTC, from binance.list_coins.",
    **{"x-enum-from": "binance.list_coins"},
)
_NETWORK = _str("Network name such as ETH or BSC, from binance.list_coins.")
_ASSET = _str("Asset symbol such as BTC or USDT.")
_CURRENT = _int("Page number to fetch, starting at 1.", minimum=1, default=1)
_SIZE = _int("Rows per page, up to 100.", minimum=1, maximum=100, default=10)
_FLEX_PRODUCT_ID = _str(
    "Flexible product id from binance.list_earn_flexible_products.",
    **{"x-enum-from": "binance.list_earn_flexible_products"},
)
_LOCKED_PROJECT_ID = _str(
    "Locked product project id from binance.list_earn_locked_products.",
    **{"x-enum-from": "binance.list_earn_locked_products"},
)
_LOCKED_POSITION_ID = _str(
    "Locked position id from binance.list_earn_locked_positions.",
    **{"x-enum-from": "binance.list_earn_locked_positions"},
)
_ACCOUNT_TYPE = _enum("Wallet to use: SPOT or MARGIN.", ["SPOT", "MARGIN"])
_STABLE = _enum("Stablecoin: USDT or USDC.", ["USDT", "USDC"])
_REDEEM_SPEED = _enum(
    "FAST for instant redemption or STANDARD for the normal queue.",
    ["FAST", "STANDARD"],
)
_CONVERT_WALLET = _enum(
    "Wallets to pay from, such as SPOT, FUNDING or SPOT_FUNDING.",
    [
        "SPOT",
        "FUNDING",
        "EARN",
        "SPOT_FUNDING",
        "FUNDING_EARN",
        "SPOT_FUNDING_EARN",
        "SPOT_EARN",
    ],
)


def _cap(
    capability_id: str,
    description: str,
    scope: str,
    properties: dict | None = None,
    required: list | None = None,
    destructive: bool = False,
    env: bool = True,
) -> dict:
    props = dict(properties or {})
    if env:
        props["environment"] = _env()
    schema: dict = {"type": "object", "properties": props}
    if required:
        schema["required"] = required
    _SCOPE_BY_NAME[scope]["capabilities"].append(capability_id)
    cap = {
        "capability_id": capability_id,
        "provider": "binance",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _read(capability_id, description, properties=None, required=None, env=True):
    return _cap(
        capability_id, description, "binance_read", properties, required, env=env
    )


def _wallet_read(capability_id, description, properties=None, required=None):
    return _read(capability_id, description, properties, required, env=False)


# ---- Spot: market data -----------------------------------------------------

_BOOK_TICKER_PROPS = {
    "symbol": _SYMBOL,
    "symbols": _SYMBOLS,
    "symbol_status": _SYMBOL_STATUS,
}

CAPABILITIES += [
    _read("binance.ping", "Public: check connectivity to the Binance API"),
    _read("binance.get_server_time", "Public: Binance server time"),
    _read(
        "binance.get_execution_rules",
        "Public: price range execution rules for symbols",
        _BOOK_TICKER_PROPS,
    ),
    _read(
        "binance.get_depth",
        "Public: order book depth for a symbol",
        {
            "symbol": _SYMBOL,
            "limit": _limit(5000, 100, "Price levels per side, up to 5000."),
            "symbol_status": _SYMBOL_STATUS,
        },
        ["symbol"],
    ),
    _read(
        "binance.get_recent_trades",
        "Public: most recent trades for a symbol",
        {"symbol": _SYMBOL, "limit": _limit(1000, 500)},
        ["symbol"],
    ),
    _read(
        "binance.get_historical_trades",
        "Public: older trades for a symbol, paged by trade id",
        {
            "symbol": _SYMBOL,
            "limit": _limit(1000, 500),
            "from_id": _int("Trade id to start from, from an earlier trades response."),
        },
        ["symbol"],
    ),
    _read(
        "binance.get_historical_block_trades",
        "Public: block trades for a symbol, paged by block trade id",
        {
            "symbol": _SYMBOL,
            "from_id": _int("Block trade id to start from, from an earlier response."),
            "limit": _limit(1000, 500),
        },
        ["symbol", "from_id"],
    ),
    _read(
        "binance.get_agg_trades",
        "Public: aggregated trades for a symbol",
        {
            "symbol": _SYMBOL,
            "from_id": _int(
                "Aggregate trade id to start from, from an earlier response."
            ),
            "start_time": _START,
            "end_time": _END,
            "limit": _limit(1000, 500),
        },
        ["symbol"],
    ),
    _read(
        "binance.get_ui_klines",
        "Public: candlestick bars tuned for chart display",
        {
            "symbol": _SYMBOL,
            "interval": _INTERVAL,
            "start_time": _START,
            "end_time": _END,
            "time_zone": _TIME_ZONE,
            "limit": _limit(1000, 500),
        },
        ["symbol", "interval"],
    ),
    _read(
        "binance.get_avg_price",
        "Public: current average price for a symbol",
        {"symbol": _SYMBOL},
        ["symbol"],
    ),
    _read(
        "binance.get_trading_day_ticker",
        "Public: price change statistics for the current trading day",
        {
            "symbol": _SYMBOL,
            "symbols": _SYMBOLS,
            "time_zone": _TIME_ZONE,
            "type": _TICKER_TYPE,
            "symbol_status": _SYMBOL_STATUS,
        },
    ),
    _read(
        "binance.get_ticker_price",
        "Public: latest price for one or more symbols",
        _BOOK_TICKER_PROPS,
    ),
    _read(
        "binance.get_book_ticker",
        "Public: best bid and ask for one or more symbols",
        _BOOK_TICKER_PROPS,
    ),
    _read(
        "binance.get_rolling_window_ticker",
        "Public: price change statistics over a rolling window",
        {
            "symbol": _SYMBOL,
            "symbols": _SYMBOLS,
            "window_size": _str(
                "Window length such as 1m to 59m, 1h to 23h, or 1d to 7d. Defaults to 1d."
            ),
            "type": _TICKER_TYPE,
            "symbol_status": _SYMBOL_STATUS,
        },
    ),
    _read(
        "binance.get_reference_price",
        "Public: reference price for a symbol",
        {"symbol": _SYMBOL},
        ["symbol"],
    ),
    _read(
        "binance.get_reference_price_calculation",
        "Public: how the reference price for a symbol is calculated",
        {"symbol": _SYMBOL, "symbol_status": _SYMBOL_STATUS},
        ["symbol"],
    ),
]

# ---- Spot: account ---------------------------------------------------------

CAPABILITIES += [
    _read(
        "binance.get_order_list",
        "Fetch one order list such as an OCO or OTO",
        {
            "order_list_id": _ORDER_LIST_ID,
            "orig_client_order_id": _str(
                "List client order id you set when placing the order list."
            ),
        },
    ),
    _read(
        "binance.list_all_order_lists",
        "List historical order lists",
        {
            "from_id": _int(
                "Order list id to start from; cannot be combined with a time range."
            ),
            "start_time": _START,
            "end_time": _END,
            "limit": _limit(1000, 500),
        },
    ),
    _read(
        "binance.list_open_order_lists",
        "OCO, OTO and OTOCO order lists that still have working orders",
    ),
    _read(
        "binance.get_order_rate_limit",
        "Unfilled order count against each order rate limit",
    ),
    _read(
        "binance.list_prevented_matches",
        "List orders that expired because of self trade prevention",
        {
            "symbol": _SYMBOL,
            "prevented_match_id": _int("Prevented match id from an earlier response."),
            "order_id": _ORDER_ID,
            "from_prevented_match_id": _int("Prevented match id to start paging from."),
            "limit": _limit(1000, 500),
        },
        ["symbol"],
    ),
    _read(
        "binance.list_allocations",
        "List fills allocated to you by smart order routing",
        {
            "symbol": _SYMBOL,
            "start_time": _START,
            "end_time": _END,
            "from_allocation_id": _int("Allocation id to start paging from."),
            "limit": _limit(1000, 500),
            "order_id": _ORDER_ID,
        },
        ["symbol"],
    ),
    _read(
        "binance.get_commission_rates",
        "Your current commission rates for a symbol",
        {"symbol": _SYMBOL},
        ["symbol"],
    ),
    _read(
        "binance.list_order_amendments",
        "List quantity amendments made to an order",
        {
            "symbol": _SYMBOL,
            "order_id": _ORDER_ID,
            "from_execution_id": _int("Execution id to start paging from."),
            "limit": _limit(1000, 500),
        },
        ["symbol", "order_id"],
    ),
    _read(
        "binance.get_symbol_filters",
        "Filters that apply to your account on a symbol",
        {"symbol": _SYMBOL},
        ["symbol"],
    ),
]

# ---- Spot: trading ---------------------------------------------------------

_ORDER_PROPS = {
    "symbol": _SYMBOL,
    "side": _SIDE,
    "type": _enum("Order type such as LIMIT or MARKET.", _ORDER_TYPES),
    "time_in_force": _TIF,
    "quantity": _num("Base asset quantity."),
    "quote_order_qty": _num(
        "Quote asset amount to spend or receive, MARKET orders only."
    ),
    "price": _num("Limit price in the quote asset."),
    "stop_price": _num("Trigger price for stop loss and take profit orders."),
    "trailing_delta": _int("Trailing stop distance in basis points."),
    "iceberg_qty": _num("Visible quantity for an iceberg order."),
    "strategy_id": _STRATEGY_ID,
    "strategy_type": _STRATEGY_TYPE,
    "new_order_resp_type": _RESP_TYPE,
    "self_trade_prevention_mode": _STP,
    "peg_price_type": _PEG_PRICE,
    "peg_offset_type": _PEG_OFFSET_TYPE,
    "peg_offset_value": _PEG_OFFSET_VALUE,
}
_COMPUTE_COMMISSION = _bool("Also return the commission this order would pay.")

_WORKING_LEG = (
    "type",
    "side",
    "client_order_id",
    "price",
    "quantity",
    "iceberg_qty",
    "time_in_force",
    "strategy_id",
    "strategy_type",
    "peg_price_type",
    "peg_offset_type",
    "peg_offset_value",
)
_PENDING_LEG = _WORKING_LEG + ("stop_price", "trailing_delta")
_BRACKET_LEG = tuple(f for f in _PENDING_LEG if f not in ("side", "quantity"))


def _leg(prefix: str, label: str, fields: tuple, types: list) -> dict:
    templates = {
        "type": lambda: _enum(f"Order type for the {label}.", types),
        "side": lambda: _enum(f"BUY or SELL for the {label}.", ["BUY", "SELL"]),
        "client_order_id": lambda: _client_id(
            f"Your own id for the {label}; Binance generates one when omitted."
        ),
        "price": lambda: _num(f"Limit price for the {label}."),
        "quantity": lambda: _num(f"Base asset quantity for the {label}."),
        "stop_price": lambda: _num(f"Trigger price for the {label}."),
        "trailing_delta": lambda: _int(
            f"Trailing stop distance in basis points for the {label}."
        ),
        "iceberg_qty": lambda: _num(
            f"Visible iceberg quantity for the {label}; GTC only."
        ),
        "time_in_force": lambda: _enum(
            f"GTC, IOC or FOK for the {label}.", ["GTC", "IOC", "FOK"]
        ),
        "strategy_id": lambda: _int(f"Your own strategy id for the {label}."),
        "strategy_type": lambda: _int(
            f"Your own strategy type for the {label}, 1000000 or greater.",
            minimum=1000000,
        ),
        "peg_price_type": lambda: _enum(
            f"PRIMARY_PEG or MARKET_PEG for the {label}.", ["PRIMARY_PEG", "MARKET_PEG"]
        ),
        "peg_offset_type": lambda: _enum(
            f"Peg offset unit for the {label}; only PRICE_LEVEL.", ["PRICE_LEVEL"]
        ),
        "peg_offset_value": lambda: _int(
            f"Peg offset in price levels for the {label}, up to 100.",
            minimum=0,
            maximum=100,
        ),
    }
    return {f"{prefix}_{f}": templates[f]() for f in fields}


_LIST_COMMON = {
    "symbol": _SYMBOL,
    "list_client_order_id": _client_id(
        "Dedup token for the order list; UUID4 generated when omitted. Max 36 chars."
    ),
    "new_order_resp_type": _RESP_TYPE,
    "self_trade_prevention_mode": _STP,
}
_WORKING = _leg("working", "working order", _WORKING_LEG, ["LIMIT", "LIMIT_MAKER"])
_WORKING_REQUIRED = [
    "working_type",
    "working_side",
    "working_price",
    "working_quantity",
]
_PENDING_ABOVE = _leg(
    "pending_above", "pending above order", _BRACKET_LEG, _ABOVE_TYPES
)
_PENDING_BELOW = _leg(
    "pending_below", "pending below order", _BRACKET_LEG, _BELOW_TYPES
)
_PENDING_SIDE = {
    "pending_side": _enum("BUY or SELL for the pending orders.", ["BUY", "SELL"])
}
_PENDING_QTY = {"pending_quantity": _num("Base asset quantity for the pending orders.")}


def _without(props: dict, *names: str) -> dict:
    return {k: v for k, v in props.items() if k not in names}


CAPABILITIES += [
    _cap(
        "binance.test_create_order",
        "Validate a spot order without placing it",
        "binance_trade",
        {
            **_ORDER_PROPS,
            "new_client_order_id": _client_id(
                "Client order id to validate. Max 36 chars."
            ),
            "compute_commission_rates": _COMPUTE_COMMISSION,
        },
        ["symbol", "side", "type"],
    ),
    _cap(
        "binance.cancel_open_orders",
        "Cancel all open orders and order lists on a symbol",
        "binance_trade",
        {"symbol": _SYMBOL},
        ["symbol"],
        destructive=True,
    ),
    _cap(
        "binance.cancel_replace_order",
        "Cancel an open order and place a new one in a single call",
        "binance_trade",
        {
            **_ORDER_PROPS,
            "cancel_replace_mode": _enum(
                "STOP_ON_FAILURE skips the new order if the cancel fails; ALLOW_FAILURE does not.",
                ["STOP_ON_FAILURE", "ALLOW_FAILURE"],
            ),
            "cancel_order_id": _OPEN_ORDER_ID,
            "cancel_orig_client_order_id": _str(
                "Client order id of the open order to cancel."
            ),
            "cancel_new_client_order_id": _client_id(
                "Your own id for the cancel itself. Max 36 chars."
            ),
            "new_client_order_id": _NEW_CLIENT_ORDER_ID,
            "cancel_restrictions": _enum(
                "Only cancel if the order is NEW or PARTIALLY_FILLED.",
                ["ONLY_NEW", "ONLY_PARTIALLY_FILLED"],
            ),
            "order_rate_limit_exceeded_mode": _enum(
                "CANCEL_ONLY still cancels when the order rate limit is hit.",
                ["DO_NOTHING", "CANCEL_ONLY"],
            ),
        },
        ["symbol", "side", "type", "cancel_replace_mode", "new_client_order_id"],
        destructive=True,
    ),
    _cap(
        "binance.amend_order",
        "Reduce the quantity of an open order and keep its queue priority",
        "binance_trade",
        {
            "symbol": _SYMBOL,
            "order_id": _OPEN_ORDER_ID,
            "orig_client_order_id": _ORIG_CLIENT_ORDER_ID,
            "new_client_order_id": _client_id(
                "New client order id after the amend. Max 36 chars."
            ),
            "new_qty": _num(
                "New quantity; must be above 0 and below the current quantity."
            ),
        },
        ["symbol", "new_qty"],
        destructive=True,
    ),
    _cap(
        "binance.create_oco_order_list",
        "Place a one cancels the other order pair",
        "binance_trade",
        {
            **_LIST_COMMON,
            "side": _SIDE,
            "quantity": _num("Base asset quantity for both orders."),
            **_leg("above", "above order", _BRACKET_LEG, _ABOVE_TYPES),
            **_leg("below", "below order", _BRACKET_LEG, _BELOW_TYPES),
        },
        [
            "symbol",
            "side",
            "quantity",
            "above_type",
            "below_type",
            "list_client_order_id",
        ],
        destructive=True,
    ),
    _cap(
        "binance.create_oto_order_list",
        "Place a working order that triggers a pending order when filled",
        "binance_trade",
        {
            **_LIST_COMMON,
            **_WORKING,
            **_leg("pending", "pending order", _PENDING_LEG, _ORDER_TYPES),
        },
        [
            "symbol",
            *_WORKING_REQUIRED,
            "pending_type",
            "pending_side",
            "pending_quantity",
            "list_client_order_id",
        ],
        destructive=True,
    ),
    _cap(
        "binance.create_otoco_order_list",
        "Place a working order that triggers a pending OCO pair when filled",
        "binance_trade",
        {
            **_LIST_COMMON,
            **_WORKING,
            **_PENDING_SIDE,
            **_PENDING_QTY,
            **_PENDING_ABOVE,
            **_PENDING_BELOW,
        },
        [
            "symbol",
            *_WORKING_REQUIRED,
            "pending_side",
            "pending_quantity",
            "pending_above_type",
            "list_client_order_id",
        ],
        destructive=True,
    ),
    _cap(
        "binance.create_opo_order_list",
        "Place a working order whose pending order takes the filled quantity",
        "binance_trade",
        {
            **_LIST_COMMON,
            **_WORKING,
            **_without(
                _leg("pending", "pending order", _PENDING_LEG, _ORDER_TYPES),
                "pending_quantity",
            ),
        },
        [
            "symbol",
            *_WORKING_REQUIRED,
            "pending_type",
            "pending_side",
            "list_client_order_id",
        ],
        destructive=True,
    ),
    _cap(
        "binance.create_opoco_order_list",
        "Place a working order whose pending OCO pair takes the filled quantity",
        "binance_trade",
        {
            **_LIST_COMMON,
            **_WORKING,
            **_PENDING_SIDE,
            **_PENDING_ABOVE,
            **_PENDING_BELOW,
        },
        [
            "symbol",
            *_WORKING_REQUIRED,
            "pending_side",
            "pending_above_type",
            "list_client_order_id",
        ],
        destructive=True,
    ),
    _cap(
        "binance.cancel_order_list",
        "Cancel an open order list",
        "binance_trade",
        {
            "symbol": _SYMBOL,
            "order_list_id": _OPEN_ORDER_LIST_ID,
            "list_client_order_id": _str(
                "List client order id you set when placing the order list."
            ),
            "new_client_order_id": _client_id(
                "Your own id for the cancel itself. Max 36 chars."
            ),
        },
        ["symbol"],
        destructive=True,
    ),
    _cap(
        "binance.create_sor_order",
        "Place a spot order through smart order routing",
        "binance_trade",
        {
            "symbol": _SYMBOL,
            "side": _SIDE,
            "type": _enum("LIMIT or MARKET.", ["LIMIT", "MARKET"]),
            "time_in_force": _TIF,
            "quantity": _num("Base asset quantity."),
            "price": _num("Limit price in the quote asset."),
            "new_client_order_id": _NEW_CLIENT_ORDER_ID,
            "strategy_id": _STRATEGY_ID,
            "strategy_type": _STRATEGY_TYPE,
            "iceberg_qty": _num("Visible quantity for an iceberg LIMIT order."),
            "new_order_resp_type": _RESP_TYPE,
            "self_trade_prevention_mode": _STP,
        },
        ["symbol", "side", "type", "quantity", "new_client_order_id"],
        destructive=True,
    ),
    _cap(
        "binance.test_create_sor_order",
        "Validate a smart order routing order without placing it",
        "binance_trade",
        {
            "symbol": _SYMBOL,
            "side": _SIDE,
            "type": _enum("LIMIT or MARKET.", ["LIMIT", "MARKET"]),
            "time_in_force": _TIF,
            "quantity": _num("Base asset quantity."),
            "price": _num("Limit price in the quote asset."),
            "new_client_order_id": _client_id(
                "Client order id to validate. Max 36 chars."
            ),
            "strategy_id": _STRATEGY_ID,
            "strategy_type": _STRATEGY_TYPE,
            "iceberg_qty": _num("Visible quantity for an iceberg LIMIT order."),
            "new_order_resp_type": _RESP_TYPE,
            "self_trade_prevention_mode": _STP,
            "compute_commission_rates": _COMPUTE_COMMISSION,
        },
        ["symbol", "side", "type", "quantity"],
    ),
]

# ---- Wallet ------------------------------------------------------------------

_TRANSFER_TYPES = [
    "MAIN_UMFUTURE",
    "MAIN_CMFUTURE",
    "MAIN_MARGIN",
    "UMFUTURE_MAIN",
    "UMFUTURE_MARGIN",
    "CMFUTURE_MAIN",
    "CMFUTURE_MARGIN",
    "MARGIN_MAIN",
    "MARGIN_UMFUTURE",
    "MARGIN_CMFUTURE",
    "ISOLATEDMARGIN_MARGIN",
    "MARGIN_ISOLATEDMARGIN",
    "ISOLATEDMARGIN_ISOLATEDMARGIN",
    "MAIN_FUNDING",
    "FUNDING_MAIN",
    "FUNDING_UMFUTURE",
    "UMFUTURE_FUNDING",
    "MARGIN_FUNDING",
    "FUNDING_MARGIN",
    "FUNDING_CMFUTURE",
    "CMFUTURE_FUNDING",
    "MAIN_OPTION",
    "OPTION_MAIN",
    "UMFUTURE_OPTION",
    "OPTION_UMFUTURE",
    "MARGIN_OPTION",
    "OPTION_MARGIN",
    "FUNDING_OPTION",
    "OPTION_FUNDING",
    "MAIN_PORTFOLIO_MARGIN",
    "PORTFOLIO_MARGIN_MAIN",
]
_TRANSFER_TYPE = _enum(
    "Source and destination wallet pair, such as MAIN_FUNDING.", _TRANSFER_TYPES
)
_FROM_SYMBOL = _str(
    "Isolated margin pair to move from; required for ISOLATEDMARGIN transfers."
)
_TO_SYMBOL = _str(
    "Isolated margin pair to move to; required for ISOLATEDMARGIN transfers."
)
_NEED_BTC = _bool("Also return each balance valued in BTC.")

CAPABILITIES += [
    _wallet_read(
        "binance.get_system_status", "Public: whether Binance is in system maintenance"
    ),
    _wallet_read(
        "binance.get_delist_schedule", "Public: upcoming spot symbol delistings"
    ),
    _wallet_read("binance.list_open_symbols", "Public: upcoming spot symbol listings"),
    _wallet_read(
        "binance.list_asset_tags",
        "Public: tags such as Monitoring or Seed attached to spot assets",
        {"tag": _str("Only return assets with this tag, such as Monitoring.")},
    ),
    _wallet_read(
        "binance.get_account_status", "Whether the account is in normal standing"
    ),
    _wallet_read(
        "binance.get_api_trading_status",
        "Whether quantitative trading rules have locked the API key",
    ),
    _wallet_read(
        "binance.get_account_info",
        "Account VIP level and margin and futures enablement",
    ),
    _wallet_read(
        "binance.get_api_key_permissions",
        "Permissions and IP restriction of the API key",
    ),
    _wallet_read(
        "binance.get_account_snapshot",
        "Daily account balance snapshots for the last month",
        {
            "type": _enum(
                "Account to snapshot: SPOT, MARGIN or FUTURES.",
                ["SPOT", "MARGIN", "FUTURES"],
            ),
            "start_time": _START,
            "end_time": _END,
            "limit": {
                "type": "integer",
                "minimum": 7,
                "maximum": 30,
                "default": 7,
                "description": "Days of snapshots to return, 7 to 30.",
            },
        },
        ["type"],
    ),
    _wallet_read(
        "binance.list_coins", "Coins and networks available for deposit and withdrawal"
    ),
    _wallet_read(
        "binance.get_deposit_address",
        "Deposit address for a coin and network",
        {
            "coin": _COIN,
            "network": _NETWORK,
            "amount": _num(
                "Expected deposit amount; required by some Lightning networks."
            ),
        },
        ["coin"],
    ),
    _wallet_read(
        "binance.list_deposit_addresses",
        "All deposit addresses for a coin",
        {"coin": _COIN, "network": _NETWORK},
        ["coin"],
    ),
    _wallet_read(
        "binance.get_deposit_history",
        "Deposit history",
        {
            "coin": _COIN,
            "status": _int(
                "0 pending, 6 credited, 7 wrong deposit, 8 waiting confirmation, 1 success."
            ),
            "start_time": _START,
            "end_time": _END,
            "offset": _int("Rows to skip, for paging.", minimum=0),
            "limit": _limit(1000, 1000),
            "tx_id": _str("On chain transaction id to look up."),
            "include_source": _bool("Also return the sending address of each deposit."),
        },
    ),
    _wallet_read("binance.list_withdraw_addresses", "Saved withdrawal addresses"),
    _wallet_read(
        "binance.get_withdraw_quota", "Withdrawal quota in USD for the last 24 hours"
    ),
    _wallet_read(
        "binance.get_withdraw_history",
        "Withdrawal history",
        {
            "coin": _COIN,
            "withdraw_order_id": _str("Withdraw order id you set on binance.withdraw."),
            "status": _int(
                "0 email sent, 2 awaiting approval, 4 processing, 6 completed, and so on."
            ),
            "offset": _int("Rows to skip, for paging.", minimum=0),
            "limit": _limit(1000, 1000),
            "id_list": _str("Comma separated withdrawal ids, up to 45."),
            "start_time": _START,
            "end_time": _END,
        },
    ),
    _wallet_read(
        "binance.get_asset_detail",
        "Deposit and withdrawal limits and fees per asset",
        {"asset": _ASSET},
    ),
    _wallet_read(
        "binance.get_trade_fee",
        "Maker and taker fee rates per symbol",
        {"symbol": _SYMBOL},
    ),
    _wallet_read(
        "binance.list_asset_dividends",
        "Distribution records such as airdrops and staking rewards",
        {
            "asset": _ASSET,
            "start_time": _START,
            "end_time": _END,
            "limit": _limit(500, 20),
        },
    ),
    _wallet_read(
        "binance.list_dust_log",
        "History of small balances converted to BNB",
        {"account_type": _ACCOUNT_TYPE, "start_time": _START, "end_time": _END},
    ),
    _wallet_read(
        "binance.list_dust_assets",
        "Small balances that can be converted to BNB",
        {"account_type": _ACCOUNT_TYPE},
    ),
    _wallet_read(
        "binance.list_dust_convertible_assets",
        "Small balances that can be converted to a target asset",
        {
            "target_asset": _str("Asset to convert into, such as BNB or USDC."),
            "account_type": _ACCOUNT_TYPE,
            "dust_quota_asset_to_target_asset_price": _num(
                "Price threshold for treating a balance as dust."
            ),
        },
        ["target_asset"],
    ),
    _wallet_read(
        "binance.get_funding_assets",
        "Funding wallet balances",
        {"asset": _ASSET, "need_btc_valuation": _NEED_BTC},
    ),
    _wallet_read(
        "binance.get_user_asset",
        "Spot wallet balances with free, locked and frozen amounts",
        {"asset": _ASSET, "need_btc_valuation": _NEED_BTC},
    ),
    _wallet_read(
        "binance.get_wallet_balance",
        "Total balance of each wallet such as Spot, Funding and Earn",
        {
            "quote_asset": _str(
                "Asset to value balances in, such as USDT or BTC. Defaults to BTC."
            ),
            "need_balance_detail": _bool(
                "Also return the per asset breakdown of each wallet."
            ),
        },
    ),
    _wallet_read(
        "binance.list_universal_transfers",
        "History of transfers between your Binance wallets",
        {
            "type": _TRANSFER_TYPE,
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "size": _SIZE,
            "from_symbol": _FROM_SYMBOL,
            "to_symbol": _TO_SYMBOL,
        },
        ["type"],
    ),
    _wallet_read(
        "binance.list_custody_transfers",
        "Delegation history for a custody sub account email",
        {
            "email": _str("Sub account email to query."),
            "start_time": _START,
            "end_time": _END,
            "type": _enum("DELEGATE or UNDELEGATE.", ["DELEGATE", "UNDELEGATE"]),
            "asset": _ASSET,
            "current": _CURRENT,
            "size": _SIZE,
        },
        ["email", "start_time", "end_time"],
    ),
    _wallet_read(
        "binance.list_cloud_mining_transfers",
        "Cloud mining payment and refund history",
        {
            "start_time": _START,
            "end_time": _END,
            "tran_id": _int("Transaction id to look up."),
            "client_tran_id": _str("Client transaction id to look up."),
            "asset": _ASSET,
            "current": _CURRENT,
            "size": _SIZE,
        },
        ["start_time", "end_time"],
    ),
    _cap(
        "binance.withdraw",
        "Withdraw crypto to an external address",
        "binance_withdraw",
        {
            "coin": _COIN,
            "address": _str(
                "Destination address; use a saved one from binance.list_withdraw_addresses."
            ),
            "amount": _num("Amount of the coin to withdraw."),
            "network": _NETWORK,
            "address_tag": _str(
                "Memo or tag required by some networks, such as XRP or EOS."
            ),
            "withdraw_order_id": _client_id(
                "Your own id to find this withdrawal later; UUID4 generated when omitted."
            ),
            "transaction_fee_flag": _bool(
                "For internal transfers, deduct the fee from the amount sent."
            ),
            "name": _str("Label to save the address under in your address book."),
            "wallet_type": _int("Wallet to pay from: 0 spot, 1 funding.", enum=[0, 1]),
        },
        ["coin", "address", "amount", "withdraw_order_id"],
        destructive=True,
        env=False,
    ),
    _cap(
        "binance.enable_fast_withdraw",
        "Turn on fast withdrawals to Binance addresses without on chain fees",
        "binance_withdraw",
        destructive=True,
        env=False,
    ),
    _cap(
        "binance.disable_fast_withdraw",
        "Turn off fast withdrawals",
        "binance_withdraw",
        destructive=True,
        env=False,
    ),
    _cap(
        "binance.universal_transfer",
        "Move an asset between your Binance wallets",
        "binance_transfer",
        {
            "type": _TRANSFER_TYPE,
            "asset": _ASSET,
            "amount": _num("Amount of the asset to move."),
            "from_symbol": _FROM_SYMBOL,
            "to_symbol": _TO_SYMBOL,
        },
        ["type", "asset", "amount"],
        destructive=True,
        env=False,
    ),
    _cap(
        "binance.dust_transfer",
        "Convert small balances to BNB",
        "binance_trade",
        {
            "asset": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Assets to convert, from binance.list_dust_assets.",
            },
            "account_type": _ACCOUNT_TYPE,
        },
        ["asset"],
        destructive=True,
        env=False,
    ),
    _cap(
        "binance.dust_convert",
        "Convert small balances to a target asset",
        "binance_trade",
        {
            "asset": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Assets to convert, from binance.list_dust_convertible_assets.",
            },
            "target_asset": _str("Asset to convert into, such as BNB or USDC."),
            "account_type": _ACCOUNT_TYPE,
            "client_id": _client_id(
                "Dedup token for this conversion; UUID4 generated when omitted."
            ),
            "third_party_client_id": _str("Optional id for a third party integration."),
            "dust_quota_asset_to_target_asset_price": _num(
                "Price threshold for treating a balance as dust."
            ),
        },
        ["asset", "client_id"],
        destructive=True,
        env=False,
    ),
    _cap(
        "binance.toggle_bnb_burn",
        "Turn paying spot fees or margin interest with BNB on or off",
        "binance_wallet_manage",
        {
            "spot_bnb_burn": _bool("Pay spot trading fees with BNB."),
            "interest_bnb_burn": _bool("Pay margin loan interest with BNB."),
        },
        destructive=True,
        env=False,
    ),
    _cap(
        "binance.apply_deposit_credit",
        "Ask Binance to credit a deposit that went to a wrong or missing memo",
        "binance_wallet_manage",
        {
            "deposit_id": _int("Deposit id from binance.get_deposit_history."),
            "tx_id": _str("On chain transaction id of the deposit."),
            "sub_account_id": _str(
                "Sub account id, when the deposit belongs to a sub account."
            ),
            "sub_user_id": _int(
                "Sub user id, when the deposit belongs to a sub account."
            ),
        },
        destructive=True,
        env=False,
    ),
]

# ---- Convert ---------------------------------------------------------------

CAPABILITIES += [
    _wallet_read(
        "binance.list_convert_pairs",
        "Public: asset pairs available for Convert with their limits",
        {
            "from_asset": _str("Asset to sell, such as BTC."),
            "to_asset": _str("Asset to buy, such as USDT."),
        },
    ),
    _wallet_read(
        "binance.get_convert_asset_precision",
        "Decimal precision Convert accepts per asset",
    ),
    _wallet_read(
        "binance.get_convert_order_status",
        "Status of a Convert order",
        {
            "order_id": _str("Convert order id from binance.accept_convert_quote."),
            "quote_id": _str("Quote id from binance.get_convert_quote."),
        },
    ),
    _wallet_read(
        "binance.list_convert_trades",
        "Convert trade history within a 30 day window",
        {"start_time": _START, "end_time": _END, "limit": _limit(1000, 100)},
        ["start_time", "end_time"],
    ),
    _wallet_read("binance.list_convert_limit_orders", "Open Convert limit orders"),
    _cap(
        "binance.get_convert_quote",
        "Request a Convert quote that can be accepted before it expires",
        "binance_trade",
        {
            "from_asset": _str("Asset to sell, such as BTC."),
            "to_asset": _str("Asset to buy, such as USDT."),
            "from_amount": _num("Amount to sell; send this or to_amount."),
            "to_amount": _num("Amount to buy; send this or from_amount."),
            "wallet_type": _CONVERT_WALLET,
            "valid_time": _enum(
                "How long the quote stays valid: 10s, 30s or 1m.", ["10s", "30s", "1m"]
            ),
        },
        ["from_asset", "to_asset"],
        destructive=True,
        env=False,
    ),
    _cap(
        "binance.accept_convert_quote",
        "Accept a Convert quote and execute the conversion",
        "binance_trade",
        {
            "quote_id": _str(
                "Quote id from binance.get_convert_quote; each quote executes at most once."
            )
        },
        ["quote_id"],
        destructive=True,
        env=False,
    ),
    _cap(
        "binance.place_convert_limit_order",
        "Place a Convert limit order",
        "binance_trade",
        {
            "base_asset": _str("Base asset of the pair, such as BTC."),
            "quote_asset": _str("Quote asset of the pair, such as USDT."),
            "limit_price": _num("Price in the quote asset at which to convert."),
            "side": _SIDE,
            "expired_type": _enum(
                "How long the order stays open: 1_D, 3_D, 7_D or 30_D.",
                ["1_D", "3_D", "7_D", "30_D"],
            ),
            "base_amount": _num("Base asset amount; send this or quote_amount."),
            "quote_amount": _num("Quote asset amount; send this or base_amount."),
            "wallet_type": _CONVERT_WALLET,
        },
        ["base_asset", "quote_asset", "limit_price", "side", "expired_type"],
        destructive=True,
        env=False,
    ),
    _cap(
        "binance.cancel_convert_limit_order",
        "Cancel an open Convert limit order",
        "binance_trade",
        {
            "order_id": _int(
                "Convert order id from binance.list_convert_limit_orders.",
                **{"x-enum-from": "binance.list_convert_limit_orders"},
            )
        },
        ["order_id"],
        destructive=True,
        env=False,
    ),
]

# ---- Simple Earn -----------------------------------------------------------

_HISTORY = {"start_time": _START, "end_time": _END, "current": _CURRENT, "size": _SIZE}


def _earn(capability_id, description, properties=None, required=None):
    return _cap(
        capability_id,
        description,
        "binance_earn",
        properties,
        required,
        destructive=True,
        env=False,
    )


CAPABILITIES += [
    _wallet_read(
        "binance.get_earn_account",
        "Simple Earn totals across flexible and locked products",
    ),
    _wallet_read(
        "binance.list_earn_flexible_products",
        "Simple Earn flexible products and their rates",
        {"asset": _ASSET, "current": _CURRENT, "size": _SIZE},
    ),
    _wallet_read(
        "binance.list_earn_locked_products",
        "Simple Earn locked products and their rates",
        {"asset": _ASSET, "current": _CURRENT, "size": _SIZE},
    ),
    _wallet_read(
        "binance.list_earn_flexible_positions",
        "Your Simple Earn flexible positions",
        {
            "asset": _ASSET,
            "product_id": _FLEX_PRODUCT_ID,
            "current": _CURRENT,
            "size": _SIZE,
        },
    ),
    _wallet_read(
        "binance.list_earn_locked_positions",
        "Your Simple Earn locked positions",
        {
            "asset": _ASSET,
            "position_id": _str("Locked position id from an earlier response."),
            "project_id": _LOCKED_PROJECT_ID,
            "current": _CURRENT,
            "size": _SIZE,
        },
    ),
    _wallet_read(
        "binance.get_earn_flexible_quota",
        "How much more you can subscribe to a flexible product",
        {"product_id": _FLEX_PRODUCT_ID},
        ["product_id"],
    ),
    _wallet_read(
        "binance.get_earn_locked_quota",
        "How much more you can subscribe to a locked product",
        {"project_id": _LOCKED_PROJECT_ID},
        ["project_id"],
    ),
    _wallet_read(
        "binance.preview_earn_flexible_subscription",
        "Preview the rewards of a flexible subscription without subscribing",
        {"product_id": _FLEX_PRODUCT_ID, "amount": _num("Amount you would subscribe.")},
        ["product_id", "amount"],
    ),
    _wallet_read(
        "binance.preview_earn_locked_subscription",
        "Preview the rewards of a locked subscription without subscribing",
        {
            "project_id": _LOCKED_PROJECT_ID,
            "amount": _num("Amount you would subscribe."),
            "auto_subscribe": _bool("Whether the preview assumes auto resubscription."),
        },
        ["project_id", "amount"],
    ),
    _wallet_read(
        "binance.list_earn_flexible_subscriptions",
        "Flexible subscription history",
        {
            "product_id": _FLEX_PRODUCT_ID,
            "purchase_id": _str("Purchase id from binance.subscribe_earn_flexible."),
            "asset": _ASSET,
            **_HISTORY,
        },
    ),
    _wallet_read(
        "binance.list_earn_locked_subscriptions",
        "Locked subscription history",
        {
            "purchase_id": _str("Purchase id from binance.subscribe_earn_locked."),
            "asset": _ASSET,
            **_HISTORY,
        },
    ),
    _wallet_read(
        "binance.list_earn_flexible_redemptions",
        "Flexible redemption history",
        {
            "product_id": _FLEX_PRODUCT_ID,
            "redeem_id": _str("Redeem id from binance.redeem_earn_flexible."),
            "asset": _ASSET,
            **_HISTORY,
        },
    ),
    _wallet_read(
        "binance.list_earn_locked_redemptions",
        "Locked redemption history",
        {
            "position_id": _LOCKED_POSITION_ID,
            "redeem_id": _str("Redeem id from binance.redeem_earn_locked."),
            "asset": _ASSET,
            **_HISTORY,
        },
    ),
    _wallet_read(
        "binance.list_earn_flexible_rewards",
        "Flexible rewards history",
        {
            "product_id": _FLEX_PRODUCT_ID,
            "asset": _ASSET,
            "type": _enum(
                "Reward kind: BONUS, REALTIME, REWARDS or ALL.",
                ["BONUS", "REALTIME", "REWARDS", "ALL"],
            ),
            **_HISTORY,
        },
    ),
    _wallet_read(
        "binance.list_earn_locked_rewards",
        "Locked rewards history",
        {"position_id": _LOCKED_POSITION_ID, "asset": _ASSET, **_HISTORY},
    ),
    _wallet_read(
        "binance.list_earn_flexible_rate_history",
        "Past annual rates of a flexible product",
        {
            "product_id": _FLEX_PRODUCT_ID,
            "apr_period": _enum("Rate period: DAY or YEAR.", ["DAY", "YEAR"]),
            **_HISTORY,
        },
        ["product_id"],
    ),
    _wallet_read(
        "binance.list_earn_collateral_records",
        "Flexible positions pledged as loan collateral",
        {"product_id": _FLEX_PRODUCT_ID, **_HISTORY},
    ),
    _wallet_read(
        "binance.list_earn_arena_activities",
        "Yield Arena promotional earn activities",
        {"lang": _str("Language code for activity text, such as en.")},
    ),
    _earn(
        "binance.subscribe_earn_flexible",
        "Subscribe funds to a Simple Earn flexible product",
        {
            "product_id": _FLEX_PRODUCT_ID,
            "amount": _num("Amount of the product asset to subscribe."),
            "auto_subscribe": _bool(
                "Automatically subscribe new deposits of this asset."
            ),
            "source_account": _enum(
                "Wallet to pay from: SPOT, FUND or ALL.", ["SPOT", "FUND", "ALL"]
            ),
        },
        ["product_id", "amount"],
    ),
    _earn(
        "binance.subscribe_earn_locked",
        "Subscribe funds to a Simple Earn locked product",
        {
            "project_id": _LOCKED_PROJECT_ID,
            "amount": _num("Amount of the product asset to subscribe."),
            "auto_subscribe": _bool("Resubscribe automatically when the lock ends."),
            "source_account": _enum(
                "Wallet to pay from: SPOT, FUND or ALL.", ["SPOT", "FUND", "ALL"]
            ),
            "redeem_to": _enum(
                "Where funds go when the lock ends: SPOT or FLEXIBLE.",
                ["SPOT", "FLEXIBLE"],
            ),
        },
        ["project_id", "amount"],
    ),
    _earn(
        "binance.redeem_earn_flexible",
        "Redeem funds from a Simple Earn flexible product",
        {
            "product_id": _FLEX_PRODUCT_ID,
            "redeem_all": _bool("Redeem the whole position."),
            "amount": _num("Amount to redeem when redeem_all is false."),
            "dest_account": _enum(
                "Wallet to receive funds: SPOT or FUND.", ["SPOT", "FUND"]
            ),
        },
        ["product_id"],
    ),
    _earn(
        "binance.redeem_earn_locked",
        "Redeem a Simple Earn locked position early",
        {"position_id": _LOCKED_POSITION_ID},
        ["position_id"],
    ),
    _earn(
        "binance.set_earn_flexible_auto_subscribe",
        "Turn auto subscribe on or off for a flexible product",
        {
            "product_id": _FLEX_PRODUCT_ID,
            "auto_subscribe": _bool("Whether auto subscribe is on."),
        },
        ["product_id", "auto_subscribe"],
    ),
    _earn(
        "binance.set_earn_locked_auto_subscribe",
        "Turn auto resubscribe on or off for a locked position",
        {
            "position_id": _LOCKED_POSITION_ID,
            "auto_subscribe": _bool("Whether auto resubscribe is on."),
        },
        ["position_id", "auto_subscribe"],
    ),
    _earn(
        "binance.set_earn_locked_redeem_option",
        "Choose where a locked position pays out when it ends",
        {
            "position_id": _LOCKED_POSITION_ID,
            "redeem_to": _enum("SPOT or FLEXIBLE.", ["SPOT", "FLEXIBLE"]),
        },
        ["position_id", "redeem_to"],
    ),
]

# ---- BFUSD and RWUSD ---------------------------------------------------------


def _stable_product(name: str, label: str) -> list:
    page = {"start_time": _START, "end_time": _END, "current": _CURRENT, "size": _SIZE}
    return [
        _wallet_read(
            f"binance.get_{name}_account", f"Your {label} balance and rewards"
        ),
        _wallet_read(
            f"binance.get_{name}_quota", f"{label} subscription and redemption quotas"
        ),
        _wallet_read(
            f"binance.list_{name}_subscriptions",
            f"{label} subscription history",
            {"asset": _STABLE, **page},
        ),
        _wallet_read(
            f"binance.list_{name}_redemptions", f"{label} redemption history", page
        ),
        _wallet_read(f"binance.list_{name}_rewards", f"{label} rewards history", page),
        _wallet_read(
            f"binance.list_{name}_rate_history", f"{label} annual rate history", page
        ),
        _earn(
            f"binance.subscribe_{name}",
            f"Subscribe USDT or USDC to {label}",
            {"asset": _STABLE, "amount": _num(f"Amount to convert into {label}.")},
            ["asset", "amount"],
        ),
        _earn(
            f"binance.redeem_{name}",
            f"Redeem {label} back to a stablecoin",
            {"amount": _num(f"Amount of {label} to redeem."), "type": _REDEEM_SPEED},
            ["amount", "type"],
        ),
    ]


CAPABILITIES += _stable_product("bfusd", "BFUSD") + _stable_product("rwusd", "RWUSD")

# ---- Margin ----------------------------------------------------------------

_ISOLATED = _enum(
    "TRUE for an isolated margin pair, FALSE for cross margin.", ["TRUE", "FALSE"]
)
_ISO_SYMBOL = _str("Isolated margin pair such as BTCUSDT; omit for cross margin.")
_MARGIN_SYMBOL = _str(
    "Margin pair such as BTCUSDT, from binance.list_cross_margin_pairs."
)
_MARGIN_ASSET = _str("Margin asset such as BTC, from binance.list_margin_assets.")
_MARGIN_ORDER_ID = _int(
    "Margin order id from binance.list_margin_orders.",
    **{"x-enum-from": "binance.list_margin_orders"},
)
_MARGIN_OPEN_ORDER_ID = _int(
    "Margin order id from binance.list_margin_open_orders.",
    **{"x-enum-from": "binance.list_margin_open_orders"},
)
_MARGIN_LIST_ID = _int(
    "Order list id from binance.list_margin_order_lists.",
    **{"x-enum-from": "binance.list_margin_order_lists"},
)
_MARGIN_OPEN_LIST_ID = _int(
    "Order list id from binance.list_margin_open_order_lists.",
    **{"x-enum-from": "binance.list_margin_open_order_lists"},
)
_SIDE_EFFECT_TYPES = ["NO_SIDE_EFFECT", "MARGIN_BUY", "AUTO_REPAY", "AUTO_BORROW_REPAY"]
_SIDE_EFFECT = _enum(
    "Borrow or repay automatically with the order; NO_SIDE_EFFECT does neither.",
    _SIDE_EFFECT_TYPES,
)
_SIDE_EFFECT_LIST = _enum(
    "Borrow or repay automatically with the orders; NO_SIDE_EFFECT does neither.",
    [t for t in _SIDE_EFFECT_TYPES if t != "AUTO_REPAY"],
)
_MARGIN_STP = _enum(
    "Self trade prevention mode for the order.",
    ["EXPIRE_TAKER", "EXPIRE_MAKER", "EXPIRE_BOTH", "NONE"],
)
_AUTO_REPAY_AT_CANCEL = _bool(
    "Repay the debt this order borrowed if the order is cancelled."
)
_LIST_TOKEN = _client_id(
    "Dedup token for the order list; UUID4 generated when omitted. Max 36 chars."
)
_LEG_CLIENT_ID = _str("Your own id for this leg; generated by Binance when omitted.")
_MARGIN_ORDER_TYPES = _enum("Order type, for example LIMIT or MARKET.", _ORDER_TYPES)
_OTO_WORKING_TYPE = _enum(
    "Working order type: LIMIT or LIMIT_MAKER.", ["LIMIT", "LIMIT_MAKER"]
)
_OTOCO_LEG_TYPE = ["LIMIT_MAKER", "STOP_LOSS", "STOP_LOSS_LIMIT"]
_ICEBERG = _num("Visible quantity for an iceberg order; needs time in force GTC.")
_TRAILING = _num("Trailing delta in basis points for a trailing stop.")
_SPECIAL_KEY = _str(
    "Special key to act on, from binance.list_margin_special_keys.",
    **{"x-enum-from": "binance.list_margin_special_keys"},
)


def _sapi(capability_id, description, scope, properties=None, required=None):
    return _cap(
        capability_id,
        description,
        scope,
        properties,
        required,
        destructive=True,
        env=False,
    )


CAPABILITIES += [
    _wallet_read(
        "binance.get_margin_account",
        "Cross margin account balances, debt and margin level",
    ),
    _wallet_read(
        "binance.get_margin_summary",
        "Margin level, collateral and liability summary of your margin account",
    ),
    _wallet_read(
        "binance.list_margin_capital_flow",
        "Cross and isolated margin ledger of transfers, borrows, repays and trades",
        {
            "asset": _ASSET,
            "symbol": _str(
                "Isolated margin pair; only with an isolated margin type filter."
            ),
            "type": _enum(
                "Ledger entry type to return, such as BORROW or REPAY.",
                [
                    "TRANSFER",
                    "BORROW",
                    "REPAY",
                    "BUY_INCOME",
                    "BUY_EXPENSE",
                    "SELL_INCOME",
                    "SELL_EXPENSE",
                    "TRADING_COMMISSION",
                    "BUY_LIQUIDATION",
                    "SELL_LIQUIDATION",
                    "REPAY_LIQUIDATION",
                    "OTHER_LIQUIDATION",
                    "LIQUIDATION_FEE",
                    "SMALL_BALANCE_CONVERT",
                    "COMMISSION_RETURN",
                    "SMALL_CONVERT",
                ],
            ),
            "start_time": _START,
            "end_time": _END,
            "from_id": _int("Return entries starting from this ledger id."),
            "limit": _limit(1000, 500),
        },
    ),
    _wallet_read(
        "binance.list_cross_margin_fee_data",
        "Cross margin borrow limits and daily interest by VIP level",
        {
            "vip_level": _int("VIP level to look up; defaults to your own level."),
            "coin": _MARGIN_ASSET,
        },
    ),
    _wallet_read(
        "binance.get_isolated_margin_account_limit",
        "How many isolated margin accounts you have enabled and may enable",
    ),
    _wallet_read(
        "binance.get_isolated_margin_account",
        "Isolated margin balances and risk for each enabled pair",
        {
            "symbols": _str(
                "Up to 5 isolated margin pairs, comma separated, such as BTCUSDT,ETHUSDT."
            )
        },
    ),
    _wallet_read(
        "binance.list_isolated_margin_fee_data",
        "Isolated margin borrow limits and daily interest by VIP level",
        {
            "vip_level": _int("VIP level to look up; defaults to your own level."),
            "symbol": _str("Isolated margin pair such as BTCUSDT."),
        },
    ),
    _wallet_read(
        "binance.get_bnb_burn_status",
        "Whether spot fees and margin interest are paid with BNB",
    ),
    _sapi(
        "binance.set_margin_max_leverage",
        "Set the maximum leverage of your cross margin account",
        "binance_margin",
        {
            "max_leverage": _int(
                "New maximum leverage: 3, 5 or 10 for Classic, 20 for Pro mode.",
                enum=[3, 5, 10, 20],
            )
        },
        ["max_leverage"],
    ),
    _sapi(
        "binance.enable_isolated_margin_account",
        "Turn on an isolated margin account for a pair",
        "binance_margin",
        {
            "symbol": _str(
                "Isolated margin pair such as BTCUSDT, from binance.list_isolated_margin_pairs."
            )
        },
        ["symbol"],
    ),
    _sapi(
        "binance.disable_isolated_margin_account",
        "Turn off an isolated margin account that has no balance or debt",
        "binance_margin",
        {
            "symbol": _str(
                "Isolated margin pair such as BTCUSDT, from binance.get_isolated_margin_account."
            )
        },
        ["symbol"],
    ),
    _wallet_read(
        "binance.list_margin_next_hourly_rates",
        "Next hourly borrow interest rate for margin assets",
        {
            "assets": _str("Up to 20 assets, comma separated, such as BTC,ETH."),
            "is_isolated": _ISOLATED,
        },
        ["assets", "is_isolated"],
    ),
    _wallet_read(
        "binance.list_margin_interest_history",
        "Interest charged on your margin loans",
        {
            "asset": _ASSET,
            "isolated_symbol": _ISO_SYMBOL,
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "size": _SIZE,
        },
    ),
    _sapi(
        "binance.margin_borrow_repay",
        "Borrow an asset on margin or repay a margin loan",
        "binance_margin",
        {
            "asset": _MARGIN_ASSET,
            "is_isolated": _ISOLATED,
            "amount": _num("Amount of the asset to borrow or repay."),
            "type": _enum("BORROW or REPAY.", ["BORROW", "REPAY"]),
            "symbol": _str("Isolated margin pair; required when is_isolated is TRUE."),
        },
        ["asset", "is_isolated", "amount", "type"],
    ),
    _wallet_read(
        "binance.list_margin_borrow_repay",
        "History of margin borrows or repayments",
        {
            "type": _enum("BORROW or REPAY.", ["BORROW", "REPAY"]),
            "asset": _ASSET,
            "isolated_symbol": _ISO_SYMBOL,
            "tx_id": _int("Transaction id from binance.margin_borrow_repay."),
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "size": _SIZE,
        },
        ["type"],
    ),
    _wallet_read(
        "binance.list_margin_interest_rate_history",
        "Past daily margin interest rates of an asset",
        {
            "asset": _MARGIN_ASSET,
            "vip_level": _int("VIP level to look up; defaults to your own level."),
            "start_time": _START,
            "end_time": _END,
        },
        ["asset"],
    ),
    _wallet_read(
        "binance.get_margin_max_borrowable",
        "How much of an asset you can still borrow on margin",
        {"asset": _MARGIN_ASSET, "isolated_symbol": _ISO_SYMBOL},
        ["asset"],
    ),
    _wallet_read(
        "binance.get_cross_margin_collateral_ratio",
        "Public: collateral ratio of each asset in cross margin",
    ),
    _wallet_read(
        "binance.list_cross_margin_pairs",
        "Public: pairs you can trade on cross margin",
        {"symbol": _SYMBOL},
    ),
    _wallet_read(
        "binance.list_isolated_margin_pairs",
        "Pairs you can trade on isolated margin",
        {"symbol": _SYMBOL},
    ),
    _wallet_read(
        "binance.list_margin_assets",
        "Public: assets you can borrow on margin",
        {"asset": _ASSET},
    ),
    _wallet_read(
        "binance.get_margin_delist_schedule",
        "Public: upcoming delistings of margin assets and pairs",
    ),
    _wallet_read(
        "binance.list_margin_limit_price_pairs",
        "Public: margin pairs with a price limit on new orders",
    ),
    _wallet_read(
        "binance.get_margin_list_schedule", "Public: upcoming margin listings"
    ),
    _wallet_read(
        "binance.list_margin_liquidation_ratios",
        "Public: risk based liquidation ratio of each margin asset",
    ),
    _wallet_read(
        "binance.list_margin_restricted_assets",
        "Public: margin assets that are restricted from opening or closing",
    ),
    _wallet_read(
        "binance.list_isolated_margin_tiers",
        "Leverage tiers and borrow limits of an isolated margin pair",
        {
            "symbol": _str("Isolated margin pair such as BTCUSDT."),
            "tier": _int("Tier to return; all tiers when omitted."),
        },
        ["symbol"],
    ),
    _wallet_read(
        "binance.list_margin_leverage_brackets",
        "Public: liability leverage brackets for Cross Margin Pro mode",
    ),
    _wallet_read(
        "binance.get_margin_available_inventory",
        "Amount of each asset Binance can still lend on margin",
        {
            "type": _enum(
                "MARGIN for cross margin or ISOLATED for isolated margin.",
                ["MARGIN", "ISOLATED"],
            )
        },
        ["type"],
    ),
    _wallet_read(
        "binance.get_margin_price_index",
        "Public: margin price index of a pair",
        {"symbol": _MARGIN_SYMBOL},
        ["symbol"],
    ),
    _wallet_read(
        "binance.list_margin_force_liquidations",
        "Orders Binance placed to force liquidate your margin positions",
        {
            "start_time": _START,
            "end_time": _END,
            "isolated_symbol": _ISO_SYMBOL,
            "current": _CURRENT,
            "size": _SIZE,
        },
    ),
    _wallet_read(
        "binance.list_margin_small_liability_assets",
        "Small margin debts that can be repaid with BNB",
    ),
    _wallet_read(
        "binance.list_margin_small_liability_exchanges",
        "History of small margin debts repaid with BNB",
        {"current": _CURRENT, "size": _SIZE, "start_time": _START, "end_time": _END},
        ["current", "size"],
    ),
    _wallet_read(
        "binance.get_margin_order_rate_limit",
        "How many margin orders you placed in the current rate limit windows",
        {
            "is_isolated": _ISOLATED,
            "symbol": _str("Isolated margin pair; required when is_isolated is TRUE."),
        },
    ),
    _wallet_read(
        "binance.get_margin_liquidation_loan",
        "Outstanding loan left after a margin liquidation",
    ),
    _wallet_read(
        "binance.list_margin_liquidation_loan_repayments",
        "Repayments of loans left after margin liquidations",
        {"start_time": _START, "end_time": _END, "current": _CURRENT, "size": _SIZE},
    ),
    _wallet_read(
        "binance.list_margin_order_lists",
        "Your margin OCO order lists",
        {
            "is_isolated": _ISOLATED,
            "symbol": _str("Isolated margin pair; required when is_isolated is TRUE."),
            "from_id": _int("Return order lists starting from this order list id."),
            "start_time": _START,
            "end_time": _END,
            "limit": _limit(500, 500),
        },
    ),
    _wallet_read(
        "binance.list_margin_orders",
        "All margin orders for a pair",
        {
            "symbol": _MARGIN_SYMBOL,
            "is_isolated": _ISOLATED,
            "order_id": _int("Return orders with an id at or after this one."),
            "start_time": _START,
            "end_time": _END,
            "limit": _limit(500, 500),
        },
        ["symbol"],
    ),
    _wallet_read(
        "binance.get_margin_order_list",
        "A single margin OCO order list",
        {
            "is_isolated": _ISOLATED,
            "symbol": _str("Isolated margin pair; required when is_isolated is TRUE."),
            "order_list_id": _MARGIN_LIST_ID,
            "orig_client_order_id": _str(
                "List client order id you set when placing the order list."
            ),
        },
    ),
    _wallet_read(
        "binance.list_margin_open_order_lists",
        "Open margin OCO order lists",
        {
            "is_isolated": _ISOLATED,
            "symbol": _str("Isolated margin pair; required when is_isolated is TRUE."),
        },
    ),
    _wallet_read(
        "binance.list_margin_open_orders",
        "Open margin orders",
        {"symbol": _MARGIN_SYMBOL, "is_isolated": _ISOLATED},
    ),
    _wallet_read(
        "binance.list_margin_open_oto_order_lists",
        "Open margin OTO and OTOCO order lists",
        {"symbol": _MARGIN_SYMBOL},
    ),
    _wallet_read(
        "binance.get_margin_order",
        "A single margin order",
        {
            "symbol": _MARGIN_SYMBOL,
            "is_isolated": _ISOLATED,
            "order_id": _MARGIN_ORDER_ID,
            "orig_client_order_id": _ORIG_CLIENT_ORDER_ID,
        },
        ["symbol"],
    ),
    _wallet_read(
        "binance.list_margin_trades",
        "Your margin trades for a pair",
        {
            "symbol": _MARGIN_SYMBOL,
            "is_isolated": _ISOLATED,
            "order_id": _MARGIN_ORDER_ID,
            "start_time": _START,
            "end_time": _END,
            "from_id": _int("Return trades starting from this trade id."),
            "limit": _limit(1000, 500),
        },
        ["symbol"],
    ),
    _wallet_read(
        "binance.list_margin_prevented_matches",
        "Margin orders expired by self trade prevention",
        {
            "symbol": _MARGIN_SYMBOL,
            "prevented_match_id": _int("Prevented match id to look up."),
            "order_id": _MARGIN_ORDER_ID,
            "from_prevented_match_id": _int(
                "Return matches starting from this prevented match id."
            ),
            "is_isolated": _ISOLATED,
        },
        ["symbol"],
    ),
    _wallet_read(
        "binance.list_margin_transfers",
        "Transfers into and out of your margin accounts",
        {
            "asset": _ASSET,
            "type": _enum(
                "ROLL_IN for transfers in, ROLL_OUT for transfers out.",
                ["ROLL_IN", "ROLL_OUT"],
            ),
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "size": _SIZE,
            "isolated_symbol": _ISO_SYMBOL,
        },
    ),
    _wallet_read(
        "binance.get_margin_max_transferable",
        "How much of an asset you can move out of margin",
        {"asset": _MARGIN_ASSET, "isolated_symbol": _ISO_SYMBOL},
        ["asset"],
    ),
    _sapi(
        "binance.create_margin_order",
        "Place a cross or isolated margin order",
        "binance_margin",
        {
            "symbol": _MARGIN_SYMBOL,
            "side": _SIDE,
            "type": _MARGIN_ORDER_TYPES,
            "is_isolated": _ISOLATED,
            "quantity": _num("Order quantity in the base asset."),
            "quote_order_qty": _num(
                "For MARKET orders, amount to spend or receive in the quote asset."
            ),
            "price": _num("Limit price in the quote asset."),
            "stop_price": _num("Trigger price for stop loss and take profit orders."),
            "new_client_order_id": _NEW_CLIENT_ORDER_ID,
            "iceberg_qty": _ICEBERG,
            "new_order_resp_type": _RESP_TYPE,
            "side_effect_type": _SIDE_EFFECT,
            "time_in_force": _TIF,
            "self_trade_prevention_mode": _MARGIN_STP,
            "trailing_delta": _int(
                "Trailing delta in basis points for a trailing stop."
            ),
            "auto_repay_at_cancel": _AUTO_REPAY_AT_CANCEL,
        },
        ["symbol", "side", "type", "new_client_order_id"],
    ),
    _sapi(
        "binance.cancel_margin_order",
        "Cancel an open margin order",
        "binance_margin",
        {
            "symbol": _MARGIN_SYMBOL,
            "is_isolated": _ISOLATED,
            "order_id": _MARGIN_OPEN_ORDER_ID,
            "orig_client_order_id": _ORIG_CLIENT_ORDER_ID,
            "new_client_order_id": _client_id(
                "Your own id for the cancel itself. Max 36 chars."
            ),
        },
        ["symbol"],
    ),
    _sapi(
        "binance.cancel_margin_open_orders",
        "Cancel all open margin orders on a pair",
        "binance_margin",
        {"symbol": _MARGIN_SYMBOL, "is_isolated": _ISOLATED},
        ["symbol"],
    ),
    _sapi(
        "binance.create_margin_oco_order_list",
        "Place a margin OCO pair of a limit order and a stop loss order",
        "binance_margin",
        {
            "symbol": _MARGIN_SYMBOL,
            "side": _SIDE,
            "quantity": _num("Quantity of both orders in the base asset."),
            "price": _num("Limit order price."),
            "stop_price": _num("Trigger price of the stop loss order."),
            "is_isolated": _ISOLATED,
            "list_client_order_id": _LIST_TOKEN,
            "limit_client_order_id": _LEG_CLIENT_ID,
            "limit_iceberg_qty": _ICEBERG,
            "stop_client_order_id": _LEG_CLIENT_ID,
            "stop_limit_price": _num(
                "Limit price once the stop triggers; needs stop_limit_time_in_force."
            ),
            "stop_iceberg_qty": _ICEBERG,
            "stop_limit_time_in_force": _enum(
                "Time in force of the stop limit order: GTC, FOK or IOC.",
                ["GTC", "FOK", "IOC"],
            ),
            "new_order_resp_type": _RESP_TYPE,
            "side_effect_type": _SIDE_EFFECT,
            "self_trade_prevention_mode": _MARGIN_STP,
            "auto_repay_at_cancel": _AUTO_REPAY_AT_CANCEL,
        },
        ["symbol", "side", "quantity", "price", "stop_price", "list_client_order_id"],
    ),
    _sapi(
        "binance.cancel_margin_order_list",
        "Cancel an open margin OCO order list",
        "binance_margin",
        {
            "symbol": _MARGIN_SYMBOL,
            "is_isolated": _ISOLATED,
            "order_list_id": _MARGIN_OPEN_LIST_ID,
            "list_client_order_id": _str(
                "List client order id you set when placing the order list."
            ),
            "new_client_order_id": _client_id(
                "Your own id for the cancel itself. Max 36 chars."
            ),
        },
        ["symbol"],
    ),
    _sapi(
        "binance.create_margin_oto_order_list",
        "Place a margin working order that triggers a pending order when filled",
        "binance_margin",
        {
            "symbol": _MARGIN_SYMBOL,
            "working_type": _OTO_WORKING_TYPE,
            "working_side": _SIDE,
            "working_price": _num("Working order price."),
            "working_quantity": _num("Working order quantity."),
            "working_iceberg_qty": _ICEBERG,
            "pending_type": _MARGIN_ORDER_TYPES,
            "pending_side": _SIDE,
            "pending_quantity": _num("Pending order quantity."),
            "is_isolated": _ISOLATED,
            "list_client_order_id": _LIST_TOKEN,
            "new_order_resp_type": _RESP_TYPE,
            "side_effect_type": _SIDE_EFFECT_LIST,
            "self_trade_prevention_mode": _MARGIN_STP,
            "auto_repay_at_cancel": _AUTO_REPAY_AT_CANCEL,
            "working_client_order_id": _LEG_CLIENT_ID,
            "working_time_in_force": _TIF,
            "pending_client_order_id": _LEG_CLIENT_ID,
            "pending_price": _num("Pending order price."),
            "pending_stop_price": _num("Pending order trigger price."),
            "pending_trailing_delta": _TRAILING,
            "pending_iceberg_qty": _ICEBERG,
            "pending_time_in_force": _TIF,
        },
        [
            "symbol",
            "working_type",
            "working_side",
            "working_price",
            "working_quantity",
            "pending_type",
            "pending_side",
            "pending_quantity",
            "list_client_order_id",
        ],
    ),
    _sapi(
        "binance.create_margin_otoco_order_list",
        "Place a margin working order that triggers a pending OCO pair when filled",
        "binance_margin",
        {
            "symbol": _MARGIN_SYMBOL,
            "working_type": _OTO_WORKING_TYPE,
            "working_side": _SIDE,
            "working_price": _num("Working order price."),
            "working_quantity": _num("Working order quantity."),
            "pending_side": _SIDE,
            "pending_quantity": _num("Quantity of both pending orders."),
            "pending_above_type": _enum("Pending above order type.", _OTOCO_LEG_TYPE),
            "is_isolated": _ISOLATED,
            "side_effect_type": _SIDE_EFFECT_LIST,
            "auto_repay_at_cancel": _AUTO_REPAY_AT_CANCEL,
            "list_client_order_id": _LIST_TOKEN,
            "new_order_resp_type": _RESP_TYPE,
            "self_trade_prevention_mode": _MARGIN_STP,
            "working_client_order_id": _LEG_CLIENT_ID,
            "working_iceberg_qty": _ICEBERG,
            "working_time_in_force": _TIF,
            "pending_above_client_order_id": _LEG_CLIENT_ID,
            "pending_above_price": _num("Pending above order price."),
            "pending_above_stop_price": _num("Pending above order trigger price."),
            "pending_above_trailing_delta": _TRAILING,
            "pending_above_iceberg_qty": _ICEBERG,
            "pending_above_time_in_force": _TIF,
            "pending_below_type": _enum("Pending below order type.", _OTOCO_LEG_TYPE),
            "pending_below_client_order_id": _LEG_CLIENT_ID,
            "pending_below_price": _num("Pending below order price."),
            "pending_below_stop_price": _num("Pending below order trigger price."),
            "pending_below_trailing_delta": _TRAILING,
            "pending_below_iceberg_qty": _ICEBERG,
            "pending_below_time_in_force": _TIF,
        },
        [
            "symbol",
            "working_type",
            "working_side",
            "working_price",
            "working_quantity",
            "pending_side",
            "pending_quantity",
            "pending_above_type",
            "list_client_order_id",
        ],
    ),
    _sapi(
        "binance.liquidate_margin_account",
        "Close all positions of a margin account to repay its debt",
        "binance_margin",
        {
            "type": _enum(
                "MARGIN for cross margin or ISOLATED for an isolated pair.",
                ["MARGIN", "ISOLATED"],
            ),
            "symbol": _str("Isolated margin pair; required when type is ISOLATED."),
        },
        ["type"],
    ),
    _sapi(
        "binance.repay_margin_liquidation_loan",
        "Repay a loan left after a margin liquidation",
        "binance_margin",
        {"asset": _ASSET, "amount": _num("Amount to repay.")},
        ["asset", "amount"],
    ),
    _sapi(
        "binance.exchange_margin_small_liability",
        "Repay small margin debts with BNB",
        "binance_margin",
        {
            "asset_names": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Assets to repay, from binance.list_margin_small_liability_assets.",
            }
        },
        ["asset_names"],
    ),
    _wallet_read(
        "binance.get_margin_special_key",
        "Details of your margin special key",
        {
            "api_key": _SPECIAL_KEY,
            "symbol": _str(
                "Isolated margin pair the key is bound to; omit for cross margin."
            ),
        },
        ["api_key"],
    ),
    _wallet_read(
        "binance.list_margin_special_keys",
        "Margin special keys for low latency trading",
        {
            "symbol": _str(
                "Isolated margin pair the keys are bound to; omit for cross margin."
            )
        },
    ),
    _sapi(
        "binance.create_margin_special_key",
        "Create an Ed25519 or RSA margin special key for low latency trading",
        "binance_api_keys",
        {
            "api_name": _str("Name for the new key."),
            "symbol": _str(
                "Isolated margin pair to bind the key to; omit for cross margin."
            ),
            "ip": _str("Up to 30 allowed IP addresses, comma separated."),
            "public_key": _str(
                "Ed25519 or RSA public key you generated; the private key stays with you."
            ),
            "permission_mode": _enum(
                "TRADE or READ; only for Ed25519 keys.", ["TRADE", "READ"]
            ),
        },
        ["api_name", "public_key"],
    ),
    _sapi(
        "binance.delete_margin_special_key",
        "Delete a margin special key",
        "binance_api_keys",
        {
            "api_key": _str(
                "Special key to delete, from binance.list_margin_special_keys; wins over api_name.",
                **{"x-enum-from": "binance.list_margin_special_keys"},
            ),
            "api_name": _str(
                "Name of the keys to delete, from binance.list_margin_special_keys."
            ),
            "symbol": _str(
                "Isolated margin pair the key is bound to; omit for cross margin."
            ),
        },
    ),
    _sapi(
        "binance.update_margin_special_key_ip",
        "Replace the allowed IP addresses of a margin special key",
        "binance_api_keys",
        {
            "api_key": _SPECIAL_KEY,
            "ip": _str("Up to 30 allowed IP addresses, comma separated."),
            "symbol": _str(
                "Isolated margin pair the key is bound to; omit for cross margin."
            ),
        },
        ["api_key", "ip"],
    ),
    _sapi(
        "binance.exit_margin_special_key_mode",
        "Turn off margin special key mode for your account",
        "binance_api_keys",
    ),
]

# ---- Sub accounts ----------------------------------------------------------

_SUB_EMAIL = _str(
    "Sub account email from binance.list_sub_accounts.",
    **{"x-enum-from": "binance.list_sub_accounts"},
)
_MANAGED_EMAIL = _str(
    "Managed sub account email from binance.list_managed_sub_accounts.",
    **{"x-enum-from": "binance.list_managed_sub_accounts"},
)
_SUB_API_KEY = _str(
    "Sub account API key from binance.list_sub_account_api_keys.",
    **{"x-enum-from": "binance.list_sub_account_api_keys"},
)
_FUTURES_TYPE = _int("1 for USD-M futures, 2 for COIN-M futures.", enum=[1, 2])
_PAGE_NUM = _int("Page number to fetch, starting at 1.", minimum=1)
_SUB_AMOUNT = _num("Amount of the asset to move.")
_API_PERMISSIONS = {
    "can_trade": _bool("Allow spot and margin trading."),
    "can_margin_loan_repay": _bool("Allow margin borrow and repay."),
    "can_futures_trade": _bool("Allow futures trading."),
    "can_universal_transfer": _bool("Allow universal transfers."),
    "can_vanilla_options": _bool("Allow options trading."),
    "can_fix_api_trading": _bool("Allow FIX API trading; Ed25519 keys only."),
    "can_fix_api_reading": _bool("Allow FIX API reading; Ed25519 keys only."),
}
_TRANSFER_LOG = {
    "start_time": _START,
    "end_time": _END,
    "page": _PAGE_NUM,
    "limit": _limit(500, 500),
    "transfers": _enum("Transfer direction: FROM or TO.", ["FROM", "TO"]),
    "transfer_function_account_type": _enum(
        "Wallet the transfer touched, such as SPOT or USDT_FUTURE.",
        ["SPOT", "MARGIN", "ISOLATED_MARGIN", "USDT_FUTURE", "COIN_FUTURE"],
    ),
}
_UNIVERSAL_ACCOUNTS = [
    "SPOT",
    "USDT_FUTURE",
    "COIN_FUTURE",
    "MARGIN",
    "ISOLATED_MARGIN",
]

CAPABILITIES += [
    _wallet_read(
        "binance.list_sub_accounts",
        "Sub accounts of this master account",
        {
            "email": _str("Sub account email to look up."),
            "is_freeze": _enum(
                "true for frozen sub accounts, false for active ones.",
                ["true", "false"],
            ),
            "page": _PAGE_NUM,
            "limit": _limit(200, 1),
        },
    ),
    _wallet_read(
        "binance.get_sub_account_status",
        "Whether sub accounts have margin and futures turned on",
        {"email": _SUB_EMAIL},
    ),
    _wallet_read(
        "binance.get_sub_account_transaction_stats",
        "Trading volume statistics of a sub account",
        {"email": _SUB_EMAIL},
    ),
    _wallet_read(
        "binance.get_sub_account_futures_positions",
        "Open futures positions of a sub account",
        {"email": _SUB_EMAIL, "futures_type": _FUTURES_TYPE},
        ["email", "futures_type"],
    ),
    _sapi(
        "binance.create_virtual_sub_account",
        "Create a sub account with a virtual email",
        "binance_sub_account",
        {
            "sub_account_string": _str(
                "Short string Binance turns into the virtual email of the sub account."
            )
        },
        ["sub_account_string"],
    ),
    _sapi(
        "binance.enable_sub_account_futures",
        "Turn on futures for a sub account",
        "binance_sub_account",
        {"email": _SUB_EMAIL},
        ["email"],
    ),
    _sapi(
        "binance.enable_sub_account_options",
        "Turn on options for a sub account",
        "binance_sub_account",
        {"email": _SUB_EMAIL},
        ["email"],
    ),
    _wallet_read(
        "binance.list_sub_account_api_keys",
        "API keys of a sub account and their permissions",
        {
            "email": _SUB_EMAIL,
            "sub_account_api_key": _str("Only return this API key."),
            "page": _PAGE_NUM,
            "size": _SIZE,
        },
        ["email"],
    ),
    _wallet_read(
        "binance.get_sub_account_api_ip_restriction",
        "IP restriction of a sub account API key",
        {"email": _SUB_EMAIL, "sub_account_api_key": _SUB_API_KEY},
        ["email", "sub_account_api_key"],
    ),
    _sapi(
        "binance.create_sub_account_api_key",
        "Create an Ed25519 or RSA API key for a sub account",
        "binance_api_keys",
        {
            "email": _SUB_EMAIL,
            "api_name": _str("Name for the new key."),
            "status": _int(
                "IP restriction: 1 none, 2 trusted IPs only, 3 third party IPs.",
                enum=[1, 2, 3],
            ),
            "can_trade": _API_PERMISSIONS["can_trade"],
            "can_margin_loan_repay": _API_PERMISSIONS["can_margin_loan_repay"],
            "can_futures_trade": _API_PERMISSIONS["can_futures_trade"],
            "can_universal_transfer": _API_PERMISSIONS["can_universal_transfer"],
            "can_vanilla_options": _API_PERMISSIONS["can_vanilla_options"],
            "can_fix_api_trading": _API_PERMISSIONS["can_fix_api_trading"],
            "can_fix_api_reading": _API_PERMISSIONS["can_fix_api_reading"],
            "ip_address": _str(
                "Trusted IP addresses, comma separated; required when status is 2."
            ),
            "third_party_name": _str("Third party name; required when status is 3."),
            "public_key": _str(
                "Ed25519 or RSA public key you generated; the private key stays with you."
            ),
        },
        ["email", "api_name", "status", "public_key"],
    ),
    _sapi(
        "binance.update_sub_account_api_permissions",
        "Change the permissions of a sub account API key",
        "binance_api_keys",
        {
            "email": _SUB_EMAIL,
            "sub_account_api_key": _SUB_API_KEY,
            "can_trade": _API_PERMISSIONS["can_trade"],
            "can_margin_loan_repay": _API_PERMISSIONS["can_margin_loan_repay"],
            "can_futures_trade": _API_PERMISSIONS["can_futures_trade"],
            "can_universal_transfer": _API_PERMISSIONS["can_universal_transfer"],
            "can_vanilla_options": _API_PERMISSIONS["can_vanilla_options"],
            "can_fix_api_trading": _API_PERMISSIONS["can_fix_api_trading"],
            "can_fix_api_reading": _API_PERMISSIONS["can_fix_api_reading"],
        },
        ["email", "sub_account_api_key"],
    ),
    _sapi(
        "binance.add_sub_account_api_ip_restriction",
        "Set the IP restriction of a sub account API key",
        "binance_api_keys",
        {
            "email": _SUB_EMAIL,
            "sub_account_api_key": _SUB_API_KEY,
            "status": _int("1 for unrestricted, 2 for trusted IPs only.", enum=[1, 2]),
            "ip_address": _str(
                "Trusted IP addresses, comma separated; required when status is 2."
            ),
        },
        ["email", "sub_account_api_key", "status"],
    ),
    _sapi(
        "binance.delete_sub_account_api_ips",
        "Remove trusted IP addresses from a sub account API key",
        "binance_api_keys",
        {
            "email": _SUB_EMAIL,
            "sub_account_api_key": _SUB_API_KEY,
            "ip_address": _str("IP addresses to remove, comma separated."),
        },
        ["email", "sub_account_api_key", "ip_address"],
    ),
    _sapi(
        "binance.delete_sub_account_api_key",
        "Delete a sub account API key",
        "binance_api_keys",
        {"email": _SUB_EMAIL, "sub_account_api_key": _SUB_API_KEY},
        ["email", "sub_account_api_key"],
    ),
    _wallet_read(
        "binance.get_sub_account_assets",
        "Spot balances of a sub account",
        {"email": _SUB_EMAIL},
        ["email"],
    ),
    _wallet_read(
        "binance.get_sub_account_spot_summary",
        "BTC value of the spot balances of your sub accounts",
        {"email": _SUB_EMAIL, "page": _PAGE_NUM, "size": _SIZE},
    ),
    _wallet_read(
        "binance.get_sub_account_futures_account",
        "Futures balances and positions of a sub account",
        {"email": _SUB_EMAIL, "futures_type": _FUTURES_TYPE},
        ["email", "futures_type"],
    ),
    _wallet_read(
        "binance.get_sub_account_futures_summary",
        "Futures balance summary across your sub accounts",
        {"futures_type": _FUTURES_TYPE, "page": _PAGE_NUM, "limit": _limit(20, 10)},
        ["futures_type"],
    ),
    _wallet_read(
        "binance.get_sub_account_margin_account",
        "Margin balances and debt of a sub account",
        {"email": _SUB_EMAIL},
        ["email"],
    ),
    _wallet_read(
        "binance.get_sub_account_margin_summary",
        "Margin balance summary across your sub accounts",
    ),
    _wallet_read(
        "binance.get_sub_account_deposit_address",
        "Deposit address of a sub account",
        {
            "email": _SUB_EMAIL,
            "coin": _COIN,
            "network": _NETWORK,
            "amount": _num("Amount, for networks that need one in the address."),
        },
        ["email", "coin"],
    ),
    _wallet_read(
        "binance.list_sub_account_deposits",
        "Deposit history of a sub account",
        {
            "email": _SUB_EMAIL,
            "include_source": _bool("Also return the source address of each deposit."),
            "coin": _COIN,
            "status": _int(
                "Deposit status: 0 pending, 1 success, 6 credited but locked, 7 wrong deposit."
            ),
            "start_time": _START,
            "end_time": _END,
            "limit": _limit(1000, 1000),
            "offset": _int("Rows to skip.", minimum=0),
            "tx_id": _str("On chain transaction id."),
        },
        ["email"],
    ),
    _wallet_read(
        "binance.list_sub_account_position_moves",
        "History of futures positions moved between your accounts",
        {
            "symbol": _SYMBOL,
            "page": _PAGE_NUM,
            "rows": _limit(100, 10),
            "product_type": _enum(
                "UM for USD-M futures or OPTION for options.", ["UM", "OPTION"]
            ),
            "start_time": _START,
            "end_time": _END,
        },
        ["symbol", "page", "rows"],
    ),
    _wallet_read(
        "binance.list_sub_account_futures_transfers",
        "Futures transfers between your sub accounts",
        {
            "email": _SUB_EMAIL,
            "futures_type": _FUTURES_TYPE,
            "start_time": _START,
            "end_time": _END,
            "page": _PAGE_NUM,
            "limit": _limit(500, 50),
        },
        ["email", "futures_type"],
    ),
    _wallet_read(
        "binance.list_sub_account_spot_transfers",
        "Spot transfers between your sub accounts",
        {
            "from_email": _str("Sender sub account email."),
            "to_email": _str("Recipient sub account email."),
            "start_time": _START,
            "end_time": _END,
            "page": _PAGE_NUM,
            "limit": _limit(500, 500),
        },
    ),
    _wallet_read(
        "binance.list_sub_account_universal_transfers",
        "Universal transfers made from the master account",
        {
            "from_email": _str("Sender sub account email."),
            "to_email": _str("Recipient sub account email."),
            "client_tran_id": _str(
                "Client transfer id from binance.sub_account_universal_transfer."
            ),
            "start_time": _START,
            "end_time": _END,
            "page": _PAGE_NUM,
            "limit": _limit(500, 500),
        },
    ),
    _wallet_read(
        "binance.list_sub_account_transfer_history",
        "Transfers into and out of this sub account, called with a sub account key",
        {
            "asset": _ASSET,
            "type": _int("1 for transfers in, 2 for transfers out.", enum=[1, 2]),
            "start_time": _START,
            "end_time": _END,
            "limit": _limit(500, 500),
            "return_fail_history": _bool("Also return failed transfers."),
        },
    ),
    _sapi(
        "binance.transfer_sub_account_futures",
        "Move an asset between a sub account's spot and futures wallets",
        "binance_sub_account_transfer",
        {
            "email": _SUB_EMAIL,
            "asset": _ASSET,
            "amount": _SUB_AMOUNT,
            "type": _int(
                "1 spot to USD-M, 2 USD-M to spot, 3 spot to COIN-M, 4 COIN-M to spot.",
                enum=[1, 2, 3, 4],
            ),
        },
        ["email", "asset", "amount", "type"],
    ),
    _sapi(
        "binance.transfer_sub_account_margin",
        "Move an asset between a sub account's spot and margin wallets",
        "binance_sub_account_transfer",
        {
            "email": _SUB_EMAIL,
            "asset": _ASSET,
            "amount": _SUB_AMOUNT,
            "type": _int("1 spot to margin, 2 margin to spot.", enum=[1, 2]),
        },
        ["email", "asset", "amount", "type"],
    ),
    _sapi(
        "binance.transfer_sub_account_futures_internal",
        "Move a futures asset between two of your accounts",
        "binance_sub_account_transfer",
        {
            "from_email": _str("Sender email, master or sub account."),
            "to_email": _str("Recipient email, master or sub account."),
            "futures_type": _FUTURES_TYPE,
            "asset": _ASSET,
            "amount": _SUB_AMOUNT,
        },
        ["from_email", "to_email", "futures_type", "asset", "amount"],
    ),
    _sapi(
        "binance.move_sub_account_position",
        "Move futures positions between two of your accounts",
        "binance_sub_account_transfer",
        {
            "from_user_email": _str("Email of the account the positions move out of."),
            "to_user_email": _str("Email of the account the positions move into."),
            "product_type": _enum(
                "UM for USD-M futures or OPTION for options.", ["UM", "OPTION"]
            ),
            "order_args": {
                "type": "array",
                "minItems": 1,
                "maxItems": 10,
                "description": "Positions to move, up to 10.",
                "items": {
                    "type": "object",
                    "properties": {
                        "symbol": _SYMBOL,
                        "quantity": _num("Position size to move."),
                        "position_side": _enum(
                            "BOTH, LONG or SHORT.", ["BOTH", "LONG", "SHORT"]
                        ),
                    },
                    "required": ["symbol", "quantity", "position_side"],
                },
            },
        },
        ["from_user_email", "to_user_email", "product_type", "order_args"],
    ),
    _sapi(
        "binance.transfer_sub_to_master",
        "Move spot funds from this sub account to its master, using a sub account key",
        "binance_sub_account_transfer",
        {"asset": _ASSET, "amount": _SUB_AMOUNT},
        ["asset", "amount"],
    ),
    _sapi(
        "binance.transfer_sub_to_sub",
        "Move spot funds from this sub account to a sibling, using a sub account key",
        "binance_sub_account_transfer",
        {
            "to_email": _str("Recipient sub account email under the same master."),
            "asset": _ASSET,
            "amount": _SUB_AMOUNT,
        },
        ["to_email", "asset", "amount"],
    ),
    _sapi(
        "binance.sub_account_universal_transfer",
        "Move an asset between any wallets of the master and its sub accounts",
        "binance_sub_account_transfer",
        {
            "from_email": _str(
                "Sender sub account email; omit for the master account."
            ),
            "to_email": _str(
                "Recipient sub account email; omit for the master account."
            ),
            "from_account_type": _enum(
                "Wallet to move from, such as SPOT.", _UNIVERSAL_ACCOUNTS
            ),
            "to_account_type": _enum(
                "Wallet to move to, such as USDT_FUTURE.", _UNIVERSAL_ACCOUNTS
            ),
            "client_tran_id": _client_id(
                "Dedup token for this transfer; UUID4 generated when omitted."
            ),
            "symbol": _str("Isolated margin pair; only for ISOLATED_MARGIN wallets."),
            "asset": _ASSET,
            "amount": _SUB_AMOUNT,
        },
        ["from_account_type", "to_account_type", "asset", "amount", "client_tran_id"],
    ),
    _wallet_read(
        "binance.list_managed_sub_accounts",
        "Managed sub accounts linked to this investor account",
        {
            "email": _str("Managed sub account email to look up."),
            "page": _PAGE_NUM,
            "limit": _limit(20, 20),
        },
    ),
    _wallet_read(
        "binance.get_managed_sub_account_assets",
        "Spot balances of a managed sub account",
        {"email": _MANAGED_EMAIL},
        ["email"],
    ),
    _wallet_read(
        "binance.get_managed_sub_account_futures_assets",
        "Futures balances of a managed sub account",
        {
            "email": _MANAGED_EMAIL,
            "account_type": _enum(
                "USDT_FUTURE or COIN_FUTURE; USDT_FUTURE when omitted.",
                ["USDT_FUTURE", "COIN_FUTURE"],
            ),
        },
        ["email"],
    ),
    _wallet_read(
        "binance.get_managed_sub_account_margin_assets",
        "Margin balances of a managed sub account",
        {
            "email": _MANAGED_EMAIL,
            "account_type": _enum(
                "MARGIN or ISOLATED_MARGIN; MARGIN when omitted.",
                ["MARGIN", "ISOLATED_MARGIN"],
            ),
        },
        ["email"],
    ),
    _wallet_read(
        "binance.get_managed_sub_account_snapshot",
        "Daily balance snapshots of a managed sub account",
        {
            "email": _MANAGED_EMAIL,
            "type": _enum("SPOT, MARGIN or FUTURES.", ["SPOT", "MARGIN", "FUTURES"]),
            "start_time": _START,
            "end_time": _END,
            "limit": _limit(30, 7, "Days to return, up to 30."),
        },
        ["email", "type"],
    ),
    _wallet_read(
        "binance.get_managed_sub_account_deposit_address",
        "Deposit address of a managed sub account",
        {
            "email": _MANAGED_EMAIL,
            "coin": _COIN,
            "network": _NETWORK,
            "amount": _num("Amount, for networks that need one in the address."),
        },
        ["email", "coin"],
    ),
    _wallet_read(
        "binance.list_managed_sub_account_investor_transfers",
        "Transfer log of a managed sub account, for its investor",
        {
            "email": _MANAGED_EMAIL,
            "start_time": _TRANSFER_LOG["start_time"],
            "end_time": _TRANSFER_LOG["end_time"],
            "page": _TRANSFER_LOG["page"],
            "limit": _TRANSFER_LOG["limit"],
            "transfers": _TRANSFER_LOG["transfers"],
            "transfer_function_account_type": _TRANSFER_LOG[
                "transfer_function_account_type"
            ],
        },
        ["email", "start_time", "end_time", "page", "limit"],
    ),
    _wallet_read(
        "binance.list_managed_sub_account_team_transfers",
        "Transfer log of a managed sub account, for its trading team",
        {
            "email": _str("Managed sub account email."),
            "start_time": _TRANSFER_LOG["start_time"],
            "end_time": _TRANSFER_LOG["end_time"],
            "page": _TRANSFER_LOG["page"],
            "limit": _TRANSFER_LOG["limit"],
            "transfers": _TRANSFER_LOG["transfers"],
            "transfer_function_account_type": _TRANSFER_LOG[
                "transfer_function_account_type"
            ],
        },
        ["email", "start_time", "end_time", "page", "limit"],
    ),
    _wallet_read(
        "binance.list_managed_sub_account_transfers",
        "Transfer log of this managed sub account, using its own key",
        {
            "start_time": _TRANSFER_LOG["start_time"],
            "end_time": _TRANSFER_LOG["end_time"],
            "page": _TRANSFER_LOG["page"],
            "limit": _TRANSFER_LOG["limit"],
            "transfers": _TRANSFER_LOG["transfers"],
            "transfer_function_account_type": _TRANSFER_LOG[
                "transfer_function_account_type"
            ],
        },
        ["start_time", "end_time", "page", "limit"],
    ),
    _sapi(
        "binance.deposit_managed_sub_account",
        "Move an asset from the investor account into a managed sub account",
        "binance_sub_account_transfer",
        {"to_email": _MANAGED_EMAIL, "asset": _ASSET, "amount": _SUB_AMOUNT},
        ["to_email", "asset", "amount"],
    ),
    _sapi(
        "binance.withdraw_managed_sub_account",
        "Move an asset from a managed sub account back to the investor account",
        "binance_sub_account_transfer",
        {
            "from_email": _MANAGED_EMAIL,
            "asset": _ASSET,
            "amount": _SUB_AMOUNT,
            "transfer_date": _int(
                "Unix ms date to run the withdrawal on; runs now when omitted."
            ),
        },
        ["from_email", "asset", "amount"],
    ),
]

# ---- Algo orders -----------------------------------------------------------

_ALGO_PAGE = _int("Page number to fetch, starting at 1.", minimum=1)
_ALGO_PAGE_SIZE = _int("Rows per page, up to 100.", minimum=1, maximum=100)
_ALGO_TOKEN = _str(
    "Dedup token for the algo order; 32 hex chars generated when omitted.",
    minLength=32,
    maxLength=32,
    pattern="^[A-Za-z0-9]{32}$",
)
_ALGO_LIMIT = _num(
    "Worst price the child orders may trade at; market price when omitted."
)
_POSITION_SIDE = _enum(
    "BOTH in one way mode; LONG or SHORT in hedge mode.", ["BOTH", "LONG", "SHORT"]
)
_REDUCE_ONLY = _bool("Only reduce an existing position; not allowed in hedge mode.")
_FUTURES_SYMBOL = _str("USD-M futures pair such as BTCUSDT.")

CAPABILITIES += [
    _wallet_read("binance.list_spot_algo_open_orders", "Open spot algo orders"),
    _wallet_read(
        "binance.list_spot_algo_orders",
        "Finished spot algo orders",
        {
            "symbol": _SYMBOL,
            "side": _SIDE,
            "start_time": _START,
            "end_time": _END,
            "page": _ALGO_PAGE,
            "page_size": _ALGO_PAGE_SIZE,
        },
    ),
    _wallet_read(
        "binance.list_spot_algo_sub_orders",
        "Child orders a spot algo order has placed",
        {
            "algo_id": _int(
                "Algo order id from binance.list_spot_algo_orders.",
                **{"x-enum-from": "binance.list_spot_algo_orders"},
            ),
            "page": _ALGO_PAGE,
            "page_size": _ALGO_PAGE_SIZE,
        },
        ["algo_id"],
    ),
    _sapi(
        "binance.create_spot_twap_order",
        "Place a spot TWAP order that trades evenly over a duration",
        "binance_algo",
        {
            "symbol": _SYMBOL,
            "side": _SIDE,
            "quantity": _num("Total quantity to trade."),
            "duration": _int(
                "Seconds to spread the order over, 300 to 86400.",
                minimum=300,
                maximum=86400,
            ),
            "client_algo_id": _ALGO_TOKEN,
            "limit_price": _ALGO_LIMIT,
        },
        ["symbol", "side", "quantity", "duration", "client_algo_id"],
    ),
    _sapi(
        "binance.create_spot_vp_order",
        "Place a spot volume participation order that follows market volume",
        "binance_algo",
        {
            "symbol": _SYMBOL,
            "side": _SIDE,
            "quantity": _num("Total quantity to trade."),
            "urgency": _enum(
                "How fast to trade relative to market volume: LOW, MEDIUM or HIGH.",
                ["LOW", "MEDIUM", "HIGH"],
            ),
            "client_algo_id": _ALGO_TOKEN,
            "vp_time_limit": _int(
                "Longest run time in seconds, 300 to 86400.", minimum=300, maximum=86400
            ),
        },
        ["symbol", "side", "quantity", "urgency", "client_algo_id"],
    ),
    _sapi(
        "binance.cancel_spot_algo_order",
        "Cancel an open spot algo order",
        "binance_algo",
        {
            "algo_id": _int(
                "Algo order id from binance.list_spot_algo_open_orders.",
                **{"x-enum-from": "binance.list_spot_algo_open_orders"},
            ),
            "client_algo_id": _str("Client algo id you set when placing the order."),
        },
    ),
    _wallet_read(
        "binance.list_futures_algo_open_orders", "Open USD-M futures algo orders"
    ),
    _wallet_read(
        "binance.list_futures_algo_orders",
        "Finished USD-M futures algo orders",
        {
            "symbol": _FUTURES_SYMBOL,
            "side": _SIDE,
            "start_time": _START,
            "end_time": _END,
            "page": _ALGO_PAGE,
            "page_size": _ALGO_PAGE_SIZE,
        },
    ),
    _wallet_read(
        "binance.list_futures_algo_sub_orders",
        "Child orders a USD-M futures algo order has placed",
        {
            "algo_id": _int(
                "Algo order id from binance.list_futures_algo_orders.",
                **{"x-enum-from": "binance.list_futures_algo_orders"},
            ),
            "page": _ALGO_PAGE,
            "page_size": _ALGO_PAGE_SIZE,
        },
        ["algo_id"],
    ),
    _sapi(
        "binance.create_futures_twap_order",
        "Place a USD-M futures TWAP order that trades evenly over a duration",
        "binance_futures_algo",
        {
            "symbol": _FUTURES_SYMBOL,
            "side": _SIDE,
            "quantity": _num("Total quantity to trade."),
            "duration": _int(
                "Seconds to spread the order over, 300 to 86400.",
                minimum=300,
                maximum=86400,
            ),
            "position_side": _POSITION_SIDE,
            "client_algo_id": _ALGO_TOKEN,
            "reduce_only": _REDUCE_ONLY,
            "limit_price": _ALGO_LIMIT,
        },
        ["symbol", "side", "quantity", "duration", "client_algo_id"],
    ),
    _sapi(
        "binance.create_futures_vp_order",
        "Place a USD-M futures volume participation order that follows market volume",
        "binance_futures_algo",
        {
            "symbol": _FUTURES_SYMBOL,
            "side": _SIDE,
            "quantity": _num("Total quantity to trade."),
            "urgency": _enum(
                "How fast to trade relative to market volume: LOW, MEDIUM or HIGH.",
                ["LOW", "MEDIUM", "HIGH"],
            ),
            "position_side": _POSITION_SIDE,
            "client_algo_id": _ALGO_TOKEN,
            "reduce_only": _REDUCE_ONLY,
            "limit_price": _ALGO_LIMIT,
        },
        ["symbol", "side", "quantity", "urgency", "client_algo_id"],
    ),
    _sapi(
        "binance.cancel_futures_algo_order",
        "Cancel an open USD-M futures algo order",
        "binance_futures_algo",
        {
            "algo_id": _int(
                "Algo order id from binance.list_futures_algo_open_orders.",
                **{"x-enum-from": "binance.list_futures_algo_open_orders"},
            ),
            "client_algo_id": _str("Client algo id you set when placing the order."),
        },
    ),
]

# ---- Staking ---------------------------------------------------------------

_OC_PROJECT_ID = _str(
    "On-chain yields product id from binance.list_onchain_yields_products.",
    **{"x-enum-from": "binance.list_onchain_yields_products"},
)
_OC_POSITION_ID = _str(
    "On-chain yields position id from binance.list_onchain_yields_positions.",
    **{"x-enum-from": "binance.list_onchain_yields_positions"},
)
_CHANNEL_ID = _str("Channel id for a partner integration; usually omitted.")

CAPABILITIES += [
    _wallet_read(
        "binance.get_eth_staking_account",
        "Your ETH staking balance and rewards in WBETH",
    ),
    _wallet_read(
        "binance.get_eth_staking_quota",
        "How much ETH you can still stake and redeem today",
    ),
    _wallet_read(
        "binance.list_eth_stakings",
        "ETH staking history",
        {
            "purchase_id": _int("Purchase id from binance.stake_eth."),
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "size": _SIZE,
        },
    ),
    _wallet_read(
        "binance.list_eth_redemptions",
        "ETH redemption history",
        {
            "redeem_id": _int("Redeem id from binance.redeem_eth."),
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "size": _SIZE,
        },
    ),
    _wallet_read(
        "binance.list_wbeth_rate_history",
        "WBETH to ETH exchange rate history",
        {"start_time": _START, "end_time": _END, "current": _CURRENT, "size": _SIZE},
    ),
    _wallet_read(
        "binance.list_wbeth_rewards",
        "WBETH staking rewards history",
        {"start_time": _START, "end_time": _END, "current": _CURRENT, "size": _SIZE},
    ),
    _wallet_read(
        "binance.list_wbeth_wraps",
        "History of BETH wrapped into WBETH",
        {"start_time": _START, "end_time": _END, "current": _CURRENT, "size": _SIZE},
    ),
    _wallet_read(
        "binance.list_wbeth_unwraps",
        "History of WBETH unwrapped into BETH",
        {"start_time": _START, "end_time": _END, "current": _CURRENT, "size": _SIZE},
    ),
    _sapi(
        "binance.stake_eth",
        "Stake ETH and receive WBETH",
        "binance_staking",
        {"amount": _num("Amount of ETH to stake, up to 8 decimals.")},
        ["amount"],
    ),
    _sapi(
        "binance.redeem_eth",
        "Redeem WBETH or BETH back to ETH",
        "binance_staking",
        {
            "amount": _num("Amount to redeem, up to 8 decimals."),
            "asset": _enum(
                "Asset to redeem: WBETH or BETH; WBETH when omitted.", ["WBETH", "BETH"]
            ),
        },
        ["amount"],
    ),
    _sapi(
        "binance.wrap_beth",
        "Wrap BETH into WBETH",
        "binance_staking",
        {"amount": _num("Amount of BETH to wrap, up to 4 decimals.")},
        ["amount"],
    ),
    _wallet_read(
        "binance.get_sol_staking_account",
        "Your SOL staking balance and rewards in BNSOL",
    ),
    _wallet_read(
        "binance.get_sol_staking_quota",
        "How much SOL you can still stake and redeem today",
    ),
    _wallet_read(
        "binance.list_sol_stakings",
        "SOL staking history",
        {
            "purchase_id": _int("Purchase id from binance.stake_sol."),
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "size": _SIZE,
        },
    ),
    _wallet_read(
        "binance.list_sol_redemptions",
        "SOL redemption history",
        {
            "redeem_id": _int("Redeem id from binance.redeem_sol."),
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "size": _SIZE,
        },
    ),
    _wallet_read(
        "binance.list_bnsol_rate_history",
        "BNSOL to SOL exchange rate history",
        {"start_time": _START, "end_time": _END, "current": _CURRENT, "size": _SIZE},
    ),
    _wallet_read(
        "binance.list_bnsol_rewards",
        "BNSOL staking rewards history",
        {"start_time": _START, "end_time": _END, "current": _CURRENT, "size": _SIZE},
    ),
    _wallet_read(
        "binance.list_sol_boost_rewards",
        "SOL boost rewards claimed or distributed",
        {
            "type": _enum(
                "CLAIM for claimed rewards or DISTRIBUTE for distributed ones.",
                ["CLAIM", "DISTRIBUTE"],
            ),
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "size": _SIZE,
        },
        ["type"],
    ),
    _wallet_read(
        "binance.list_sol_unclaimed_rewards",
        "SOL boost rewards you have not claimed yet",
    ),
    _sapi(
        "binance.stake_sol",
        "Stake SOL and receive BNSOL",
        "binance_staking",
        {"amount": _num("Amount of SOL to stake, up to 9 decimals.")},
        ["amount"],
    ),
    _sapi(
        "binance.redeem_sol",
        "Redeem BNSOL back to SOL",
        "binance_staking",
        {"amount": _num("Amount of BNSOL to redeem, up to 8 decimals.")},
        ["amount"],
    ),
    _sapi(
        "binance.claim_sol_boost_rewards",
        "Claim your unclaimed SOL boost rewards",
        "binance_staking",
    ),
    _wallet_read(
        "binance.get_onchain_yields_account",
        "On-chain yields totals across your positions",
    ),
    _wallet_read(
        "binance.list_onchain_yields_products",
        "On-chain yields locked products and their rates",
        {"asset": _ASSET, "current": _CURRENT, "size": _SIZE},
    ),
    _wallet_read(
        "binance.list_onchain_yields_positions",
        "Your on-chain yields locked positions",
        {
            "asset": _ASSET,
            "position_id": _str("Position id from an earlier response."),
            "project_id": _OC_PROJECT_ID,
            "current": _CURRENT,
            "size": _SIZE,
        },
    ),
    _wallet_read(
        "binance.get_onchain_yields_quota",
        "How much more you can subscribe to an on-chain yields product",
        {"project_id": _OC_PROJECT_ID},
        ["project_id"],
    ),
    _wallet_read(
        "binance.preview_onchain_yields_subscription",
        "Preview the rewards of an on-chain yields subscription",
        {
            "project_id": _OC_PROJECT_ID,
            "amount": _num("Amount you would subscribe."),
            "auto_subscribe": _bool("Whether the preview assumes auto resubscription."),
        },
        ["project_id", "amount"],
    ),
    _wallet_read(
        "binance.list_onchain_yields_subscriptions",
        "On-chain yields subscription history",
        {
            "purchase_id": _str("Purchase id from binance.subscribe_onchain_yields."),
            "client_id": _str("Client id you set when subscribing."),
            "asset": _ASSET,
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "size": _SIZE,
        },
    ),
    _wallet_read(
        "binance.list_onchain_yields_redemptions",
        "On-chain yields redemption history",
        {
            "position_id": _OC_POSITION_ID,
            "redeem_id": _str("Redeem id from binance.redeem_onchain_yields."),
            "asset": _ASSET,
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "size": _SIZE,
        },
    ),
    _wallet_read(
        "binance.list_onchain_yields_rewards",
        "On-chain yields rewards history",
        {
            "position_id": _OC_POSITION_ID,
            "asset": _ASSET,
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "size": _SIZE,
        },
    ),
    _sapi(
        "binance.subscribe_onchain_yields",
        "Subscribe funds to an on-chain yields locked product",
        "binance_staking",
        {
            "project_id": _OC_PROJECT_ID,
            "amount": _num("Amount of the product asset to subscribe."),
            "auto_subscribe": _bool("Resubscribe automatically when the lock ends."),
            "source_account": _enum(
                "Wallet to pay from: SPOT, FUND or ALL.", ["SPOT", "FUND", "ALL"]
            ),
            "redeem_to": _enum(
                "Where funds go when the lock ends: SPOT or FLEXIBLE.",
                ["SPOT", "FLEXIBLE"],
            ),
            "channel_id": _CHANNEL_ID,
            "client_id": _str("Your own id to find this subscription in its history."),
        },
        ["project_id", "amount"],
    ),
    _sapi(
        "binance.redeem_onchain_yields",
        "Redeem an on-chain yields position early",
        "binance_staking",
        {"position_id": _OC_POSITION_ID, "channel_id": _CHANNEL_ID},
        ["position_id"],
    ),
    _sapi(
        "binance.set_onchain_yields_auto_subscribe",
        "Turn auto resubscribe on or off for an on-chain yields position",
        "binance_staking",
        {
            "position_id": _OC_POSITION_ID,
            "auto_subscribe": _bool("Whether auto resubscribe is on."),
        },
        ["position_id", "auto_subscribe"],
    ),
    _sapi(
        "binance.set_onchain_yields_redeem_option",
        "Choose where an on-chain yields position pays out when it ends",
        "binance_staking",
        {
            "position_id": _OC_POSITION_ID,
            "redeem_to": _enum("SPOT or FLEXIBLE.", ["SPOT", "FLEXIBLE"]),
        },
        ["position_id", "redeem_to"],
    ),
    _wallet_read(
        "binance.list_soft_staking_products",
        "Soft staking products and their rates",
        {"asset": _ASSET, "current": _CURRENT, "size": _SIZE},
    ),
    _wallet_read(
        "binance.list_soft_staking_rewards",
        "Soft staking rewards history",
        {
            "asset": _ASSET,
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "size": _SIZE,
        },
    ),
    _sapi(
        "binance.set_soft_staking",
        "Turn soft staking of your spot balances on or off",
        "binance_staking",
        {"soft_staking": _bool("Whether soft staking is on.")},
        ["soft_staking"],
    ),
]

# ---- Flexible crypto loans -------------------------------------------------

_LOAN_COIN = _str(
    "Asset to borrow, such as USDT, from binance.list_flexible_loan_assets."
)
_COLLATERAL_COIN = _str(
    "Collateral asset, such as BTC, from binance.list_flexible_loan_collateral_assets."
)

CAPABILITIES += [
    _wallet_read(
        "binance.list_flexible_loan_assets",
        "Assets you can borrow with flexible loans and their rates",
        {"loan_coin": _LOAN_COIN},
    ),
    _wallet_read(
        "binance.list_flexible_loan_collateral_assets",
        "Assets you can pledge as flexible loan collateral and their LTVs",
        {"collateral_coin": _COLLATERAL_COIN},
    ),
    _wallet_read(
        "binance.list_flexible_loan_orders",
        "Your open flexible loans",
        {
            "loan_coin": _LOAN_COIN,
            "collateral_coin": _COLLATERAL_COIN,
            "current": _CURRENT,
            "limit": _limit(100, 10),
        },
    ),
    _wallet_read(
        "binance.list_flexible_loan_borrows",
        "Flexible loan borrow history",
        {
            "loan_coin": _LOAN_COIN,
            "collateral_coin": _COLLATERAL_COIN,
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "limit": _limit(100, 10),
        },
    ),
    _wallet_read(
        "binance.list_flexible_loan_repayments",
        "Flexible loan repayment history",
        {
            "loan_coin": _LOAN_COIN,
            "collateral_coin": _COLLATERAL_COIN,
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "limit": _limit(100, 10),
        },
    ),
    _wallet_read(
        "binance.list_flexible_loan_ltv_adjustments",
        "History of collateral added to or removed from flexible loans",
        {
            "loan_coin": _LOAN_COIN,
            "collateral_coin": _COLLATERAL_COIN,
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "limit": _limit(100, 10),
        },
    ),
    _wallet_read(
        "binance.list_flexible_loan_liquidations",
        "Flexible loans liquidated for low collateral",
        {
            "loan_coin": _LOAN_COIN,
            "collateral_coin": _COLLATERAL_COIN,
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "limit": _limit(100, 10),
        },
    ),
    _wallet_read(
        "binance.list_flexible_loan_interest_rates",
        "Past flexible loan interest rates of an asset",
        {
            "coin": _LOAN_COIN,
            "start_time": _START,
            "end_time": _END,
            "current": _CURRENT,
            "limit": _limit(100, 10),
        },
        ["coin"],
    ),
    _wallet_read(
        "binance.get_flexible_loan_repay_rate",
        "Rate for repaying a flexible loan with its collateral",
        {"loan_coin": _LOAN_COIN, "collateral_coin": _COLLATERAL_COIN},
        ["loan_coin", "collateral_coin"],
    ),
    _sapi(
        "binance.borrow_flexible_loan",
        "Borrow an asset against collateral with a flexible loan",
        "binance_loan",
        {
            "loan_coin": _LOAN_COIN,
            "collateral_coin": _COLLATERAL_COIN,
            "loan_amount": _num("Amount to borrow; send this or collateral_amount."),
            "collateral_amount": _num(
                "Collateral to pledge; send this or loan_amount."
            ),
        },
        ["loan_coin", "collateral_coin"],
    ),
    _sapi(
        "binance.repay_flexible_loan",
        "Repay a flexible loan with the loan asset or its collateral",
        "binance_loan",
        {
            "loan_coin": _LOAN_COIN,
            "collateral_coin": _COLLATERAL_COIN,
            "repay_amount": _num("Amount of the loan asset to repay."),
            "collateral_return": _bool(
                "Return extra collateral to your spot wallet; true when omitted."
            ),
            "full_repayment": _bool("Repay the whole loan."),
            "repayment_type": _int(
                "1 to repay with the loan asset, 2 to repay with collateral.",
                enum=[1, 2],
            ),
        },
        ["loan_coin", "collateral_coin", "repay_amount"],
    ),
    _sapi(
        "binance.adjust_flexible_loan_ltv",
        "Add collateral to or remove collateral from a flexible loan",
        "binance_loan",
        {
            "loan_coin": _LOAN_COIN,
            "collateral_coin": _COLLATERAL_COIN,
            "adjustment_amount": _num("Amount of collateral to add or remove."),
            "direction": _enum(
                "ADDITIONAL to add collateral, REDUCED to remove it.",
                ["ADDITIONAL", "REDUCED"],
            ),
        },
        ["loan_coin", "collateral_coin", "adjustment_amount", "direction"],
    ),
]

# ---- Dual Investment -------------------------------------------------------

_DCI_PAGE_SIZE = _int("Rows per page, up to 100.", minimum=1, maximum=100)
_DCI_PAGE = _int("Page number to fetch, starting at 1.", minimum=1)

CAPABILITIES += [
    _wallet_read(
        "binance.list_dual_investment_products",
        "Dual Investment products with their strike prices and rates",
        {
            "option_type": _enum(
                "CALL to sell high or PUT to buy low.", ["CALL", "PUT"]
            ),
            "exercised_coin": _str(
                "Asset you receive if the product settles at the strike price."
            ),
            "invest_coin": _str(
                "Asset you invest, such as BTC for CALL or USDT for PUT."
            ),
            "page_size": _DCI_PAGE_SIZE,
            "page_index": _DCI_PAGE,
        },
        ["option_type", "exercised_coin", "invest_coin"],
    ),
    _wallet_read(
        "binance.get_dual_investment_accounts",
        "Total value of your Dual Investment positions",
    ),
    _wallet_read(
        "binance.list_dual_investment_positions",
        "Your Dual Investment positions",
        {
            "status": _enum(
                "Only positions in this state, such as PURCHASE_SUCCESS or SETTLED.",
                [
                    "PENDING",
                    "PURCHASE_SUCCESS",
                    "SETTLED",
                    "PURCHASE_FAIL",
                    "REFUNDING",
                    "REFUND_SUCCESS",
                    "SETTLING",
                ],
            ),
            "page_size": _DCI_PAGE_SIZE,
            "page_index": _DCI_PAGE,
        },
    ),
    _sapi(
        "binance.subscribe_dual_investment",
        "Subscribe to a Dual Investment product",
        "binance_dual_investment",
        {
            "id": _str(
                "Product id from binance.list_dual_investment_products.",
                **{"x-enum-from": "binance.list_dual_investment_products"},
            ),
            "order_id": _str(
                "Quote order id of the same product row; each quote subscribes once."
            ),
            "deposit_amount": _num("Amount of the invest asset to subscribe."),
            "auto_compound_plan": _enum(
                "Reinvest at settlement: NONE, STANDARD or ADVANCED.",
                ["NONE", "STANDARD", "ADVANCED"],
            ),
        },
        ["id", "order_id", "deposit_amount"],
    ),
]

# ---- Mining ----------------------------------------------------------------

_MINING_ALGO = _str(
    "Mining algorithm such as sha256, from binance.list_mining_algorithms."
)
_MINING_USER = _str("Mining account name, from binance.list_mining_accounts.")
_MINING_PAGE = _int("Page number to fetch, starting at 1.", minimum=1)
_MINING_PAGE_SIZE = _int("Rows per page, 10 to 200.", minimum=10, maximum=200)
_MINING_COIN = _str("Coin mined, such as BTC, from binance.list_mining_coins.")
_RESALE_ID = _int(
    "Resale config id from binance.list_hashrate_resales.",
    **{"x-enum-from": "binance.list_hashrate_resales"},
)

CAPABILITIES += [
    _wallet_read(
        "binance.list_mining_algorithms",
        "Public: mining algorithms Binance Pool supports",
    ),
    _wallet_read("binance.list_mining_coins", "Public: coins Binance Pool mines"),
    _wallet_read(
        "binance.list_mining_accounts",
        "Hashrate of your mining accounts",
        {"algo": _MINING_ALGO, "user_name": _MINING_USER},
        ["algo", "user_name"],
    ),
    _wallet_read(
        "binance.get_mining_statistics",
        "Hashrate, worker counts and earnings of a mining account",
        {"algo": _MINING_ALGO, "user_name": _MINING_USER},
        ["algo", "user_name"],
    ),
    _wallet_read(
        "binance.list_mining_workers",
        "Miners of a mining account",
        {
            "algo": _MINING_ALGO,
            "user_name": _MINING_USER,
            "page_index": _MINING_PAGE,
            "sort": _int("0 for ascending, 1 for descending.", enum=[0, 1]),
            "sort_column": _int(
                "Sort by 1 name, 2 hashrate, 3 daily hashrate, 4 rejects, 5 last share.",
                enum=[1, 2, 3, 4, 5],
            ),
            "worker_status": _int(
                "0 all, 1 valid, 2 invalid, 3 failed.", enum=[0, 1, 2, 3]
            ),
        },
        ["algo", "user_name"],
    ),
    _wallet_read(
        "binance.get_mining_worker",
        "Hashrate history of one miner",
        {
            "algo": _MINING_ALGO,
            "user_name": _MINING_USER,
            "worker_name": _str("Miner name, from binance.list_mining_workers."),
        },
        ["algo", "user_name", "worker_name"],
    ),
    _wallet_read(
        "binance.list_mining_earnings",
        "Daily mining earnings of a mining account",
        {
            "algo": _MINING_ALGO,
            "user_name": _MINING_USER,
            "coin": _MINING_COIN,
            "start_date": _START,
            "end_date": _END,
            "page_index": _MINING_PAGE,
            "page_size": _MINING_PAGE_SIZE,
        },
        ["algo", "user_name"],
    ),
    _wallet_read(
        "binance.list_mining_bonuses",
        "Extra bonus payments of a mining account",
        {
            "algo": _MINING_ALGO,
            "user_name": _MINING_USER,
            "coin": _MINING_COIN,
            "start_date": _START,
            "end_date": _END,
            "page_index": _MINING_PAGE,
            "page_size": _MINING_PAGE_SIZE,
        },
        ["algo", "user_name"],
    ),
    _wallet_read(
        "binance.list_mining_account_earnings",
        "Mining earnings across all your mining accounts",
        {
            "algo": _MINING_ALGO,
            "start_date": _START,
            "end_date": _END,
            "page_index": _MINING_PAGE,
            "page_size": _MINING_PAGE_SIZE,
        },
        ["algo"],
    ),
    _wallet_read(
        "binance.list_hashrate_resales",
        "Your hashrate resale configurations",
        {"page_index": _MINING_PAGE, "page_size": _MINING_PAGE_SIZE},
    ),
    _wallet_read(
        "binance.get_hashrate_resale_details",
        "Daily results of a hashrate resale",
        {
            "config_id": _RESALE_ID,
            "page_index": _MINING_PAGE,
            "page_size": _MINING_PAGE_SIZE,
        },
        ["config_id"],
    ),
    _sapi(
        "binance.create_hashrate_resale",
        "Resell part of your hashrate to another mining account",
        "binance_mining",
        {
            "user_name": _MINING_USER,
            "algo": _MINING_ALGO,
            "start_date": _int("Resale start, in Unix milliseconds."),
            "end_date": _int("Resale end, in Unix milliseconds."),
            "to_pool_user": _str("Mining account that receives the hashrate."),
            "hash_rate": _int(
                "Hashrate to resell in H/s; BTC needs more than 500000000000."
            ),
        },
        ["user_name", "algo", "end_date", "start_date", "to_pool_user", "hash_rate"],
    ),
    _sapi(
        "binance.cancel_hashrate_resale",
        "Cancel a hashrate resale configuration",
        "binance_mining",
        {"config_id": _RESALE_ID, "user_name": _MINING_USER},
        ["config_id", "user_name"],
    ),
]

# ---- US equities -----------------------------------------------------------

_EQUITY_SYMBOL = _str(
    "US stock ticker such as AAPL, from binance.get_equity_exchange_info."
)
_EQUITY_TOKEN = _str(
    "Dedup token; UUID4 generated when omitted. 32 to 36 letters, digits, - or _.",
    pattern="^[a-zA-Z0-9_-]{32,36}$",
)
_EQUITY_PAGE = _int("Page number to fetch, starting at 1.", minimum=1)
_EQUITY_SIZE = _int("Rows per page, up to 100.", minimum=1, maximum=100)

CAPABILITIES += [
    _wallet_read(
        "binance.get_equity_exchange_info",
        "Public: tradable US stocks and their trading rules",
        {"symbol": _str("Only this ticker, such as AAPL.")},
    ),
    _wallet_read(
        "binance.get_equity_quote",
        "Public: latest quote of a US stock",
        {"symbol": _EQUITY_SYMBOL},
        ["symbol"],
    ),
    _wallet_read(
        "binance.list_tokenized_assets",
        "Public: US stocks that can be minted as tokenized assets",
    ),
    _wallet_read("binance.list_equity_open_orders", "Your open US stock orders"),
    _wallet_read(
        "binance.get_equity_order",
        "A single US stock order",
        {
            "order_id": _str(
                "Equity order id from binance.list_equity_orders.",
                **{"x-enum-from": "binance.list_equity_orders"},
            ),
            "client_order_id": _str("Client order id you set when placing the order."),
        },
    ),
    _wallet_read(
        "binance.list_equity_orders",
        "Your US stock order history",
        {
            "start_time": _START,
            "end_time": _END,
            "symbol": _str("Only this ticker, such as AAPL."),
            "order_type": _enum("MARKET or LIMIT.", ["MARKET", "LIMIT"]),
            "side": _SIDE,
            "order_status": _str(
                "Statuses, comma separated: FILLED, PARTIALLY_FILLED, CANCELED, EXPIRED, REJECTED."
            ),
            "current": _EQUITY_PAGE,
            "size": _EQUITY_SIZE,
        },
        ["start_time", "end_time"],
    ),
    _wallet_read(
        "binance.list_equity_trades",
        "Your US stock executions",
        {
            "start_time": _START,
            "end_time": _END,
            "symbol": _str("Only this ticker, such as AAPL."),
            "side": _SIDE,
            "order_id": _str("Only executions of this equity order id."),
            "current": _EQUITY_PAGE,
            "size": _EQUITY_SIZE,
        },
        ["start_time", "end_time"],
    ),
    _wallet_read(
        "binance.list_tokenized_conversions",
        "History of stock mints and tokenized stock redemptions",
        {
            "start_time": _START,
            "end_time": _END,
            "last_id": _int(
                "Last record id of the previous page; omit for the first page."
            ),
            "size": _EQUITY_SIZE,
        },
    ),
    _wallet_read(
        "binance.get_tokenized_conversion_status",
        "Status of a stock mint or tokenized stock redemption",
        {
            "issuer_request_id": _str(
                "Request id from binance.mint_tokenized_stock or binance.redeem_tokenized_stock."
            ),
            "convert_type": _enum("MINT or REDEEM.", ["MINT", "REDEEM"]),
        },
        ["issuer_request_id", "convert_type"],
    ),
    _sapi(
        "binance.sign_equity_disclaimer",
        "Accept the US equity trading disclaimer for your account",
        "binance_stocks",
    ),
    _sapi(
        "binance.create_equity_order",
        "Place a US stock order",
        "binance_stocks",
        {
            "symbol": _EQUITY_SYMBOL,
            "side": _SIDE,
            "order_type": _enum("MARKET or LIMIT.", ["MARKET", "LIMIT"]),
            "quote_asset": _str("Quote asset; USDC when omitted."),
            "price": _num("Limit price, up to 2 decimals; LIMIT orders only."),
            "quantity": _num("Shares; for LIMIT orders and MARKET sells."),
            "notional": _num("Amount to spend; MARKET buys only."),
            "time_in_force": _enum(
                "DAY or GTC; GTC is for LIMIT orders only.", ["DAY", "GTC"]
            ),
            "trading_session": _enum(
                "RTH, EXTENDED or 24H; LIMIT orders only.", ["RTH", "EXTENDED", "24H"]
            ),
            "wallet_type": _enum(
                "Wallet that pays for buys: CARD or MAIN; CARD when omitted.",
                ["CARD", "MAIN"],
            ),
            "client_order_id": _EQUITY_TOKEN,
            "tokenize": _bool(
                "Tokenize the shares at settlement when the stock supports it."
            ),
        },
        ["symbol", "side", "order_type", "client_order_id"],
    ),
    _sapi(
        "binance.cancel_equity_order",
        "Cancel an open US stock order",
        "binance_stocks",
        {
            "order_id": _str(
                "Equity order id from binance.list_equity_open_orders.",
                **{"x-enum-from": "binance.list_equity_open_orders"},
            )
        },
        ["order_id"],
    ),
    _sapi(
        "binance.cancel_all_equity_orders",
        "Cancel all open US stock orders",
        "binance_stocks",
    ),
    _sapi(
        "binance.mint_tokenized_stock",
        "Mint tokenized stock from US shares you hold",
        "binance_stocks",
        {
            "underlying_asset": _EQUITY_SYMBOL,
            "underlying_asset_amount": _num("Shares to mint from."),
            "client_order_id": _EQUITY_TOKEN,
        },
        ["underlying_asset", "underlying_asset_amount", "client_order_id"],
    ),
    _sapi(
        "binance.redeem_tokenized_stock",
        "Redeem tokenized stock back into US shares",
        "binance_stocks",
        {
            "tokenized_asset": _str(
                "Tokenized asset such as AAPLB, from binance.list_tokenized_assets."
            ),
            "tokenized_asset_amount": _num("Amount of the tokenized asset to redeem."),
            "client_order_id": _EQUITY_TOKEN,
        },
        ["tokenized_asset", "tokenized_asset_amount", "client_order_id"],
    ),
]

# ---- Fiat, C2C, Pay, rebates and gift cards --------------------------------

_FIAT_PAGE = _int("Page number to fetch, starting at 1.", minimum=1)
_FIAT_ROWS = _int("Rows per page, up to 500.", minimum=1, maximum=500)
_FIAT_CURRENCY = _str("Fiat currency code such as BRL.")

CAPABILITIES += [
    _wallet_read(
        "binance.list_c2c_trades",
        "Your P2P (C2C) trade history",
        {
            "trade_type": _SIDE,
            "start_timestamp": _START,
            "end_timestamp": _END,
            "page": _FIAT_PAGE,
            "rows": _int("Rows per page, up to 100.", minimum=1, maximum=100),
        },
    ),
    _wallet_read(
        "binance.list_pay_transactions",
        "Your Binance Pay transactions",
        {"start_time": _START, "end_time": _END, "limit": _limit(100, 100)},
    ),
    _wallet_read(
        "binance.list_spot_rebates",
        "Spot referral rebates you earned",
        {"start_time": _START, "end_time": _END, "page": _FIAT_PAGE},
    ),
    _wallet_read(
        "binance.list_fiat_orders",
        "Fiat deposit or withdrawal history",
        {
            "transaction_type": _enum("0 for deposits, 1 for withdrawals.", ["0", "1"]),
            "begin_time": _START,
            "end_time": _END,
            "page": _FIAT_PAGE,
            "rows": _FIAT_ROWS,
        },
        ["transaction_type"],
    ),
    _wallet_read(
        "binance.list_fiat_payments",
        "Crypto bought or sold with fiat",
        {
            "transaction_type": _enum("0 for buys, 1 for sells.", ["0", "1"]),
            "begin_time": _START,
            "end_time": _END,
            "page": _FIAT_PAGE,
            "rows": _FIAT_ROWS,
        },
        ["transaction_type"],
    ),
    _wallet_read(
        "binance.get_fiat_order",
        "Details of a fiat deposit or withdrawal",
        {
            "order_no": _str(
                "Order id from binance.list_fiat_orders or a fiat deposit or withdrawal.",
                **{"x-enum-from": "binance.list_fiat_orders"},
            )
        },
        ["order_no"],
    ),
    _sapi(
        "binance.create_fiat_deposit",
        "Start a fiat deposit, such as BRL by PIX",
        "binance_fiat",
        {
            "currency": _FIAT_CURRENCY,
            "api_payment_method": _enum("Payment method; only pix today.", ["pix"]),
            "amount": _num("Amount of the currency to deposit."),
        },
        ["currency", "api_payment_method", "amount"],
    ),
    _sapi(
        "binance.create_fiat_withdrawal",
        "Withdraw fiat to a bank account, such as BRL by bank transfer",
        "binance_fiat",
        {
            "currency": _FIAT_CURRENCY,
            "api_payment_method": _enum(
                "Payment method; only bank_transfer today.", ["bank_transfer"]
            ),
            "amount": _num("Amount of the currency to withdraw."),
            "account_info": {
                "type": "object",
                "description": "Bank account that receives the money.",
                "properties": {
                    "account_number": _str("Bank account number."),
                    "agency": _str("Bank branch code."),
                    "bank_code_for_pix": _str("Bank code used by PIX."),
                    "account_type": _str("Account type, such as checking or savings."),
                },
                "required": ["account_number"],
            },
        },
        ["currency", "api_payment_method", "amount", "account_info"],
    ),
    _wallet_read(
        "binance.get_gift_card_rsa_key",
        "RSA public key for encrypting a gift card code before redeeming it",
    ),
    _wallet_read(
        "binance.get_gift_card_token_limit",
        "Gift card value limits for a payment token",
        {"base_token": _str("Token you pay with, such as USDT.")},
        ["base_token"],
    ),
    _wallet_read(
        "binance.verify_gift_card",
        "Check whether a gift card is valid and what it holds",
        {"reference_no": _str("Gift card number from binance.create_gift_card.")},
        ["reference_no"],
    ),
    _sapi(
        "binance.create_gift_card",
        "Create a gift card from your funding wallet; the response holds its code",
        "binance_gift_card",
        {
            "token": _str("Token the card holds, such as USDT."),
            "amount": _num("Amount of the token the card holds."),
        },
        ["token", "amount"],
    ),
    _sapi(
        "binance.create_dual_token_gift_card",
        "Buy a gift card holding one token, paid in another; the response holds its code",
        "binance_gift_card",
        {
            "base_token": _str("Token you pay with, such as USDT."),
            "face_token": _str("Token the card holds, such as BNB."),
            "base_token_amount": _num("Amount of the base token to spend."),
        },
        ["base_token", "face_token", "base_token_amount"],
    ),
    _sapi(
        "binance.redeem_gift_card",
        "Redeem a gift card code into your funding wallet",
        "binance_gift_card",
        {
            "code": _str(
                "Gift card code, plain or encrypted with binance.get_gift_card_rsa_key."
            ),
            "external_uid": _str(
                "Your own id for the user redeeming, up to 400 chars."
            ),
        },
        ["code"],
    ),
]

# ---- Travel rule -----------------------------------------------------------

_QUESTIONNAIRE = _str(
    "Answers as JSON text, shaped by binance.get_travel_rule_questionnaire_requirements."
)
_TR_STATUS = _int(
    "Travel rule status: 0 completed, 1 pending, 2 failed.", enum=[0, 1, 2]
)
_TR_OFFSET = _int("Rows to skip.", minimum=0)

CAPABILITIES += [
    _wallet_read(
        "binance.get_travel_rule_questionnaire_requirements",
        "Travel rule questions your Binance entity asks for deposits and withdrawals",
    ),
    _wallet_read(
        "binance.list_travel_rule_countries",
        "Countries accepted in travel rule answers",
    ),
    _wallet_read(
        "binance.list_travel_rule_regions",
        "Regions of a country accepted in travel rule answers",
        {
            "country_code": _str(
                "Two letter country code from binance.list_travel_rule_countries."
            )
        },
        ["country_code"],
    ),
    _wallet_read(
        "binance.list_travel_rule_vasps",
        "Exchanges and custodians you can name as the other side of a transfer",
    ),
    _wallet_read(
        "binance.list_address_verifications",
        "Withdrawal addresses you verified for the travel rule",
    ),
    _wallet_read(
        "binance.list_travel_rule_deposit_records",
        "Travel rule records of your deposits, filterable by status",
        {
            "tr_id": _str("Travel rule record ids, comma separated."),
            "tx_id": _str("On chain transaction ids, comma separated."),
            "tran_id": _str("Wallet transaction ids, comma separated."),
            "network": _NETWORK,
            "coin": _COIN,
            "travel_rule_status": _TR_STATUS,
            "pending_questionnaire": _bool(
                "Only deposits still waiting for a questionnaire."
            ),
            "start_time": _START,
            "end_time": _END,
            "offset": _TR_OFFSET,
            "limit": _limit(1000, 1000),
        },
    ),
    _wallet_read(
        "binance.list_travel_rule_deposits",
        "Your deposits with their travel rule questionnaires",
        {
            "deposit_id": _int("Deposit id from binance.get_deposit_history."),
            "tx_id": _str("On chain transaction ids, comma separated."),
            "network": _NETWORK,
            "coin": _COIN,
            "retrieve_questionnaire": _bool(
                "Also return the questionnaire of each deposit."
            ),
            "start_time": _START,
            "end_time": _END,
            "offset": _TR_OFFSET,
            "limit": _limit(1000, 1000),
        },
    ),
    _wallet_read(
        "binance.list_travel_rule_withdrawals",
        "Your withdrawals with their travel rule status",
        {
            "tr_id": _str("Travel rule record ids, comma separated."),
            "tx_id": _str("On chain transaction ids, comma separated."),
            "withdraw_order_id": _str("Your withdraw_order_id from the withdrawal."),
            "network": _NETWORK,
            "coin": _COIN,
            "travel_rule_status": _TR_STATUS,
            "offset": _TR_OFFSET,
            "limit": _limit(1000, 1000),
            "start_time": _START,
            "end_time": _END,
        },
    ),
    _sapi(
        "binance.submit_travel_rule_deposit_info",
        "Answer the travel rule questionnaire so a held deposit is credited",
        "binance_wallet_manage",
        {
            "deposit_id": _int("Deposit id from binance.list_travel_rule_deposits."),
            "questionnaire": _QUESTIONNAIRE,
        },
        ["deposit_id", "questionnaire"],
    ),
    _sapi(
        "binance.withdraw_travel_rule",
        "Withdraw crypto with the travel rule questionnaire your Binance entity requires",
        "binance_withdraw",
        {
            "coin": _COIN,
            "address": _str(
                "Destination address; use a saved one from binance.list_withdraw_addresses."
            ),
            "amount": _num("Amount of the coin to withdraw."),
            "questionnaire": _QUESTIONNAIRE,
            "withdraw_order_id": _client_id(
                "Your own id to find this withdrawal later; UUID4 generated when omitted."
            ),
            "network": _NETWORK,
            "address_tag": _str(
                "Memo or tag required by some networks, such as XRP or EOS."
            ),
            "transaction_fee_flag": _bool(
                "For internal transfers, deduct the fee from the amount sent."
            ),
            "name": _str("Label to save the address under in your address book."),
            "wallet_type": _int("Wallet to pay from: 0 spot, 1 funding.", enum=[0, 1]),
        },
        ["coin", "address", "amount", "questionnaire", "withdraw_order_id"],
    ),
]
