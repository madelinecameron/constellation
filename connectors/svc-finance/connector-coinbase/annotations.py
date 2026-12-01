"""Effect and scope annotations for the Coinbase capabilities."""

SCOPE_ROLES = [
    {
        "name": "account",
        "label": "Coinbase account",
        "description": "Wallet account UUID that holds the funds the call reads or moves",
        "case_insensitive": False,
    },
    {
        "name": "portfolio",
        "label": "Portfolio",
        "description": "Advanced Trade portfolio UUID the call reads or changes",
        "case_insensitive": False,
    },
    {
        "name": "product",
        "label": "Trading pair",
        "description": "Product ID such as BTC-USD that orders and positions are placed on",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "coinbase.cancel_futures_sweep": {"effect": "destructive"},
    "coinbase.cancel_orders": {"effect": "destructive"},
    "coinbase.close_position": {
        "effect": "destructive",
        "scopes": {"product_id": "product"},
    },
    "coinbase.commit_convert_trade": {
        "effect": "destructive",
        "scopes": {"from_account": "account", "to_account": "account"},
    },
    "coinbase.commit_deposit": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "coinbase.commit_withdrawal": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "coinbase.create_address": {"effect": "write", "scopes": {"account_id": "account"}},
    "coinbase.create_convert_quote": {
        "effect": "write",
        "scopes": {"from_account": "account", "to_account": "account"},
    },
    "coinbase.create_order": {
        "effect": "destructive",
        "scopes": {"product_id": "product"},
    },
    "coinbase.create_portfolio": {"effect": "write"},
    "coinbase.delete_portfolio": {
        "effect": "destructive",
        "scopes": {"portfolio_uuid": "portfolio"},
    },
    "coinbase.deposit_funds": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "coinbase.edit_order": {"effect": "destructive"},
    "coinbase.edit_portfolio": {
        "effect": "write",
        "scopes": {"portfolio_uuid": "portfolio"},
    },
    "coinbase.get_account": {"effect": "read", "scopes": {"account_uuid": "account"}},
    "coinbase.get_address": {"effect": "read", "scopes": {"account_id": "account"}},
    "coinbase.get_api_key_permissions": {"effect": "read", "unscoped": True},
    "coinbase.get_app_account": {"effect": "read", "scopes": {"account_id": "account"}},
    "coinbase.get_best_bid_ask": {"effect": "read", "unscoped": True},
    "coinbase.get_buy_price": {"effect": "read", "unscoped": True},
    "coinbase.get_convert_trade": {
        "effect": "read",
        "scopes": {"from_account": "account", "to_account": "account"},
    },
    "coinbase.get_current_margin_window": {"effect": "read"},
    "coinbase.get_current_user": {"effect": "read", "unscoped": True},
    "coinbase.get_deposit": {"effect": "read", "scopes": {"account_id": "account"}},
    "coinbase.get_exchange_rates": {"effect": "read", "unscoped": True},
    "coinbase.get_futures_balance_summary": {"effect": "read"},
    "coinbase.get_futures_position": {
        "effect": "read",
        "scopes": {"product_id": "product"},
    },
    "coinbase.get_intraday_margin_setting": {"effect": "read"},
    "coinbase.get_market_trades": {"effect": "read", "unscoped": True},
    "coinbase.get_order": {"effect": "read"},
    "coinbase.get_payment_method": {"effect": "read"},
    "coinbase.get_portfolio_breakdown": {
        "effect": "read",
        "scopes": {"portfolio_uuid": "portfolio"},
    },
    "coinbase.get_product": {"effect": "read", "unscoped": True},
    "coinbase.get_product_book": {"effect": "read", "unscoped": True},
    "coinbase.get_product_candles": {"effect": "read", "unscoped": True},
    "coinbase.get_sell_price": {"effect": "read", "unscoped": True},
    "coinbase.get_server_time": {"effect": "read", "unscoped": True},
    "coinbase.get_spot_price": {"effect": "read", "unscoped": True},
    "coinbase.get_transaction": {"effect": "read", "scopes": {"account_id": "account"}},
    "coinbase.get_transaction_summary": {"effect": "read"},
    "coinbase.get_withdrawal": {"effect": "read", "scopes": {"account_id": "account"}},
    "coinbase.list_accounts": {"effect": "read"},
    "coinbase.list_address_transactions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "coinbase.list_addresses": {"effect": "read", "scopes": {"account_id": "account"}},
    "coinbase.list_app_accounts": {"effect": "read"},
    "coinbase.list_crypto_currencies": {"effect": "read", "unscoped": True},
    "coinbase.list_deposits": {"effect": "read", "scopes": {"account_id": "account"}},
    "coinbase.list_fiat_currencies": {"effect": "read", "unscoped": True},
    "coinbase.list_fills": {"effect": "read"},
    "coinbase.list_futures_positions": {"effect": "read"},
    "coinbase.list_futures_sweeps": {"effect": "read"},
    "coinbase.list_orders": {"effect": "read"},
    "coinbase.list_payment_methods": {"effect": "read"},
    "coinbase.list_portfolios": {"effect": "read"},
    "coinbase.list_products": {"effect": "read", "unscoped": True},
    "coinbase.list_transactions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "coinbase.list_withdrawals": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "coinbase.move_portfolio_funds": {
        "effect": "destructive",
        "scopes": {
            "source_portfolio_uuid": "portfolio",
            "target_portfolio_uuid": "portfolio",
        },
    },
    "coinbase.preview_edit_order": {"effect": "read"},
    "coinbase.preview_order": {"effect": "read", "scopes": {"product_id": "product"}},
    "coinbase.schedule_futures_sweep": {"effect": "destructive"},
    "coinbase.send_money": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "coinbase.set_intraday_margin_setting": {"effect": "write"},
    "coinbase.withdraw_funds": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
}
