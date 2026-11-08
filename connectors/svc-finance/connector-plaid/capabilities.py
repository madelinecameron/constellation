"""Plaid capability declarations for the ConnectorService contract."""

_SCOPE_OPTIONS = [
    {
        "scope": "accounts",
        "label": "View linked bank accounts, items, institutions",
        "capabilities": [
            "plaid.get_accounts",
            "plaid.get_balances",
            "plaid.get_item",
            "plaid.remove_item",
            "plaid.get_institution_by_id",
            "plaid.search_institutions",
            "plaid.list_institutions",
            "plaid.get_application",
            "plaid.list_item_applications",
            "plaid.list_item_activity",
            "plaid.get_consent_events",
            "plaid.get_webhook_verification_key",
            "plaid.get_link_token",
            "plaid.issues_search",
            "plaid.issues_get",
            "plaid.institution_issues_get",
            "plaid.institution_issues_list",
            "plaid.institution_issues_match",
        ],
        "default": True,
    },
    {
        "scope": "transactions",
        "label": "View bank transactions",
        "capabilities": [
            "plaid.get_transactions",
            "plaid.sync_transactions",
            "plaid.get_transactions_recurring",
            "plaid.enrich_transactions",
            "plaid.cashflow_report_get",
            "plaid.cashflow_report_transactions_get",
            "plaid.cashflow_report_insights_get",
            "plaid.transactions_rules_list",
            "plaid.transactions_user_insights_get",
        ],
        "default": True,
    },
    {
        "scope": "item_management",
        "label": "Change Item webhooks, products and connected apps",
        "capabilities": [
            "plaid.update_item_webhook",
            "plaid.terminate_item_products",
            "plaid.unlink_item_application",
            "plaid.update_item_application_scopes",
        ],
        "default": False,
    },
    {
        "scope": "link",
        "label": "Create Plaid Link tokens to connect bank accounts",
        "capabilities": [
            "plaid.create_link_token",
            "plaid.exchange_link_correlation_id",
        ],
        "default": False,
    },
    {
        "scope": "webhooks",
        "label": "View webhook history and subscribe to issue alerts",
        "capabilities": [
            "plaid.list_webhook_events",
            "plaid.issues_subscribe",
            "plaid.institution_issues_subscribe",
            "plaid.institution_issues_unsubscribe",
        ],
        "default": False,
    },
    {
        "scope": "sandbox",
        "label": "Simulate Items, logins and transactions in Sandbox",
        "capabilities": [
            "plaid.sandbox_create_public_token",
            "plaid.sandbox_reset_login",
            "plaid.sandbox_fire_webhook",
            "plaid.sandbox_set_verification_status",
            "plaid.sandbox_seed_item_application",
            "plaid.sandbox_select_oauth_accounts",
            "plaid.sandbox_create_transactions",
        ],
        "default": False,
    },
    {
        "scope": "transactions_manage",
        "label": "Refresh transactions and manage categorization rules",
        "capabilities": [
            "plaid.refresh_transactions",
            "plaid.cashflow_report_refresh",
            "plaid.transactions_rules_create",
            "plaid.transactions_rules_remove",
        ],
        "default": False,
    },
    {
        "scope": "transfer",
        "label": "Move money via Plaid Transfer (ACH)",
        "capabilities": [
            "plaid.transfer_authorization_create",
            "plaid.transfer_create",
            "plaid.transfer_cancel",
            "plaid.transfer_list",
            "plaid.transfer_get",
            "plaid.transfer_authorization_cancel",
            "plaid.transfer_event_list",
            "plaid.transfer_event_sync",
            "plaid.transfer_sweep_get",
            "plaid.transfer_sweep_list",
            "plaid.transfer_capabilities_get",
            "plaid.transfer_configuration_get",
            "plaid.transfer_metrics_get",
            "plaid.transfer_ledger_get",
            "plaid.transfer_ledger_event_list",
            "plaid.transfer_ledger_deposit",
            "plaid.transfer_ledger_withdraw",
            "plaid.transfer_ledger_distribute",
            "plaid.transfer_recurring_create",
            "plaid.transfer_recurring_get",
            "plaid.transfer_recurring_list",
            "plaid.transfer_recurring_cancel",
            "plaid.transfer_refund_create",
            "plaid.transfer_refund_get",
            "plaid.transfer_refund_cancel",
            "plaid.transfer_intent_create",
            "plaid.transfer_intent_get",
            "plaid.transfer_repayment_list",
            "plaid.transfer_repayment_return_list",
            "plaid.sandbox_transfer_simulate",
            "plaid.sandbox_transfer_sweep_simulate",
            "plaid.sandbox_transfer_refund_simulate",
            "plaid.sandbox_transfer_fire_webhook",
            "plaid.sandbox_transfer_ledger_simulate_available",
            "plaid.sandbox_transfer_ledger_deposit_simulate",
            "plaid.sandbox_transfer_ledger_withdraw_simulate",
            "plaid.sandbox_transfer_test_clock_create",
            "plaid.sandbox_transfer_test_clock_advance",
            "plaid.sandbox_transfer_test_clock_get",
            "plaid.sandbox_transfer_test_clock_list",
            "plaid.transfer_return_recover",
        ],
        "default": False,
    },
    {
        "scope": "payment_initiation",
        "label": "Initiate outbound payments (UK/EU PIS)",
        "capabilities": [
            "plaid.payment_initiation_create",
            "plaid.payment_initiation_get",
            "plaid.payment_initiation_list",
            "plaid.payment_initiation_recipient_create",
            "plaid.payment_initiation_recipient_get",
            "plaid.payment_initiation_recipient_list",
            "plaid.payment_initiation_reverse",
            "plaid.payment_initiation_consent_create",
            "plaid.payment_initiation_consent_get",
            "plaid.payment_initiation_consent_revoke",
            "plaid.payment_initiation_consent_execute",
            "plaid.sandbox_payment_simulate",
        ],
        "default": False,
    },
    {
        "scope": "signal",
        "label": "Score ACH risk via Plaid Signal",
        "capabilities": [
            "plaid.signal_evaluate",
            "plaid.signal_decision_report",
            "plaid.signal_return_report",
            "plaid.signal_prepare",
            "plaid.signal_schedule",
        ],
        "default": False,
    },
    {
        "scope": "identity",
        "label": "View account-holder identity",
        "capabilities": [
            "plaid.get_identity",
            "plaid.match_identity",
            "plaid.refresh_identity",
            "plaid.get_identity_document_uploads",
            "plaid.list_identity_match_attempts",
            "plaid.get_network_status",
            "plaid.get_profile_network_status",
        ],
        "default": False,
    },
    {
        "scope": "auth",
        "label": "View ACH routing/account numbers",
        "capabilities": ["plaid.get_auth", "plaid.verify_auth_numbers"],
        "default": False,
    },
    {
        "scope": "investments",
        "label": "View investment holdings and transactions",
        "capabilities": [
            "plaid.get_investment_holdings",
            "plaid.get_investment_transactions",
            "plaid.refresh_investments",
            "plaid.get_investments_auth",
        ],
        "default": False,
    },
    {
        "scope": "liabilities",
        "label": "View credit and loan liabilities",
        "capabilities": ["plaid.get_liabilities"],
        "default": False,
    },
    {
        "scope": "statements",
        "label": "View bank statement records",
        "capabilities": ["plaid.list_statements", "plaid.refresh_statements"],
        "default": False,
    },
    {
        "scope": "wallet",
        "label": "Manage e-wallets and pay out from them (UK/EU)",
        "capabilities": [
            "plaid.wallet_create",
            "plaid.wallet_get",
            "plaid.wallet_list",
            "plaid.wallet_transaction_execute",
            "plaid.wallet_transaction_get",
            "plaid.wallet_transaction_list",
        ],
        "default": False,
    },
    {
        "scope": "assets",
        "label": "Create and manage Asset Reports",
        "capabilities": [
            "plaid.asset_report_create",
            "plaid.asset_report_get",
            "plaid.asset_report_refresh",
            "plaid.asset_report_filter",
            "plaid.asset_report_remove",
            "plaid.asset_report_audit_copy_remove",
            "plaid.credit_audit_copy_token_remove",
        ],
        "default": False,
    },
    {
        "scope": "users",
        "label": "Manage Plaid users for user-based products",
        "capabilities": [
            "plaid.user_create",
            "plaid.user_get",
            "plaid.user_update",
            "plaid.user_remove",
            "plaid.user_identity_remove",
            "plaid.user_products_terminate",
            "plaid.user_items_get",
            "plaid.user_items_associate",
            "plaid.user_items_remove",
            "plaid.user_third_party_token_remove",
            "plaid.user_transactions_refresh",
            "plaid.user_financial_data_refresh",
            "plaid.credit_sessions_get",
            "plaid.sandbox_user_reset_login",
            "plaid.sandbox_user_fire_webhook",
        ],
        "default": False,
    },
    {
        "scope": "income",
        "label": "View income and employment data",
        "capabilities": [
            "plaid.credit_bank_income_get",
            "plaid.credit_payroll_income_get",
            "plaid.credit_payroll_income_risk_signals_get",
            "plaid.credit_payroll_income_refresh",
            "plaid.credit_payroll_income_parsing_config_update",
            "plaid.credit_bank_statements_uploads_get",
            "plaid.credit_employment_get",
            "plaid.credit_bank_employment_get",
            "plaid.sandbox_income_fire_webhook",
        ],
        "default": False,
    },
    {
        "scope": "identity_verification",
        "label": "Run identity and business verification (KYC/KYB)",
        "capabilities": [
            "plaid.identity_verification_create",
            "plaid.identity_verification_get",
            "plaid.identity_verification_list",
            "plaid.identity_verification_retry",
            "plaid.identity_verification_autofill_create",
            "plaid.business_verification_create",
            "plaid.business_verification_get",
        ],
        "default": False,
    },
    {
        "scope": "monitor",
        "label": "Screen people and businesses against watchlists",
        "capabilities": [
            "plaid.watchlist_screening_individual_create",
            "plaid.watchlist_screening_individual_get",
            "plaid.watchlist_screening_individual_update",
            "plaid.watchlist_screening_individual_list",
            "plaid.watchlist_screening_individual_history_list",
            "plaid.watchlist_screening_individual_hit_list",
            "plaid.watchlist_screening_individual_review_create",
            "plaid.watchlist_screening_individual_review_list",
            "plaid.watchlist_screening_individual_program_get",
            "plaid.watchlist_screening_individual_program_list",
            "plaid.watchlist_screening_entity_create",
            "plaid.watchlist_screening_entity_get",
            "plaid.watchlist_screening_entity_update",
            "plaid.watchlist_screening_entity_list",
            "plaid.watchlist_screening_entity_history_list",
            "plaid.watchlist_screening_entity_hit_list",
            "plaid.watchlist_screening_entity_review_create",
            "plaid.watchlist_screening_entity_review_list",
            "plaid.watchlist_screening_entity_program_get",
            "plaid.watchlist_screening_entity_program_list",
            "plaid.dashboard_user_get",
            "plaid.dashboard_user_list",
        ],
        "default": False,
    },
    {
        "scope": "protect",
        "label": "Score fraud and cash advance risk (Protect)",
        "capabilities": [
            "plaid.protect_compute",
            "plaid.protect_user_insights_get",
            "plaid.protect_report_create",
            "plaid.protect_cash_advance_decision_create",
            "plaid.protect_cash_advance_repayment_create",
            "plaid.ewa_report_get",
            "plaid.cash_advance_income_insights_get",
        ],
        "default": False,
    },
]


def _account_ids():
    return {
        "type": "array",
        "items": {"type": "string", "x-enum-from": "plaid.get_accounts"},
    }


def _account_ref():
    return {"type": "string", "x-enum-from": "plaid.get_accounts"}


def _confirm():
    return {"type": "boolean", "enum": [True, False]}


CAPABILITIES = [
    {
        "capability_id": "plaid.get_accounts",
        "provider": "plaid",
        "description": "Retrieve linked bank accounts and account metadata",
        "parameter_schema": {
            "type": "object",
            "properties": {"account_ids": _account_ids()},
        },
        "required_scopes": ["accounts"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "plaid.get_balances",
        "provider": "plaid",
        "description": "Retrieve real-time account balances",
        "parameter_schema": {
            "type": "object",
            "properties": {"account_ids": _account_ids()},
        },
        "required_scopes": ["accounts"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "plaid.get_transactions",
        "provider": "plaid",
        "description": "Retrieve bank transactions for a date range",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_date": {"type": "string", "format": "date"},
                "end_date": {"type": "string", "format": "date"},
                "account_ids": _account_ids(),
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 100,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
            "required": ["start_date", "end_date"],
        },
        "required_scopes": ["transactions"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "plaid.sync_transactions",
        "provider": "plaid",
        "description": "Incremental transaction sync via /transactions/sync",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cursor": {"type": "string"},
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 100,
                },
                "options": {"type": "object"},
            },
        },
        "required_scopes": ["transactions"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "plaid.get_item",
        "provider": "plaid",
        "description": "Item (institution link) status",
        "parameter_schema": {"type": "object"},
        "required_scopes": ["accounts"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "plaid.remove_item",
        "provider": "plaid",
        "description": "Unlink an Item (revokes the access_token)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"confirm": _confirm()},
            "required": [],
        },
        "required_scopes": ["accounts"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "plaid.get_institution_by_id",
        "provider": "plaid",
        "description": "Institution metadata",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "institution_id": {"type": "string"},
                "country_codes": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["institution_id", "country_codes"],
        },
        "required_scopes": ["accounts"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "plaid.search_institutions",
        "provider": "plaid",
        "description": "Search institutions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "products": {"type": "array", "items": {"type": "string"}},
                "country_codes": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["query", "country_codes"],
        },
        "required_scopes": ["accounts"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "plaid.transfer_authorization_create",
        "provider": "plaid",
        "description": "Create a transfer authorization (Plaid Transfer)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_ref(),
                "type": {"type": "string", "enum": ["debit", "credit"]},
                "network": {"type": "string"},
                "amount": {"type": "string"},
                "iso_currency_code": {"type": "string"},
                "user": {"type": "object"},
            },
            "required": ["account_id"],
        },
        "required_scopes": ["transfer"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "plaid.transfer_create",
        "provider": "plaid",
        "description": "Create a Plaid Transfer (money movement)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_ref(),
                "authorization_id": {"type": "string"},
                "amount": {"type": "string"},
                "description": {"type": "string"},
            },
            "required": ["account_id", "authorization_id"],
        },
        "required_scopes": ["transfer"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "plaid.transfer_cancel",
        "provider": "plaid",
        "description": "Cancel a Plaid Transfer",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "transfer_id": {"type": "string"},
            },
            "required": ["transfer_id"],
        },
        "required_scopes": ["transfer"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "plaid.transfer_list",
        "provider": "plaid",
        "description": "List Plaid Transfers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_date": {"type": "string"},
                "end_date": {"type": "string"},
                "count": {"type": "integer"},
                "offset": {"type": "integer"},
                "origination_account_id": {"type": "string"},
            },
        },
        "required_scopes": ["transfer"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "plaid.payment_initiation_create",
        "provider": "plaid",
        "description": "Initiate an outbound payment (UK/EU PIS)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "recipient_id": {"type": "string"},
                "reference": {"type": "string"},
                "amount": {"type": "object"},
                "schedule": {"type": "object"},
            },
            "required": ["recipient_id", "reference", "amount"],
        },
        "required_scopes": ["payment_initiation"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "plaid.payment_initiation_get",
        "provider": "plaid",
        "description": "Get a Payment Initiation payment",
        "parameter_schema": {
            "type": "object",
            "properties": {"payment_id": {"type": "string"}},
            "required": ["payment_id"],
        },
        "required_scopes": ["payment_initiation"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "plaid.payment_initiation_list",
        "provider": "plaid",
        "description": "List Payment Initiation payments",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "count": {"type": "integer"},
                "cursor": {"type": "string"},
            },
        },
        "required_scopes": ["payment_initiation"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "plaid.signal_evaluate",
        "provider": "plaid",
        "description": "Evaluate ACH risk via Plaid Signal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_ref(),
                "client_transaction_id": {"type": "string"},
                "amount": {"type": "number"},
                "user_present": {"type": "boolean"},
                "client_user_id": {"type": "string"},
            },
            "required": ["account_id", "client_transaction_id", "amount"],
        },
        "required_scopes": ["signal"],
        "scope_options": _SCOPE_OPTIONS,
    },
]


def _str(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _int(description: str, **extra) -> dict:
    return {"type": "integer", "description": description, **extra}


def _num(description: str) -> dict:
    return {"type": "number", "description": description}


def _bool(description: str) -> dict:
    return {"type": "boolean", "description": description}


def _obj(description: str) -> dict:
    return {"type": "object", "description": description}


def _strs(description: str, **items) -> dict:
    return {
        "type": "array",
        "description": description,
        "items": {"type": "string", **items},
    }


def _ref(description: str, source: str) -> dict:
    return {"type": "string", "description": description, "x-enum-from": source}


def _account(description: str = "Account ID from get_accounts.") -> dict:
    return _ref(description, "plaid.get_accounts")


def _filter_accounts() -> dict:
    return {
        **_account_ids(),
        "description": "Limit results to these account IDs from get_accounts.",
    }


def _idempotency(max_len: int) -> dict:
    return _str(
        f"Your dedup token; send the same value when retrying. Max {max_len} chars.",
        maxLength=max_len,
    )


def _count(maximum: int, default: int) -> dict:
    return _int(
        "Maximum results per page.", minimum=1, maximum=maximum, default=default
    )


def _offset() -> dict:
    return _int("Results to skip, for paging.", minimum=0, default=0)


def _rfc3339(description: str) -> dict:
    return _str(f"{description}, RFC 3339 datetime such as 2026-01-31T00:00:00Z.")


def _date(description: str) -> dict:
    return _str(f"{description} (YYYY-MM-DD).", format="date")


def _cap(
    capability_id: str,
    description: str,
    scope: str,
    properties: dict | None = None,
    required=(),
    destructive: bool = False,
) -> dict:
    schema: dict = {"type": "object", "properties": properties or {}}
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": capability_id,
        "provider": "plaid",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [scope],
        "scope_options": _SCOPE_OPTIONS,
    }
    if destructive:
        cap["destructive"] = True
    return cap


_COUNTRY_CODES = [
    "US",
    "GB",
    "ES",
    "NL",
    "FR",
    "IE",
    "CA",
    "DE",
    "IT",
    "PL",
    "DK",
    "NO",
    "SE",
    "EE",
    "LT",
    "LV",
    "PT",
    "BE",
    "AT",
    "FI",
]

_PRODUCTS = [
    "assets",
    "auth",
    "balance",
    "identity",
    "identity_match",
    "investments",
    "investments_auth",
    "liabilities",
    "payment_initiation",
    "identity_verification",
    "income_verification",
    "employment",
    "transactions",
    "signal",
    "statements",
    "transfer",
]

_TERMINATE_REASONS = [
    "FRAUD_FIRST_PARTY",
    "FRAUD_FALSE_IDENTITY",
    "FRAUD_ABUSE",
    "FRAUD_OTHER",
    "FRAUD_TRANSACTION",
    "CONSUMER_LOAN_PAID_OFF",
    "CONSUMER_ACCOUNT_CLOSED",
    "CONSUMER_CHARGE_OFF",
    "CONSUMER_PAYMENT_METHOD_SWITCHED",
    "USER_OFFBOARDING",
    "DUPLICATE_ITEM",
    "BILLING_TERMINATION",
    "OTHER",
]

_ITEM_WEBHOOK_CODES = [
    "DEFAULT_UPDATE",
    "NEW_ACCOUNTS_AVAILABLE",
    "SMS_MICRODEPOSITS_VERIFICATION",
    "AUTHORIZATION_GRANTED",
    "USER_PERMISSION_REVOKED",
    "USER_ACCOUNT_REVOKED",
    "PENDING_DISCONNECT",
    "RECURRING_TRANSACTIONS_UPDATE",
    "LOGIN_REPAIRED",
    "SYNC_UPDATES_AVAILABLE",
    "PRODUCT_READY",
    "ERROR",
]

_TRANSFER_EVENT_TYPES = [
    "pending",
    "cancelled",
    "failed",
    "posted",
    "settled",
    "funds_available",
    "guaranteed",
    "returned",
    "adjustment",
    "guarantee_reimbursed",
    "client_return_recovered",
    "plaid_return_recovered",
    "swept",
    "swept_settled",
    "return_swept",
    "sweep.pending",
    "sweep.posted",
    "sweep.settled",
    "sweep.returned",
    "sweep.failed",
    "sweep.funds_available",
    "refund.pending",
    "refund.cancelled",
    "refund.failed",
    "refund.posted",
    "refund.settled",
    "refund.returned",
    "refund.swept",
    "refund.return_swept",
]

_SWEEP_EVENT_TYPES = [
    "sweep.posted",
    "sweep.settled",
    "sweep.returned",
    "sweep.failed",
    "sweep.funds_available",
]

_ACH_CLASS = _str(
    "ACH SEC code for the use case; required on ACH networks.",
    enum=["ccd", "ppd", "tel", "web"],
)
_TRANSFER_USER = _obj(
    "Account holder: legal_name (required), phone_number, email_address, address."
)
_FAILURE_REASON = _obj(
    "Failure details for failed or returned events: failure_code, ach_return_code."
)
_SIM_WEBHOOK = _str("URL to receive the TRANSFER_EVENTS_UPDATE webhook.")
_TEST_CLOCK = _ref(
    "Test clock ID from sandbox_transfer_test_clock_list.",
    "plaid.sandbox_transfer_test_clock_list",
)
_TRANSFER_ID = _ref("Transfer ID from transfer_list.", "plaid.transfer_list")
_RECURRING_ID = _ref(
    "Recurring transfer ID from transfer_recurring_list.",
    "plaid.transfer_recurring_list",
)
_SWEEP_ID = _ref("Sweep ID from transfer_sweep_list.", "plaid.transfer_sweep_list")
_REFUND_ID = _str("Refund ID returned by transfer_refund_create.")
_FUNDING_ACCOUNT = _str("Funding account ID from the Plaid Dashboard Accounts page.")
_LEDGER_ID = _str(
    "Ledger ID from the Plaid Dashboard Accounts page; default if omitted."
)
_RECIPIENT_ID = _ref(
    "Recipient ID from payment_initiation_recipient_list.",
    "plaid.payment_initiation_recipient_list",
)
_PAYMENT_ID = _ref(
    "Payment ID from payment_initiation_list.", "plaid.payment_initiation_list"
)
_CONSENT_ID = _str("Consent ID returned by payment_initiation_consent_create.")
_WALLET_ID = _ref("Wallet ID from wallet_list.", "plaid.wallet_list")
_PI_AMOUNT = _obj("Amount object: currency (GBP or EUR) and value as a number.")
_CURSOR = _str("next_cursor from a previous call.")


CAPABILITIES += [
    _cap(
        "plaid.list_institutions",
        "List supported institutions, paged",
        "accounts",
        {
            "country_codes": _strs(
                "Countries to include, as ISO-3166-1 alpha-2 codes.",
                enum=_COUNTRY_CODES,
            ),
            "count": _count(500, 100),
            "offset": _offset(),
            "products": _strs("Only institutions supporting all these products."),
            "routing_numbers": _strs("Only institutions with these routing numbers."),
            "oauth": _bool("true for OAuth institutions only, false for non-OAuth."),
            "include_optional_metadata": _bool("Include logo, colour and URL."),
            "include_auth_metadata": _bool("Include Auth flow support details."),
            "include_payment_initiation_metadata": _bool(
                "Include Payment Initiation support details."
            ),
        },
        ("country_codes",),
    ),
    _cap(
        "plaid.update_item_webhook",
        "Set the webhook URL for the linked Item",
        "item_management",
        {"webhook": _str("HTTPS URL that should receive this Item's webhooks.")},
        ("webhook",),
        destructive=True,
    ),
    _cap(
        "plaid.terminate_item_products",
        "Stop billing and access for products on the linked Item",
        "item_management",
        {
            "reason_code": _str(
                "Why products are terminated.", enum=_TERMINATE_REASONS
            ),
            "reason_note": _str("Extra context for the reason. Do not include PII."),
        },
        ("reason_code",),
        destructive=True,
    ),
    _cap(
        "plaid.get_application",
        "Retrieve a connected application's details",
        "accounts",
        {
            "application_id": _ref(
                "Application ID from list_item_applications.",
                "plaid.list_item_applications",
            )
        },
        ("application_id",),
    ),
    _cap(
        "plaid.list_item_applications",
        "List applications the user connected to this Item",
        "accounts",
    ),
    _cap(
        "plaid.list_item_activity",
        "List data access and consent activity for the Item",
        "accounts",
        {"cursor": _str("cursor from a previous call."), "count": _count(50, 50)},
    ),
    _cap(
        "plaid.get_consent_events",
        "List the Item's consent event history",
        "accounts",
    ),
    _cap(
        "plaid.get_webhook_verification_key",
        "Fetch the public JWK used to verify a webhook signature",
        "accounts",
        {"key_id": _str("kid value from the Plaid-Verification JWT header.")},
        ("key_id",),
    ),
    _cap(
        "plaid.list_webhook_events",
        "List webhooks Plaid sent in the last 7 days",
        "webhooks",
        {
            "cursor": _CURSOR,
            "start_time": _str("Earliest send time, ISO 8601, within the last 7 days."),
            "count": _count(100, 100),
            "webhook_types": _strs("Only these webhook types, such as ITEM."),
            "webhook_codes": _strs("Only these webhook codes, such as ERROR."),
            "item_ids": _strs("Only events for these Item IDs."),
            "delivery_statuses": _strs(
                "Only these delivery statuses.", enum=["PENDING", "DELIVERED", "FAILED"]
            ),
        },
    ),
    _cap(
        "plaid.create_link_token",
        "Create a Link token to start a Plaid Link session",
        "link",
        {
            "client_name": _str("App name shown in Link, up to 30 characters."),
            "client_user_id": _str("Your stable ID for the end user. Do not use PII."),
            "country_codes": _strs(
                "Countries whose institutions Link shows.", enum=_COUNTRY_CODES
            ),
            "language": _str("Link display language code, such as en.", default="en"),
            "products": _strs(
                "Products to initialise on the new Item.", enum=_PRODUCTS
            ),
            "optional_products": _strs(
                "Products added only if the institution supports them.", enum=_PRODUCTS
            ),
            "required_if_supported_products": _strs(
                "Products required when the institution supports them.", enum=_PRODUCTS
            ),
            "webhook": _str("URL to receive webhooks for Items created by this token."),
            "redirect_uri": _str(
                "OAuth redirect URI registered in the Plaid Dashboard."
            ),
            "android_package_name": _str("Android package name, for Android Link."),
            "link_customization_name": _str(
                "Link customization name from the Dashboard."
            ),
            "account_filters": _obj("Account type and subtype filters, keyed by type."),
            "update_mode": _bool("true to open Link in update mode for this Item."),
            "user_id": _str(
                "Plaid user ID from user_create; needed for Payment Initiation and Protect."
            ),
            "payment_initiation": _obj(
                "Needed with payment_initiation: payment_id or consent_id to authorise."
            ),
            "identity_verification": _obj(
                "Needed with identity_verification: template_id from the Plaid Dashboard."
            ),
            "income_verification": _obj(
                "Income options: income_source_types, bank_income, payroll_income."
            ),
            "employment": _obj(
                "Employment options: employment_source_types, bank_employment."
            ),
        },
        ("client_name", "client_user_id", "country_codes"),
        destructive=True,
    ),
    _cap(
        "plaid.get_link_token",
        "Retrieve a Link token's sessions and results",
        "accounts",
        {"link_token": _str("link_token returned by create_link_token.")},
        ("link_token",),
    ),
    _cap(
        "plaid.sandbox_create_public_token",
        "Create a Sandbox Item and return its public_token",
        "sandbox",
        {
            "institution_id": _str("Sandbox institution ID, such as ins_109508."),
            "initial_products": _strs(
                "Products to enable on the Item.", enum=_PRODUCTS
            ),
            "options": _obj("Item options: webhook, override_username, transactions."),
        },
        ("institution_id", "initial_products"),
        destructive=True,
    ),
    _cap(
        "plaid.sandbox_reset_login",
        "Force the Sandbox Item into ITEM_LOGIN_REQUIRED",
        "sandbox",
        destructive=True,
    ),
    _cap(
        "plaid.sandbox_fire_webhook",
        "Fire a test webhook for the Sandbox Item",
        "sandbox",
        {
            "webhook_code": _str("Webhook code to fire.", enum=_ITEM_WEBHOOK_CODES),
            "webhook_type": _str(
                "Webhook type; defaults to the code's usual type.",
                enum=[
                    "AUTH",
                    "HOLDINGS",
                    "INVESTMENTS_TRANSACTIONS",
                    "ITEM",
                    "LIABILITIES",
                    "TRANSACTIONS",
                    "ASSETS",
                    "IDENTITY",
                ],
            ),
        },
        ("webhook_code",),
        destructive=True,
    ),
    _cap(
        "plaid.sandbox_set_verification_status",
        "Set a Sandbox account's micro-deposit verification status",
        "sandbox",
        {
            "account_id": _account(),
            "verification_status": _str(
                "Status to set.",
                enum=["automatically_verified", "verification_expired"],
            ),
        },
        ("account_id", "verification_status"),
        destructive=True,
    ),
    _cap(
        "plaid.get_transactions_recurring",
        "List recurring inflow and outflow transaction streams",
        "transactions",
        {"account_ids": _filter_accounts()},
    ),
    _cap(
        "plaid.refresh_transactions",
        "Ask Plaid to fetch new transactions for the Item now",
        "transactions_manage",
        destructive=True,
    ),
    _cap(
        "plaid.enrich_transactions",
        "Enrich your own transaction records with merchant and category data",
        "transactions",
        {
            "account_type": _str(
                "Account type the transactions came from.",
                enum=["depository", "credit"],
            ),
            "transactions": {
                "type": "array",
                "description": "Up to 100 objects with id, description, amount, direction.",
                "items": {"type": "object"},
                "maxItems": 100,
            },
        },
        ("account_type", "transactions"),
    ),
    _cap(
        "plaid.sandbox_create_transactions",
        "Add custom transactions to the Sandbox Item",
        "sandbox",
        {
            "transactions": {
                "type": "array",
                "description": "Objects with amount, date_posted, date_transacted, description.",
                "items": {"type": "object"},
            }
        },
        ("transactions",),
        destructive=True,
    ),
    _cap(
        "plaid.get_auth",
        "Retrieve account and routing numbers for ACH",
        "auth",
        {"account_ids": _filter_accounts()},
    ),
    _cap(
        "plaid.verify_auth_numbers",
        "Check account and routing numbers against Plaid's database",
        "auth",
        {
            "numbers": _obj("ACH numbers to check: {ach: {account, routing}}."),
            "legal_name": _str("Account owner's legal name."),
        },
        ("numbers",),
    ),
    _cap(
        "plaid.get_identity",
        "Retrieve account-holder names, emails, phones and addresses",
        "identity",
        {"account_ids": _filter_accounts()},
    ),
    _cap(
        "plaid.match_identity",
        "Score how well user details match the account holder",
        "identity",
        {
            "user": _obj(
                "User details: legal_name, phone_number, email_address, address."
            ),
            "account_ids": _filter_accounts(),
        },
        ("user",),
    ),
    _cap(
        "plaid.refresh_identity",
        "Ask Plaid to fetch fresh identity data for the Item",
        "identity",
        destructive=True,
    ),
    _cap(
        "plaid.get_identity_document_uploads",
        "Retrieve identity data from documents the user uploaded",
        "identity",
        {"account_ids": _filter_accounts()},
    ),
    _cap(
        "plaid.list_identity_match_attempts",
        "List Link identity match attempts in a time window",
        "identity",
        {
            "start_time": _rfc3339("Window start"),
            "end_time": _rfc3339("Window end"),
            "count": _count(25, 25),
            "cursor": _CURSOR,
        },
        ("start_time", "end_time"),
    ),
    _cap(
        "plaid.get_investment_holdings",
        "Retrieve investment holdings and securities",
        "investments",
        {"account_ids": _filter_accounts()},
    ),
    _cap(
        "plaid.get_investment_transactions",
        "Retrieve investment transactions for a date range",
        "investments",
        {
            "start_date": _date("Earliest transaction date"),
            "end_date": _date("Latest transaction date"),
            "account_ids": _filter_accounts(),
            "count": _count(500, 100),
            "offset": _offset(),
        },
        ("start_date", "end_date"),
    ),
    _cap(
        "plaid.refresh_investments",
        "Ask Plaid to fetch fresh investment data for the Item",
        "investments",
        destructive=True,
    ),
    _cap(
        "plaid.get_investments_auth",
        "Retrieve data needed to move an investment account",
        "investments",
        {"account_ids": _filter_accounts()},
    ),
    _cap(
        "plaid.get_liabilities",
        "Retrieve credit card, student loan and mortgage details",
        "liabilities",
        {"account_ids": _filter_accounts()},
    ),
    _cap(
        "plaid.list_statements",
        "List bank statements available for the Item",
        "statements",
    ),
    _cap(
        "plaid.refresh_statements",
        "Ask Plaid to fetch statements for a date range",
        "statements",
        {
            "start_date": _date("Earliest statement date"),
            "end_date": _date("Latest statement date, up to two years after start"),
        },
        ("start_date", "end_date"),
        destructive=True,
    ),
    _cap(
        "plaid.signal_decision_report",
        "Report whether you initiated an ACH debit scored by Signal",
        "signal",
        {
            "client_transaction_id": _str(
                "client_transaction_id sent to signal_evaluate."
            ),
            "initiated": _bool("true if you initiated the ACH debit."),
            "days_funds_on_hold": _int(
                "Days you held funds before release.", minimum=0
            ),
            "decision_outcome": _str(
                "Your risk decision.",
                enum=[
                    "APPROVE",
                    "REVIEW",
                    "REJECT",
                    "TAKE_OTHER_RISK_MEASURES",
                    "NOT_EVALUATED",
                ],
            ),
            "payment_method": _str(
                "Payment method used.",
                enum=[
                    "SAME_DAY_ACH",
                    "NEXT_DAY_ACH",
                    "STANDARD_ACH",
                    "MULTIPLE_PAYMENT_METHODS",
                ],
            ),
            "amount_instantly_available": _num("USD made available instantly."),
            "submitted_at": _rfc3339("When the debit was submitted"),
        },
        ("client_transaction_id", "initiated"),
        destructive=True,
    ),
    _cap(
        "plaid.signal_return_report",
        "Report an ACH return for a Signal-scored transaction",
        "signal",
        {
            "client_transaction_id": _str(
                "client_transaction_id sent to signal_evaluate."
            ),
            "return_code": _str("ACH return code, such as R01."),
            "returned_at": _rfc3339("When you received the return"),
        },
        ("client_transaction_id", "return_code"),
        destructive=True,
    ),
    _cap(
        "plaid.signal_prepare",
        "Opt the Item into Signal so later scores are more accurate",
        "signal",
        destructive=True,
    ),
    _cap(
        "plaid.signal_schedule",
        "Get the best date to submit a planned ACH debit",
        "signal",
        {
            "account_id": _account("Funding account ID from get_accounts."),
            "client_transaction_id": _str(
                "Your unique ID for this planned transaction."
            ),
            "amount": _num("Amount in USD, such as 102.05."),
            "default_payment_method": _str(
                "Payment method you plan to use.",
                enum=["SAME_DAY_ACH", "STANDARD_ACH", "MULTIPLE_PAYMENT_METHODS"],
            ),
        },
        ("account_id", "client_transaction_id", "amount"),
    ),
    _cap(
        "plaid.transfer_get",
        "Retrieve a transfer by transfer or authorization ID",
        "transfer",
        {
            "transfer_id": _TRANSFER_ID,
            "authorization_id": _str(
                "Authorization ID from transfer_authorization_create."
            ),
        },
    ),
    _cap(
        "plaid.transfer_authorization_cancel",
        "Cancel an unused transfer authorization",
        "transfer",
        {
            "authorization_id": _str(
                "Authorization ID from transfer_authorization_create."
            )
        },
        ("authorization_id",),
        destructive=True,
    ),
    _cap(
        "plaid.transfer_event_list",
        "List transfer events with filters",
        "transfer",
        {
            "start_date": _rfc3339("Earliest event time"),
            "end_date": _rfc3339("Latest event time"),
            "transfer_id": _TRANSFER_ID,
            "account_id": _account(),
            "transfer_type": _str("Transfer direction.", enum=["debit", "credit"]),
            "event_types": _strs("Only these event types.", enum=_TRANSFER_EVENT_TYPES),
            "sweep_id": _SWEEP_ID,
            "count": _count(25, 25),
            "offset": _offset(),
            "origination_account_id": _str("Origination account ID to filter by."),
            "funding_account_id": _FUNDING_ACCOUNT,
        },
    ),
    _cap(
        "plaid.transfer_event_sync",
        "Fetch transfer events after a known event ID",
        "transfer",
        {
            "after_id": _int(
                "Largest event_id already seen, or 0 to start.", minimum=0
            ),
            "count": _count(500, 100),
        },
        ("after_id",),
    ),
    _cap(
        "plaid.transfer_sweep_get",
        "Retrieve a sweep",
        "transfer",
        {"sweep_id": _SWEEP_ID},
        ("sweep_id",),
    ),
    _cap(
        "plaid.transfer_sweep_list",
        "List sweeps with filters",
        "transfer",
        {
            "start_date": _rfc3339("Earliest sweep creation time"),
            "end_date": _rfc3339("Latest sweep creation time"),
            "count": _count(25, 25),
            "offset": _offset(),
            "amount": _str("Only sweeps of this amount, such as 10.00."),
            "status": _str(
                "Only sweeps in this status.",
                enum=[
                    "pending",
                    "posted",
                    "settled",
                    "funds_available",
                    "returned",
                    "failed",
                ],
            ),
            "funding_account_id": _FUNDING_ACCOUNT,
            "transfer_id": _TRANSFER_ID,
            "trigger": _str(
                "Only sweeps with this trigger.",
                enum=["manual", "incoming", "balance_threshold", "automatic_aggregate"],
            ),
        },
    ),
    _cap(
        "plaid.transfer_capabilities_get",
        "Check which transfer networks an account supports",
        "transfer",
        {"account_id": _account()},
        ("account_id",),
    ),
    _cap(
        "plaid.transfer_configuration_get",
        "Retrieve your Transfer limits and configuration",
        "transfer",
    ),
    _cap(
        "plaid.transfer_metrics_get",
        "Retrieve Transfer volume, return rates and limit usage",
        "transfer",
    ),
    _cap(
        "plaid.transfer_ledger_get",
        "Retrieve a Plaid Ledger balance",
        "transfer",
        {"ledger_id": _LEDGER_ID},
    ),
    _cap(
        "plaid.transfer_ledger_event_list",
        "List Plaid Ledger events",
        "transfer",
        {
            "start_date": _rfc3339("Earliest event time"),
            "end_date": _rfc3339("Latest event time"),
            "ledger_id": _LEDGER_ID,
            "ledger_event_id": _str("Only this ledger event ID."),
            "source_type": _str(
                "Only events from this source.", enum=["TRANSFER", "SWEEP", "REFUND"]
            ),
            "source_id": _str("Only events for this transfer, sweep or refund ID."),
            "count": _count(25, 25),
            "offset": _offset(),
        },
    ),
    _cap(
        "plaid.transfer_ledger_deposit",
        "Deposit funds from your funding account into a Plaid Ledger",
        "transfer",
        {
            "amount": _str("Positive amount with two decimals, such as 10.00."),
            "network": _str("ACH network to use.", enum=["ach", "same-day-ach"]),
            "funding_account_id": _FUNDING_ACCOUNT,
            "ledger_id": _LEDGER_ID,
            "description": _str("Bank statement description, up to 10 characters."),
            "idempotency_key": _idempotency(50),
        },
        ("amount", "network", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "plaid.transfer_ledger_withdraw",
        "Withdraw funds from a Plaid Ledger to your funding account",
        "transfer",
        {
            "amount": _str("Positive amount with two decimals, such as 10.00."),
            "network": _str(
                "Network to use.", enum=["ach", "same-day-ach", "rtp", "wire"]
            ),
            "funding_account_id": _FUNDING_ACCOUNT,
            "ledger_id": _LEDGER_ID,
            "description": _str("Bank statement description, up to 10 characters."),
            "idempotency_key": _idempotency(50),
        },
        ("amount", "network", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "plaid.transfer_ledger_distribute",
        "Move available balance between two Plaid Ledgers",
        "transfer",
        {
            "from_ledger_id": _str("Ledger ID to debit, from the Plaid Dashboard."),
            "to_ledger_id": _str("Ledger ID to credit, from the Plaid Dashboard."),
            "amount": _str("Positive amount with two decimals, such as 10.00."),
            "description": _str("Optional note for the move."),
            "idempotency_key": _idempotency(50),
        },
        ("from_ledger_id", "to_ledger_id", "amount", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "plaid.transfer_recurring_create",
        "Create a recurring transfer on a schedule",
        "transfer",
        {
            "account_id": _account(),
            "type": _str(
                "debit pulls from the user, credit pays them.", enum=["debit", "credit"]
            ),
            "network": _str("Network to use.", enum=["ach", "same-day-ach", "rtp"]),
            "amount": _str("Amount per transfer with two decimals, such as 10.00."),
            "description": _str("Description shown to the user, up to 15 characters."),
            "schedule": _obj(
                "interval_unit (week or month), interval_count, interval_execution_day, start_date."
            ),
            "user": _TRANSFER_USER,
            "ach_class": _ACH_CLASS,
            "funding_account_id": _FUNDING_ACCOUNT,
            "user_present": _bool("true if the user is initiating this in your UI."),
            "iso_currency_code": _str("Currency code; defaults to USD."),
            "test_clock_id": _TEST_CLOCK,
            "device": _obj("Device details: ip_address, user_agent."),
            "idempotency_key": _idempotency(50),
        },
        (
            "account_id",
            "type",
            "network",
            "amount",
            "description",
            "schedule",
            "user",
            "idempotency_key",
        ),
        destructive=True,
    ),
    _cap(
        "plaid.transfer_recurring_get",
        "Retrieve a recurring transfer",
        "transfer",
        {"recurring_transfer_id": _RECURRING_ID},
        ("recurring_transfer_id",),
    ),
    _cap(
        "plaid.transfer_recurring_list",
        "List recurring transfers",
        "transfer",
        {
            "start_time": _rfc3339("Earliest creation time"),
            "end_time": _rfc3339("Latest creation time"),
            "count": _count(25, 25),
            "offset": _offset(),
            "funding_account_id": _FUNDING_ACCOUNT,
        },
    ),
    _cap(
        "plaid.transfer_recurring_cancel",
        "Cancel a recurring transfer",
        "transfer",
        {"recurring_transfer_id": _RECURRING_ID},
        ("recurring_transfer_id",),
        destructive=True,
    ),
    _cap(
        "plaid.transfer_refund_create",
        "Refund all or part of a debit transfer",
        "transfer",
        {
            "transfer_id": _TRANSFER_ID,
            "amount": _str("Refund amount with two decimals, such as 10.00."),
            "idempotency_key": _idempotency(50),
        },
        ("transfer_id", "amount", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "plaid.transfer_refund_get",
        "Retrieve a refund",
        "transfer",
        {"refund_id": _REFUND_ID},
        ("refund_id",),
    ),
    _cap(
        "plaid.transfer_refund_cancel",
        "Cancel a pending refund",
        "transfer",
        {"refund_id": _REFUND_ID},
        ("refund_id",),
        destructive=True,
    ),
    _cap(
        "plaid.transfer_intent_create",
        "Create a transfer intent to run through the Transfer UI",
        "transfer",
        {
            "mode": _str(
                "PAYMENT pulls from the user, DISBURSEMENT pays them.",
                enum=["PAYMENT", "DISBURSEMENT"],
            ),
            "amount": _str("Amount with two decimals, such as 10.00."),
            "description": _str("Description shown to the user, up to 15 characters."),
            "user": _TRANSFER_USER,
            "account_id": _account(),
            "network": _str(
                "Network; defaults to same-day-ach.",
                enum=["ach", "same-day-ach", "rtp"],
            ),
            "ach_class": _ACH_CLASS,
            "origination_account_id": _str(
                "Origination account ID; default if omitted."
            ),
            "funding_account_id": _FUNDING_ACCOUNT,
            "metadata": _obj("Up to 50 string key-value pairs stored on the transfer."),
            "iso_currency_code": _str("Currency code; defaults to USD."),
            "require_guarantee": _bool("true to require a Guarantee decision."),
        },
        ("mode", "amount", "description", "user"),
        destructive=True,
    ),
    _cap(
        "plaid.transfer_intent_get",
        "Retrieve a transfer intent and its outcome",
        "transfer",
        {"transfer_intent_id": _str("Intent ID returned by transfer_intent_create.")},
        ("transfer_intent_id",),
    ),
    _cap(
        "plaid.transfer_repayment_list",
        "List Guarantee repayments",
        "transfer",
        {
            "start_date": _rfc3339("Earliest repayment time"),
            "end_date": _rfc3339("Latest repayment time"),
            "count": _count(25, 25),
            "offset": _offset(),
        },
    ),
    _cap(
        "plaid.transfer_repayment_return_list",
        "List the returns covered by a repayment",
        "transfer",
        {
            "repayment_id": _ref(
                "Repayment ID from transfer_repayment_list.",
                "plaid.transfer_repayment_list",
            ),
            "count": _count(25, 25),
            "offset": _offset(),
        },
        ("repayment_id",),
    ),
    _cap(
        "plaid.sandbox_transfer_simulate",
        "Simulate a transfer event in Sandbox",
        "transfer",
        {
            "transfer_id": _TRANSFER_ID,
            "event_type": _str(
                "Event to simulate.",
                enum=["posted", "settled", "failed", "funds_available", "returned"],
            ),
            "failure_reason": _FAILURE_REASON,
            "test_clock_id": _TEST_CLOCK,
            "webhook": _SIM_WEBHOOK,
        },
        ("transfer_id", "event_type"),
        destructive=True,
    ),
    _cap(
        "plaid.sandbox_transfer_sweep_simulate",
        "Simulate creating a sweep in Sandbox",
        "transfer",
        {"test_clock_id": _TEST_CLOCK, "webhook": _SIM_WEBHOOK},
        destructive=True,
    ),
    _cap(
        "plaid.sandbox_transfer_refund_simulate",
        "Simulate a refund event in Sandbox",
        "transfer",
        {
            "refund_id": _REFUND_ID,
            "event_type": _str(
                "Event to simulate.",
                enum=[
                    "refund.posted",
                    "refund.settled",
                    "refund.failed",
                    "refund.returned",
                ],
            ),
            "failure_reason": _FAILURE_REASON,
            "test_clock_id": _TEST_CLOCK,
            "webhook": _SIM_WEBHOOK,
        },
        ("refund_id", "event_type"),
        destructive=True,
    ),
    _cap(
        "plaid.sandbox_transfer_fire_webhook",
        "Fire a TRANSFER_EVENTS_UPDATE webhook in Sandbox",
        "transfer",
        {"webhook": _str("URL that should receive the webhook.")},
        ("webhook",),
        destructive=True,
    ),
    _cap(
        "plaid.sandbox_transfer_ledger_simulate_available",
        "Simulate pending Ledger balance becoming available in Sandbox",
        "transfer",
        {
            "ledger_id": _LEDGER_ID,
            "test_clock_id": _TEST_CLOCK,
            "webhook": _SIM_WEBHOOK,
        },
        destructive=True,
    ),
    _cap(
        "plaid.sandbox_transfer_ledger_deposit_simulate",
        "Simulate a Ledger deposit sweep event in Sandbox",
        "transfer",
        {
            "sweep_id": _SWEEP_ID,
            "event_type": _str("Event to simulate.", enum=_SWEEP_EVENT_TYPES),
            "failure_reason": _FAILURE_REASON,
        },
        ("sweep_id", "event_type"),
        destructive=True,
    ),
    _cap(
        "plaid.sandbox_transfer_ledger_withdraw_simulate",
        "Simulate a Ledger withdrawal sweep event in Sandbox",
        "transfer",
        {
            "sweep_id": _SWEEP_ID,
            "event_type": _str("Event to simulate.", enum=_SWEEP_EVENT_TYPES),
            "failure_reason": _FAILURE_REASON,
        },
        ("sweep_id", "event_type"),
        destructive=True,
    ),
    _cap(
        "plaid.sandbox_transfer_test_clock_create",
        "Create a Sandbox test clock for recurring transfers",
        "transfer",
        {"virtual_time": _rfc3339("Starting virtual time; defaults to now")},
        destructive=True,
    ),
    _cap(
        "plaid.sandbox_transfer_test_clock_advance",
        "Advance a Sandbox test clock",
        "transfer",
        {
            "test_clock_id": _TEST_CLOCK,
            "new_virtual_time": _rfc3339(
                "New virtual time, later than the current one"
            ),
        },
        ("test_clock_id", "new_virtual_time"),
        destructive=True,
    ),
    _cap(
        "plaid.sandbox_transfer_test_clock_get",
        "Retrieve a Sandbox test clock",
        "transfer",
        {"test_clock_id": _TEST_CLOCK},
        ("test_clock_id",),
    ),
    _cap(
        "plaid.sandbox_transfer_test_clock_list",
        "List Sandbox test clocks",
        "transfer",
        {
            "start_virtual_time": _rfc3339("Earliest virtual time"),
            "end_virtual_time": _rfc3339("Latest virtual time"),
            "count": _count(25, 25),
            "offset": _offset(),
        },
    ),
    _cap(
        "plaid.payment_initiation_recipient_create",
        "Create a payment recipient (UK/EU PIS)",
        "payment_initiation",
        {
            "name": _str("Recipient name, ideally 18 characters or fewer."),
            "iban": _str("Recipient IBAN. Required unless bacs is given."),
            "bacs": _obj("UK account details: {account, sort_code}."),
            "address": _obj("Recipient address: street[], city, postal_code, country."),
        },
        ("name",),
        destructive=True,
    ),
    _cap(
        "plaid.payment_initiation_recipient_get",
        "Retrieve a payment recipient",
        "payment_initiation",
        {"recipient_id": _RECIPIENT_ID},
        ("recipient_id",),
    ),
    _cap(
        "plaid.payment_initiation_recipient_list",
        "List payment recipients",
        "payment_initiation",
        {"count": _count(100, 100), "cursor": _CURSOR},
    ),
    _cap(
        "plaid.payment_initiation_reverse",
        "Refund a settled payment to the payer from your e-wallet",
        "payment_initiation",
        {
            "payment_id": _PAYMENT_ID,
            "reference": _str("Refund reference, 6 to 18 letters, numbers or spaces."),
            "amount": _PI_AMOUNT,
            "counterparty_date_of_birth": _date("Payer date of birth"),
            "counterparty_address": _obj(
                "Payer address: street[], city, postal_code, country."
            ),
            "idempotency_key": _idempotency(128),
        },
        ("payment_id", "reference", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "plaid.payment_initiation_consent_create",
        "Create a payment consent for variable recurring payments",
        "payment_initiation",
        {
            "recipient_id": _RECIPIENT_ID,
            "reference": _str(
                "Consent reference, up to 18 letters, numbers or spaces."
            ),
            "constraints": _obj(
                "Limits: valid_date_time, max_payment_amount, periodic_amounts."
            ),
            "scopes": _strs("Consent scopes.", enum=["ME_TO_ME", "EXTERNAL"]),
            "type": _str("Consent use case.", enum=["SWEEPING", "COMMERCIAL"]),
            "payer_details": _obj("Payer name, account numbers and address."),
        },
        ("recipient_id", "reference", "constraints"),
        destructive=True,
    ),
    _cap(
        "plaid.payment_initiation_consent_get",
        "Retrieve a payment consent",
        "payment_initiation",
        {"consent_id": _CONSENT_ID},
        ("consent_id",),
    ),
    _cap(
        "plaid.payment_initiation_consent_revoke",
        "Revoke a payment consent",
        "payment_initiation",
        {"consent_id": _CONSENT_ID},
        ("consent_id",),
        destructive=True,
    ),
    _cap(
        "plaid.payment_initiation_consent_execute",
        "Make a payment under an authorised payment consent",
        "payment_initiation",
        {
            "consent_id": _CONSENT_ID,
            "amount": _PI_AMOUNT,
            "reference": _str(
                "Payment reference, up to 18 letters, numbers or spaces."
            ),
            "scope": _str("Consent scope to use.", enum=["ME_TO_ME", "EXTERNAL"]),
            "processing_mode": _str(
                "IMMEDIATE (default) or ASYNC processing.", enum=["ASYNC", "IMMEDIATE"]
            ),
            "idempotency_key": _idempotency(128),
        },
        ("consent_id", "amount", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "plaid.sandbox_payment_simulate",
        "Simulate a payment status change in Sandbox",
        "payment_initiation",
        {
            "payment_id": _PAYMENT_ID,
            "status": _str("Status to set, such as PAYMENT_STATUS_EXECUTED."),
            "webhook": _str("URL that should receive the status webhook."),
        },
        ("payment_id", "status", "webhook"),
        destructive=True,
    ),
    _cap(
        "plaid.wallet_create",
        "Create an e-wallet",
        "wallet",
        {"iso_currency_code": _str("Wallet currency.", enum=["GBP", "EUR"])},
        ("iso_currency_code",),
        destructive=True,
    ),
    _cap(
        "plaid.wallet_get",
        "Retrieve an e-wallet's balance and account numbers",
        "wallet",
        {"wallet_id": _WALLET_ID},
        ("wallet_id",),
    ),
    _cap(
        "plaid.wallet_list",
        "List e-wallets",
        "wallet",
        {
            "iso_currency_code": _str(
                "Only wallets in this currency.", enum=["GBP", "EUR"]
            ),
            "cursor": _CURSOR,
            "count": _count(20, 10),
        },
    ),
    _cap(
        "plaid.wallet_transaction_execute",
        "Pay out from an e-wallet to a counterparty",
        "wallet",
        {
            "wallet_id": _WALLET_ID,
            "counterparty": _obj(
                "Payee: name and numbers (bacs or international iban)."
            ),
            "amount": _obj("Amount object: iso_currency_code and value as a number."),
            "reference": _str("Payment reference, 6 to 18 letters, numbers or spaces."),
            "originating_fund_source": _obj(
                "Original fund source, when local regulation requires it."
            ),
            "idempotency_key": _idempotency(128),
        },
        ("wallet_id", "counterparty", "amount", "reference", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "plaid.wallet_transaction_get",
        "Retrieve an e-wallet transaction",
        "wallet",
        {
            "transaction_id": _ref(
                "Transaction ID from wallet_transaction_list.",
                "plaid.wallet_transaction_list",
            )
        },
        ("transaction_id",),
    ),
    _cap(
        "plaid.wallet_transaction_list",
        "List an e-wallet's transactions",
        "wallet",
        {
            "wallet_id": _WALLET_ID,
            "cursor": _CURSOR,
            "count": _count(200, 10),
            "start_time": _rfc3339("Earliest transaction time"),
            "end_time": _rfc3339("Latest transaction time"),
        },
        ("wallet_id",),
    ),
]
_APPLICATION_ID = _ref(
    "Application ID from list_item_applications.", "plaid.list_item_applications"
)
_ISSUE_WEBHOOK = _str("URL that should receive issue status webhooks.")
_USER_ID = _str("Plaid user ID returned by user_create.")
_USER_TOKEN = _str(
    "Legacy user token from user_create; use user_id on newer integrations."
)
_CLIENT_USER_ID = _str("Your own ID for the end user, as sent to Plaid earlier.")
_ITEM_IDS = _strs("Item IDs, as returned by get_item or user_items_get.")
_ASSET_REPORT_TOKEN = _str("asset_report_token returned by asset_report_create.")
_AUDIT_COPY_TOKEN = _str("Audit copy token you previously shared with an auditor.")
_ASSETS_WEBHOOK = _str("URL that should receive Assets webhooks for this report.")
_ASSETS_USER = _obj(
    "Borrower details to add to the report: name, ssn, phone_number, email."
)
_CLIENT_REPORT_ID = _str(
    "Your own reference for the report, such as a loan application ID."
)
_TEMPLATE_ID = _str("Identity Verification template ID from the Plaid Dashboard.")
_IDV_ID = _ref(
    "Identity Verification ID from identity_verification_list.",
    "plaid.identity_verification_list",
)
_IDV_USER = _obj(
    "Known user details: email_address, phone_number, date_of_birth, name, address."
)
_SCREENING_STATUS = _str(
    "Screening review status.", enum=["rejected", "pending_review", "cleared"]
)
_ASSIGNEE = _ref(
    "Dashboard user ID from dashboard_user_list.", "plaid.dashboard_user_list"
)
_HITS_CONFIRMED = _strs("Hit IDs from the hit list to mark as true matches.")
_HITS_DISMISSED = _strs("Hit IDs from the hit list to mark as false positives.")
_RESET_FIELDS = _strs("Fields to clear back to null.", enum=["assignee"])
_INDIVIDUAL_PROGRAM = _ref(
    "Individual program ID from watchlist_screening_individual_program_list.",
    "plaid.watchlist_screening_individual_program_list",
)
_INDIVIDUAL_SCREENING = _ref(
    "Screening ID from watchlist_screening_individual_list.",
    "plaid.watchlist_screening_individual_list",
)
_INDIVIDUAL_TERMS = _obj(
    "Search terms: watchlist_program_id, legal_name, date_of_birth, document_number, country."
)
_ENTITY_PROGRAM = _ref(
    "Entity program ID from watchlist_screening_entity_program_list.",
    "plaid.watchlist_screening_entity_program_list",
)
_ENTITY_SCREENING = _ref(
    "Screening ID from watchlist_screening_entity_list.",
    "plaid.watchlist_screening_entity_list",
)
_ENTITY_TERMS = _obj(
    "Search terms: entity_watchlist_program_id, legal_name and optional contact fields."
)
_PROTECT_USER_ID = _str("Plaid user ID; send this or client_user_id.")
_PROTECT_CLIENT_USER_ID = _str("Your own end-user ID; send this or user_id.")
_PHONE = _str("End user's phone number in E.164 format, such as +14155550123.")


def _paged(id_key: str, id_schema: dict) -> dict:
    return {id_key: id_schema, "cursor": _CURSOR}


def _screening_caps(kind: str) -> list:
    if kind == "individual":
        label, id_key, program_key = (
            "individual",
            "watchlist_screening_id",
            "watchlist_program_id",
        )
        screening, program, terms = (
            _INDIVIDUAL_SCREENING,
            _INDIVIDUAL_PROGRAM,
            _INDIVIDUAL_TERMS,
        )
    else:
        label, id_key = "entity", "entity_watchlist_screening_id"
        program_key = "entity_watchlist_program_id"
        screening, program, terms = _ENTITY_SCREENING, _ENTITY_PROGRAM, _ENTITY_TERMS
    prefix = f"plaid.watchlist_screening_{kind}"
    return [
        _cap(
            f"{prefix}_create",
            f"Screen an {label} against watchlists"
            if kind == "entity"
            else "Screen a person against watchlists",
            "monitor",
            {"search_terms": terms, "client_user_id": _CLIENT_USER_ID},
            ("search_terms",),
            destructive=True,
        ),
        _cap(
            f"{prefix}_get",
            f"Retrieve an {label} watchlist screening",
            "monitor",
            {id_key: screening},
            (id_key,),
        ),
        _cap(
            f"{prefix}_update",
            f"Update an {label} watchlist screening's terms, status or assignee",
            "monitor",
            {
                id_key: screening,
                "search_terms": terms,
                "assignee": _ASSIGNEE,
                "status": _SCREENING_STATUS,
                "client_user_id": _CLIENT_USER_ID,
                "reset_fields": _RESET_FIELDS,
            },
            (id_key,),
            destructive=True,
        ),
        _cap(
            f"{prefix}_list",
            f"List {label} watchlist screenings in a program",
            "monitor",
            {
                program_key: program,
                "client_user_id": _CLIENT_USER_ID,
                "status": _SCREENING_STATUS,
                "assignee": _ASSIGNEE,
                "cursor": _CURSOR,
            },
            (program_key,),
        ),
        _cap(
            f"{prefix}_history_list",
            f"List the change history of an {label} screening",
            "monitor",
            _paged(id_key, screening),
            (id_key,),
        ),
        _cap(
            f"{prefix}_hit_list",
            f"List watchlist hits for an {label} screening",
            "monitor",
            _paged(id_key, screening),
            (id_key,),
        ),
        _cap(
            f"{prefix}_review_create",
            f"Confirm or dismiss hits on an {label} screening",
            "monitor",
            {
                id_key: screening,
                "confirmed_hits": _HITS_CONFIRMED,
                "dismissed_hits": _HITS_DISMISSED,
                "comment": _str("Reviewer comment to store with the review."),
            },
            (id_key,),
            destructive=True,
        ),
        _cap(
            f"{prefix}_review_list",
            f"List reviews of an {label} screening",
            "monitor",
            _paged(id_key, screening),
            (id_key,),
        ),
        _cap(
            f"{prefix}_program_get",
            f"Retrieve an {label} watchlist screening program",
            "monitor",
            {program_key: program},
            (program_key,),
        ),
        _cap(
            f"{prefix}_program_list",
            f"List {label} watchlist screening programs",
            "monitor",
            {"cursor": _CURSOR},
        ),
    ]


def _user_handle() -> dict:
    return {"user_id": _USER_ID, "user_token": _USER_TOKEN}


CAPABILITIES += [
    _cap(
        "plaid.unlink_item_application",
        "Disconnect an application from the Item",
        "item_management",
        {"application_id": _APPLICATION_ID},
        ("application_id",),
        destructive=True,
    ),
    _cap(
        "plaid.update_item_application_scopes",
        "Change which products and accounts an application can access",
        "item_management",
        {
            "application_id": _APPLICATION_ID,
            "scopes": _obj("Access granted: product_access, accounts, new_accounts."),
            "context": _str("Where the change happens.", enum=["ENROLLMENT", "PORTAL"]),
            "state": _str("OAuth state sent to the partner; required for ENROLLMENT."),
        },
        ("application_id", "scopes", "context"),
        destructive=True,
    ),
    _cap(
        "plaid.sandbox_seed_item_application",
        "Connect an application to the Sandbox Item for Permissions Manager tests",
        "sandbox",
        {
            "application_id": _str(
                "Application ID to connect, from the Plaid Dashboard."
            )
        },
        ("application_id",),
        destructive=True,
    ),
    _cap(
        "plaid.exchange_link_correlation_id",
        "Exchange an OAuth redirect link_correlation_id for its Link token",
        "link",
        {
            "link_correlation_id": _str(
                "link_correlation_id from the OAuth redirect URI callback."
            )
        },
        ("link_correlation_id",),
    ),
    _cap(
        "plaid.sandbox_select_oauth_accounts",
        "Save account choices for a Sandbox Platypus OAuth connection",
        "sandbox",
        {
            "oauth_state_id": _str("oauth_state_id from the Sandbox OAuth redirect."),
            "accounts": _strs(
                "Account IDs the user picked on the Platypus OAuth page."
            ),
        },
        ("oauth_state_id", "accounts"),
        destructive=True,
    ),
    _cap(
        "plaid.issues_search",
        "Find a known connection issue for an Item or Link session",
        "accounts",
        {
            "item_id": _str("Item ID, as returned by get_item."),
            "link_session_id": _str("Link session ID from Link or get_link_token."),
            "link_session_request_id": _str("request_id of the Link session to check."),
        },
    ),
    _cap(
        "plaid.issues_get",
        "Retrieve a connection issue",
        "accounts",
        {"issue_id": _str("Issue ID returned by issues_search.")},
        ("issue_id",),
    ),
    _cap(
        "plaid.issues_subscribe",
        "Get a webhook when a connection issue changes status",
        "webhooks",
        {
            "issue_id": _str("Issue ID returned by issues_search."),
            "webhook": _ISSUE_WEBHOOK,
        },
        ("issue_id", "webhook"),
        destructive=True,
    ),
    _cap(
        "plaid.institution_issues_get",
        "Retrieve a known institution issue",
        "accounts",
        {"issue_id": _str("KI- or INC- issue ID from institution_issues_list.")},
        ("issue_id",),
    ),
    _cap(
        "plaid.institution_issues_list",
        "List high-severity issues at an institution",
        "accounts",
        {
            "institution_id": _ref(
                "Institution ID from list_institutions.", "plaid.list_institutions"
            )
        },
        ("institution_id",),
    ),
    _cap(
        "plaid.institution_issues_match",
        "Match an Item, account, request or Link session to institution issues",
        "accounts",
        {
            "identifier_type": _str(
                "Kind of identifier sent.",
                enum=["ITEM_ID", "REQUEST_ID", "LINK_SESSION_ID", "ACCOUNT_ID"],
            ),
            "identifier": _str(
                "The Item, request, Link session or account ID to match."
            ),
        },
        ("identifier_type", "identifier"),
    ),
    _cap(
        "plaid.institution_issues_subscribe",
        "Get a webhook when an institution issue is resolved",
        "webhooks",
        {
            "issue_id": _str("KI- or INC- issue ID from institution_issues_list."),
            "webhook": _ISSUE_WEBHOOK,
        },
        ("issue_id", "webhook"),
        destructive=True,
    ),
    _cap(
        "plaid.institution_issues_unsubscribe",
        "Stop webhooks for an institution issue",
        "webhooks",
        {"issue_id": _str("KI- or INC- issue ID you subscribed to.")},
        ("issue_id",),
        destructive=True,
    ),
    _cap(
        "plaid.get_network_status",
        "Check whether Plaid has a returning-user profile for a phone number",
        "identity",
        {
            "phone_number": _PHONE,
            "template_id": _str("Layer template ID from the Plaid Dashboard."),
        },
        ("phone_number",),
    ),
    _cap(
        "plaid.get_profile_network_status",
        "Check whether Plaid has a matching profile for a phone number",
        "identity",
        {"phone_number": _PHONE},
        ("phone_number",),
    ),
    _cap(
        "plaid.cashflow_report_get",
        "Retrieve the Item's Cashflow Report transactions, paged",
        "transactions",
        {
            "days_requested": _int("Days of history to cover.", minimum=1, maximum=730),
            "count": _count(500, 100),
            "cursor": _str(
                "next_cursor from a previous call; empty on the first call."
            ),
            "account_ids": _filter_accounts(),
        },
        ("days_requested",),
    ),
    _cap(
        "plaid.cashflow_report_transactions_get",
        "Page through the transactions in the Item's Cashflow Report",
        "transactions",
        {
            "count": _count(500, 100),
            "cursor": _str(
                "next_cursor from a previous call; empty on the first call."
            ),
            "account_ids": _filter_accounts(),
        },
    ),
    _cap(
        "plaid.cashflow_report_insights_get",
        "Retrieve cash flow insights from the Item's Cashflow Report",
        "transactions",
    ),
    _cap(
        "plaid.cashflow_report_refresh",
        "Rebuild the Item's Cashflow Report with fresh data",
        "transactions_manage",
        {"days_requested": _int("Days of history to cover.", minimum=1, maximum=730)},
        ("days_requested",),
        destructive=True,
    ),
    _cap(
        "plaid.transactions_rules_create",
        "Create a rule that recategorizes a user's matching transactions",
        "transactions_manage",
        {
            "client_user_id": _CLIENT_USER_ID,
            "pfc_primary_category": _str("Primary personal finance category to apply."),
            "pfc_detailed_category": _str(
                "Detailed personal finance category to apply."
            ),
            "rule_details": _obj(
                "Match: field (TRANSACTION_ID or MERCHANT_NAME), type, query."
            ),
        },
        (
            "client_user_id",
            "pfc_primary_category",
            "pfc_detailed_category",
            "rule_details",
        ),
        destructive=True,
    ),
    _cap(
        "plaid.transactions_rules_list",
        "List a user's transaction category rules",
        "transactions",
        {"client_user_id": _CLIENT_USER_ID},
        ("client_user_id",),
    ),
    _cap(
        "plaid.transactions_rules_remove",
        "Delete a transaction category rule",
        "transactions_manage",
        {
            "client_user_id": _CLIENT_USER_ID,
            "rule_id": _str("Rule ID from transactions_rules_list."),
        },
        ("client_user_id", "rule_id"),
        destructive=True,
    ),
    _cap(
        "plaid.transactions_user_insights_get",
        "Retrieve insights built from a user's enriched transactions",
        "transactions",
        {"client_user_id": _CLIENT_USER_ID},
        ("client_user_id",),
    ),
    _cap(
        "plaid.transfer_return_recover",
        "Record money recovered after a transfer was returned",
        "transfer",
        {
            "transfer_id": _TRANSFER_ID,
            "amount": _str("Amount recovered as a decimal string, such as 10.00."),
            "idempotency_key": _idempotency(50),
        },
        ("transfer_id", "amount", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "plaid.asset_report_create",
        "Create an Asset Report for the Item",
        "assets",
        {
            "days_requested": _int(
                "Days of history to include.", minimum=0, maximum=731
            ),
            "client_report_id": _CLIENT_REPORT_ID,
            "webhook": _ASSETS_WEBHOOK,
            "include_fast_report": _bool(
                "Also build a quick report without transactions."
            ),
            "products": _strs("Extra data to include.", enum=["investments"]),
            "add_ons": _strs(
                "Add-ons to include.", enum=["investments", "fast_assets"]
            ),
            "user": _ASSETS_USER,
            "require_all_items": _bool(
                "Fail the report if any Item fails; default true."
            ),
        },
        ("days_requested",),
        destructive=True,
    ),
    _cap(
        "plaid.asset_report_get",
        "Retrieve a finished Asset Report",
        "assets",
        {
            "asset_report_token": _ASSET_REPORT_TOKEN,
            "include_insights": _bool("Include merchant and category insights."),
            "fast_report": _bool(
                "Fetch the fast version created with include_fast_report."
            ),
            "days_to_include": _int(
                "Limit history to this many days.", minimum=0, maximum=731
            ),
        },
        ("asset_report_token",),
    ),
    _cap(
        "plaid.asset_report_refresh",
        "Create a new Asset Report from an existing one with fresh data",
        "assets",
        {
            "asset_report_token": _ASSET_REPORT_TOKEN,
            "days_requested": _int(
                "Days of history; defaults to the original report's value.",
                minimum=0,
                maximum=731,
            ),
            "client_report_id": _CLIENT_REPORT_ID,
            "webhook": _ASSETS_WEBHOOK,
            "user": _ASSETS_USER,
        },
        ("asset_report_token",),
        destructive=True,
    ),
    _cap(
        "plaid.asset_report_filter",
        "Create a copy of an Asset Report without some accounts",
        "assets",
        {
            "asset_report_token": _ASSET_REPORT_TOKEN,
            "account_ids_to_exclude": {
                **_account_ids(),
                "description": "Account IDs from get_accounts to leave out of the copy.",
            },
        },
        ("asset_report_token", "account_ids_to_exclude"),
        destructive=True,
    ),
    _cap(
        "plaid.asset_report_remove",
        "Delete an Asset Report and revoke its audit copies",
        "assets",
        {"asset_report_token": _ASSET_REPORT_TOKEN},
        ("asset_report_token",),
        destructive=True,
    ),
    _cap(
        "plaid.asset_report_audit_copy_remove",
        "Revoke an auditor's access to an Asset Report audit copy",
        "assets",
        {"audit_copy_token": _AUDIT_COPY_TOKEN},
        ("audit_copy_token",),
        destructive=True,
    ),
    _cap(
        "plaid.credit_audit_copy_token_remove",
        "Revoke an Asset or Income Report audit copy token",
        "assets",
        {"audit_copy_token": _AUDIT_COPY_TOKEN},
        ("audit_copy_token",),
        destructive=True,
    ),
    _cap(
        "plaid.user_create",
        "Create a Plaid user for user-based products",
        "users",
        {
            "client_user_id": _str("Your own unique ID for the user, up to 128 chars."),
            "identity": _obj(
                "User identity: name, date_of_birth, emails, phone_numbers, addresses."
            ),
            "end_customer": _str("Your end customer's ID, for CRA resellers."),
            "with_upgraded_user": _bool(
                "Opt older integrations into the new user API."
            ),
        },
        ("client_user_id",),
        destructive=True,
    ),
    _cap(
        "plaid.user_get",
        "Retrieve a Plaid user and their identity details",
        "users",
        {"user_id": _USER_ID},
        ("user_id",),
    ),
    _cap(
        "plaid.user_update",
        "Update a Plaid user's identity details",
        "users",
        {
            **_user_handle(),
            "identity": _obj(
                "User identity: name, date_of_birth, emails, phone_numbers, addresses."
            ),
        },
        ("identity",),
        destructive=True,
    ),
    _cap(
        "plaid.user_remove",
        "Delete a Plaid user and its associated Items",
        "users",
        _user_handle(),
        destructive=True,
    ),
    _cap(
        "plaid.user_identity_remove",
        "Erase a Plaid user's stored identity details",
        "users",
        {"user_id": _USER_ID},
        ("user_id",),
        destructive=True,
    ),
    _cap(
        "plaid.user_products_terminate",
        "End billing for a user's user-based products",
        "users",
        {
            "user_id": _USER_ID,
            "reason_code": _str(
                "Why the products are ending.", enum=_TERMINATE_REASONS
            ),
            "reason_note": _str("Extra context for the reason; no personal data."),
        },
        ("user_id", "reason_code"),
        destructive=True,
    ),
    _cap(
        "plaid.user_items_get",
        "List the Items associated with a Plaid user",
        "users",
        _user_handle(),
    ),
    _cap(
        "plaid.user_items_associate",
        "Associate Items with a Plaid user",
        "users",
        {"user_id": _USER_ID, "item_ids": _ITEM_IDS},
        ("user_id", "item_ids"),
        destructive=True,
    ),
    _cap(
        "plaid.user_items_remove",
        "Remove Items from a Plaid user",
        "users",
        {**_user_handle(), "item_ids": _ITEM_IDS},
        ("item_ids",),
        destructive=True,
    ),
    _cap(
        "plaid.user_third_party_token_remove",
        "Revoke a third-party user token",
        "users",
        {"third_party_user_token": _str("Third-party user token to revoke.")},
        ("third_party_user_token",),
        destructive=True,
    ),
    _cap(
        "plaid.user_transactions_refresh",
        "Refresh transactions on all of a user's Items",
        "users",
        {"user_id": _USER_ID},
        ("user_id",),
        destructive=True,
    ),
    _cap(
        "plaid.user_financial_data_refresh",
        "Refresh financial data on all of a user's Items",
        "users",
        {"user_id": _USER_ID},
        ("user_id",),
        destructive=True,
    ),
    _cap(
        "plaid.credit_sessions_get",
        "List a user's Link sessions and their results",
        "users",
        _user_handle(),
    ),
    _cap(
        "plaid.sandbox_user_reset_login",
        "Force a Sandbox user's Items into a login-required state",
        "users",
        {
            **_user_handle(),
            "item_ids": _strs(
                "Item IDs to reset; all of the user's Items when omitted."
            ),
        },
        destructive=True,
    ),
    _cap(
        "plaid.sandbox_user_fire_webhook",
        "Fire a test user webhook in Sandbox",
        "users",
        {
            **_user_handle(),
            "webhook_type": _str("Webhook type to fire.", enum=["CHECK_REPORT"]),
            "webhook_code": _str(
                "Webhook code to fire.",
                enum=[
                    "USER_CHECK_REPORT_READY",
                    "USER_CHECK_REPORT_FAILED",
                    "CHECK_REPORT_READY",
                    "CHECK_REPORT_FAILED",
                ],
            ),
            "webhook": _str("URL that should receive the test webhook."),
        },
        ("webhook", "webhook_code", "webhook_type"),
        destructive=True,
    ),
    _cap(
        "plaid.credit_bank_income_get",
        "Retrieve a user's bank income report",
        "income",
        {**_user_handle(), "count": _int("Number of reports to return.", minimum=1)},
    ),
    _cap(
        "plaid.credit_payroll_income_get",
        "Retrieve a user's payroll income data",
        "income",
        {**_user_handle(), "item_ids": _strs("Only these payroll Item IDs.")},
    ),
    _cap(
        "plaid.credit_payroll_income_risk_signals_get",
        "Retrieve fraud signals for a user's uploaded payroll documents",
        "income",
        _user_handle(),
    ),
    _cap(
        "plaid.credit_payroll_income_refresh",
        "Refresh a user's digital payroll income data",
        "income",
        {
            **_user_handle(),
            "item_ids": _strs("Only refresh these payroll Item IDs."),
            "webhook": _str("URL that should receive the refresh webhook."),
        },
        destructive=True,
    ),
    _cap(
        "plaid.credit_payroll_income_parsing_config_update",
        "Choose which analyses run on a user's uploaded income documents",
        "income",
        {
            **_user_handle(),
            "item_id": _str("Document income Item ID from the income webhook."),
            "parsing_config": _strs("Analyses to run.", enum=["ocr", "risk_signals"]),
        },
        ("parsing_config",),
        destructive=True,
    ),
    _cap(
        "plaid.credit_bank_statements_uploads_get",
        "Retrieve data parsed from a user's uploaded bank statements",
        "income",
        {**_user_handle(), "item_ids": _strs("Only these bank statement Item IDs.")},
    ),
    _cap(
        "plaid.credit_employment_get",
        "Retrieve a user's employment summary",
        "income",
        _user_handle(),
    ),
    _cap(
        "plaid.credit_bank_employment_get",
        "Retrieve employment reports derived from a user's bank data",
        "income",
        {"user_token": _str("User token returned by user_create.")},
        ("user_token",),
    ),
    _cap(
        "plaid.sandbox_income_fire_webhook",
        "Fire a test Income webhook in Sandbox",
        "income",
        {
            "item_id": _str("Income Item ID to include in the webhook."),
            "user_id": _USER_ID,
            "webhook": _str("URL that should receive the test webhook."),
            "webhook_code": _str(
                "Webhook code to fire.",
                enum=[
                    "INCOME_VERIFICATION",
                    "USER_INCOME_VERIFICATION",
                    "INCOME_VERIFICATION_RISK_SIGNALS",
                    "USER_INCOME_VERIFICATION_RISK_SIGNALS",
                ],
            ),
            "verification_status": _str(
                "Status to report; required for the verification codes.",
                enum=[
                    "VERIFICATION_STATUS_PROCESSING_COMPLETE",
                    "VERIFICATION_STATUS_PROCESSING_FAILED",
                    "VERIFICATION_STATUS_DOCUMENT_REJECTED",
                ],
            ),
        },
        ("item_id", "webhook", "webhook_code"),
        destructive=True,
    ),
    _cap(
        "plaid.identity_verification_create",
        "Start an Identity Verification for a user",
        "identity_verification",
        {
            "template_id": _TEMPLATE_ID,
            "client_user_id": _str("Your own end-user ID; send this or user_id."),
            "user_id": _str(
                "Plaid user ID from user_create; send this or client_user_id."
            ),
            "gave_consent": _bool(
                "Whether the user already agreed to your data policy."
            ),
            "is_shareable": _bool(
                "Whether Plaid should return a shareable verification URL."
            ),
            "language": _str(
                "Language shown to the user.",
                enum=["en-US", "es-ES", "es-US", "fr-CA", "ja-JP", "pt-BR", "pt-PT"],
            ),
            "user": _IDV_USER,
            "is_idempotent": _bool(
                "Return the existing session instead of failing on repeat."
            ),
        },
        ("template_id", "gave_consent", "is_shareable"),
        destructive=True,
    ),
    _cap(
        "plaid.identity_verification_get",
        "Retrieve an Identity Verification",
        "identity_verification",
        {"identity_verification_id": _IDV_ID},
        ("identity_verification_id",),
    ),
    _cap(
        "plaid.identity_verification_list",
        "List a user's Identity Verifications for a template",
        "identity_verification",
        {
            "template_id": _TEMPLATE_ID,
            "client_user_id": _str("Your own end-user ID; send this or user_id."),
            "user_id": _str(
                "Plaid user ID from user_create; send this or client_user_id."
            ),
            "cursor": _CURSOR,
        },
        ("template_id",),
    ),
    _cap(
        "plaid.identity_verification_retry",
        "Let a user retry an Identity Verification",
        "identity_verification",
        {
            "client_user_id": _str(
                "Your own end-user ID used on the original attempt."
            ),
            "template_id": _TEMPLATE_ID,
            "strategy": _str(
                "Which steps the retry repeats.",
                enum=["reset", "incomplete", "infer", "custom"],
            ),
            "user": _IDV_USER,
            "steps": _obj(
                "For custom: verify_sms, kyc_check, documentary_verification, selfie_check."
            ),
            "is_shareable": _bool(
                "Whether Plaid should return a shareable verification URL."
            ),
        },
        ("client_user_id", "template_id", "strategy"),
        destructive=True,
    ),
    _cap(
        "plaid.identity_verification_autofill_create",
        "Prefill an Identity Verification with data Plaid already holds",
        "identity_verification",
        {"identity_verification_id": _IDV_ID},
        ("identity_verification_id",),
        destructive=True,
    ),
    _cap(
        "plaid.business_verification_create",
        "Start a Business Verification (KYB) for a business",
        "identity_verification",
        {
            "client_user_id": _str("Your own ID for the business."),
            "business": _obj(
                "Business details: name, address, website, phone_number, email_address."
            ),
        },
        ("client_user_id",),
        destructive=True,
    ),
    _cap(
        "plaid.business_verification_get",
        "Retrieve a Business Verification",
        "identity_verification",
        {
            "business_verification_id": _str(
                "Business verification ID returned by business_verification_create."
            )
        },
        ("business_verification_id",),
    ),
    *_screening_caps("individual"),
    *_screening_caps("entity"),
    _cap(
        "plaid.dashboard_user_get",
        "Retrieve a Plaid Dashboard user, such as a screening reviewer",
        "monitor",
        {"dashboard_user_id": _ASSIGNEE},
        ("dashboard_user_id",),
    ),
    _cap(
        "plaid.dashboard_user_list",
        "List Plaid Dashboard users",
        "monitor",
        {"cursor": _CURSOR},
    ),
    _cap(
        "plaid.protect_compute",
        "Compute a Protect Trust Index score for a user",
        "protect",
        {
            "model": _str("Trust Index model name, such as ti-link-session-3."),
            "user_id": _PROTECT_USER_ID,
            "client_user_id": _PROTECT_CLIENT_USER_ID,
            "model_inputs": _obj(
                "Model inputs: link (for link-session models) or device."
            ),
        },
        ("model",),
    ),
    _cap(
        "plaid.protect_user_insights_get",
        "Retrieve a user's latest Protect score and fraud reports",
        "protect",
        {"user_id": _PROTECT_USER_ID, "client_user_id": _PROTECT_CLIENT_USER_ID},
    ),
    _cap(
        "plaid.protect_report_create",
        "Report a fraud or risk incident to Plaid Protect",
        "protect",
        {
            "report_type": _str(
                "Kind of incident.",
                enum=[
                    "USER_ACCOUNT_TAKEOVER",
                    "FALSE_IDENTITY",
                    "STOLEN_IDENTITY",
                    "SYNTHETIC_IDENTITY",
                    "MULTIPLE_USER_ACCOUNTS",
                    "SCAM_VICTIM",
                    "BANK_ACCOUNT_TAKEOVER",
                    "BANK_CONNECTION_REVOKED",
                    "CARD_TESTING",
                    "UNAUTHORIZED_TRANSACTION",
                    "CARD_CHARGEBACK",
                    "ACH_RETURN",
                    "DISPUTE",
                    "FIRST_PARTY_FRAUD",
                    "MISSED_PAYMENT",
                    "LOAN_STACKING",
                    "MONEY_LAUNDERING",
                    "NO_FRAUD",
                    "OTHER",
                ],
            ),
            "report_confidence": _str(
                "How sure you are.", enum=["CONFIRMED", "SUSPECTED"]
            ),
            "report_source": _str(
                "Who found the incident.",
                enum=[
                    "INTERNAL_REVIEW",
                    "USER_SELF_REPORTED",
                    "BANK_FEEDBACK",
                    "NETWORK_FEEDBACK",
                    "AUTOMATED_SYSTEM",
                    "THIRD_PARTY_ALERT",
                    "OTHER",
                ],
            ),
            "user_id": _str("Plaid user ID the incident relates to."),
            "incident_event": _obj(
                "Linked event: protect_event_id, link_session_id, item_id, time, amount."
            ),
            "bank_account": _obj(
                "Bank account: account_id or account and routing numbers."
            ),
            "ach_return_code": _str(
                "ACH return code such as R01; required for ACH_RETURN."
            ),
            "notes": _str("Extra context for the report; no personal data."),
        },
        ("report_type", "report_confidence", "report_source"),
        destructive=True,
    ),
    _cap(
        "plaid.protect_cash_advance_decision_create",
        "Record a cash advance approval or decline for Protect scoring",
        "protect",
        {
            "user_id": _PROTECT_USER_ID,
            "client_user_id": _PROTECT_CLIENT_USER_ID,
            "decision": _str("Decision outcome.", enum=["APPROVED", "DECLINED"]),
            "decision_time": _rfc3339("When the decision was made"),
            "is_taken": _bool(
                "Whether the user took the advance; required when approved."
            ),
            "client_advance_id": _str(
                "Your advance ID; required when is_taken is true."
            ),
            "advance_type": _str("First or repeat advance.", enum=["FIRST", "REPEAT"]),
            "previous_advance_count": _int("Advances the user took before.", minimum=0),
            "cash_advance": _obj(
                "Advance details: amount_approved, amount_due, due_date."
            ),
        },
        ("decision", "decision_time"),
        destructive=True,
    ),
    _cap(
        "plaid.protect_cash_advance_repayment_create",
        "Record a cash advance repayment for Protect scoring",
        "protect",
        {
            "user_id": _PROTECT_USER_ID,
            "client_user_id": _PROTECT_CLIENT_USER_ID,
            "client_advance_id": _str("Your advance ID, as sent with the decision."),
            "status": _str(
                "Repayment status.", enum=["REPAID", "PARTIAL_PAYMENT", "UNPAID"]
            ),
            "repayment": _obj("Repayment details: amount_paid, amount_due, due_date."),
            "repayment_time": _rfc3339("When the repayment happened"),
        },
        ("client_advance_id", "status", "repayment"),
        destructive=True,
    ),
    _cap(
        "plaid.ewa_report_get",
        "Retrieve the Item's earned wage access risk scores",
        "protect",
    ),
    _cap(
        "plaid.cash_advance_income_insights_get",
        "Retrieve a user's next pay date and income streams for cash advances",
        "protect",
        {"user_id": _USER_ID},
        ("user_id",),
    ),
]
