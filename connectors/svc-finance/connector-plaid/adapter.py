"""Plaid provider adapter — pure business logic, no gRPC or protobuf.

Capability map:
    plaid.get_accounts      -> POST /accounts/get
    plaid.get_balances      -> POST /accounts/balance/get
    plaid.get_transactions  -> POST /transactions/get

Notes:
    - Auth: every Plaid call is a POST with ``client_id`` + ``secret`` in the
      body; item-scoped calls also carry an ``access_token``.
    - 400 responses include an ``error_code`` discriminator. We subclass
      HTTPClient to map ``INVALID_API_KEYS`` / ``INVALID_ACCESS_TOKEN`` /
      ``ITEM_LOGIN_REQUIRED`` onto INVALID_TOKEN (instead of the default
      BAD_REQUEST) so callers can trigger a re-auth flow, and
      ``PRODUCT_NOT_READY`` onto a retryable UPSTREAM_ERROR so callers poll.
    - Client-level endpoints (institutions, transfer and payment records,
      wallets, sandbox simulators) go through ``_app_call``, which leaves the
      Item ``access_token`` out of the body. ``create_link_token`` only adds
      it for update mode, since its presence switches Link into update mode.
    - Money movers require an ``idempotency_key`` in their schema so retries
      reuse the caller's key: 50 chars max on Transfer, 128 on Payment
      Initiation and wallets. A direct caller that skips schema validation
      still gets a UUID4.
"""

import uuid
from typing import Optional

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
    probe_verify,
)

IDEMPOTENCY_KEY_MAX = 50
PAYMENT_IDEMPOTENCY_KEY_MAX = 128


class _PlaidHTTPClient(HTTPClient):
    """HTTPClient that promotes Plaid auth-style 400s to INVALID_TOKEN."""

    _AUTH_ERROR_CODES = {
        "INVALID_API_KEYS",
        "INVALID_ACCESS_TOKEN",
        "ITEM_LOGIN_REQUIRED",
    }

    def _classify_response(self, resp, extra_ok=None):
        if resp.status_code == 400:
            try:
                body = resp.json()
            except ValueError:
                body = {}
            error_code = body.get("error_code") or ""
            error_message = body.get("error_message") or resp.text
            if error_code in self._AUTH_ERROR_CODES:
                return ExecutionError(INVALID_TOKEN, error_message)
            if error_code == "PRODUCT_NOT_READY":
                return ExecutionError(UPSTREAM_ERROR, error_message, retryable=True)
            return ExecutionError(BAD_REQUEST, error_message)
        return super()._classify_response(resp, extra_ok)


_PLAID_HOSTS = {
    "sandbox": "https://sandbox.plaid.com",
    "development": "https://development.plaid.com",
    "production": "https://production.plaid.com",
}


def _base_url_for(credentials: dict) -> str:
    """Pick the Plaid host based on credentials.environment.

    Plaid's sandbox/development/production keys are not interchangeable, and
    each environment is served from its own host. The selected environment
    in the connect modal must match the dashboard that issued the
    client_id/secret/access_token. Default to production for safety —
    sending a sandbox token to production returns a clear error, but the
    reverse leaks no information.
    """
    env = (credentials.get("environment") or "production").lower()
    return _PLAID_HOSTS.get(env, _PLAID_HOSTS["production"])


class PlaidAdapter:
    def __init__(self, base_url: Optional[str] = None):
        # base_url is honored for tests; production callers leave it None and
        # the per-request _base_url_for(credentials) takes over.
        self._fixed_base_url = base_url

    def _http_factory(self, credentials: dict, session=None):
        base = self._fixed_base_url or _base_url_for(credentials)
        return _PlaidHTTPClient(base_url=base, session=session)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "plaid.get_accounts", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "plaid.get_accounts": self._get_accounts,
            "plaid.get_balances": self._get_balances,
            "plaid.get_transactions": self._get_transactions,
            "plaid.sync_transactions": self._sync_transactions,
            "plaid.get_item": self._get_item,
            "plaid.remove_item": self._remove_item,
            "plaid.get_institution_by_id": self._get_institution_by_id,
            "plaid.search_institutions": self._search_institutions,
            "plaid.transfer_authorization_create": self._transfer_authorization_create,
            "plaid.transfer_create": self._transfer_create,
            "plaid.transfer_cancel": self._transfer_cancel,
            "plaid.transfer_list": self._transfer_list,
            "plaid.payment_initiation_create": self._payment_initiation_create,
            "plaid.payment_initiation_get": self._payment_initiation_get,
            "plaid.payment_initiation_list": self._payment_initiation_list,
            "plaid.signal_evaluate": self._signal_evaluate,
            "plaid.list_institutions": self._list_institutions,
            "plaid.update_item_webhook": self._update_item_webhook,
            "plaid.terminate_item_products": self._terminate_item_products,
            "plaid.get_application": self._get_application,
            "plaid.list_item_applications": self._list_item_applications,
            "plaid.list_item_activity": self._list_item_activity,
            "plaid.get_consent_events": self._get_consent_events,
            "plaid.get_webhook_verification_key": self._get_webhook_verification_key,
            "plaid.list_webhook_events": self._list_webhook_events,
            "plaid.create_link_token": self._create_link_token,
            "plaid.get_link_token": self._get_link_token,
            "plaid.sandbox_create_public_token": self._sandbox_create_public_token,
            "plaid.sandbox_reset_login": self._sandbox_reset_login,
            "plaid.sandbox_fire_webhook": self._sandbox_fire_webhook,
            "plaid.sandbox_set_verification_status": (
                self._sandbox_set_verification_status
            ),
            "plaid.get_transactions_recurring": self._get_transactions_recurring,
            "plaid.refresh_transactions": self._refresh_transactions,
            "plaid.enrich_transactions": self._enrich_transactions,
            "plaid.sandbox_create_transactions": self._sandbox_create_transactions,
            "plaid.get_auth": self._get_auth,
            "plaid.verify_auth_numbers": self._verify_auth_numbers,
            "plaid.get_identity": self._get_identity,
            "plaid.match_identity": self._match_identity,
            "plaid.refresh_identity": self._refresh_identity,
            "plaid.get_identity_document_uploads": (
                self._get_identity_document_uploads
            ),
            "plaid.list_identity_match_attempts": self._list_identity_match_attempts,
            "plaid.get_investment_holdings": self._get_investment_holdings,
            "plaid.get_investment_transactions": self._get_investment_transactions,
            "plaid.refresh_investments": self._refresh_investments,
            "plaid.get_investments_auth": self._get_investments_auth,
            "plaid.get_liabilities": self._get_liabilities,
            "plaid.list_statements": self._list_statements,
            "plaid.refresh_statements": self._refresh_statements,
            "plaid.signal_decision_report": self._signal_decision_report,
            "plaid.signal_return_report": self._signal_return_report,
            "plaid.signal_prepare": self._signal_prepare,
            "plaid.signal_schedule": self._signal_schedule,
            "plaid.transfer_get": self._transfer_get,
            "plaid.transfer_authorization_cancel": self._transfer_authorization_cancel,
            "plaid.transfer_event_list": self._transfer_event_list,
            "plaid.transfer_event_sync": self._transfer_event_sync,
            "plaid.transfer_sweep_get": self._transfer_sweep_get,
            "plaid.transfer_sweep_list": self._transfer_sweep_list,
            "plaid.transfer_capabilities_get": self._transfer_capabilities_get,
            "plaid.transfer_configuration_get": self._transfer_configuration_get,
            "plaid.transfer_metrics_get": self._transfer_metrics_get,
            "plaid.transfer_ledger_get": self._transfer_ledger_get,
            "plaid.transfer_ledger_event_list": self._transfer_ledger_event_list,
            "plaid.transfer_ledger_deposit": self._transfer_ledger_deposit,
            "plaid.transfer_ledger_withdraw": self._transfer_ledger_withdraw,
            "plaid.transfer_ledger_distribute": self._transfer_ledger_distribute,
            "plaid.transfer_recurring_create": self._transfer_recurring_create,
            "plaid.transfer_recurring_get": self._transfer_recurring_get,
            "plaid.transfer_recurring_list": self._transfer_recurring_list,
            "plaid.transfer_recurring_cancel": self._transfer_recurring_cancel,
            "plaid.transfer_refund_create": self._transfer_refund_create,
            "plaid.transfer_refund_get": self._transfer_refund_get,
            "plaid.transfer_refund_cancel": self._transfer_refund_cancel,
            "plaid.transfer_intent_create": self._transfer_intent_create,
            "plaid.transfer_intent_get": self._transfer_intent_get,
            "plaid.transfer_repayment_list": self._transfer_repayment_list,
            "plaid.transfer_repayment_return_list": (
                self._transfer_repayment_return_list
            ),
            "plaid.sandbox_transfer_simulate": self._sandbox_transfer_simulate,
            "plaid.sandbox_transfer_sweep_simulate": (
                self._sandbox_transfer_sweep_simulate
            ),
            "plaid.sandbox_transfer_refund_simulate": (
                self._sandbox_transfer_refund_simulate
            ),
            "plaid.sandbox_transfer_fire_webhook": self._sandbox_transfer_fire_webhook,
            "plaid.sandbox_transfer_ledger_simulate_available": (
                self._sandbox_transfer_ledger_simulate_available
            ),
            "plaid.sandbox_transfer_ledger_deposit_simulate": (
                self._sandbox_transfer_ledger_deposit_simulate
            ),
            "plaid.sandbox_transfer_ledger_withdraw_simulate": (
                self._sandbox_transfer_ledger_withdraw_simulate
            ),
            "plaid.sandbox_transfer_test_clock_create": (
                self._sandbox_transfer_test_clock_create
            ),
            "plaid.sandbox_transfer_test_clock_advance": (
                self._sandbox_transfer_test_clock_advance
            ),
            "plaid.sandbox_transfer_test_clock_get": (
                self._sandbox_transfer_test_clock_get
            ),
            "plaid.sandbox_transfer_test_clock_list": (
                self._sandbox_transfer_test_clock_list
            ),
            "plaid.payment_initiation_recipient_create": (
                self._payment_initiation_recipient_create
            ),
            "plaid.payment_initiation_recipient_get": (
                self._payment_initiation_recipient_get
            ),
            "plaid.payment_initiation_recipient_list": (
                self._payment_initiation_recipient_list
            ),
            "plaid.payment_initiation_reverse": self._payment_initiation_reverse,
            "plaid.payment_initiation_consent_create": (
                self._payment_initiation_consent_create
            ),
            "plaid.payment_initiation_consent_get": (
                self._payment_initiation_consent_get
            ),
            "plaid.payment_initiation_consent_revoke": (
                self._payment_initiation_consent_revoke
            ),
            "plaid.payment_initiation_consent_execute": (
                self._payment_initiation_consent_execute
            ),
            "plaid.sandbox_payment_simulate": self._sandbox_payment_simulate,
            "plaid.wallet_create": self._wallet_create,
            "plaid.wallet_get": self._wallet_get,
            "plaid.wallet_list": self._wallet_list,
            "plaid.wallet_transaction_execute": self._wallet_transaction_execute,
            "plaid.wallet_transaction_get": self._wallet_transaction_get,
            "plaid.wallet_transaction_list": self._wallet_transaction_list,
            "plaid.unlink_item_application": self._unlink_item_application,
            "plaid.sandbox_seed_item_application": self._sandbox_seed_item_application,
            "plaid.exchange_link_correlation_id": self._exchange_link_correlation_id,
            "plaid.sandbox_select_oauth_accounts": self._sandbox_select_oauth_accounts,
            "plaid.issues_search": self._issues_search,
            "plaid.issues_get": self._issues_get,
            "plaid.issues_subscribe": self._issues_subscribe,
            "plaid.institution_issues_get": self._institution_issues_get,
            "plaid.institution_issues_list": self._institution_issues_list,
            "plaid.institution_issues_match": self._institution_issues_match,
            "plaid.institution_issues_subscribe": self._institution_issues_subscribe,
            "plaid.institution_issues_unsubscribe": self._institution_issues_unsubscribe,
            "plaid.get_network_status": self._get_network_status,
            "plaid.get_profile_network_status": self._get_profile_network_status,
            "plaid.cashflow_report_get": self._cashflow_report_get,
            "plaid.cashflow_report_insights_get": self._cashflow_report_insights_get,
            "plaid.cashflow_report_refresh": self._cashflow_report_refresh,
            "plaid.transactions_rules_create": self._transactions_rules_create,
            "plaid.transactions_rules_list": self._transactions_rules_list,
            "plaid.transactions_rules_remove": self._transactions_rules_remove,
            "plaid.transactions_user_insights_get": self._transactions_user_insights_get,
            "plaid.transfer_return_recover": self._transfer_return_recover,
            "plaid.asset_report_create": self._asset_report_create,
            "plaid.asset_report_get": self._asset_report_get,
            "plaid.asset_report_refresh": self._asset_report_refresh,
            "plaid.asset_report_filter": self._asset_report_filter,
            "plaid.asset_report_remove": self._asset_report_remove,
            "plaid.asset_report_audit_copy_remove": self._asset_report_audit_copy_remove,
            "plaid.credit_audit_copy_token_remove": self._credit_audit_copy_token_remove,
            "plaid.user_create": self._user_create,
            "plaid.user_get": self._user_get,
            "plaid.user_update": self._user_update,
            "plaid.user_remove": self._user_remove,
            "plaid.user_identity_remove": self._user_identity_remove,
            "plaid.user_products_terminate": self._user_products_terminate,
            "plaid.user_items_get": self._user_items_get,
            "plaid.user_items_associate": self._user_items_associate,
            "plaid.user_items_remove": self._user_items_remove,
            "plaid.user_third_party_token_remove": self._user_third_party_token_remove,
            "plaid.user_transactions_refresh": self._user_transactions_refresh,
            "plaid.user_financial_data_refresh": self._user_financial_data_refresh,
            "plaid.credit_sessions_get": self._credit_sessions_get,
            "plaid.sandbox_user_reset_login": self._sandbox_user_reset_login,
            "plaid.sandbox_user_fire_webhook": self._sandbox_user_fire_webhook,
            "plaid.credit_bank_income_get": self._credit_bank_income_get,
            "plaid.credit_payroll_income_get": self._credit_payroll_income_get,
            "plaid.credit_payroll_income_refresh": self._credit_payroll_income_refresh,
            "plaid.credit_employment_get": self._credit_employment_get,
            "plaid.credit_bank_employment_get": self._credit_bank_employment_get,
            "plaid.sandbox_income_fire_webhook": self._sandbox_income_fire_webhook,
            "plaid.identity_verification_create": self._identity_verification_create,
            "plaid.identity_verification_get": self._identity_verification_get,
            "plaid.identity_verification_list": self._identity_verification_list,
            "plaid.identity_verification_retry": self._identity_verification_retry,
            "plaid.business_verification_create": self._business_verification_create,
            "plaid.business_verification_get": self._business_verification_get,
            "plaid.watchlist_screening_individual_create": self._watchlist_screening_individual_create,
            "plaid.watchlist_screening_individual_get": self._watchlist_screening_individual_get,
            "plaid.watchlist_screening_individual_update": self._watchlist_screening_individual_update,
            "plaid.watchlist_screening_individual_list": self._watchlist_screening_individual_list,
            "plaid.watchlist_screening_individual_history_list": self._watchlist_screening_individual_history_list,
            "plaid.watchlist_screening_individual_hit_list": self._watchlist_screening_individual_hit_list,
            "plaid.watchlist_screening_individual_review_create": self._watchlist_screening_individual_review_create,
            "plaid.watchlist_screening_individual_review_list": self._watchlist_screening_individual_review_list,
            "plaid.watchlist_screening_individual_program_get": self._watchlist_screening_individual_program_get,
            "plaid.watchlist_screening_individual_program_list": self._watchlist_screening_individual_program_list,
            "plaid.watchlist_screening_entity_create": self._watchlist_screening_entity_create,
            "plaid.watchlist_screening_entity_get": self._watchlist_screening_entity_get,
            "plaid.watchlist_screening_entity_update": self._watchlist_screening_entity_update,
            "plaid.watchlist_screening_entity_list": self._watchlist_screening_entity_list,
            "plaid.watchlist_screening_entity_history_list": self._watchlist_screening_entity_history_list,
            "plaid.watchlist_screening_entity_hit_list": self._watchlist_screening_entity_hit_list,
            "plaid.watchlist_screening_entity_review_create": self._watchlist_screening_entity_review_create,
            "plaid.watchlist_screening_entity_review_list": self._watchlist_screening_entity_review_list,
            "plaid.watchlist_screening_entity_program_get": self._watchlist_screening_entity_program_get,
            "plaid.watchlist_screening_entity_program_list": self._watchlist_screening_entity_program_list,
            "plaid.dashboard_user_get": self._dashboard_user_get,
            "plaid.dashboard_user_list": self._dashboard_user_list,
            "plaid.protect_compute": self._protect_compute,
            "plaid.protect_user_insights_get": self._protect_user_insights_get,
            "plaid.protect_report_create": self._protect_report_create,
            "plaid.ewa_report_get": self._ewa_report_get,
            "plaid.update_item_application_scopes": self._update_item_application_scopes,
            "plaid.cashflow_report_transactions_get": self._cashflow_report_transactions_get,
            "plaid.credit_payroll_income_risk_signals_get": self._credit_payroll_income_risk_signals_get,
            "plaid.credit_payroll_income_parsing_config_update": self._credit_payroll_income_parsing_config_update,
            "plaid.credit_bank_statements_uploads_get": self._credit_bank_statements_uploads_get,
            "plaid.identity_verification_autofill_create": self._identity_verification_autofill_create,
            "plaid.protect_cash_advance_decision_create": self._protect_cash_advance_decision_create,
            "plaid.protect_cash_advance_repayment_create": self._protect_cash_advance_repayment_create,
            "plaid.cash_advance_income_insights_get": self._cash_advance_income_insights_get,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _do_request(self, endpoint: str, credentials: dict, body: dict) -> dict:
        """Make an authenticated Plaid API call.

        Plaid uses POST for all endpoints with client_id + secret in the body,
        plus an access_token for item-scoped calls.
        """
        payload = {
            "client_id": credentials.get("client_id", ""),
            "secret": credentials.get("secret", ""),
        }
        if credentials.get("access_token"):
            payload["access_token"] = credentials["access_token"]
        payload.update(body)

        http = self._http_factory(credentials)
        return http.post_json(
            endpoint,
            json=payload,
            headers={"Content-Type": "application/json"},
        )

    def _get_accounts(self, params: dict, credentials: dict) -> dict:
        """Retrieve all accounts linked to an access token."""
        body = {}
        if params.get("account_ids"):
            body["options"] = {"account_ids": params["account_ids"]}

        data = self._do_request("/accounts/get", credentials, body) or {}

        accounts = []
        for acct in data.get("accounts", []):
            accounts.append(
                {
                    "account_id": acct.get("account_id"),
                    "name": acct.get("name"),
                    "official_name": acct.get("official_name"),
                    "type": acct.get("type"),
                    "subtype": acct.get("subtype"),
                    "mask": acct.get("mask"),
                }
            )

        return {
            "accounts": accounts,
            "item_id": data.get("item", {}).get("item_id"),
            "institution_id": data.get("item", {}).get("institution_id"),
        }

    def _get_balances(self, params: dict, credentials: dict) -> dict:
        """Retrieve real-time balances for accounts."""
        body = {}
        if params.get("account_ids"):
            body["options"] = {"account_ids": params["account_ids"]}

        data = self._do_request("/accounts/balance/get", credentials, body) or {}

        accounts = []
        for acct in data.get("accounts", []):
            balances = acct.get("balances", {})
            accounts.append(
                {
                    "account_id": acct.get("account_id"),
                    "name": acct.get("name"),
                    "type": acct.get("type"),
                    "subtype": acct.get("subtype"),
                    "balances": {
                        "available": balances.get("available"),
                        "current": balances.get("current"),
                        "limit": balances.get("limit"),
                        "iso_currency_code": balances.get("iso_currency_code"),
                    },
                }
            )

        return {"accounts": accounts}

    def _get_transactions(self, params: dict, credentials: dict) -> dict:
        """Retrieve transactions for a date range."""
        body = {
            "start_date": params["start_date"],
            "end_date": params["end_date"],
        }
        options = {}
        if params.get("account_ids"):
            options["account_ids"] = params["account_ids"]
        if params.get("count"):
            options["count"] = params["count"]
        if params.get("offset"):
            options["offset"] = params["offset"]
        if options:
            body["options"] = options

        data = self._do_request("/transactions/get", credentials, body) or {}

        transactions = []
        for txn in data.get("transactions", []):
            transactions.append(
                {
                    "transaction_id": txn.get("transaction_id"),
                    "account_id": txn.get("account_id"),
                    "amount": txn.get("amount"),
                    "date": txn.get("date"),
                    "name": txn.get("name"),
                    "merchant_name": txn.get("merchant_name"),
                    "category": txn.get("category"),
                    "pending": txn.get("pending"),
                    "iso_currency_code": txn.get("iso_currency_code"),
                    "payment_channel": txn.get("payment_channel"),
                }
            )

        return {
            "transactions": transactions,
            "total_transactions": data.get("total_transactions", 0),
        }

    def _sync_transactions(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        if params.get("cursor"):
            body["cursor"] = params["cursor"]
        if params.get("count"):
            body["count"] = params["count"]
        if params.get("options"):
            body["options"] = params["options"]
        return self._do_request("/transactions/sync", credentials, body) or {}

    def _get_item(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("/item/get", credentials, {}) or {}
        return {"item": data.get("item"), "status": data.get("status")}

    def _remove_item(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("/item/remove", credentials, {}) or {}
        return {
            "removed": data.get("removed", True),
            "request_id": data.get("request_id"),
        }

    def _get_institution_by_id(self, params: dict, credentials: dict) -> dict:
        institution_id = params.get("institution_id")
        country_codes = params.get("country_codes")
        if not institution_id or not country_codes:
            raise ExecutionError(
                BAD_REQUEST, "institution_id and country_codes required"
            )
        body = {"institution_id": institution_id, "country_codes": country_codes}
        data = self._do_request("/institutions/get_by_id", credentials, body) or {}
        return {"institution": data.get("institution")}

    def _search_institutions(self, params: dict, credentials: dict) -> dict:
        query = params.get("query")
        country_codes = params.get("country_codes")
        if not query or not country_codes:
            raise ExecutionError(BAD_REQUEST, "query and country_codes required")
        body: dict = {"query": query, "country_codes": country_codes}
        if params.get("products"):
            body["products"] = params["products"]
        data = self._do_request("/institutions/search", credentials, body) or {}
        return {"institutions": data.get("institutions", [])}

    def _transfer_authorization_create(self, params: dict, credentials: dict) -> dict:
        account_id = params.get("account_id")
        if not account_id:
            raise ExecutionError(BAD_REQUEST, "account_id required")
        body: dict = {"account_id": account_id}
        for k in ("type", "network", "amount", "iso_currency_code", "user"):
            if params.get(k):
                body[k] = params[k]
        return (
            self._do_request("/transfer/authorization/create", credentials, body) or {}
        )

    def _transfer_create(self, params: dict, credentials: dict) -> dict:
        account_id = params.get("account_id")
        authorization_id = params.get("authorization_id")
        if not account_id or not authorization_id:
            raise ExecutionError(
                BAD_REQUEST, "account_id and authorization_id required"
            )
        body: dict = {
            "account_id": account_id,
            "authorization_id": authorization_id,
        }
        for k in ("amount", "description"):
            if params.get(k):
                body[k] = params[k]
        return self._do_request("/transfer/create", credentials, body) or {}

    def _transfer_cancel(self, params: dict, credentials: dict) -> dict:
        transfer_id = params.get("transfer_id")
        if not transfer_id:
            raise ExecutionError(BAD_REQUEST, "transfer_id required")
        return (
            self._do_request(
                "/transfer/cancel", credentials, {"transfer_id": transfer_id}
            )
            or {}
        )

    def _transfer_list(self, params: dict, credentials: dict) -> dict:
        body = {
            k: params[k]
            for k in (
                "start_date",
                "end_date",
                "count",
                "offset",
                "origination_account_id",
            )
            if params.get(k) is not None
        }
        data = self._do_request("/transfer/list", credentials, body) or {}
        return {"transfers": data.get("transfers", [])}

    def _payment_initiation_create(self, params: dict, credentials: dict) -> dict:
        recipient_id = params.get("recipient_id")
        reference = params.get("reference")
        amount = params.get("amount")
        if not recipient_id or not reference or amount is None:
            raise ExecutionError(
                BAD_REQUEST, "recipient_id, reference, amount required"
            )
        body: dict = {
            "recipient_id": recipient_id,
            "reference": reference,
            "amount": amount,
        }
        if params.get("schedule"):
            body["schedule"] = params["schedule"]
        return (
            self._do_request("/payment_initiation/payment/create", credentials, body)
            or {}
        )

    def _payment_initiation_get(self, params: dict, credentials: dict) -> dict:
        payment_id = params.get("payment_id")
        if not payment_id:
            raise ExecutionError(BAD_REQUEST, "payment_id required")
        return (
            self._do_request(
                "/payment_initiation/payment/get",
                credentials,
                {"payment_id": payment_id},
            )
            or {}
        )

    def _payment_initiation_list(self, params: dict, credentials: dict) -> dict:
        body = {k: params[k] for k in ("count", "cursor") if params.get(k) is not None}
        data = (
            self._do_request("/payment_initiation/payment/list", credentials, body)
            or {}
        )
        return {"payments": data.get("payments", [])}

    def _signal_evaluate(self, params: dict, credentials: dict) -> dict:
        account_id = params.get("account_id")
        client_txn_id = params.get("client_transaction_id")
        amount = params.get("amount")
        if not account_id or not client_txn_id or amount is None:
            raise ExecutionError(
                BAD_REQUEST,
                "account_id, client_transaction_id, amount required",
            )
        body: dict = {
            "account_id": account_id,
            "client_transaction_id": client_txn_id,
            "amount": amount,
        }
        for k in ("user_present", "client_user_id"):
            if params.get(k) is not None:
                body[k] = params[k]
        return self._do_request("/signal/evaluate", credentials, body) or {}

    def _item_call(self, endpoint: str, credentials: dict, body: dict) -> dict:
        return self._do_request(endpoint, credentials, body) or {}

    def _app_call(self, endpoint: str, credentials: dict, body: dict) -> dict:
        """Client-level call: client_id + secret only, never the Item token."""
        app_credentials = {k: v for k, v in credentials.items() if k != "access_token"}
        return self._do_request(endpoint, app_credentials, body) or {}

    # --- Items, institutions, Link, webhooks ---

    def _list_institutions(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("country_codes",))
        body["count"] = params.get("count") or 100
        body["offset"] = params.get("offset") or 0
        options = _body(
            params,
            optional=(
                "products",
                "routing_numbers",
                "oauth",
                "include_optional_metadata",
                "include_auth_metadata",
                "include_payment_initiation_metadata",
            ),
        )
        if options:
            body["options"] = options
        data = self._app_call("/institutions/get", credentials, body)
        return {
            "institutions": data.get("institutions", []),
            "total": data.get("total"),
        }

    def _update_item_webhook(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("webhook",))
        data = self._item_call("/item/webhook/update", credentials, body)
        return {"item": data.get("item")}

    def _terminate_item_products(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("reason_code",), ("reason_note",))
        data = self._item_call("/item/products/terminate", credentials, body)
        return {"terminated": True, "request_id": data.get("request_id")}

    def _get_application(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("application_id",))
        data = self._app_call("/application/get", credentials, body)
        return {"application": data.get("application")}

    def _list_item_applications(self, params: dict, credentials: dict) -> dict:
        data = self._item_call("/item/application/list", credentials, {})
        return {
            "applications": data.get("applications", []),
            "disconnected_applications": data.get("disconnected_applications", []),
        }

    def _list_item_activity(self, params: dict, credentials: dict) -> dict:
        body = _body(params, optional=("cursor", "count"))
        data = self._item_call("/item/activity/list", credentials, body)
        return _pluck(data, "activities", "last_data_access_times", "cursor")

    def _get_consent_events(self, params: dict, credentials: dict) -> dict:
        data = self._item_call("/consent/events/get", credentials, {})
        return {"consent_events": data.get("consent_events", [])}

    def _get_webhook_verification_key(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("key_id",))
        data = self._app_call("/webhook_verification_key/get", credentials, body)
        return {"key": data.get("key")}

    def _list_webhook_events(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            optional=(
                "cursor",
                "start_time",
                "count",
                "webhook_types",
                "webhook_codes",
                "item_ids",
                "delivery_statuses",
            ),
        )
        data = self._app_call("/beta/webhook_events/list", credentials, body)
        return _pluck(data, "webhook_events", "has_more", "next_cursor")

    def _create_link_token(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("client_name", "country_codes"),
            (
                "products",
                "optional_products",
                "required_if_supported_products",
                "webhook",
                "redirect_uri",
                "android_package_name",
                "link_customization_name",
                "account_filters",
                "user_id",
                "payment_initiation",
                "identity_verification",
                "income_verification",
                "employment",
            ),
        )
        client_user_id = params.get("client_user_id")
        if not client_user_id:
            raise ExecutionError(BAD_REQUEST, "client_user_id required")
        body["user"] = {"client_user_id": client_user_id}
        body["language"] = params.get("language") or "en"
        if params.get("update_mode"):
            data = self._item_call("/link/token/create", credentials, body)
        else:
            data = self._app_call("/link/token/create", credentials, body)
        return _pluck(data, "link_token", "expiration", "hosted_link_url")

    def _get_link_token(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("link_token",))
        data = self._app_call("/link/token/get", credentials, body)
        data["link_sessions"] = _drop_public_tokens(data.get("link_sessions") or [])
        return _pluck(
            data, "created_at", "expiration", "link_sessions", "metadata", "user_id"
        )

    def _sandbox_create_public_token(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("institution_id", "initial_products"), ("options",))
        data = self._app_call("/sandbox/public_token/create", credentials, body)
        return {"public_token": data.get("public_token")}

    def _sandbox_reset_login(self, params: dict, credentials: dict) -> dict:
        data = self._item_call("/sandbox/item/reset_login", credentials, {})
        return {"reset_login": data.get("reset_login")}

    def _sandbox_fire_webhook(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("webhook_code",), ("webhook_type",))
        data = self._item_call("/sandbox/item/fire_webhook", credentials, body)
        return {"webhook_fired": data.get("webhook_fired")}

    def _sandbox_set_verification_status(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("account_id", "verification_status"))
        data = self._item_call(
            "/sandbox/item/set_verification_status", credentials, body
        )
        return {"updated": True, "request_id": data.get("request_id")}

    # --- Transactions ---

    def _get_transactions_recurring(self, params: dict, credentials: dict) -> dict:
        body = _body(params, optional=("account_ids",))
        data = self._item_call("/transactions/recurring/get", credentials, body)
        return _pluck(
            data,
            "inflow_streams",
            "outflow_streams",
            "updated_datetime",
            "personal_finance_category_version",
        )

    def _refresh_transactions(self, params: dict, credentials: dict) -> dict:
        data = self._item_call("/transactions/refresh", credentials, {})
        return {"refreshing": True, "request_id": data.get("request_id")}

    def _enrich_transactions(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("account_type", "transactions"))
        data = self._app_call("/transactions/enrich", credentials, body)
        return {"enriched_transactions": data.get("enriched_transactions", [])}

    def _sandbox_create_transactions(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("transactions",))
        data = self._item_call("/sandbox/transactions/create", credentials, body)
        return {"created": True, "request_id": data.get("request_id")}

    # --- Auth ---

    def _get_auth(self, params: dict, credentials: dict) -> dict:
        data = self._item_call("/auth/get", credentials, _account_options(params))
        return _pluck(data, "accounts", "numbers", "item")

    def _verify_auth_numbers(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("numbers",), ("legal_name",))
        data = self._app_call("/auth/verify", credentials, body)
        return _pluck(data, "item_id", "verification_status", "verification_insights")

    # --- Identity ---

    def _get_identity(self, params: dict, credentials: dict) -> dict:
        data = self._item_call("/identity/get", credentials, _account_options(params))
        return _pluck(data, "accounts", "item")

    def _match_identity(self, params: dict, credentials: dict) -> dict:
        body = {**_account_options(params), **_body(params, ("user",))}
        data = self._item_call("/identity/match", credentials, body)
        return _pluck(data, "accounts", "item")

    def _refresh_identity(self, params: dict, credentials: dict) -> dict:
        data = self._item_call("/identity/refresh", credentials, {})
        return {"refreshing": True, "request_id": data.get("request_id")}

    def _get_identity_document_uploads(self, params: dict, credentials: dict) -> dict:
        data = self._item_call(
            "/identity/documents/uploads/get", credentials, _account_options(params)
        )
        return _pluck(data, "accounts", "item")

    def _list_identity_match_attempts(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("start_time", "end_time"), ("count", "cursor"))
        data = self._app_call("/identity/match/list", credentials, body)
        return _pluck(data, "identity_match_attempts", "next_cursor", "has_more")

    # --- Investments ---

    def _get_investment_holdings(self, params: dict, credentials: dict) -> dict:
        data = self._item_call(
            "/investments/holdings/get", credentials, _account_options(params)
        )
        return _pluck(data, "accounts", "holdings", "securities", "item")

    def _get_investment_transactions(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("start_date", "end_date"))
        options = _body(params, optional=("account_ids", "count", "offset"))
        if options:
            body["options"] = options
        data = self._item_call("/investments/transactions/get", credentials, body)
        return _pluck(
            data,
            "investment_transactions",
            "total_investment_transactions",
            "securities",
            "accounts",
        )

    def _refresh_investments(self, params: dict, credentials: dict) -> dict:
        data = self._item_call("/investments/refresh", credentials, {})
        return {"refreshing": True, "request_id": data.get("request_id")}

    def _get_investments_auth(self, params: dict, credentials: dict) -> dict:
        data = self._item_call(
            "/investments/auth/get", credentials, _account_options(params)
        )
        return _pluck(
            data,
            "accounts",
            "holdings",
            "securities",
            "owners",
            "numbers",
            "data_sources",
            "item",
        )

    # --- Liabilities ---

    def _get_liabilities(self, params: dict, credentials: dict) -> dict:
        data = self._item_call(
            "/liabilities/get", credentials, _account_options(params)
        )
        return _pluck(data, "accounts", "liabilities", "item")

    # --- Statements ---

    def _list_statements(self, params: dict, credentials: dict) -> dict:
        data = self._item_call("/statements/list", credentials, {})
        return _pluck(data, "accounts", "institution_id", "institution_name", "item_id")

    def _refresh_statements(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("start_date", "end_date"))
        data = self._item_call("/statements/refresh", credentials, body)
        return {"refreshing": True, "request_id": data.get("request_id")}

    # --- Signal ---

    def _signal_decision_report(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("client_transaction_id", "initiated"),
            (
                "days_funds_on_hold",
                "decision_outcome",
                "payment_method",
                "amount_instantly_available",
                "submitted_at",
            ),
        )
        data = self._app_call("/signal/decision/report", credentials, body)
        return {"reported": True, "request_id": data.get("request_id")}

    def _signal_return_report(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("client_transaction_id", "return_code"), ("returned_at",))
        data = self._app_call("/signal/return/report", credentials, body)
        return {"reported": True, "request_id": data.get("request_id")}

    def _signal_prepare(self, params: dict, credentials: dict) -> dict:
        data = self._item_call("/signal/prepare", credentials, {})
        return {"prepared": True, "request_id": data.get("request_id")}

    def _signal_schedule(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("account_id", "client_transaction_id", "amount"),
            ("default_payment_method",),
        )
        data = self._item_call("/signal/schedule", credentials, body)
        return _pluck(data, "optimal_date", "recommendations", "warnings")

    # --- Transfer ---

    def _transfer_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, optional=("transfer_id", "authorization_id"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "transfer_id or authorization_id required"
            )
        data = self._app_call("/transfer/get", credentials, body)
        return {"transfer": data.get("transfer")}

    def _transfer_authorization_cancel(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("authorization_id",))
        data = self._app_call("/transfer/authorization/cancel", credentials, body)
        return {"cancelled": True, "request_id": data.get("request_id")}

    def _transfer_event_list(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            optional=(
                "start_date",
                "end_date",
                "transfer_id",
                "account_id",
                "transfer_type",
                "event_types",
                "sweep_id",
                "count",
                "offset",
                "origination_account_id",
                "funding_account_id",
            ),
        )
        data = self._app_call("/transfer/event/list", credentials, body)
        return {
            "transfer_events": data.get("transfer_events", []),
            "has_more": data.get("has_more"),
        }

    def _transfer_event_sync(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("after_id",), ("count",))
        data = self._app_call("/transfer/event/sync", credentials, body)
        return {
            "transfer_events": data.get("transfer_events", []),
            "has_more": data.get("has_more"),
        }

    def _transfer_sweep_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("sweep_id",))
        data = self._app_call("/transfer/sweep/get", credentials, body)
        return {"sweep": data.get("sweep")}

    def _transfer_sweep_list(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            optional=(
                "start_date",
                "end_date",
                "count",
                "offset",
                "amount",
                "status",
                "funding_account_id",
                "transfer_id",
                "trigger",
            ),
        )
        data = self._app_call("/transfer/sweep/list", credentials, body)
        return {"sweeps": data.get("sweeps", [])}

    def _transfer_capabilities_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("account_id",))
        data = self._item_call("/transfer/capabilities/get", credentials, body)
        return {
            "institution_supported_networks": data.get("institution_supported_networks")
        }

    def _transfer_configuration_get(self, params: dict, credentials: dict) -> dict:
        data = self._app_call("/transfer/configuration/get", credentials, {})
        return _without_request_id(data)

    def _transfer_metrics_get(self, params: dict, credentials: dict) -> dict:
        data = self._app_call("/transfer/metrics/get", credentials, {})
        return _without_request_id(data)

    def _transfer_ledger_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, optional=("ledger_id",))
        data = self._app_call("/transfer/ledger/get", credentials, body)
        return _pluck(data, "ledger_id", "balance", "name", "is_default")

    def _transfer_ledger_event_list(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            optional=(
                "start_date",
                "end_date",
                "ledger_id",
                "ledger_event_id",
                "source_type",
                "source_id",
                "count",
                "offset",
            ),
        )
        data = self._app_call("/transfer/ledger/event/list", credentials, body)
        return {
            "ledger_events": data.get("ledger_events", []),
            "has_more": data.get("has_more"),
        }

    def _ledger_movement(self, endpoint: str, params: dict, credentials: dict):
        body = _body(
            params,
            ("amount", "network"),
            ("funding_account_id", "ledger_id", "description"),
        )
        body["idempotency_key"] = _idempotency_key(params)
        data = self._app_call(endpoint, credentials, body)
        return {"sweep": data.get("sweep")}

    def _transfer_ledger_deposit(self, params: dict, credentials: dict) -> dict:
        return self._ledger_movement("/transfer/ledger/deposit", params, credentials)

    def _transfer_ledger_withdraw(self, params: dict, credentials: dict) -> dict:
        return self._ledger_movement("/transfer/ledger/withdraw", params, credentials)

    def _transfer_ledger_distribute(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params, ("from_ledger_id", "to_ledger_id", "amount"), ("description",)
        )
        body["idempotency_key"] = _idempotency_key(params)
        data = self._app_call("/transfer/ledger/distribute", credentials, body)
        return {"distributed": True, "request_id": data.get("request_id")}

    def _transfer_recurring_create(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            (
                "account_id",
                "type",
                "network",
                "amount",
                "description",
                "schedule",
                "user",
            ),
            (
                "ach_class",
                "funding_account_id",
                "user_present",
                "iso_currency_code",
                "test_clock_id",
                "device",
            ),
        )
        body["idempotency_key"] = _idempotency_key(params)
        data = self._item_call("/transfer/recurring/create", credentials, body)
        return _pluck(data, "recurring_transfer", "decision", "decision_rationale")

    def _transfer_recurring_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("recurring_transfer_id",))
        data = self._app_call("/transfer/recurring/get", credentials, body)
        return {"recurring_transfer": data.get("recurring_transfer")}

    def _transfer_recurring_list(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            optional=(
                "start_time",
                "end_time",
                "count",
                "offset",
                "funding_account_id",
            ),
        )
        data = self._app_call("/transfer/recurring/list", credentials, body)
        return {"recurring_transfers": data.get("recurring_transfers", [])}

    def _transfer_recurring_cancel(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("recurring_transfer_id",))
        data = self._app_call("/transfer/recurring/cancel", credentials, body)
        return {"cancelled": True, "request_id": data.get("request_id")}

    def _transfer_refund_create(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("transfer_id", "amount"))
        body["idempotency_key"] = _idempotency_key(params)
        data = self._app_call("/transfer/refund/create", credentials, body)
        return {"refund": data.get("refund")}

    def _transfer_refund_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("refund_id",))
        data = self._app_call("/transfer/refund/get", credentials, body)
        return {"refund": data.get("refund")}

    def _transfer_refund_cancel(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("refund_id",))
        data = self._app_call("/transfer/refund/cancel", credentials, body)
        return {"cancelled": True, "request_id": data.get("request_id")}

    def _transfer_intent_create(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("mode", "amount", "description", "user"),
            (
                "account_id",
                "network",
                "ach_class",
                "origination_account_id",
                "funding_account_id",
                "metadata",
                "iso_currency_code",
                "require_guarantee",
            ),
        )
        data = self._app_call("/transfer/intent/create", credentials, body)
        return {"transfer_intent": data.get("transfer_intent")}

    def _transfer_intent_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("transfer_intent_id",))
        data = self._app_call("/transfer/intent/get", credentials, body)
        return {"transfer_intent": data.get("transfer_intent")}

    def _transfer_repayment_list(self, params: dict, credentials: dict) -> dict:
        body = _body(params, optional=("start_date", "end_date", "count", "offset"))
        data = self._app_call("/transfer/repayment/list", credentials, body)
        return {"repayments": data.get("repayments", [])}

    def _transfer_repayment_return_list(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("repayment_id",), ("count", "offset"))
        data = self._app_call("/transfer/repayment/return/list", credentials, body)
        return {"repayment_returns": data.get("repayment_returns", [])}

    # --- Transfer sandbox ---

    def _sandbox_transfer_simulate(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("transfer_id", "event_type"),
            ("failure_reason", "test_clock_id", "webhook"),
        )
        data = self._app_call("/sandbox/transfer/simulate", credentials, body)
        return {"simulated": True, "request_id": data.get("request_id")}

    def _sandbox_transfer_sweep_simulate(self, params: dict, credentials: dict) -> dict:
        body = _body(params, optional=("test_clock_id", "webhook"))
        data = self._app_call("/sandbox/transfer/sweep/simulate", credentials, body)
        return {"sweep": data.get("sweep")}

    def _sandbox_transfer_refund_simulate(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(
            params,
            ("refund_id", "event_type"),
            ("failure_reason", "test_clock_id", "webhook"),
        )
        data = self._app_call("/sandbox/transfer/refund/simulate", credentials, body)
        return {"simulated": True, "request_id": data.get("request_id")}

    def _sandbox_transfer_fire_webhook(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("webhook",))
        data = self._app_call("/sandbox/transfer/fire_webhook", credentials, body)
        return {"fired": True, "request_id": data.get("request_id")}

    def _sandbox_transfer_ledger_simulate_available(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(params, optional=("ledger_id", "test_clock_id", "webhook"))
        data = self._app_call(
            "/sandbox/transfer/ledger/simulate_available", credentials, body
        )
        return {"simulated": True, "request_id": data.get("request_id")}

    def _sweep_simulation(self, endpoint: str, params: dict, credentials: dict):
        body = _body(params, ("sweep_id", "event_type"), ("failure_reason",))
        data = self._app_call(endpoint, credentials, body)
        return {"simulated": True, "request_id": data.get("request_id")}

    def _sandbox_transfer_ledger_deposit_simulate(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._sweep_simulation(
            "/sandbox/transfer/ledger/deposit/simulate", params, credentials
        )

    def _sandbox_transfer_ledger_withdraw_simulate(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._sweep_simulation(
            "/sandbox/transfer/ledger/withdraw/simulate", params, credentials
        )

    def _sandbox_transfer_test_clock_create(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(params, optional=("virtual_time",))
        data = self._app_call("/sandbox/transfer/test_clock/create", credentials, body)
        return {"test_clock": data.get("test_clock")}

    def _sandbox_transfer_test_clock_advance(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(params, ("test_clock_id", "new_virtual_time"))
        data = self._app_call("/sandbox/transfer/test_clock/advance", credentials, body)
        return {"advanced": True, "request_id": data.get("request_id")}

    def _sandbox_transfer_test_clock_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("test_clock_id",))
        data = self._app_call("/sandbox/transfer/test_clock/get", credentials, body)
        return {"test_clock": data.get("test_clock")}

    def _sandbox_transfer_test_clock_list(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(
            params,
            optional=("start_virtual_time", "end_virtual_time", "count", "offset"),
        )
        data = self._app_call("/sandbox/transfer/test_clock/list", credentials, body)
        return {"test_clocks": data.get("test_clocks", [])}

    # --- Payment Initiation (UK/EU) ---

    def _payment_initiation_recipient_create(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(params, ("name",), ("iban", "bacs", "address"))
        if "iban" not in body and "bacs" not in body:
            raise ExecutionError(BAD_REQUEST, "iban or bacs required")
        data = self._app_call("/payment_initiation/recipient/create", credentials, body)
        return {"recipient_id": data.get("recipient_id")}

    def _payment_initiation_recipient_get(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(params, ("recipient_id",))
        data = self._app_call("/payment_initiation/recipient/get", credentials, body)
        return _without_request_id(data)

    def _payment_initiation_recipient_list(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(params, optional=("count", "cursor"))
        data = self._app_call("/payment_initiation/recipient/list", credentials, body)
        return {
            "recipients": data.get("recipients", []),
            "next_cursor": data.get("next_cursor"),
        }

    def _payment_initiation_reverse(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("payment_id", "reference"),
            ("amount", "counterparty_date_of_birth", "counterparty_address"),
        )
        body["idempotency_key"] = _idempotency_key(params, PAYMENT_IDEMPOTENCY_KEY_MAX)
        data = self._app_call("/payment_initiation/payment/reverse", credentials, body)
        return _pluck(data, "refund_id", "status")

    def _payment_initiation_consent_create(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(
            params,
            ("recipient_id", "reference", "constraints"),
            ("scopes", "type", "payer_details"),
        )
        data = self._app_call("/payment_initiation/consent/create", credentials, body)
        return _pluck(data, "consent_id", "status")

    def _payment_initiation_consent_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("consent_id",))
        data = self._app_call("/payment_initiation/consent/get", credentials, body)
        return _without_request_id(data)

    def _payment_initiation_consent_revoke(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(params, ("consent_id",))
        data = self._app_call("/payment_initiation/consent/revoke", credentials, body)
        return {"revoked": True, "request_id": data.get("request_id")}

    def _payment_initiation_consent_execute(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(
            params,
            ("consent_id", "amount"),
            ("reference", "scope", "processing_mode"),
        )
        body["idempotency_key"] = _idempotency_key(params, PAYMENT_IDEMPOTENCY_KEY_MAX)
        data = self._app_call(
            "/payment_initiation/consent/payment/execute", credentials, body
        )
        return _pluck(data, "payment_id", "status", "error")

    def _sandbox_payment_simulate(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("payment_id", "status", "webhook"))
        data = self._app_call("/sandbox/payment/simulate", credentials, body)
        return _pluck(data, "old_status", "new_status")

    # --- Virtual Accounts (e-wallets) ---

    def _wallet_create(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("iso_currency_code",))
        data = self._app_call("/wallet/create", credentials, body)
        return _without_request_id(data)

    def _wallet_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("wallet_id",))
        data = self._app_call("/wallet/get", credentials, body)
        return _without_request_id(data)

    def _wallet_list(self, params: dict, credentials: dict) -> dict:
        body = _body(params, optional=("iso_currency_code", "cursor", "count"))
        data = self._app_call("/wallet/list", credentials, body)
        return {
            "wallets": data.get("wallets", []),
            "next_cursor": data.get("next_cursor"),
        }

    def _wallet_transaction_execute(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("wallet_id", "counterparty", "amount", "reference"),
            ("originating_fund_source",),
        )
        body["idempotency_key"] = _idempotency_key(params, PAYMENT_IDEMPOTENCY_KEY_MAX)
        data = self._app_call("/wallet/transaction/execute", credentials, body)
        return _pluck(data, "transaction_id", "status")

    def _wallet_transaction_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("transaction_id",))
        data = self._app_call("/wallet/transaction/get", credentials, body)
        return _without_request_id(data)

    def _wallet_transaction_list(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("wallet_id",), ("cursor", "count"))
        window = _body(params, optional=("start_time", "end_time"))
        if window:
            body["options"] = window
        data = self._app_call("/wallet/transaction/list", credentials, body)
        return {
            "transactions": data.get("transactions", []),
            "next_cursor": data.get("next_cursor"),
        }

    # --- Item applications, Link OAuth, Sandbox OAuth ---

    def _unlink_item_application(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("application_id",))
        data = self._item_call("/item/application/unlink", credentials, body)
        return {"unlinked": True, "request_id": data.get("request_id")}

    def _update_item_application_scopes(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("application_id", "scopes", "context"), ("state",))
        data = self._item_call("/item/application/scopes/update", credentials, body)
        return {"updated": True, "request_id": data.get("request_id")}

    def _sandbox_seed_item_application(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("application_id",))
        data = self._item_call("/sandbox/item/application/seed", credentials, body)
        return {"item_id": data.get("item_id")}

    def _exchange_link_correlation_id(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("link_correlation_id",))
        data = self._app_call("/link/oauth/correlation_id/exchange", credentials, body)
        return {"link_token": data.get("link_token")}

    def _sandbox_select_oauth_accounts(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("oauth_state_id", "accounts"))
        data = self._app_call("/sandbox/oauth/select_accounts", credentials, body)
        return {"saved": True, "request_id": data.get("request_id")}

    # --- Institution issues ---

    def _issues_search(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params, optional=("item_id", "link_session_id", "link_session_request_id")
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "item_id, link_session_id or link_session_request_id required",
            )
        data = self._app_call("/issues/search", credentials, body)
        return {"issues": data.get("issues", [])}

    def _issues_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("issue_id",))
        data = self._app_call("/issues/get", credentials, body)
        return {"issue": data.get("issue")}

    def _issues_subscribe(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("issue_id", "webhook"))
        data = self._app_call("/issues/subscribe", credentials, body)
        return {"subscribed": True, "request_id": data.get("request_id")}

    def _institution_issues_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("issue_id",))
        data = self._app_call("/beta/issues/v1/get", credentials, body)
        return _without_request_id(data)

    def _institution_issues_list(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("institution_id",))
        data = self._app_call("/beta/issues/v1/list", credentials, body)
        return {"issues": data.get("issues", [])}

    def _institution_issues_match(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("identifier_type", "identifier"))
        data = self._app_call("/beta/issues/v1/match", credentials, body)
        return {"item_id": data.get("item_id"), "issues": data.get("issues", [])}

    def _institution_issues_subscribe(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("issue_id", "webhook"))
        data = self._app_call("/beta/issues/v1/subscribe", credentials, body)
        return {"subscribed": True, "request_id": data.get("request_id")}

    def _institution_issues_unsubscribe(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("issue_id",))
        data = self._app_call("/beta/issues/v1/unsubscribe", credentials, body)
        return {"unsubscribed": True, "request_id": data.get("request_id")}

    # --- Plaid Network status ---

    def _get_network_status(self, params: dict, credentials: dict) -> dict:
        body = {
            "user": _body(params, ("phone_number",)),
            **_body(params, optional=("template_id",)),
        }
        data = self._app_call("/network/status/get", credentials, body)
        return _pluck(data, "network_status", "layer")

    def _get_profile_network_status(self, params: dict, credentials: dict) -> dict:
        body = {"user": _body(params, ("phone_number",))}
        data = self._app_call("/profile/network_status/get", credentials, body)
        return {"network_status": data.get("network_status")}

    # --- Transactions: Cashflow Report, rules, user insights ---

    def _cashflow_report_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("days_requested",), ("count", "cursor"))
        body.update(_account_options(params))
        data = self._item_call("/cashflow_report/get", credentials, body)
        return _without_request_id(data)

    def _cashflow_report_transactions_get(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(params, optional=("count", "cursor"))
        body.update(_account_options(params))
        data = self._item_call("/cashflow_report/transactions/get", credentials, body)
        return _without_request_id(data)

    def _cashflow_report_insights_get(self, params: dict, credentials: dict) -> dict:
        data = self._item_call("/cashflow_report/insights/get", credentials, {})
        return _without_request_id(data)

    def _cashflow_report_refresh(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("days_requested",))
        data = self._item_call("/cashflow_report/refresh", credentials, body)
        return {"refreshing": True, "request_id": data.get("request_id")}

    def _transactions_rules_create(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            (
                "client_user_id",
                "pfc_primary_category",
                "pfc_detailed_category",
                "rule_details",
            ),
        )
        data = self._app_call("/beta/transactions/rules/v1/create", credentials, body)
        return {"rule": data.get("rule")}

    def _transactions_rules_list(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("client_user_id",))
        data = self._app_call("/beta/transactions/rules/v1/list", credentials, body)
        return {"rules": data.get("rules", [])}

    def _transactions_rules_remove(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("client_user_id", "rule_id"))
        data = self._app_call("/beta/transactions/rules/v1/remove", credentials, body)
        return {"removed": True, "request_id": data.get("request_id")}

    def _transactions_user_insights_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("client_user_id",))
        data = self._app_call(
            "/beta/transactions/user_insights/v1/get", credentials, body
        )
        return _without_request_id(data)

    # --- Transfer return recovery ---

    def _transfer_return_recover(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("transfer_id", "amount"))
        body["idempotency_key"] = _idempotency_key(params)
        data = self._app_call("/transfer/return/recover", credentials, body)
        return {"recorded": True, "request_id": data.get("request_id")}

    # --- Assets ---

    def _asset_report_create(self, params: dict, credentials: dict) -> dict:
        if not credentials.get("access_token"):
            raise ExecutionError(BAD_REQUEST, "access_token credential required")
        body = _body(params, ("days_requested",))
        body["access_tokens"] = [credentials["access_token"]]
        options = _body(
            params,
            optional=(
                "client_report_id",
                "webhook",
                "include_fast_report",
                "products",
                "add_ons",
                "user",
                "require_all_items",
            ),
        )
        if options:
            body["options"] = options
        data = self._app_call("/asset_report/create", credentials, body)
        return _pluck(data, "asset_report_token", "asset_report_id")

    def _asset_report_get(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("asset_report_token",),
            ("include_insights", "fast_report"),
        )
        if params.get("days_to_include") is not None:
            body["options"] = {"days_to_include": params["days_to_include"]}
        data = self._app_call("/asset_report/get", credentials, body)
        return _pluck(data, "report", "warnings")

    def _asset_report_refresh(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("asset_report_token",), ("days_requested",))
        options = _body(params, optional=("client_report_id", "webhook", "user"))
        if options:
            body["options"] = options
        data = self._app_call("/asset_report/refresh", credentials, body)
        return _pluck(data, "asset_report_token", "asset_report_id")

    def _asset_report_filter(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("asset_report_token", "account_ids_to_exclude"))
        data = self._app_call("/asset_report/filter", credentials, body)
        return _pluck(data, "asset_report_token", "asset_report_id")

    def _asset_report_remove(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("asset_report_token",))
        data = self._app_call("/asset_report/remove", credentials, body)
        return {"removed": data.get("removed", True)}

    def _asset_report_audit_copy_remove(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("audit_copy_token",))
        data = self._app_call("/asset_report/audit_copy/remove", credentials, body)
        return {"removed": data.get("removed", True)}

    def _credit_audit_copy_token_remove(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("audit_copy_token",))
        data = self._app_call("/credit/audit_copy_token/remove", credentials, body)
        return {"removed": data.get("removed", True)}

    # --- Users ---

    def _user_create(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("client_user_id",),
            ("identity", "end_customer", "with_upgraded_user"),
        )
        data = self._app_call("/user/create", credentials, body)
        return _pluck(data, "user_id", "user_token")

    def _user_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("user_id",))
        data = self._app_call("/user/get", credentials, body)
        return _without_request_id(data)

    def _user_update(self, params: dict, credentials: dict) -> dict:
        body = {**_user_ref(params), **_body(params, ("identity",))}
        data = self._app_call("/user/update", credentials, body)
        return {"updated": True, "request_id": data.get("request_id")}

    def _user_remove(self, params: dict, credentials: dict) -> dict:
        data = self._app_call("/user/remove", credentials, _user_ref(params))
        return {"removed": True, "request_id": data.get("request_id")}

    def _user_identity_remove(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("user_id",))
        data = self._app_call("/user/identity/remove", credentials, body)
        return {"removed": True, "request_id": data.get("request_id")}

    def _user_products_terminate(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("user_id", "reason_code"), ("reason_note",))
        data = self._app_call("/user/products/terminate", credentials, body)
        return {"terminated": True, "request_id": data.get("request_id")}

    def _user_items_get(self, params: dict, credentials: dict) -> dict:
        data = self._app_call("/user/items/get", credentials, _user_ref(params))
        return {"items": data.get("items", [])}

    def _user_items_associate(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("user_id", "item_ids"))
        data = self._app_call("/user/items/associate", credentials, body)
        return {"associated": True, "request_id": data.get("request_id")}

    def _user_items_remove(self, params: dict, credentials: dict) -> dict:
        body = {**_user_ref(params), **_body(params, ("item_ids",))}
        data = self._app_call("/user/items/remove", credentials, body)
        return {"removed": True, "request_id": data.get("request_id")}

    def _user_third_party_token_remove(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("third_party_user_token",))
        data = self._app_call("/user/third_party_token/remove", credentials, body)
        return {"removed": data.get("removed", True)}

    def _user_transactions_refresh(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("user_id",))
        data = self._app_call("/user/transactions/refresh", credentials, body)
        return _pluck(data, "user_id", "results")

    def _user_financial_data_refresh(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("user_id",))
        data = self._app_call("/user/financial_data/refresh", credentials, body)
        return _pluck(data, "user_id", "results")

    def _credit_sessions_get(self, params: dict, credentials: dict) -> dict:
        data = self._app_call("/credit/sessions/get", credentials, _user_ref(params))
        return {"sessions": _drop_public_tokens(data.get("sessions", []))}

    def _sandbox_user_reset_login(self, params: dict, credentials: dict) -> dict:
        body = {**_user_ref(params), **_body(params, optional=("item_ids",))}
        data = self._app_call("/sandbox/user/reset_login", credentials, body)
        return {"reset_login": True, "request_id": data.get("request_id")}

    def _sandbox_user_fire_webhook(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("webhook", "webhook_code", "webhook_type"),
            ("user_id", "user_token"),
        )
        data = self._app_call("/sandbox/user/fire_webhook", credentials, body)
        return {"webhook_fired": data.get("webhook_fired")}

    # --- Income and employment ---

    def _credit_bank_income_get(self, params: dict, credentials: dict) -> dict:
        body = _user_ref(params)
        if params.get("count") is not None:
            body["options"] = {"count": params["count"]}
        data = self._app_call("/credit/bank_income/get", credentials, body)
        return {"bank_income": data.get("bank_income", [])}

    def _credit_payroll_income_get(self, params: dict, credentials: dict) -> dict:
        body = {**_user_ref(params), **_item_options(params)}
        data = self._app_call("/credit/payroll_income/get", credentials, body)
        return _pluck(data, "items", "error")

    def _credit_payroll_income_risk_signals_get(
        self, params: dict, credentials: dict
    ) -> dict:
        data = self._app_call(
            "/credit/payroll_income/risk_signals/get", credentials, _user_ref(params)
        )
        return _pluck(data, "items", "error")

    def _credit_payroll_income_refresh(self, params: dict, credentials: dict) -> dict:
        body = _user_ref(params)
        options = _body(params, optional=("item_ids", "webhook"))
        if options:
            body["options"] = options
        data = self._app_call("/credit/payroll_income/refresh", credentials, body)
        return {"verification_refresh_status": data.get("verification_refresh_status")}

    def _credit_payroll_income_parsing_config_update(
        self, params: dict, credentials: dict
    ) -> dict:
        body = {
            **_user_ref(params),
            **_body(params, ("parsing_config",), ("item_id",)),
        }
        data = self._app_call(
            "/credit/payroll_income/parsing_config/update", credentials, body
        )
        return {"updated": True, "request_id": data.get("request_id")}

    def _credit_bank_statements_uploads_get(
        self, params: dict, credentials: dict
    ) -> dict:
        body = {**_user_ref(params), **_item_options(params)}
        data = self._app_call("/credit/bank_statements/uploads/get", credentials, body)
        return {"items": data.get("items", [])}

    def _credit_employment_get(self, params: dict, credentials: dict) -> dict:
        data = self._app_call("/credit/employment/get", credentials, _user_ref(params))
        return {"items": data.get("items", [])}

    def _credit_bank_employment_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("user_token",))
        data = self._app_call("/beta/credit/v1/bank_employment/get", credentials, body)
        return {"bank_employment_reports": data.get("bank_employment_reports", [])}

    def _sandbox_income_fire_webhook(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("item_id", "webhook", "webhook_code"),
            ("user_id", "verification_status"),
        )
        data = self._app_call("/sandbox/income/fire_webhook", credentials, body)
        return {"fired": True, "request_id": data.get("request_id")}

    # --- Identity Verification and Business Verification ---

    def _identity_verification_create(self, params: dict, credentials: dict) -> dict:
        body = {
            **_end_user_ref(params),
            **_body(
                params,
                ("template_id",),
                ("language", "user", "is_idempotent"),
            ),
        }
        for flag in ("gave_consent", "is_shareable"):
            if not isinstance(params.get(flag), bool):
                raise ExecutionError(BAD_REQUEST, f"{flag} required")
            body[flag] = params[flag]
        data = self._app_call("/identity_verification/create", credentials, body)
        return _without_request_id(data)

    def _identity_verification_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("identity_verification_id",))
        data = self._app_call("/identity_verification/get", credentials, body)
        return _without_request_id(data)

    def _identity_verification_list(self, params: dict, credentials: dict) -> dict:
        body = {
            **_end_user_ref(params),
            **_body(params, ("template_id",), ("cursor",)),
        }
        data = self._app_call("/identity_verification/list", credentials, body)
        return _pluck(data, "identity_verifications", "next_cursor")

    def _identity_verification_retry(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("client_user_id", "template_id", "strategy"),
            ("user", "steps", "is_shareable"),
        )
        data = self._app_call("/identity_verification/retry", credentials, body)
        return _without_request_id(data)

    def _identity_verification_autofill_create(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(params, ("identity_verification_id",))
        data = self._app_call(
            "/identity_verification/autofill/create", credentials, body
        )
        return _pluck(data, "status", "user")

    def _business_verification_create(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("client_user_id",), ("business",))
        data = self._app_call("/business_verification/create", credentials, body)
        return _without_request_id(data)

    def _business_verification_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("business_verification_id",))
        data = self._app_call("/business_verification/get", credentials, body)
        return _without_request_id(data)

    # --- Monitor (watchlist screening) and Dashboard users ---

    def _screening(self, kind: str, action: str, params: dict, credentials: dict):
        spec = _SCREENING[kind]
        id_key, program_key = spec["id"], spec["program"]
        if action == "create":
            body = _body(params, ("search_terms",), ("client_user_id",))
        elif action == "update":
            body = _body(
                params,
                (id_key,),
                (
                    "search_terms",
                    "assignee",
                    "status",
                    "client_user_id",
                    "reset_fields",
                ),
            )
        elif action == "list":
            body = _body(
                params,
                (program_key,),
                ("client_user_id", "status", "assignee", "cursor"),
            )
        elif action == "program/get":
            body = _body(params, (program_key,))
        elif action == "program/list":
            body = _body(params, optional=("cursor",))
        elif action == "review/create":
            body = _body(params, (id_key,), ("comment",))
            for hits in ("confirmed_hits", "dismissed_hits"):
                body[hits] = params.get(hits) or []
        elif action == "get":
            body = _body(params, (id_key,))
        else:
            body = _body(params, (id_key,), ("cursor",))
        data = self._app_call(
            f"/watchlist_screening/{kind}/{action}", credentials, body
        )
        return _without_request_id(data)

    def _watchlist_screening_individual_create(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("individual", "create", params, credentials)

    def _watchlist_screening_individual_get(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("individual", "get", params, credentials)

    def _watchlist_screening_individual_update(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("individual", "update", params, credentials)

    def _watchlist_screening_individual_list(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("individual", "list", params, credentials)

    def _watchlist_screening_individual_history_list(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("individual", "history/list", params, credentials)

    def _watchlist_screening_individual_hit_list(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("individual", "hit/list", params, credentials)

    def _watchlist_screening_individual_review_create(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("individual", "review/create", params, credentials)

    def _watchlist_screening_individual_review_list(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("individual", "review/list", params, credentials)

    def _watchlist_screening_individual_program_get(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("individual", "program/get", params, credentials)

    def _watchlist_screening_individual_program_list(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("individual", "program/list", params, credentials)

    def _watchlist_screening_entity_create(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("entity", "create", params, credentials)

    def _watchlist_screening_entity_get(self, params: dict, credentials: dict) -> dict:
        return self._screening("entity", "get", params, credentials)

    def _watchlist_screening_entity_update(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("entity", "update", params, credentials)

    def _watchlist_screening_entity_list(self, params: dict, credentials: dict) -> dict:
        return self._screening("entity", "list", params, credentials)

    def _watchlist_screening_entity_history_list(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("entity", "history/list", params, credentials)

    def _watchlist_screening_entity_hit_list(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("entity", "hit/list", params, credentials)

    def _watchlist_screening_entity_review_create(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("entity", "review/create", params, credentials)

    def _watchlist_screening_entity_review_list(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("entity", "review/list", params, credentials)

    def _watchlist_screening_entity_program_get(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("entity", "program/get", params, credentials)

    def _watchlist_screening_entity_program_list(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._screening("entity", "program/list", params, credentials)

    def _dashboard_user_get(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("dashboard_user_id",))
        data = self._app_call("/dashboard_user/get", credentials, body)
        return _without_request_id(data)

    def _dashboard_user_list(self, params: dict, credentials: dict) -> dict:
        body = _body(params, optional=("cursor",))
        data = self._app_call("/dashboard_user/list", credentials, body)
        return _pluck(data, "dashboard_users", "next_cursor")

    # --- Protect, EWA and cash advance insights ---

    def _protect_compute(self, params: dict, credentials: dict) -> dict:
        body = {
            "user": _end_user_ref(params),
            **_body(params, ("model",), ("model_inputs",)),
        }
        data = self._app_call("/protect/compute", credentials, body)
        return _without_request_id(data)

    def _protect_user_insights_get(self, params: dict, credentials: dict) -> dict:
        data = self._app_call(
            "/protect/user/insights/get", credentials, _end_user_ref(params)
        )
        return _pluck(data, "user_id", "latest_scored_event", "reports")

    def _protect_report_create(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("report_type", "report_confidence", "report_source"),
            ("user_id", "incident_event", "bank_account", "ach_return_code", "notes"),
        )
        data = self._app_call("/protect/report/create", credentials, body)
        return {"report_id": data.get("report_id")}

    def _protect_cash_advance_decision_create(
        self, params: dict, credentials: dict
    ) -> dict:
        body = {
            "user": _end_user_ref(params),
            **_body(
                params,
                ("decision", "decision_time"),
                (
                    "is_taken",
                    "client_advance_id",
                    "advance_type",
                    "previous_advance_count",
                    "cash_advance",
                ),
            ),
        }
        data = self._app_call(
            "/protect/cash_advance/decision/create", credentials, body
        )
        return {"recorded": True, "request_id": data.get("request_id")}

    def _protect_cash_advance_repayment_create(
        self, params: dict, credentials: dict
    ) -> dict:
        body = {
            "user": _end_user_ref(params),
            **_body(
                params,
                ("client_advance_id", "status", "repayment"),
                ("repayment_time",),
            ),
        }
        data = self._app_call(
            "/protect/cash_advance/repayment/create", credentials, body
        )
        return {"recorded": True, "request_id": data.get("request_id")}

    def _ewa_report_get(self, params: dict, credentials: dict) -> dict:
        data = self._item_call("/beta/ewa_report/v1/get", credentials, {})
        return _without_request_id(data)

    def _cash_advance_income_insights_get(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(params, ("user_id",))
        data = self._app_call(
            "/beta/cash_advance/income_insights/v1/get", credentials, body
        )
        return _without_request_id(data)


# --- Module helpers ---


def _body(params: dict, required=(), optional=()) -> dict:
    """Copy named params into a request body, enforcing the required ones."""
    missing = [k for k in required if params.get(k) in (None, "", [], {})]
    if missing:
        raise ExecutionError(BAD_REQUEST, f"{', '.join(missing)} required")
    body = {k: params[k] for k in required}
    body.update({k: params[k] for k in optional if params.get(k) is not None})
    return body


def _account_options(params: dict) -> dict:
    if params.get("account_ids"):
        return {"options": {"account_ids": params["account_ids"]}}
    return {}


_SCREENING = {
    "individual": {"id": "watchlist_screening_id", "program": "watchlist_program_id"},
    "entity": {
        "id": "entity_watchlist_screening_id",
        "program": "entity_watchlist_program_id",
    },
}


def _one_of(params: dict, keys) -> dict:
    body = {k: params[k] for k in keys if params.get(k)}
    if not body:
        raise ExecutionError(BAD_REQUEST, f"{' or '.join(keys)} required")
    return body


def _user_ref(params: dict) -> dict:
    """Plaid user handle: user_id, or user_token on older integrations."""
    return _one_of(params, ("user_id", "user_token"))


def _end_user_ref(params: dict) -> dict:
    """End user for Identity Verification and Protect: user_id or client_user_id."""
    return _one_of(params, ("user_id", "client_user_id"))


def _item_options(params: dict) -> dict:
    if params.get("item_ids"):
        return {"options": {"item_ids": params["item_ids"]}}
    return {}


def _pluck(data: dict, *keys: str) -> dict:
    return {k: data.get(k) for k in keys}


def _drop_public_tokens(sessions: list) -> list:
    for session in sessions:
        # on_success.public_token: exchangeable for an Item access_token
        (session.get("on_success") or {}).pop("public_token", None)
        for added in (session.get("results") or {}).get("item_add_results") or []:
            # item_add_results[].public_token: exchangeable for an Item access_token
            added.pop("public_token", None)
    return sessions


def _without_request_id(data: dict) -> dict:
    return {k: v for k, v in data.items() if k != "request_id"}


def _idempotency_key(params: dict, max_len: int = IDEMPOTENCY_KEY_MAX) -> str:
    """Dedup token for money movers; generated when the caller omits one."""
    key = params.get("idempotency_key")
    if key is None:
        return str(uuid.uuid4())
    if not isinstance(key, str) or not key:
        raise ExecutionError(BAD_REQUEST, "idempotency_key must be a non-empty string")
    if len(key) > max_len:
        raise ExecutionError(BAD_REQUEST, f"idempotency_key exceeds {max_len} chars")
    return key
