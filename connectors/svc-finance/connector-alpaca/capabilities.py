"""Alpaca capability declarations."""

# Alpaca uses static API key+secret pairs (no OAuth scopes). The read/write
# split surfaces in the consent UI for parity.
_SCOPE_OPTIONS = [
    {
        "scope": "alpaca_read",
        "label": "View Alpaca account, positions, orders, assets, and watchlists",
        "capabilities": [
            "alpaca.get_account",
            "alpaca.list_positions",
            "alpaca.get_position",
            "alpaca.list_orders",
            "alpaca.get_order",
            "alpaca.get_clock",
            "alpaca.get_calendar",
            "alpaca.get_account_configurations",
            "alpaca.get_account_activities",
            "alpaca.get_portfolio_history",
            "alpaca.get_order_by_client_order_id",
            "alpaca.list_assets",
            "alpaca.get_asset",
            "alpaca.list_option_contracts",
            "alpaca.get_option_contract",
            "alpaca.list_watchlists",
            "alpaca.get_watchlist",
            "alpaca.get_market_clock",
            "alpaca.get_market_calendar",
            "alpaca.list_crypto_wallets",
            "alpaca.list_crypto_transfers",
            "alpaca.get_crypto_transfer",
            "alpaca.list_whitelisted_addresses",
            "alpaca.estimate_crypto_transfer_fee",
            "alpaca.search_vasps",
            "alpaca.list_locates",
            "alpaca.get_locate",
            "alpaca.get_locate_quotes",
        ],
        "default": True,
    },
    {
        "scope": "alpaca_trade",
        "label": "Place, replace, and cancel orders, close positions, manage watchlists",
        "capabilities": [
            "alpaca.place_order",
            "alpaca.cancel_order",
            "alpaca.cancel_all_orders",
            "alpaca.replace_order",
            "alpaca.place_multi_leg_order",
            "alpaca.close_position",
            "alpaca.close_all_positions",
            "alpaca.exercise_option",
            "alpaca.do_not_exercise_option",
            "alpaca.create_watchlist",
            "alpaca.update_watchlist",
            "alpaca.add_watchlist_symbol",
            "alpaca.remove_watchlist_symbol",
            "alpaca.delete_watchlist",
            "alpaca.create_locate",
        ],
        "default": False,
    },
    {
        "scope": "alpaca_account_settings",
        "label": "Change account configuration (shorting, margin, options level)",
        "capabilities": [
            "alpaca.update_account_configurations",
        ],
        "default": False,
    },
    {
        "scope": "alpaca_crypto_funding",
        "label": "Open crypto deposit wallets and manage withdrawal addresses",
        "capabilities": [
            "alpaca.get_or_create_crypto_wallet",
            "alpaca.create_whitelisted_address",
            "alpaca.delete_whitelisted_address",
            "alpaca.update_whitelisted_address_travel_rule",
        ],
        "default": False,
    },
]


def _env():
    return {
        "type": "string",
        "enum": ["paper", "live"],
        "default": "paper",
        "description": "Defaults to paper for safety",
    }


_ACTIVITY_TYPES = [
    "FILL",
    "TRANS",
    "MISC",
    "ACATC",
    "ACATS",
    "CFEE",
    "CGD",
    "CSD",
    "CSW",
    "DIV",
    "DIVCGL",
    "DIVCGS",
    "DIVFEE",
    "DIVFT",
    "DIVNRA",
    "DIVROC",
    "DIVTW",
    "DIVTXEX",
    "FEE",
    "INT",
    "INTNRA",
    "INTTW",
    "JNL",
    "JNLC",
    "JNLS",
    "MA",
    "NC",
    "OPASN",
    "OPCA",
    "OPCSH",
    "OPEXC",
    "OPEXP",
    "OPTRD",
    "PTC",
    "PTR",
    "REO",
    "REORG",
    "SPIN",
    "SPLIT",
    "FOPT",
    "OCT",
]

_POSITION_INTENTS = ["buy_to_open", "buy_to_close", "sell_to_open", "sell_to_close"]

_ASSET_CLASSES = [
    "us_equity",
    "us_option",
    "crypto",
    "crypto_perp",
    "treasury",
    "corporate",
    "global_equity",
    "us_index",
    "us_equity_chain",
    "ipo",
    "all",
]

_MARKETS = [
    "BMO",
    "BNYM",
    "BOATS",
    "CEUX",
    "CHIX",
    "HKEX",
    "IEX",
    "IEXG",
    "ISE",
    "LSE",
    "MTA",
    "MTAA",
    "NASDAQ",
    "NYSE",
    "OCEA",
    "OPRA",
    "OTC",
    "OTCM",
    "SIFMA",
    "TADAWUL",
    "XAMS",
    "XBRU",
    "XDUB",
    "XETR",
    "XETRA",
    "XHKG",
    "XLIS",
    "XLON",
    "XNAS",
    "XNYS",
    "XPAR",
    "XSAU",
]

CAPABILITIES = [
    {
        "capability_id": "alpaca.get_account",
        "provider": "alpaca",
        "description": "Fetch account details (cash, equity, buying power)",
        "parameter_schema": {
            "type": "object",
            "properties": {"environment": _env()},
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "alpaca.list_positions",
        "provider": "alpaca",
        "description": "List open positions",
        "parameter_schema": {
            "type": "object",
            "properties": {"environment": _env()},
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "alpaca.get_position",
        "provider": "alpaca",
        "description": "Fetch a single position by symbol",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "x-enum-from": "alpaca.list_positions"},
                "environment": _env(),
            },
            "required": ["symbol"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "alpaca.list_orders",
        "provider": "alpaca",
        "description": "List orders",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["open", "closed", "all"],
                    "default": "open",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 50,
                },
                "direction": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "default": "desc",
                },
                "after": {"type": "string"},
                "until": {"type": "string"},
                "nested": {"type": "boolean"},
                "symbols": {"type": "array", "items": {"type": "string"}},
                "side": {
                    "type": "string",
                    "enum": ["buy", "sell"],
                    "description": "Only orders on this side.",
                },
                "asset_class": {
                    "type": "array",
                    "items": {"type": "string", "enum": _ASSET_CLASSES},
                    "description": "Only orders in these asset classes.",
                },
                "before_order_id": {
                    "type": "string",
                    "description": "Orders submitted before this order ID from list_orders.",
                },
                "after_order_id": {
                    "type": "string",
                    "description": "Orders submitted after this order ID from list_orders.",
                },
                "environment": _env(),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "alpaca.get_order",
        "provider": "alpaca",
        "description": "Fetch a single order",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "x-enum-from": "alpaca.list_orders"},
                "nested": {
                    "type": "boolean",
                    "description": "Roll multi-leg orders up under the legs field.",
                },
                "environment": _env(),
            },
            "required": ["order_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "alpaca.place_order",
        "provider": "alpaca",
        "description": "Place an order",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string"},
                "side": {"type": "string", "enum": ["buy", "sell"]},
                "type": {
                    "type": "string",
                    "enum": ["market", "limit", "stop", "stop_limit", "trailing_stop"],
                    "default": "market",
                },
                "qty": {"type": ["number", "string"]},
                "notional": {"type": ["number", "string"]},
                "time_in_force": {
                    "type": "string",
                    "enum": ["day", "gtc", "opg", "cls", "ioc", "fok"],
                    "default": "day",
                },
                "limit_price": {"type": ["number", "string"]},
                "stop_price": {"type": ["number", "string"]},
                "trail_price": {"type": ["number", "string"]},
                "trail_percent": {"type": ["number", "string"]},
                "client_order_id": {"type": "string"},
                "extended_hours": {"type": "boolean"},
                "order_class": {
                    "type": "string",
                    "enum": ["simple", "bracket", "oco", "oto"],
                },
                "take_profit": {"type": "object"},
                "stop_loss": {"type": "object"},
                "position_intent": {
                    "type": "string",
                    "enum": _POSITION_INTENTS,
                    "description": "Options only: whether the order opens or closes a position.",
                },
                "advanced_instructions": {
                    "type": "object",
                    "description": "Elite Smart Router instructions object, as in Alpaca's docs.",
                },
                "environment": _env(),
            },
            "required": ["symbol", "side"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "alpaca.cancel_order",
        "provider": "alpaca",
        "description": "Cancel a single open order",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "x-enum-from": "alpaca.list_orders"},
                "environment": _env(),
            },
            "required": ["order_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "alpaca.cancel_all_orders",
        "provider": "alpaca",
        "description": "Cancel ALL open orders",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "environment": _env(),
            },
            "required": [],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "alpaca.get_clock",
        "provider": "alpaca",
        "description": "Get the market clock (is_open + next open/close)",
        "parameter_schema": {
            "type": "object",
            "properties": {"environment": _env()},
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "alpaca.get_calendar",
        "provider": "alpaca",
        "description": "Get the trading calendar for a date range",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start": {"type": "string", "description": "YYYY-MM-DD"},
                "end": {"type": "string", "description": "YYYY-MM-DD"},
                "date_type": {
                    "type": "string",
                    "enum": ["TRADING", "SETTLEMENT"],
                    "description": "Whether start and end are trading or settlement dates.",
                },
                "environment": _env(),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
]


def _cap(
    capability_id: str,
    description: str,
    properties: dict,
    required: tuple = (),
    destructive: bool = False,
    environment: bool = True,
) -> dict:
    props = dict(properties)
    if environment:
        props["environment"] = _env()
    cap = {
        "capability_id": capability_id,
        "provider": "alpaca",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "properties": props,
            "required": list(required),
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _str(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _int(description: str, **extra) -> dict:
    return {"type": "integer", "description": description, **extra}


def _bool(description: str) -> dict:
    return {"type": "boolean", "description": description}


def _num(description: str) -> dict:
    return {"type": ["number", "string"], "description": description}


def _list(description: str, **extra) -> dict:
    return {
        "type": "array",
        "items": {"type": "string", **extra},
        "description": description,
    }


def _confirm(action: str) -> dict:
    return {
        "type": "boolean",
        "const": True,
        "description": f"Must be true to {action}.",
    }


def _watchlist_ref() -> dict:
    return {
        "watchlist_id": _str(
            "Watchlist ID from list_watchlists. Use this or watchlist_name.",
            **{"x-enum-from": "alpaca.list_watchlists"},
        ),
        "watchlist_name": _str(
            "Watchlist name from list_watchlists. Used when watchlist_id is not set."
        ),
    }


CAPABILITIES += [
    _cap(
        "alpaca.get_account_configurations",
        "Get account configuration flags (shorting, margin, options level)",
        {},
    ),
    _cap(
        "alpaca.update_account_configurations",
        "Update account configuration flags such as shorting or margin multiplier",
        {
            "trade_confirm_email": _str(
                "Fill confirmation emails: all or none.", enum=["all", "none"]
            ),
            "suspend_trade": _bool("Block all new orders when true."),
            "no_shorting": _bool("Make the account long only when true."),
            "fractional_trading": _bool("Allow fractional share trading when true."),
            "max_margin_multiplier": _str(
                "Maximum margin multiplier: 1, 2 or 4.", enum=["1", "2", "4"]
            ),
            "max_options_trading_level": _int(
                "Options level: 0 off, 1 covered, 2 long calls/puts, 3 spreads.",
                enum=[0, 1, 2, 3],
            ),
            "ptp_no_exception_entry": _bool(
                "Accept orders for PTP symbols with no exception when true."
            ),
            "disable_overnight_trading": _bool("Disable overnight trading when true."),
            "confirm": _confirm("change account configuration"),
        },
        required=("confirm",),
    ),
    _cap(
        "alpaca.get_account_activities",
        "List account activities such as fills, dividends and transfers",
        {
            "activity_type": _str(
                "Single activity type to fetch, such as FILL or DIV.",
                enum=_ACTIVITY_TYPES,
            ),
            "activity_types": _list(
                "Activity types to include. Ignored when activity_type is set.",
                enum=_ACTIVITY_TYPES,
            ),
            "category": _str(
                "Activity category. Cannot be combined with activity_type(s).",
                enum=["trade_activity", "non_trade_activity"],
            ),
            "order_id": _str(
                "Only activities for this order ID from list_orders.",
                **{"x-enum-from": "alpaca.list_orders"},
            ),
            "date": _str("Only activities created on this date (YYYY-MM-DD)."),
            "until": _str("Only activities created before this date or timestamp."),
            "after": _str("Only activities created after this date or timestamp."),
            "direction": _str(
                "Sort order by activity time.", enum=["asc", "desc"], default="desc"
            ),
            "page_size": _int(
                "Maximum activities per page.", minimum=1, maximum=100, default=100
            ),
            "page_token": _str("next_page_token from a previous call."),
        },
    ),
    _cap(
        "alpaca.get_portfolio_history",
        "Get equity and profit/loss time series for the account",
        {
            "period": _str("History length as number plus unit (D, W, M, A), e.g. 1M."),
            "timeframe": _str(
                "Resolution of each data point.",
                enum=["1Min", "5Min", "15Min", "1H", "1D"],
            ),
            "intraday_reporting": _str(
                "Which timestamps to include for intraday timeframes.",
                enum=["market_hours", "extended_hours", "continuous"],
            ),
            "start": _str("First timestamp of the series (RFC-3339)."),
            "end": _str("Last timestamp of the series (RFC-3339)."),
            "pnl_reset": _str(
                "Baseline for profit/loss on intraday timeframes.",
                enum=["no_reset", "per_day"],
            ),
            "extended_hours": _bool("Deprecated. Use intraday_reporting instead."),
            "cashflow_types": _str(
                "Cashflow activities to include: ALL, NONE or comma separated types."
            ),
        },
    ),
    _cap(
        "alpaca.get_order_by_client_order_id",
        "Fetch a single order by the client_order_id it was placed with",
        {
            "client_order_id": _str(
                "client_order_id sent with place_order or shown in list_orders."
            ),
        },
        required=("client_order_id",),
    ),
    _cap(
        "alpaca.replace_order",
        "Replace an open order with new quantity, prices or time in force",
        {
            "order_id": _str(
                "Open order ID from list_orders.",
                **{"x-enum-from": "alpaca.list_orders"},
            ),
            "qty": _num("New share quantity. Whole shares only."),
            "notional": _num(
                "New dollar amount. Only for IPO indications of interest."
            ),
            "time_in_force": _str(
                "New time in force.", enum=["day", "gtc", "opg", "cls", "ioc", "fok"]
            ),
            "limit_price": _num("New limit price for limit and stop_limit orders."),
            "stop_price": _num("New stop price for stop and stop_limit orders."),
            "trail": _num("New trail_price or trail_percent for trailing_stop orders."),
            "advanced_instructions": {
                "type": "object",
                "description": "Algo routing instructions object, as in Alpaca's docs.",
            },
            "client_order_id": _str(
                "Dedup token for the new order; UUID4 auto-generated when omitted.",
                maxLength=128,
            ),
        },
        required=("order_id", "client_order_id"),
        destructive=True,
    ),
    _cap(
        "alpaca.place_multi_leg_order",
        "Place a multi-leg options order (spread, straddle, condor) that fills as one unit",
        {
            "legs": {
                "type": "array",
                "minItems": 2,
                "maxItems": 4,
                "description": "2 to 4 legs. Option symbols come from list_option_contracts.",
                "items": {
                    "type": "object",
                    "properties": {
                        "symbol": _str(
                            "Option contract symbol or stock symbol for this leg."
                        ),
                        "ratio_qty": _num(
                            "Units of this leg per unit of the strategy."
                        ),
                        "side": _str("Leg side.", enum=["buy", "sell"]),
                        "position_intent": _str(
                            "Whether the leg opens or closes a position.",
                            enum=_POSITION_INTENTS,
                        ),
                    },
                    "required": ["symbol", "ratio_qty"],
                },
            },
            "qty": _num("Number of strategy units to trade. Whole numbers only."),
            "type": _str("Order type.", enum=["market", "limit"], default="limit"),
            "limit_price": _num(
                "Net price per unit. Positive is a debit, negative a credit."
            ),
            "time_in_force": _str("Time in force.", enum=["day", "gtc"], default="day"),
            "client_order_id": _str(
                "Dedup token for the order; UUID4 auto-generated when omitted.",
                maxLength=128,
            ),
        },
        required=("legs", "qty", "client_order_id"),
        destructive=True,
    ),
    _cap(
        "alpaca.close_position",
        "Close all or part of one open position with a market order",
        {
            "symbol": _str(
                "Symbol or asset ID of an open position from list_positions.",
                **{"x-enum-from": "alpaca.list_positions"},
            ),
            "qty": _num("Shares to sell. Cannot be combined with percentage."),
            "percentage": _num("Percent of the position to close, 0 to 100."),
        },
        required=("symbol",),
        destructive=True,
    ),
    _cap(
        "alpaca.close_all_positions",
        "Liquidate every open position with market orders",
        {
            "cancel_orders": _bool("Cancel all open orders before liquidating."),
            "confirm": _confirm("liquidate every position"),
        },
        required=("confirm",),
        destructive=True,
    ),
    _cap(
        "alpaca.exercise_option",
        "Exercise a held option contract now instead of waiting for expiry",
        {
            "symbol_or_contract_id": _str(
                "Option symbol or contract ID of a held position from list_positions.",
                **{"x-enum-from": "alpaca.list_positions"},
            ),
        },
        required=("symbol_or_contract_id",),
        destructive=True,
    ),
    _cap(
        "alpaca.do_not_exercise_option",
        "Opt out of automatic exercise for a held options position",
        {
            "symbol_or_contract_id": _str(
                "Option symbol or contract ID of a held position from list_positions.",
                **{"x-enum-from": "alpaca.list_positions"},
            ),
        },
        required=("symbol_or_contract_id",),
        destructive=True,
    ),
    _cap(
        "alpaca.list_assets",
        "List assets available to trade or query",
        {
            "status": _str("Asset status filter.", enum=["active", "inactive"]),
            "asset_class": _str(
                "Asset class. Defaults to us_equity.",
                enum=["us_equity", "us_option", "crypto"],
            ),
            "exchange": _str("Comma separated exchanges, such as NASDAQ or NYSE."),
            "attributes": _list(
                "Only assets with any of these attributes, such as fractional_eh_enabled."
            ),
        },
    ),
    _cap(
        "alpaca.get_asset",
        "Fetch one asset by symbol or asset ID",
        {
            "symbol_or_asset_id": _str(
                "Symbol or asset ID from list_assets. Crypto uses BTCUSD form.",
                **{"x-enum-from": "alpaca.list_assets"},
            ),
        },
        required=("symbol_or_asset_id",),
    ),
    _cap(
        "alpaca.list_option_contracts",
        "Search option contracts by underlying, expiry, strike and type",
        {
            "underlying_symbols": _list("Underlying symbols, such as AAPL."),
            "show_deliverables": _bool("Include the deliverables array."),
            "status": _str("Contract status.", enum=["active", "inactive"]),
            "expiration_date": _str("Exact expiration date (YYYY-MM-DD)."),
            "expiration_date_gte": _str("Earliest expiration date (YYYY-MM-DD)."),
            "expiration_date_lte": _str("Latest expiration date (YYYY-MM-DD)."),
            "root_symbol": _str("Option root symbol."),
            "type": _str("Contract type.", enum=["call", "put"]),
            "style": _str("Exercise style.", enum=["american", "european"]),
            "strike_price_gte": _num("Minimum strike price."),
            "strike_price_lte": _num("Maximum strike price."),
            "ppind": _bool("Only contracts in the Penny Program when true."),
            "limit": _int(
                "Maximum contracts per page.", minimum=1, maximum=10000, default=100
            ),
            "page_token": _str("next_page_token from a previous call."),
        },
    ),
    _cap(
        "alpaca.get_option_contract",
        "Fetch one option contract by symbol or contract ID",
        {
            "symbol_or_id": _str(
                "Option symbol or contract ID from list_option_contracts.",
                **{"x-enum-from": "alpaca.list_option_contracts"},
            ),
        },
        required=("symbol_or_id",),
    ),
    _cap(
        "alpaca.list_watchlists",
        "List watchlist names and IDs, without their symbols",
        {},
    ),
    _cap(
        "alpaca.get_watchlist",
        "Fetch a watchlist and its assets by ID or name",
        _watchlist_ref(),
    ),
    _cap(
        "alpaca.create_watchlist",
        "Create a named list of symbols to track, optionally seeded with symbols",
        {
            "name": _str("Name for the new watchlist. Must be unique."),
            "symbols": _list("Symbols to add, such as AAPL."),
        },
        required=("name",),
    ),
    _cap(
        "alpaca.update_watchlist",
        "Rename a watchlist or replace its symbols",
        {
            **_watchlist_ref(),
            "name": _str("New watchlist name."),
            "symbols": _list("Full replacement list of symbols."),
        },
        destructive=True,
    ),
    _cap(
        "alpaca.add_watchlist_symbol",
        "Append a symbol to the end of a watchlist by ID or name",
        {**_watchlist_ref(), "symbol": _str("Symbol to add, such as AAPL.")},
        required=("symbol",),
    ),
    _cap(
        "alpaca.remove_watchlist_symbol",
        "Remove one symbol from a watchlist",
        {
            "watchlist_id": _str(
                "Watchlist ID from list_watchlists.",
                **{"x-enum-from": "alpaca.list_watchlists"},
            ),
            "symbol": _str("Symbol to remove, as shown in get_watchlist."),
        },
        required=("watchlist_id", "symbol"),
        destructive=True,
    ),
    _cap(
        "alpaca.delete_watchlist",
        "Delete a watchlist by ID or name",
        _watchlist_ref(),
        destructive=True,
    ),
    _cap(
        "alpaca.get_market_clock",
        "Get current phase and next open/close for one or more markets",
        {
            "markets": _list("Market codes, such as NYSE or LSE.", enum=_MARKETS),
            "time": _str("Evaluate the clock at this RFC-3339 time instead of now."),
        },
    ),
    _cap(
        "alpaca.get_market_calendar",
        "Get trading days and session times for one market",
        {
            "market": _str("Market code, such as NYSE or LSE.", enum=_MARKETS),
            "start": _str("First date (YYYY-MM-DD). Defaults to today."),
            "end": _str("Last date (YYYY-MM-DD). Defaults to a week after start."),
            "timezone": _str("Return times in this timezone.", enum=["UTC"]),
        },
        required=("market",),
    ),
]

_CHAINS = ["SOL", "ETH", "BTC", "XRP", "ARB"]

CAPABILITIES += [
    _cap(
        "alpaca.list_crypto_wallets",
        "List existing crypto deposit wallets and their addresses",
        {},
    ),
    _cap(
        "alpaca.get_or_create_crypto_wallet",
        "Get the deposit wallet for a crypto asset, creating one if none exists",
        {
            "asset": _str("Crypto asset symbol, such as BTC or USDC."),
            "chain": _str("Chain for multi-chain assets.", enum=_CHAINS),
        },
        required=("asset",),
    ),
    _cap("alpaca.list_crypto_transfers", "List crypto deposits and withdrawals", {}),
    _cap(
        "alpaca.get_crypto_transfer",
        "Fetch one crypto deposit or withdrawal",
        {
            "transfer_id": _str(
                "Transfer ID from list_crypto_transfers.",
                **{"x-enum-from": "alpaca.list_crypto_transfers"},
            ),
        },
        required=("transfer_id",),
    ),
    _cap(
        "alpaca.list_whitelisted_addresses",
        "List whitelisted crypto withdrawal addresses",
        {},
    ),
    _cap(
        "alpaca.create_whitelisted_address",
        "Whitelist a crypto withdrawal address (usable after 24 hours)",
        {
            "address": _str("Destination wallet address to whitelist."),
            "asset": _str("Crypto asset symbol for the address, such as BTC."),
            "chain": _str("Chain for multi-chain assets.", enum=_CHAINS),
            "travel_rule_info": {
                "type": "object",
                "description": "Beneficiary travel rule details. Find VASP IDs with search_vasps.",
            },
        },
        required=("address", "asset"),
        destructive=True,
    ),
    _cap(
        "alpaca.delete_whitelisted_address",
        "Remove a whitelisted crypto withdrawal address",
        {
            "whitelisted_address_id": _str(
                "Whitelisted address ID from list_whitelisted_addresses.",
                **{"x-enum-from": "alpaca.list_whitelisted_addresses"},
            ),
        },
        required=("whitelisted_address_id",),
        destructive=True,
    ),
    _cap(
        "alpaca.update_whitelisted_address_travel_rule",
        "Update travel rule details on a whitelisted crypto address",
        {
            "whitelisted_address_id": _str(
                "Whitelisted address ID from list_whitelisted_addresses.",
                **{"x-enum-from": "alpaca.list_whitelisted_addresses"},
            ),
            "travel_rule_info": {
                "type": "object",
                "description": "Beneficiary travel rule details. Find VASP IDs with search_vasps.",
            },
        },
        required=("whitelisted_address_id", "travel_rule_info"),
    ),
    _cap(
        "alpaca.estimate_crypto_transfer_fee",
        "Estimate the network fee for a proposed crypto withdrawal",
        {
            "asset": _str("Crypto asset symbol, such as ETH."),
            "from_address": _str("Source address, from list_crypto_wallets."),
            "to_address": _str("Destination address, from list_whitelisted_addresses."),
            "amount": _str("Amount in units of the asset."),
        },
        required=("asset", "from_address", "to_address", "amount"),
    ),
    _cap(
        "alpaca.search_vasps",
        "Search crypto exchanges (VASPs) for travel rule reporting",
        {
            "q": _str("Free text search, such as an exchange name."),
            "email_domain": _str("Filter by the VASP email domain."),
            "chainalysis_name": _str("Filter by the Chainalysis VASP name."),
            "fields": _str("Comma separated fields to return."),
            "page": _int("Zero based page number.", minimum=0, default=0),
            "per_page": _int("Results per page.", minimum=1, maximum=100, default=10),
            "order": _str("Sort expression, such as name:ASC."),
            "include_subsidiary_vasps": _bool("Include subsidiary entities."),
        },
    ),
    _cap(
        "alpaca.list_locates",
        "List short-sale locate requests (live accounts only)",
        {
            "status": _str("Locate status.", enum=["active", "expired", "rejected"]),
            "symbol": _str("Only locates for this stock symbol."),
            "start": _str("Locate trading date on or after (YYYY-MM-DD)."),
            "end": _str("Locate trading date before (YYYY-MM-DD)."),
            "limit": _int(
                "Maximum locates per page.", minimum=1, maximum=10000, default=1000
            ),
            "page_token": _str("next_page_token from a previous call."),
        },
    ),
    _cap(
        "alpaca.create_locate",
        "Request a short-sale locate and pay its fee (live accounts only)",
        {
            "symbol": _str("Stock symbol to locate, such as GME."),
            "qty": _int("Shares to locate, in round lots of 100.", minimum=100),
            "all_or_none": _bool("Reject unless the full quantity is available."),
            "limit_price": _num("Maximum locate fee per share in USD."),
            "idempotency_key": _str(
                "Dedup token for this request; UUID4 auto-generated when omitted.",
                maxLength=255,
            ),
        },
        required=("symbol", "qty", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "alpaca.get_locate",
        "Fetch the status, quantity and fee of one short-sale locate",
        {
            "locate_id": _str(
                "Locate ID from list_locates.",
                **{"x-enum-from": "alpaca.list_locates"},
            ),
        },
        required=("locate_id",),
    ),
    _cap(
        "alpaca.get_locate_quotes",
        "Quote locate availability and fee for symbols (live accounts only)",
        {"symbols": _list("Stock symbols to quote, such as GME.")},
        required=("symbols",),
    ),
]


def _symbols(example: str) -> dict:
    return _list(f"Symbols to query, such as {example}.")


def _timeframe() -> dict:
    return _str("Bar size: [1-59]Min, [1-23]Hour, 1Day, 1Week or [1-12]Month.")


def _hist(max_limit: int = 10000, default_limit: int = 1000) -> dict:
    return {
        "start": _str("Inclusive start, RFC-3339 or YYYY-MM-DD."),
        "end": _str("Inclusive end, RFC-3339 or YYYY-MM-DD. Defaults to now."),
        "limit": _int(
            "Maximum data points per page.",
            minimum=1,
            maximum=max_limit,
            default=default_limit,
        ),
        "page_token": _str("next_page_token from a previous call."),
        "sort": _str("Sort by timestamp.", enum=["asc", "desc"], default="asc"),
    }


def _stock_extras(latest: bool = False) -> dict:
    feeds = ["sip", "iex", "otc", "boats"]
    if latest:
        feeds += ["delayed_sip", "overnight"]
    props = {
        "feed": _str("Data feed. Free plans use iex.", enum=feeds),
        "currency": _str("ISO 4217 price currency. Defaults to USD."),
    }
    if not latest:
        props["asof"] = _str("As-of date for symbol renames (YYYY-MM-DD).")
    return props


def _option_feed() -> dict:
    return _str(
        "opra for the official feed, indicative for the free delayed feed.",
        enum=["opra", "indicative"],
        default="opra",
    )


def _loc() -> dict:
    return _str(
        "Crypto venue: us (Alpaca US), us-1, us-2, eu-1 or bs-1.",
        enum=["us", "us-1", "us-2", "eu-1", "bs-1"],
        default="us",
    )


def _data_cap(capability_id, description, properties, required=()) -> dict:
    return _cap(capability_id, description, properties, required, environment=False)


_TICKTYPE = _str("Tick type.", enum=["trade", "quote"])

_CORPORATE_ACTION_TYPES = [
    "reverse_split",
    "forward_split",
    "unit_split",
    "cash_dividend",
    "stock_dividend",
    "spin_off",
    "cash_merger",
    "stock_merger",
    "stock_and_cash_merger",
    "redemption",
    "name_change",
    "worthless_removal",
    "rights_distribution",
    "reorganization",
    "partial_call",
    "capital_gains_distribution",
]

_MARKET_DATA_CAPABILITIES = [
    _data_cap(
        "alpaca.get_stock_bars",
        "Historical OHLCV bars for stocks",
        {
            "symbols": _symbols("AAPL"),
            "timeframe": _timeframe(),
            "adjustment": _str(
                "raw, split, dividend, spin-off or all; comma separate to combine.",
                default="raw",
            ),
            **_hist(),
            **_stock_extras(),
        },
        ("symbols", "timeframe"),
    ),
    _data_cap(
        "alpaca.get_stock_quotes",
        "Historical bid/ask quotes for stocks",
        {"symbols": _symbols("AAPL"), **_hist(), **_stock_extras()},
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_stock_trades",
        "Historical trades for stocks",
        {"symbols": _symbols("AAPL"), **_hist(), **_stock_extras()},
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_stock_auctions",
        "Historical opening and closing auction prints for stocks",
        {
            "symbols": _symbols("AAPL"),
            **_hist(),
            **_stock_extras(),
            "feed": _str("Data feed. Only sip is valid for auctions.", enum=["sip"]),
        },
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_latest_stock_bar",
        "Latest minute bar for each stock symbol",
        {"symbols": _symbols("AAPL"), **_stock_extras(latest=True)},
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_latest_stock_quote",
        "Latest bid/ask quote for each stock symbol",
        {"symbols": _symbols("AAPL"), **_stock_extras(latest=True)},
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_latest_stock_trade",
        "Latest trade for each stock symbol",
        {"symbols": _symbols("AAPL"), **_stock_extras(latest=True)},
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_stock_snapshots",
        "Latest trade, quote, minute bar and daily bars for each stock symbol",
        {"symbols": _symbols("AAPL"), **_stock_extras(latest=True)},
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_stock_condition_codes",
        "Map of stock trade or quote condition codes to descriptions",
        {
            "ticktype": _TICKTYPE,
            "tape": _str("SIP tape: A, B or C.", enum=["A", "B", "C"]),
        },
        ("ticktype", "tape"),
    ),
    _data_cap(
        "alpaca.get_stock_exchange_codes",
        "Map of stock exchange codes to exchange names",
        {},
    ),
    _data_cap(
        "alpaca.get_option_bars",
        "Historical OHLCV bars for option contracts",
        {
            "symbols": _symbols("AAPL250620C00100000"),
            "timeframe": _timeframe(),
            **_hist(),
        },
        ("symbols", "timeframe"),
    ),
    _data_cap(
        "alpaca.get_option_trades",
        "Historical trades for option contracts",
        {"symbols": _symbols("AAPL250620C00100000"), **_hist()},
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_latest_option_quote",
        "Latest bid/ask quote for each option contract",
        {"symbols": _symbols("AAPL250620C00100000"), "feed": _option_feed()},
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_latest_option_trade",
        "Latest trade for each option contract",
        {"symbols": _symbols("AAPL250620C00100000"), "feed": _option_feed()},
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_option_snapshots",
        "Latest trade, quote and greeks for each option contract",
        {
            "symbols": _symbols("AAPL250620C00100000"),
            "feed": _option_feed(),
            "updated_since": _str("Only snapshots updated after this RFC-3339 time."),
            "limit": _int(
                "Maximum snapshots per page.", minimum=1, maximum=1000, default=100
            ),
            "page_token": _str("next_page_token from a previous call."),
        },
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_option_chain",
        "Snapshots for every option contract on an underlying symbol",
        {
            "underlying_symbol": _str("Underlying stock symbol, such as AAPL."),
            "feed": _option_feed(),
            "type": _str("Contract type.", enum=["call", "put"]),
            "strike_price_gte": _num("Minimum strike price."),
            "strike_price_lte": _num("Maximum strike price."),
            "expiration_date": _str("Exact expiration date (YYYY-MM-DD)."),
            "expiration_date_gte": _str("Earliest expiration date (YYYY-MM-DD)."),
            "expiration_date_lte": _str("Latest expiration date (YYYY-MM-DD)."),
            "root_symbol": _str("Option root symbol."),
            "updated_since": _str("Only snapshots updated after this RFC-3339 time."),
            "limit": _int(
                "Maximum snapshots per page.", minimum=1, maximum=1000, default=100
            ),
            "page_token": _str("next_page_token from a previous call."),
        },
        ("underlying_symbol",),
    ),
    _data_cap(
        "alpaca.get_option_condition_codes",
        "Map of option trade or quote condition codes to descriptions",
        {"ticktype": _TICKTYPE},
        ("ticktype",),
    ),
    _data_cap(
        "alpaca.get_option_exchange_codes",
        "Map of option exchange codes to exchange names",
        {},
    ),
    _data_cap(
        "alpaca.get_crypto_bars",
        "Historical OHLCV bars for crypto pairs",
        {
            "symbols": _symbols("BTC/USD"),
            "timeframe": _timeframe(),
            "loc": _loc(),
            **_hist(),
        },
        ("symbols", "timeframe"),
    ),
    _data_cap(
        "alpaca.get_crypto_quotes",
        "Historical bid/ask quotes for crypto pairs",
        {"symbols": _symbols("BTC/USD"), "loc": _loc(), **_hist()},
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_crypto_trades",
        "Historical trades for crypto pairs",
        {"symbols": _symbols("BTC/USD"), "loc": _loc(), **_hist()},
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_latest_crypto_bar",
        "Latest minute bar for each crypto pair",
        {"symbols": _symbols("BTC/USD"), "loc": _loc()},
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_latest_crypto_quote",
        "Latest bid/ask quote for each crypto pair",
        {"symbols": _symbols("BTC/USD"), "loc": _loc()},
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_latest_crypto_trade",
        "Latest trade for each crypto pair",
        {"symbols": _symbols("BTC/USD"), "loc": _loc()},
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_latest_crypto_orderbook",
        "Latest order book for each crypto pair",
        {"symbols": _symbols("BTC/USD"), "loc": _loc()},
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_crypto_snapshots",
        "Latest trade, quote, bars and order book for each crypto pair",
        {"symbols": _symbols("BTC/USD"), "loc": _loc()},
        ("symbols",),
    ),
    _data_cap(
        "alpaca.get_latest_fixed_income_prices",
        "Latest prices for bonds and treasuries by ISIN",
        {"isins": _list("ISINs to query, up to 100.")},
        ("isins",),
    ),
    _data_cap(
        "alpaca.get_latest_fixed_income_quotes",
        "Latest bid/ask quotes for bonds and treasuries by ISIN",
        {
            "isins": _list("ISINs to query, up to 100."),
            "trade_size": _int("Only quotes whose minimum trade size is at most this."),
        },
        ("isins",),
    ),
    _data_cap(
        "alpaca.get_most_active_stocks",
        "Most active stocks today by volume or trade count",
        {
            "by": _str("Ranking metric.", enum=["volume", "trades"], default="volume"),
            "top": _int(
                "Number of stocks to return.", minimum=1, maximum=100, default=10
            ),
        },
    ),
    _data_cap(
        "alpaca.get_top_movers",
        "Top gaining and losing stocks or crypto today",
        {
            "market_type": _str("Market to screen.", enum=["stocks", "crypto"]),
            "top": _int(
                "Number of gainers and losers each.", minimum=1, maximum=50, default=10
            ),
        },
        ("market_type",),
    ),
    _data_cap(
        "alpaca.get_news",
        "News articles, optionally filtered by symbol",
        {
            "symbols": _list("Only news about these symbols, such as AAPL."),
            "start": _str("Inclusive start, RFC-3339 or YYYY-MM-DD."),
            "end": _str("Inclusive end, RFC-3339 or YYYY-MM-DD."),
            "sort": _str("Sort by update time.", enum=["asc", "desc"], default="desc"),
            "limit": _int("Articles per page.", minimum=1, maximum=50, default=10),
            "include_content": _bool("Include full article content when available."),
            "exclude_contentless": _bool("Skip articles without content."),
            "page_token": _str("next_page_token from a previous call."),
        },
    ),
    _data_cap(
        "alpaca.list_corporate_actions",
        "Corporate actions such as splits, dividends and mergers",
        {
            "symbols": _list("Only actions for these symbols, such as AAPL."),
            "cusips": _list("Only actions for these CUSIPs."),
            "types": _list("Only these action types.", enum=_CORPORATE_ACTION_TYPES),
            "ids": _list("Specific corporate action IDs. Excludes other filters."),
            "region": _str("Region.", enum=["us", "non_us", "all"], default="us"),
            "start": _str("Inclusive start process date (YYYY-MM-DD)."),
            "end": _str("Inclusive end process date (YYYY-MM-DD)."),
            "data_quality": _str(
                "complete for verified records only, all to include partial ones.",
                enum=["complete", "all"],
                default="complete",
            ),
            "limit": _int("Actions per page.", minimum=1, maximum=1000, default=100),
            "page_token": _str("next_page_token from a previous call."),
            "sort": _str("Sort by process date.", enum=["asc", "desc"], default="asc"),
        },
    ),
]
CAPABILITIES += _MARKET_DATA_CAPABILITIES

_SCOPE_OPTIONS.append(
    {
        "scope": "alpaca_market_data",
        "label": "Read stock, option, crypto and bond market data, news and screeners",
        "capabilities": [c["capability_id"] for c in _MARKET_DATA_CAPABILITIES],
        "default": True,
    }
)

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
