"""Effect and scope annotations for the Alpaca capabilities."""

SCOPE_ROLES = [
    {
        "name": "environment",
        "label": "Alpaca environment",
        "description": "Paper or live trading environment the call acts in",
        "case_insensitive": True,
    }
]

ANNOTATIONS = {
    "alpaca.add_watchlist_symbol": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "alpaca.cancel_all_orders": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "alpaca.cancel_order": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "alpaca.close_all_positions": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "alpaca.close_position": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "alpaca.create_locate": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "alpaca.create_watchlist": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "alpaca.create_whitelisted_address": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "alpaca.delete_watchlist": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "alpaca.delete_whitelisted_address": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "alpaca.do_not_exercise_option": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "alpaca.estimate_crypto_transfer_fee": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "alpaca.exercise_option": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "alpaca.get_account": {"effect": "read", "scopes": {"environment": "environment"}},
    "alpaca.get_account_activities": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "alpaca.get_account_configurations": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "alpaca.get_asset": {"effect": "read", "scopes": {"environment": "environment"}},
    "alpaca.get_calendar": {"effect": "read", "scopes": {"environment": "environment"}},
    "alpaca.get_clock": {"effect": "read", "scopes": {"environment": "environment"}},
    "alpaca.get_crypto_bars": {"effect": "read", "unscoped": True},
    "alpaca.get_crypto_quotes": {"effect": "read", "unscoped": True},
    "alpaca.get_crypto_snapshots": {"effect": "read", "unscoped": True},
    "alpaca.get_crypto_trades": {"effect": "read", "unscoped": True},
    "alpaca.get_crypto_transfer": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "alpaca.get_latest_crypto_bar": {"effect": "read", "unscoped": True},
    "alpaca.get_latest_crypto_orderbook": {"effect": "read", "unscoped": True},
    "alpaca.get_latest_crypto_quote": {"effect": "read", "unscoped": True},
    "alpaca.get_latest_crypto_trade": {"effect": "read", "unscoped": True},
    "alpaca.get_latest_fixed_income_prices": {"effect": "read", "unscoped": True},
    "alpaca.get_latest_fixed_income_quotes": {"effect": "read", "unscoped": True},
    "alpaca.get_latest_option_quote": {"effect": "read", "unscoped": True},
    "alpaca.get_latest_option_trade": {"effect": "read", "unscoped": True},
    "alpaca.get_latest_stock_bar": {"effect": "read", "unscoped": True},
    "alpaca.get_latest_stock_quote": {"effect": "read", "unscoped": True},
    "alpaca.get_latest_stock_trade": {"effect": "read", "unscoped": True},
    "alpaca.get_locate": {"effect": "read", "scopes": {"environment": "environment"}},
    "alpaca.get_locate_quotes": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "alpaca.get_market_calendar": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "alpaca.get_market_clock": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "alpaca.get_most_active_stocks": {"effect": "read", "unscoped": True},
    "alpaca.get_news": {"effect": "read", "unscoped": True},
    "alpaca.get_option_bars": {"effect": "read", "unscoped": True},
    "alpaca.get_option_chain": {"effect": "read", "unscoped": True},
    "alpaca.get_option_condition_codes": {"effect": "read", "unscoped": True},
    "alpaca.get_option_contract": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "alpaca.get_option_exchange_codes": {"effect": "read", "unscoped": True},
    "alpaca.get_option_snapshots": {"effect": "read", "unscoped": True},
    "alpaca.get_option_trades": {"effect": "read", "unscoped": True},
    "alpaca.get_or_create_crypto_wallet": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "alpaca.get_order": {"effect": "read", "scopes": {"environment": "environment"}},
    "alpaca.get_order_by_client_order_id": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "alpaca.get_portfolio_history": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "alpaca.get_position": {"effect": "read", "scopes": {"environment": "environment"}},
    "alpaca.get_stock_auctions": {"effect": "read", "unscoped": True},
    "alpaca.get_stock_bars": {"effect": "read", "unscoped": True},
    "alpaca.get_stock_condition_codes": {"effect": "read", "unscoped": True},
    "alpaca.get_stock_exchange_codes": {"effect": "read", "unscoped": True},
    "alpaca.get_stock_quotes": {"effect": "read", "unscoped": True},
    "alpaca.get_stock_snapshots": {"effect": "read", "unscoped": True},
    "alpaca.get_stock_trades": {"effect": "read", "unscoped": True},
    "alpaca.get_top_movers": {"effect": "read", "unscoped": True},
    "alpaca.get_watchlist": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "alpaca.list_assets": {"effect": "read", "scopes": {"environment": "environment"}},
    "alpaca.list_corporate_actions": {"effect": "read", "unscoped": True},
    "alpaca.list_crypto_transfers": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "alpaca.list_crypto_wallets": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "alpaca.list_locates": {"effect": "read", "scopes": {"environment": "environment"}},
    "alpaca.list_option_contracts": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "alpaca.list_orders": {"effect": "read", "scopes": {"environment": "environment"}},
    "alpaca.list_positions": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "alpaca.list_watchlists": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "alpaca.list_whitelisted_addresses": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "alpaca.place_multi_leg_order": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "alpaca.place_order": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "alpaca.remove_watchlist_symbol": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "alpaca.replace_order": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "alpaca.search_vasps": {"effect": "read", "scopes": {"environment": "environment"}},
    "alpaca.update_account_configurations": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "alpaca.update_watchlist": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "alpaca.update_whitelisted_address_travel_rule": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
}
