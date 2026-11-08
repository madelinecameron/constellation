"""Wise (TransferWise) provider adapter — minimal viable surface.

Capability map:
    wise.list_profiles   -> GET  /v2/profiles
    wise.list_balances   -> GET  /v4/profiles/{profile_id}/balances?types=STANDARD
    wise.create_quote    -> POST /v3/profiles/{profile_id}/quotes
    wise.list_recipients -> GET  /v2/accounts?profile={id}
    wise.list_transfers  -> GET  /v1/transfers
    wise.get_transfer    -> GET  /v1/transfers/{id}

Notes:
    - Auth: Bearer access_token (OAuth user-delegated or own-account API token).
    - Sandbox: ``api.wise-sandbox.com``; live: ``api.transferwise.com``.
    - Endpoints that exist only in Wise's calendar-versioned API use ``CALVER``.
    - Multi-step transfer flow (quote → recipient → transfer → fund) is the
      caller's responsibility. This connector exposes the building blocks.
    - Calls Wise dedupes with ``X-idempotence-uuid`` take ``idempotency_key``;
      the adapter generates a UUID4 when the caller omits one.
"""

import base64
import uuid
from typing import Any
from urllib.parse import quote

from clawband_connector import (
    BAD_REQUEST,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

LIVE_BASE = "https://api.transferwise.com"
SANDBOX_BASE = "https://api.wise-sandbox.com"
CALVER = "/2026Q4"
MAX_DOCUMENT_BYTES = 10 * 1024 * 1024


class WiseAdapter:
    def __init__(self):
        self._http_factory = lambda base, session=None: HTTPClient(
            base_url=base, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "wise.list_profiles": self._list_profiles,
            "wise.get_profile": self._get_profile,
            "wise.list_balances": self._list_balances,
            "wise.get_balance_statement": self._get_balance_statement,
            "wise.create_quote": self._create_quote,
            "wise.get_quote": self._get_quote,
            "wise.list_recipients": self._list_recipients,
            "wise.get_recipient": self._get_recipient,
            "wise.get_recipient_requirements": self._get_recipient_requirements,
            "wise.create_recipient": self._create_recipient,
            "wise.list_transfers": self._list_transfers,
            "wise.get_transfer": self._get_transfer,
            "wise.list_transfer_requirements": self._list_transfer_requirements,
            "wise.create_transfer": self._create_transfer,
            "wise.fund_transfer": self._fund_transfer,
            "wise.cancel_transfer": self._cancel_transfer,
            "wise.list_currencies": self._list_currencies,
            "wise.get_balance": self._get_balance,
            "wise.create_balance": self._create_balance,
            "wise.delete_balance": self._delete_balance,
            "wise.move_balance": self._move_balance,
            "wise.get_balance_capacity": self._get_balance_capacity,
            "wise.get_total_funds": self._get_total_funds,
            "wise.set_excess_money_account": self._set_excess_money_account,
            "wise.list_hold_limit_breaches": self._list_hold_limit_breaches,
            "wise.close_hold_limit_breach": self._close_hold_limit_breach,
            "wise.list_activities": self._list_activities,
            "wise.get_multi_currency_account": self._get_multi_currency_account,
            "wise.get_multi_currency_account_eligibility": self._get_multi_currency_account_eligibility,
            "wise.list_available_balance_currencies": self._list_available_balance_currencies,
            "wise.list_payin_currencies": self._list_payin_currencies,
            "wise.list_account_details": self._list_account_details,
            "wise.list_account_details_orders": self._list_account_details_orders,
            "wise.create_account_details_order": self._create_account_details_order,
            "wise.create_bank_details": self._create_bank_details,
            "wise.return_account_details_payment": self._return_account_details_payment,
            "wise.get_rates": self._get_rates,
            "wise.get_comparison": self._get_comparison,
            "wise.update_quote": self._update_quote,
            "wise.get_quote_account_requirements": self._get_quote_account_requirements,
            "wise.refresh_quote_account_requirements": self._refresh_quote_account_requirements,
            "wise.check_recipient_compatibility": self._check_recipient_compatibility,
            "wise.accept_recipient_confirmations": self._accept_recipient_confirmations,
            "wise.deactivate_recipient": self._deactivate_recipient,
            "wise.list_transfer_payments": self._list_transfer_payments,
            "wise.get_delivery_estimate": self._get_delivery_estimate,
            "wise.get_transfer_payout_info": self._get_transfer_payout_info,
            "wise.get_transfer_deposit_details": self._get_transfer_deposit_details,
            "wise.get_transfer_receipt": self._get_transfer_receipt,
            "wise.get_transfer_us_combined_receipt": self._get_transfer_us_combined_receipt,
            "wise.get_transfer_noc": self._get_transfer_noc,
            "wise.create_third_party_transfer": self._create_third_party_transfer,
            "wise.get_third_party_transfer": self._get_third_party_transfer,
            "wise.create_paynow_payment": self._create_paynow_payment,
            "wise.create_batch_group": self._create_batch_group,
            "wise.get_batch_group": self._get_batch_group,
            "wise.update_batch_group": self._update_batch_group,
            "wise.create_batch_transfer": self._create_batch_transfer,
            "wise.fund_batch_group": self._fund_batch_group,
            "wise.create_batch_payment_initiation": self._create_batch_payment_initiation,
            "wise.get_batch_payment_initiation": self._get_batch_payment_initiation,
            "wise.list_direct_debit_accounts": self._list_direct_debit_accounts,
            "wise.create_direct_debit_account": self._create_direct_debit_account,
            "wise.get_me": self._get_me,
            "wise.get_user": self._get_user,
            "wise.get_user_contact_email": self._get_user_contact_email,
            "wise.set_user_contact_email": self._set_user_contact_email,
            "wise.list_addresses": self._list_addresses,
            "wise.get_address": self._get_address,
            "wise.create_address": self._create_address,
            "wise.get_address_requirements": self._get_address_requirements,
            "wise.list_profile_webhooks": self._list_profile_webhooks,
            "wise.get_profile_webhook": self._get_profile_webhook,
            "wise.create_profile_webhook": self._create_profile_webhook,
            "wise.delete_profile_webhook": self._delete_profile_webhook,
            "wise.list_cards": self._list_cards,
            "wise.get_card": self._get_card,
            "wise.update_card_status": self._update_card_status,
            "wise.reset_card_pin_count": self._reset_card_pin_count,
            "wise.get_card_permissions": self._get_card_permissions,
            "wise.update_card_permissions": self._update_card_permissions,
            "wise.get_card_production": self._get_card_production,
            "wise.produce_card": self._produce_card,
            "wise.list_card_payment_tokens": self._list_card_payment_tokens,
            "wise.activate_card_payment_token": self._activate_card_payment_token,
            "wise.list_card_orders": self._list_card_orders,
            "wise.get_card_order": self._get_card_order,
            "wise.create_card_order": self._create_card_order,
            "wise.list_card_programs": self._list_card_programs,
            "wise.get_card_order_requirements": self._get_card_order_requirements,
            "wise.cancel_card_order": self._cancel_card_order,
            "wise.validate_card_address": self._validate_card_address,
            "wise.list_card_transactions": self._list_card_transactions,
            "wise.get_card_transaction": self._get_card_transaction,
            "wise.get_card_spend_limits": self._get_card_spend_limits,
            "wise.update_card_spend_limits": self._update_card_spend_limits,
            "wise.delete_card_spend_limit": self._delete_card_spend_limit,
            "wise.get_profile_spend_limits": self._get_profile_spend_limits,
            "wise.update_profile_spend_limits": self._update_profile_spend_limits,
            "wise.list_dispute_reasons": self._list_dispute_reasons,
            "wise.list_disputes": self._list_disputes,
            "wise.get_dispute": self._get_dispute,
            "wise.submit_dispute": self._submit_dispute,
            "wise.withdraw_dispute": self._withdraw_dispute,
            "wise.submit_3ds_challenge_result": self._submit_3ds_challenge_result,
            "wise.create_personal_profile": self._create_personal_profile,
            "wise.update_personal_profile": self._update_personal_profile,
            "wise.create_business_profile": self._create_business_profile,
            "wise.update_business_profile": self._update_business_profile,
            "wise.get_business_representative": self._get_business_representative,
            "wise.update_business_representative": self._update_business_representative,
            "wise.list_directors": self._list_directors,
            "wise.add_directors": self._add_directors,
            "wise.replace_directors": self._replace_directors,
            "wise.list_ubos": self._list_ubos,
            "wise.add_ubos": self._add_ubos,
            "wise.replace_ubos": self._replace_ubos,
            "wise.open_profile_update_window": self._open_profile_update_window,
            "wise.close_profile_update_window": self._close_profile_update_window,
            "wise.create_verification_document": self._create_verification_document,
            "wise.update_verification_document": self._update_verification_document,
            "wise.check_verification_status": self._check_verification_status,
            "wise.list_required_evidences": self._list_required_evidences,
            "wise.submit_verification_evidences": self._submit_verification_evidences,
            "wise.list_kyc_reviews": self._list_kyc_reviews,
            "wise.get_kyc_review": self._get_kyc_review,
            "wise.create_kyc_review": self._create_kyc_review,
            "wise.update_kyc_review": self._update_kyc_review,
            "wise.simulate_balance_topup": self._simulate_balance_topup,
            "wise.simulate_transfer_state": self._simulate_transfer_state,
            "wise.simulate_transfer_payout_failure": self._simulate_transfer_payout_failure,
            "wise.simulate_incoming_bank_transfer": self._simulate_incoming_bank_transfer,
            "wise.simulate_incoming_swift": self._simulate_incoming_swift,
            "wise.simulate_profile_verification": self._simulate_profile_verification,
            "wise.simulate_verify_all_profiles": self._simulate_verify_all_profiles,
            "wise.simulate_card_production": self._simulate_card_production,
            "wise.simulate_card_authorisation": self._simulate_card_authorisation,
            "wise.simulate_card_clearing": self._simulate_card_clearing,
            "wise.simulate_card_reversal": self._simulate_card_reversal,
            "wise.list_simulated_card_transactions": self._list_simulated_card_transactions,
            "wise.list_simulated_kyc_requirements": self._list_simulated_kyc_requirements,
            "wise.simulate_kyc_requirement_add": self._simulate_kyc_requirement_add,
            "wise.simulate_kyc_requirement_submit": self._simulate_kyc_requirement_submit,
            "wise.simulate_kyc_review_verify": self._simulate_kyc_review_verify,
            "wise.get_account_details": self._get_account_details,
            "wise.get_cardholder_spend_limits": self._get_cardholder_spend_limits,
            "wise.update_cardholder_spend_limits": self._update_cardholder_spend_limits,
            "wise.delete_cardholder_spend_limits": self._delete_cardholder_spend_limits,
            "wise.create_payment_instrument": self._create_payment_instrument,
            "wise.get_payment_instrument": self._get_payment_instrument,
            "wise.confirm_payment_instrument": self._confirm_payment_instrument,
            "wise.list_payment_instrument_payins": self._list_payment_instrument_payins,
            "wise.create_payment_instrument_payin": self._create_payment_instrument_payin,
            "wise.simulate_payment_instrument_status": self._simulate_payment_instrument_status,
            "wise.simulate_payin_status": self._simulate_payin_status,
            "wise.create_recipient_link_request": self._create_recipient_link_request,
            "wise.create_payment_instrument_link_request": self._create_payment_instrument_link_request,
            "wise.create_kyc_review_link_request": self._create_kyc_review_link_request,
            "wise.get_embedded_link_request": self._get_embedded_link_request,
            "wise.simulate_transfer_delivery_update": self._simulate_transfer_delivery_update,
            "wise.simulate_sanction_case": self._simulate_sanction_case,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "wise.get_me", credentials)

    def _http(
        self, params: dict, credentials: dict, retry: bool = True
    ) -> tuple[HTTPClient, dict]:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        env = (
            params.get("environment") or credentials.get("environment") or "sandbox"
        ).lower()
        base = LIVE_BASE if env == "live" else SANDBOX_BASE
        http = self._http_factory(base)
        if not retry:
            http.max_retries = 0
        return http, {"Authorization": f"Bearer {token}"}

    # -- Profiles / balances --------------------------------------------------

    def _list_profiles(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        profiles = http.get_json("/v2/profiles", headers=headers)
        return {
            "profiles": [
                {
                    "id": p.get("id"),
                    "type": p.get("type"),
                    "category": p.get("category"),
                    "user_id": p.get("userId"),
                    "details": p.get("details"),
                }
                for p in profiles
            ]
        }

    def _list_balances(self, params: dict, credentials: dict) -> dict:
        profile_id = _required(params, "profile_id")
        http, headers = self._http(params, credentials)
        query = {"types": params.get("types", "STANDARD")}
        balances = http.get_json(
            f"/v4/profiles/{profile_id}/balances", params=query, headers=headers
        )
        return {
            "balances": [
                {
                    "id": b.get("id"),
                    "currency": b.get("currency"),
                    "amount_value": (b.get("amount") or {}).get("value"),
                    "amount_currency": (b.get("amount") or {}).get("currency"),
                    "type": b.get("type"),
                    "creation_time": b.get("creationTime"),
                }
                for b in balances
            ]
        }

    # -- Quotes / recipients --------------------------------------------------

    def _create_quote(self, params: dict, credentials: dict) -> dict:
        profile_id = _required(params, "profile_id")
        source_currency = _required(params, "source_currency")
        target_currency = _required(params, "target_currency")
        body: dict = {
            "sourceCurrency": source_currency,
            "targetCurrency": target_currency,
            "payOut": params.get("pay_out", "BANK_TRANSFER"),
        }
        if "source_amount" in params:
            body["sourceAmount"] = float(params["source_amount"])
        elif "target_amount" in params:
            body["targetAmount"] = float(params["target_amount"])
        else:
            raise ExecutionError(
                BAD_REQUEST, "create_quote requires source_amount or target_amount"
            )
        if params.get("preferred_pay_in"):
            body["preferredPayIn"] = params["preferred_pay_in"]
        if params.get("target_account") is not None:
            body["targetAccount"] = params["target_account"]
        if params.get("payment_metadata"):
            body["paymentMetadata"] = params["payment_metadata"]

        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v3/profiles/{profile_id}/quotes",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"quote": resp}

    def _list_recipients(self, params: dict, credentials: dict) -> dict:
        profile_id = _required(params, "profile_id")
        http, headers = self._http(params, credentials)
        query: dict[str, str] = {"profile": str(profile_id)}
        if params.get("currency"):
            query["currency"] = params["currency"]
        resp = http.get_json("/v2/accounts", params=query, headers=headers)
        return {
            "recipients": [
                {
                    "id": r.get("id"),
                    "currency": r.get("currency"),
                    "country": r.get("country"),
                    "type": r.get("type"),
                    "account_holder_name": r.get("accountHolderName"),
                    "details": r.get("details"),
                }
                for r in resp.get("content") or []
            ]
        }

    # -- Transfers ------------------------------------------------------------

    def _list_transfers(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 50), 1, 1000)),
            "offset": str(int(params.get("offset", 0))),
        }
        for src, dst in (
            ("profile", "profile"),
            ("status", "status"),
            ("source_currency", "sourceCurrency"),
            ("target_currency", "targetCurrency"),
            ("created_date_start", "createdDateStart"),
            ("created_date_end", "createdDateEnd"),
        ):
            if params.get(src):
                query[dst] = params[src]
        transfers = http.get_json("/v1/transfers", params=query, headers=headers)
        return {"transfers": [_strip_transfer(t) for t in transfers]}

    def _get_transfer(self, params: dict, credentials: dict) -> dict:
        transfer_id = _required(params, "transfer_id")
        http, headers = self._http(params, credentials)
        t = http.get_json(f"/v1/transfers/{transfer_id}", headers=headers)
        return {"transfer": _strip_transfer(t)}

    # -- Additional read endpoints --------------------------------------------

    def _get_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _required(params, "profile_id")
        http, headers = self._http(params, credentials)
        p = http.get_json(f"/v2/profiles/{profile_id}", headers=headers)
        return {"profile": p}

    def _get_balance_statement(self, params: dict, credentials: dict) -> dict:
        profile_id = _required(params, "profile_id")
        balance_id = _required(params, "balance_id")
        interval_start = _required(params, "interval_start")
        interval_end = _required(params, "interval_end")
        http, headers = self._http(params, credentials)
        query = {
            "currency": params.get("currency", ""),
            "intervalStart": interval_start,
            "intervalEnd": interval_end,
            "type": params.get("type", "FLAT"),
        }
        # currency is required by Wise but typically derived from balance
        if not query["currency"]:
            query.pop("currency")
        resp = http.get_json(
            f"/v1/profiles/{profile_id}/balance-statements/{balance_id}/statement.json",
            params=query,
            headers=headers,
        )
        return {"statement": resp}

    def _get_quote(self, params: dict, credentials: dict) -> dict:
        profile_id = _required(params, "profile_id")
        quote_id = _required(params, "quote_id")
        http, headers = self._http(params, credentials)
        q = http.get_json(
            f"/v3/profiles/{profile_id}/quotes/{quote_id}", headers=headers
        )
        return {"quote": q}

    def _get_recipient(self, params: dict, credentials: dict) -> dict:
        recipient_id = _required(params, "recipient_id")
        http, headers = self._http(params, credentials)
        r = http.get_json(f"/v2/accounts/{recipient_id}", headers=headers)
        return {"recipient": r}

    def _get_recipient_requirements(self, params: dict, credentials: dict) -> dict:
        source_currency = _required(params, "source_currency")
        target_currency = _required(params, "target_currency")
        source_amount = _required(params, "source_amount")
        http, headers = self._http(params, credentials)
        query = {
            "source": source_currency,
            "target": target_currency,
            "sourceAmount": str(source_amount),
        }
        resp = http.get_json("/v1/account-requirements", params=query, headers=headers)
        return {"requirements": resp}

    def _create_recipient(self, params: dict, credentials: dict) -> dict:
        profile_id = _required(params, "profile_id")
        body = {
            "profile": profile_id,
            "currency": _required(params, "currency"),
            "type": _required(params, "type"),
            "accountHolderName": _required(params, "account_holder_name"),
            "details": _required(params, "details"),
        }
        http, headers = self._http(params, credentials)
        resp = http.post(
            "/v1/accounts",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"recipient": resp}

    def _list_transfer_requirements(self, params: dict, credentials: dict) -> dict:
        target_account = _required(params, "target_account")
        quote_uuid = _required(params, "quote_uuid")
        body = {"targetAccount": target_account, "quoteUuid": quote_uuid}
        http, headers = self._http(params, credentials)
        resp = http.post(
            "/v1/transfer-requirements",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"requirements": resp}

    def _create_transfer(self, params: dict, credentials: dict) -> dict:
        target_account = _required(params, "target_account")
        quote_uuid = _required(params, "quote_uuid")
        customer_txn_id = _required(params, "customer_transaction_id")
        body = {
            "targetAccount": target_account,
            "quoteUuid": quote_uuid,
            "customerTransactionId": customer_txn_id,
            "details": params.get("details", {}),
        }
        http, headers = self._http(params, credentials)
        resp = http.post(
            "/v1/transfers",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"transfer": _strip_transfer(resp)}

    def _fund_transfer(self, params: dict, credentials: dict) -> dict:
        profile_id = _required(params, "profile_id")
        transfer_id = _required(params, "transfer_id")
        body = {"type": params.get("type", "BALANCE")}
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v3/profiles/{profile_id}/transfers/{transfer_id}/payments",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"funding": resp}

    def _cancel_transfer(self, params: dict, credentials: dict) -> dict:
        transfer_id = _required(params, "transfer_id")
        http, headers = self._http(params, credentials)
        resp = http.put(f"/v1/transfers/{transfer_id}/cancel", headers=headers).json()
        return {"transfer": _strip_transfer(resp)}

    def _list_currencies(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        currencies = http.get_json("/v1/currencies", headers=headers)
        return {"currencies": currencies}

    # -- Balances / accounts --------------------------------------------------

    def _get_balance(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        balance_id = _seg(params, "balance_id")
        http, headers = self._http(params, credentials)
        b = http.get_json(
            f"/v4/profiles/{profile_id}/balances/{balance_id}", headers=headers
        )
        return {"balance": b}

    def _create_balance(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = {
            "currency": _required(params, "currency"),
            "type": params.get("type", "STANDARD"),
        }
        if body["type"] == "SAVINGS":
            body["name"] = _required(params, "name")
        elif params.get("name"):
            body["name"] = params["name"]
        key = _idempotency_key(params)
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v4/profiles/{profile_id}/balances",
            json=body,
            headers=_json_headers(headers, **{"X-idempotence-uuid": key}),
        ).json()
        return {"balance": resp, "idempotency_key": key}

    def _delete_balance(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        balance_id = _seg(params, "balance_id")
        http, headers = self._http(params, credentials)
        resp = http.delete(
            f"/v4/profiles/{profile_id}/balances/{balance_id}", headers=headers
        )
        return {"deleted": True, "balance": _body(resp)}

    def _move_balance(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = _pick(
            params,
            (
                ("quote_id", "quoteId"),
                ("source_balance_id", "sourceBalanceId"),
                ("target_balance_id", "targetBalanceId"),
            ),
        )
        if params.get("amount") is not None:
            body["amount"] = {
                "value": float(params["amount"]),
                "currency": _required(params, "currency"),
            }
        if "quoteId" not in body and "amount" not in body:
            raise ExecutionError(
                BAD_REQUEST, "move_balance requires quote_id or amount and currency"
            )
        key = _idempotency_key(params)
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v2/profiles/{profile_id}/balance-movements",
            json=body,
            headers=_json_headers(headers, **{"X-idempotence-uuid": key}),
        ).json()
        return {"movement": resp, "idempotency_key": key}

    def _get_balance_capacity(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        query = {"currency": _required(params, "currency")}
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v1/profiles/{profile_id}/balance-capacity",
            params=query,
            headers=headers,
        )
        return {"capacity": resp}

    def _get_total_funds(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        currency = _seg(params, "currency")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v1/profiles/{profile_id}/total-funds/{currency}", headers=headers
        )
        return {"total_funds": resp}

    def _set_excess_money_account(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = {"recipientId": _required(params, "recipient_id")}
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v1/profiles/{profile_id}/excess-money-account",
            json=body,
            headers=_json_headers(headers),
        )
        return {"excess_money_account": _body(resp)}

    def _list_hold_limit_breaches(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        query = _pick(params, (("state", "state"), ("closing_reason", "closingReason")))
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v1/profiles/{profile_id}/balances/hold-limit-breach",
            params=query,
            headers=headers,
        )
        return {"hold_limit_breaches": resp or []}

    def _close_hold_limit_breach(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        breach_id = _seg(params, "hold_limit_breach_id")
        body = {
            "targetRecipientId": _required(params, "target_recipient_id"),
            "state": "CLOSED",
        }
        http, headers = self._http(params, credentials)
        http.post(
            f"/v1/profiles/{profile_id}/balances/hold-limit-breach/{breach_id}",
            json=body,
            headers=_json_headers(headers),
        )
        return {"closed": True, "hold_limit_breach_id": params["hold_limit_breach_id"]}

    def _list_activities(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        query = _pick(
            params,
            (
                ("monetary_resource_type", "monetaryResourceType"),
                ("status", "status"),
                ("since", "since"),
                ("until", "until"),
                ("next_cursor", "nextCursor"),
            ),
        )
        query["size"] = str(_clamp(params.get("size", 10), 1, 100))
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v1/profiles/{profile_id}/activities", params=query, headers=headers
        )
        return {
            "activities": resp.get("activities") or [],
            "next_cursor": resp.get("cursor"),
        }

    def _get_multi_currency_account(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v4/profiles/{profile_id}/multi-currency-account", headers=headers
        )
        return {"multi_currency_account": resp}

    def _get_multi_currency_account_eligibility(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _pick(
            params,
            (("profile_id", "profileId"), ("country", "country"), ("state", "state")),
        )
        if "profileId" not in query and "country" not in query:
            raise ExecutionError(
                BAD_REQUEST, "eligibility check requires profile_id or country"
            )
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            "/v4/multi-currency-account/eligibility", params=query, headers=headers
        )
        return {"eligibility": resp}

    def _list_available_balance_currencies(
        self, params: dict, credentials: dict
    ) -> dict:
        profile_id = _seg(params, "profile_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            "/v2/borderless-accounts-configuration/profiles/"
            f"{profile_id}/available-currencies",
            headers=headers,
        )
        return {"currencies": resp or []}

    def _list_payin_currencies(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            "/v2/borderless-accounts-configuration/profiles/"
            f"{profile_id}/payin-currencies",
            headers=headers,
        )
        return {"currencies": resp or []}

    def _list_account_details(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v1/profiles/{profile_id}/account-details", headers=headers
        )
        return {"account_details": resp or []}

    def _list_account_details_orders(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        query = {"currency": _required(params, "currency")}
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v3/profiles/{profile_id}/account-details-orders",
            params=query,
            headers=headers,
        )
        return {"orders": resp or []}

    def _create_account_details_order(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = {"currency": _required(params, "currency")}
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v1/profiles/{profile_id}/account-details-orders",
            json=body,
            headers=_json_headers(headers),
        )
        return {"order": _body(resp)}

    def _create_bank_details(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = {"targetAccountId": _required(params, "balance_id")}
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v3/profiles/{profile_id}/bank-details",
            json=body,
            headers=_json_headers(headers),
        )
        return {"bank_details": _body(resp)}

    def _return_account_details_payment(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        payment_id = _seg(params, "payment_id")
        body = _pick(params, (("reason", "reason"),))
        http, headers = self._http(params, credentials, retry=False)
        resp = http.post(
            f"/v1/profiles/{profile_id}/account-details/payments/{payment_id}/returns",
            json=body,
            headers=_json_headers(headers),
        )
        return {"return": _body(resp)}

    def _get_rates(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            (
                ("source", "source"),
                ("target", "target"),
                ("time", "time"),
                ("from", "from"),
                ("to", "to"),
                ("group", "group"),
            ),
        )
        http, headers = self._http(params, credentials)
        resp = http.get_json("/v1/rates", params=query, headers=headers)
        return {"rates": resp or []}

    def _get_comparison(self, params: dict, credentials: dict) -> dict:
        query = {
            "sourceCurrency": _required(params, "source_currency"),
            "targetCurrency": _required(params, "target_currency"),
        }
        query.update(
            _pick(
                params,
                (
                    ("send_amount", "sendAmount"),
                    ("recipient_gets_amount", "recipientGetsAmount"),
                    ("source_country", "sourceCountry"),
                    ("target_country", "targetCountry"),
                    ("provider_country", "providerCountry"),
                    ("pay_in_method", "payInMethod"),
                    ("filter", "filter"),
                    ("providers", "providers"),
                    ("number_of_providers", "numberOfProviders"),
                    ("include_wise", "includeWise"),
                ),
            )
        )
        if "sendAmount" not in query and "recipientGetsAmount" not in query:
            raise ExecutionError(
                BAD_REQUEST,
                "get_comparison requires send_amount or recipient_gets_amount",
            )
        if "includeWise" in query:
            query["includeWise"] = "true" if query["includeWise"] else "false"
        http, headers = self._http(params, credentials)
        resp = http.get_json("/v4/comparisons", params=query, headers=headers)
        return {"comparison": resp}

    # -- Quotes / recipients (extended) ---------------------------------------

    def _update_quote(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        quote_id = _seg(params, "quote_id")
        body = _pick(
            params,
            (
                ("target_account", "targetAccount"),
                ("pay_out", "payOut"),
                ("payment_metadata", "paymentMetadata"),
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_quote requires target_account, pay_out or metadata"
            )
        http, headers = self._http(params, credentials)
        resp = http.patch(
            f"/v3/profiles/{profile_id}/quotes/{quote_id}",
            json=body,
            headers={**headers, "Content-Type": "application/merge-patch+json"},
        ).json()
        return {"quote": resp}

    def _get_quote_account_requirements(self, params: dict, credentials: dict) -> dict:
        quote_id = _seg(params, "quote_id")
        query = _pick(
            params, (("originator_legal_entity_type", "originatorLegalEntityType"),)
        )
        if params.get("address_required") is not None:
            query["addressRequired"] = "true" if params["address_required"] else "false"
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v1/quotes/{quote_id}/account-requirements",
            params=query,
            headers={**headers, "Accept-Minor-Version": "1"},
        )
        return {"requirements": resp}

    def _refresh_quote_account_requirements(
        self, params: dict, credentials: dict
    ) -> dict:
        quote_id = _seg(params, "quote_id")
        query = _pick(
            params, (("originator_legal_entity_type", "originatorLegalEntityType"),)
        )
        body = _pick(
            params,
            (
                ("profile_id", "profile"),
                ("currency", "currency"),
                ("type", "type"),
                ("account_holder_name", "accountHolderName"),
                ("owned_by_customer", "ownedByCustomer"),
                ("details", "details"),
            ),
        )
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v1/quotes/{quote_id}/account-requirements",
            params=query,
            json=body,
            headers=_json_headers(headers, **{"Accept-Minor-Version": "1"}),
        ).json()
        return {"requirements": resp}

    def _check_recipient_compatibility(self, params: dict, credentials: dict) -> dict:
        recipient_id = _seg(params, "recipient_id")
        quote_id = _seg(params, "quote_id")
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v2/accounts/{recipient_id}/quotes/{quote_id}/compatibility",
            headers=headers,
        )
        return {"compatibility": _body(resp)}

    def _accept_recipient_confirmations(self, params: dict, credentials: dict) -> dict:
        recipient_id = _seg(params, "recipient_id")
        query = _pick(params, (("quote_id", "quoteId"),))
        body = {"acceptedOutcomes": bool(params.get("accepted_outcomes", True))}
        http, headers = self._http(params, credentials)
        resp = http.patch(
            f"/v2/accounts/{recipient_id}/confirmations",
            params=query,
            json=body,
            headers=_json_headers(headers),
        )
        return {"recipient": _body(resp)}

    def _deactivate_recipient(self, params: dict, credentials: dict) -> dict:
        recipient_id = _seg(params, "recipient_id")
        http, headers = self._http(params, credentials)
        resp = http.delete(f"/v2/accounts/{recipient_id}", headers=headers)
        return {"recipient": _body(resp)}

    # -- Transfers (extended) -------------------------------------------------

    def _list_transfer_payments(self, params: dict, credentials: dict) -> dict:
        transfer_id = _seg(params, "transfer_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v1/transfers/{transfer_id}/payments", headers=headers)
        return {"payments": resp or []}

    def _get_delivery_estimate(self, params: dict, credentials: dict) -> dict:
        transfer_id = _seg(params, "transfer_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v1/delivery-estimates/{transfer_id}",
            params=_pick(params, (("timezone", "timezone"),)),
            headers=headers,
        )
        return {"delivery_estimate": resp}

    def _get_transfer_payout_info(self, params: dict, credentials: dict) -> dict:
        transfer_id = _seg(params, "transfer_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v2/transfers/{transfer_id}/invoices/bankingpartner", headers=headers
        )
        return {"payout_info": resp}

    def _get_transfer_deposit_details(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        transfer_id = _seg(params, "transfer_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v1/profiles/{profile_id}/transfers/{transfer_id}"
            "/deposit-details/bank-transfer",
            headers=headers,
        )
        return {"deposit_details": resp}

    def _get_transfer_receipt(self, params: dict, credentials: dict) -> dict:
        transfer_id = _seg(params, "transfer_id")
        http, headers = self._http(params, credentials)
        resp = http.get(
            f"/v1/transfers/{transfer_id}/receipt.pdf",
            headers={**headers, "Accept": "application/pdf"},
        )
        return {"receipt": _document(resp)}

    def _get_transfer_us_combined_receipt(
        self, params: dict, credentials: dict
    ) -> dict:
        transfer_id = _seg(params, "transfer_id")
        http, headers = self._http(params, credentials)
        resp = http.get(
            f"/v1/transfers/{transfer_id}/us-combined-receipt.pdf",
            headers={**headers, "Accept": "application/pdf"},
        )
        return {"receipt": _document(resp)}

    def _get_transfer_noc(self, params: dict, credentials: dict) -> dict:
        transfer_id = _seg(params, "transfer_id")
        http, headers = self._http(params, credentials)
        resp = http.get(
            f"/v1/transfers/{transfer_id}/documents/noc",
            headers={**headers, "Accept": "application/pdf"},
        )
        return {"certificate": _document(resp)}

    def _create_third_party_transfer(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = {
            "originalTransferId": _required(params, "original_transfer_id"),
            "targetAccount": _required(params, "target_account"),
            "quote": _required(params, "quote_id"),
            "details": _required(params, "details"),
            "originator": _required(params, "originator"),
        }
        if params.get("source_account") is not None:
            body["sourceAccount"] = params["source_account"]
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v2/profiles/{profile_id}/third-party-transfers",
            json=body,
            headers=_json_headers(headers),
        ).json()
        return {"transfer": resp}

    def _get_third_party_transfer(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        transfer_id = _seg(params, "transfer_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v2/profiles/{profile_id}/third-party-transfers/{transfer_id}",
            headers=headers,
        )
        return {"transfer": resp}

    def _create_paynow_payment(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        session_id = _seg(params, "payin_session_id")
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v1/profiles/{profile_id}/payin-sessions/{session_id}/paynow",
            headers=headers,
        )
        return {"paynow": _body(resp)}

    # -- Batch groups / direct debit ------------------------------------------

    def _create_batch_group(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = {
            "sourceCurrency": _required(params, "source_currency"),
            "name": _required(params, "name"),
        }
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v3/profiles/{profile_id}/batch-groups",
            json=body,
            headers=_json_headers(headers),
        ).json()
        return {"batch_group": resp}

    def _get_batch_group(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        batch_group_id = _seg(params, "batch_group_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v3/profiles/{profile_id}/batch-groups/{batch_group_id}",
            headers=headers,
        )
        return {"batch_group": resp}

    def _update_batch_group(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        batch_group_id = _seg(params, "batch_group_id")
        body = {
            "status": _required(params, "status"),
            "version": int(_required(params, "version")),
        }
        http, headers = self._http(params, credentials)
        resp = http.patch(
            f"/v3/profiles/{profile_id}/batch-groups/{batch_group_id}",
            json=body,
            headers=_json_headers(headers),
        ).json()
        return {"batch_group": resp}

    def _create_batch_transfer(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        batch_group_id = _seg(params, "batch_group_id")
        body = {
            "targetAccount": _required(params, "target_account"),
            "quoteUuid": _required(params, "quote_uuid"),
            "customerTransactionId": _required(params, "customer_transaction_id"),
            "details": params.get("details", {}),
        }
        if params.get("source_account") is not None:
            body["sourceAccount"] = params["source_account"]
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v3/profiles/{profile_id}/batch-groups/{batch_group_id}/transfers",
            json=body,
            headers=_json_headers(headers),
        ).json()
        return {"transfer": _strip_transfer(resp)}

    def _fund_batch_group(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        batch_group_id = _seg(params, "batch_group_id")
        http, headers = self._http(params, credentials, retry=False)
        resp = http.post(
            f"/v3/profiles/{profile_id}/batch-payments/{batch_group_id}/payments",
            json={"type": "BALANCE"},
            headers=_json_headers(headers),
        ).json()
        return {"funding": resp}

    def _create_batch_payment_initiation(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        batch_group_id = _seg(params, "batch_group_id")
        body = {
            "type": "DIRECT_DEBIT",
            "accountId": _required(params, "direct_debit_account_id"),
        }
        if params.get("reference"):
            body["reference"] = params["reference"]
        http, headers = self._http(params, credentials, retry=False)
        resp = http.post(
            f"/v1/profiles/{profile_id}/batch-groups/{batch_group_id}"
            "/payment-initiations",
            json=body,
            headers=_json_headers(headers),
        ).json()
        return {"payment_initiation": resp}

    def _get_batch_payment_initiation(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        batch_group_id = _seg(params, "batch_group_id")
        initiation_id = _seg(params, "payment_initiation_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v1/profiles/{profile_id}/batch-groups/{batch_group_id}"
            f"/payment-initiations/{initiation_id}",
            headers=headers,
        )
        return {"payment_initiation": resp}

    def _list_direct_debit_accounts(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        query = {
            "type": params.get("type", "ACH"),
            "currency": params.get("currency", "USD"),
        }
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v1/profiles/{profile_id}/direct-debit-accounts",
            params=query,
            headers=headers,
        )
        return {"direct_debit_accounts": resp or []}

    def _create_direct_debit_account(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = {
            "currency": params.get("currency", "USD"),
            "type": params.get("type", "ACH"),
            "details": _required(params, "details"),
        }
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v1/profiles/{profile_id}/direct-debit-accounts",
            json=body,
            headers=_json_headers(headers),
        ).json()
        return {"direct_debit_account": resp}

    # -- Users / addresses ----------------------------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        return {"user": http.get_json("/v1/me", headers=headers)}

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        http, headers = self._http(params, credentials)
        return {"user": http.get_json(f"/v1/users/{user_id}", headers=headers)}

    def _get_user_contact_email(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v1/users/{user_id}/contact-email", headers=headers)
        return {"email": resp.get("email")}

    def _set_user_contact_email(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        body = {"email": _required(params, "email")}
        http, headers = self._http(params, credentials)
        resp = http.put(
            f"/v1/users/{user_id}/contact-email",
            json=body,
            headers=_json_headers(headers),
        ).json()
        return {"email": resp.get("email")}

    def _list_addresses(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, (("profile_id", "profile"),))
        http, headers = self._http(params, credentials)
        resp = http.get_json("/v1/addresses", params=query, headers=headers)
        return {"addresses": resp or []}

    def _get_address(self, params: dict, credentials: dict) -> dict:
        address_id = _seg(params, "address_id")
        http, headers = self._http(params, credentials)
        return {
            "address": http.get_json(f"/v1/addresses/{address_id}", headers=headers)
        }

    def _create_address(self, params: dict, credentials: dict) -> dict:
        body = {
            "profile": _required(params, "profile_id"),
            "details": _required(params, "details"),
        }
        http, headers = self._http(params, credentials)
        resp = http.post(
            "/v1/addresses", json=body, headers=_json_headers(headers)
        ).json()
        return {"address": resp}

    def _get_address_requirements(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        if not params.get("details"):
            resp = http.get_json("/v1/address-requirements", headers=headers)
            return {"requirements": resp}
        body = {"details": params["details"]}
        if params.get("profile_id") is not None:
            body["profile"] = params["profile_id"]
        resp = http.post(
            "/v1/address-requirements", json=body, headers=_json_headers(headers)
        ).json()
        return {"requirements": resp}

    # -- Profile webhooks -----------------------------------------------------

    def _list_profile_webhooks(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v3/profiles/{profile_id}/subscriptions", headers=headers
        )
        return {"subscriptions": resp or []}

    def _get_profile_webhook(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        subscription_id = _seg(params, "subscription_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v3/profiles/{profile_id}/subscriptions/{subscription_id}",
            headers=headers,
        )
        return {"subscription": resp}

    def _create_profile_webhook(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        url = _required(params, "url")
        if not str(url).startswith("https://"):
            raise ExecutionError(BAD_REQUEST, "webhook url must use https")
        body = {
            "name": _required(params, "name"),
            "trigger_on": _required(params, "trigger_on"),
            "delivery": {"version": params.get("version", "2.0.0"), "url": url},
        }
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v3/profiles/{profile_id}/subscriptions",
            json=body,
            headers=_json_headers(headers),
        ).json()
        return {"subscription": resp}

    def _delete_profile_webhook(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        subscription_id = _seg(params, "subscription_id")
        http, headers = self._http(params, credentials)
        http.delete(
            f"/v3/profiles/{profile_id}/subscriptions/{subscription_id}",
            headers=headers,
        )
        return {"deleted": True, "subscription_id": params["subscription_id"]}

    # -- Cards ----------------------------------------------------------------

    def _card_path(self, params: dict) -> str:
        profile_id = _seg(params, "profile_id")
        card_token = _seg(params, "card_token")
        return f"/spend/profiles/{profile_id}/cards/{card_token}"

    def _list_cards(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        query = {
            "pageSize": str(_clamp(params.get("page_size", 10), 10, 100)),
            "pageNumber": str(max(1, int(params.get("page_number", 1)))),
        }
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v3/spend/profiles/{profile_id}/cards", params=query, headers=headers
        )
        return {
            "cards": resp.get("cards") or [],
            "total_count": resp.get("totalCount"),
        }

    def _get_card(self, params: dict, credentials: dict) -> dict:
        path = self._card_path(params)
        http, headers = self._http(params, credentials)
        return {"card": http.get_json(f"/v3{path}", headers=headers)}

    def _update_card_status(self, params: dict, credentials: dict) -> dict:
        path = self._card_path(params)
        body = {"status": _required(params, "status")}
        http, headers = self._http(params, credentials)
        resp = http.put(
            f"/v3{path}/status", json=body, headers=_json_headers(headers)
        ).json()
        return {"card": resp}

    def _reset_card_pin_count(self, params: dict, credentials: dict) -> dict:
        path = self._card_path(params)
        http, headers = self._http(params, credentials)
        resp = http.post(f"/v3{path}/reset-pin-count", headers=headers)
        return {"card": _body(resp)}

    def _get_card_permissions(self, params: dict, credentials: dict) -> dict:
        path = self._card_path(params)
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v3{path}/spending-permissions", headers=headers)
        return {"permissions": resp.get("permissions") or []}

    def _update_card_permissions(self, params: dict, credentials: dict) -> dict:
        path = self._card_path(params)
        permissions = _required(params, "permissions")
        if not isinstance(permissions, list):
            raise ExecutionError(BAD_REQUEST, "permissions must be a list")
        body = {
            "permissions": [
                {"type": p.get("type"), "isEnabled": bool(p.get("is_enabled"))}
                for p in permissions
            ]
        }
        http, headers = self._http(params, credentials)
        resp = http.patch(
            f"/v4{path}/spending-permissions",
            json=body,
            headers=_json_headers(headers),
        )
        return {"permissions": _body(resp).get("permissions") or []}

    def _get_card_production(self, params: dict, credentials: dict) -> dict:
        path = self._card_path(params)
        http, headers = self._http(params, credentials)
        return {"production": http.get_json(f"/v3{path}/production", headers=headers)}

    def _produce_card(self, params: dict, credentials: dict) -> dict:
        path = self._card_path(params)
        body = {"kioskId": _required(params, "kiosk_id")}
        http, headers = self._http(params, credentials)
        resp = http.put(
            f"/v3{path}/production", json=body, headers=_json_headers(headers)
        )
        return {"production": _body(resp)}

    def _list_card_payment_tokens(self, params: dict, credentials: dict) -> dict:
        path = self._card_path(params)
        body = {
            "walletNames": params.get("wallet_names") or ["APPLE_PAY", "GOOGLE_PAY"]
        }
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v3{path}/payment-tokens", json=body, headers=_json_headers(headers)
        ).json()
        return {"payment_tokens": resp.get("paymentTokens") or []}

    def _activate_card_payment_token(self, params: dict, credentials: dict) -> dict:
        path = self._card_path(params)
        token_ref = _seg(params, "payment_token_reference")
        body = {"activation": _required(params, "activation")}
        http, headers = self._http(params, credentials)
        http.post(
            f"/v3{path}/payment-tokens/{token_ref}/activation",
            json=body,
            headers=_json_headers(headers),
        )
        return {"activation": body["activation"]}

    # -- Card orders ----------------------------------------------------------

    def _list_card_orders(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        query = {
            "pageSize": str(_clamp(params.get("page_size", 10), 10, 100)),
            "pageNumber": str(max(1, int(params.get("page_number", 1)))),
        }
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v3/spend/profiles/{profile_id}/card-orders",
            params=query,
            headers=headers,
        )
        return {
            "card_orders": resp.get("cardOrders") or [],
            "total_count": resp.get("totalCount"),
        }

    def _get_card_order(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        order_id = _seg(params, "card_order_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v3/spend/profiles/{profile_id}/card-orders/{order_id}", headers=headers
        )
        return {"card_order": resp}

    def _create_card_order(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = {
            "program": _required(params, "program"),
            "cardHolderName": _required(params, "card_holder_name"),
        }
        body.update(
            _pick(
                params,
                (
                    ("embossed_name", "embossedName"),
                    ("phone_number", "phoneNumber"),
                    ("address", "address"),
                    ("delivery_option", "deliveryOption"),
                    ("lifetime_limit", "lifetimeLimit"),
                    ("card_holder_profile_id", "cardHolderProfileId"),
                    ("replacement_details", "replacementDetails"),
                ),
            )
        )
        key = _idempotency_key(params)
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v3/spend/profiles/{profile_id}/card-orders",
            json=body,
            headers=_json_headers(headers, **{"X-idempotence-uuid": key}),
        ).json()
        return {"card_order": resp, "idempotency_key": key}

    def _list_card_programs(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v3/spend/profiles/{profile_id}/card-orders/availability",
            headers=headers,
        )
        return {"programs": resp.get("cardPrograms") or []}

    def _get_card_order_requirements(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        order_id = _seg(params, "card_order_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v3/spend/profiles/{profile_id}/card-orders/{order_id}/requirements",
            headers=headers,
        )
        return {"requirements": resp}

    def _cancel_card_order(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        order_id = _seg(params, "card_order_id")
        http, headers = self._http(params, credentials)
        resp = http.put(
            f"/v3/spend/profiles/{profile_id}/card-orders/{order_id}/status",
            json={"status": "CANCELLED"},
            headers=_json_headers(headers),
        )
        return {"card_order": _body(resp)}

    def _validate_card_address(self, params: dict, credentials: dict) -> dict:
        body = _pick(
            params,
            (
                ("first_line", "firstLine"),
                ("second_line", "secondLine"),
                ("third_line", "thirdLine"),
                ("city", "city"),
                ("post_code", "postCode"),
                ("state", "state"),
                ("country", "country"),
            ),
        )
        _required(params, "country")
        http, headers = self._http(params, credentials)
        resp = http.post(
            "/v3/spend/address/validate", json=body, headers=_json_headers(headers)
        ).json()
        return {"validation": resp}

    # -- Card transactions / limits -------------------------------------------

    def _list_card_transactions(self, params: dict, credentials: dict) -> dict:
        path = self._card_path(params)
        query = {
            "fromCreationTime": _required(params, "from_creation_time"),
            "toCreationTime": _required(params, "to_creation_time"),
            "pageSize": str(_clamp(params.get("page_size", 20), 10, 100)),
        }
        if params.get("last_id") is not None:
            query["lastId"] = str(params["last_id"])
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v4{path}/transactions", params=query, headers=headers)
        transactions = resp.get("transactions") or []
        return {
            "transactions": transactions,
            "last_id": transactions[-1].get("id") if transactions else None,
        }

    def _get_card_transaction(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        transaction_id = _seg(params, "transaction_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v4/spend/profiles/{profile_id}/cards/transactions/{transaction_id}",
            headers=headers,
        )
        return {"transaction": resp}

    def _get_card_spend_limits(self, params: dict, credentials: dict) -> dict:
        path = self._card_path(params)
        http, headers = self._http(params, credentials)
        return {
            "spend_limits": http.get_json(f"/v4{path}/spend-limits", headers=headers)
        }

    def _update_card_spend_limits(self, params: dict, credentials: dict) -> dict:
        path = self._card_path(params)
        currency = _required(params, "currency")
        body = {
            window: {"value": {"amount": float(params[window]), "currency": currency}}
            for window in ("transaction", "daily", "monthly", "lifetime")
            if params.get(window) is not None
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_card_spend_limits requires transaction, daily, monthly or lifetime",
            )
        http, headers = self._http(params, credentials)
        resp = http.patch(
            f"/v4{path}/spend-limits", json=body, headers=_json_headers(headers)
        )
        return {"spend_limits": _body(resp)}

    def _delete_card_spend_limit(self, params: dict, credentials: dict) -> dict:
        path = self._card_path(params)
        granularity = _seg(params, "granularity")
        http, headers = self._http(params, credentials)
        resp = http.delete(f"/v4{path}/spend-limits/{granularity}", headers=headers)
        return {"spend_limits": _body(resp)}

    def _get_profile_spend_limits(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v4/spend/profiles/{profile_id}/spend-limits", headers=headers
        )
        return {"spend_limits": resp}

    def _update_profile_spend_limits(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        currency = _required(params, "currency")
        window = {
            name: {
                "value": {
                    "amount": float(_required(params, name)),
                    "currency": currency,
                }
            }
            for name in ("daily", "monthly")
        }
        body = {"type": _required(params, "type"), "aggregateWindow": window}
        http, headers = self._http(params, credentials)
        resp = http.patch(
            f"/v4/spend/profiles/{profile_id}/spend-limits",
            json=body,
            headers=_json_headers(headers),
        )
        return {"spend_limits": _body(resp)}

    # -- Card disputes / 3DS --------------------------------------------------

    def _list_dispute_reasons(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v3/spend/profiles/{profile_id}/dispute-form/reasons", headers=headers
        )
        return {"reasons": resp or []}

    def _list_disputes(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        query = {
            "pageSize": str(_clamp(params.get("page_size", 10), 10, 100)),
            "pageNumber": str(max(1, int(params.get("page_number", 1)))),
        }
        query.update(
            _pick(params, (("status", "status"), ("transaction_id", "transactionId")))
        )
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v3/spend/profiles/{profile_id}/disputes", params=query, headers=headers
        )
        return {
            "disputes": resp.get("disputes") or [],
            "total_count": resp.get("totalCount"),
        }

    def _get_dispute(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        dispute_id = _seg(params, "dispute_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v3/spend/profiles/{profile_id}/disputes/{dispute_id}", headers=headers
        )
        return {"dispute": resp}

    def _submit_dispute(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        scheme = _seg(params, "scheme")
        reason = _seg(params, "reason")
        transaction = {"transactionId": str(_required(params, "transaction_id"))}
        if params.get("support_email"):
            transaction["email"] = params["support_email"]
        body = {
            "transaction": transaction,
            "form": params.get("form") or {},
            "disclaimer": params.get("disclaimer") or {},
            "files": params.get("files") or {},
        }
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v3/spend/profiles/{profile_id}/dispute-form/flows/{scheme}/{reason}",
            json=body,
            headers=_json_headers(headers),
        )
        return {"dispute": _body(resp)}

    def _withdraw_dispute(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        dispute_id = _seg(params, "dispute_id")
        http, headers = self._http(params, credentials)
        resp = http.put(
            f"/v3/spend/profiles/{profile_id}/disputes/{dispute_id}/status",
            json={"status": "CLOSED"},
            headers=_json_headers(headers),
        )
        return {"dispute": _body(resp)}

    def _submit_3ds_challenge_result(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = {
            "transactionReference": _required(params, "transaction_reference"),
            "challengeStatus": _required(params, "challenge_status"),
        }
        http, headers = self._http(params, credentials)
        http.post(
            f"/v3/spend/profiles/{profile_id}/3dsecure/challenge-result",
            json=body,
            headers=_json_headers(headers),
        )
        return {"challenge_status": body["challengeStatus"]}

    # -- Profile management ---------------------------------------------------

    def _create_personal_profile(self, params: dict, credentials: dict) -> dict:
        for name in _PERSONAL_REQUIRED:
            _required(params, name)
        body = _camel_fields(params, _PERSONAL_FIELDS)
        key = _idempotency_key(params)
        http, headers = self._http(params, credentials)
        resp = http.post(
            "/v2/profiles/personal-profile",
            json=body,
            headers=_json_headers(headers, **{"X-idempotence-uuid": key}),
        ).json()
        return {"profile": resp, "idempotency_key": key}

    def _update_personal_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = _camel_fields(params, _PERSONAL_FIELDS)
        http, headers = self._http(params, credentials)
        resp = http.put(
            f"/v2/profiles/{profile_id}/personal-profile",
            json=body,
            headers=_json_headers(headers),
        )
        return {"profile": _body(resp)}

    def _create_business_profile(self, params: dict, credentials: dict) -> dict:
        for name in _BUSINESS_REQUIRED:
            _required(params, name)
        body = _camel_fields(
            params, _BUSINESS_FIELDS + ("actor_email", "business_representative")
        )
        key = _idempotency_key(params)
        http, headers = self._http(params, credentials)
        resp = http.post(
            "/v3/profiles/business-profile",
            json=body,
            headers=_json_headers(headers, **{"X-idempotence-uuid": key}),
        ).json()
        return {"profile": resp, "idempotency_key": key}

    def _update_business_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = _camel_fields(params, _BUSINESS_FIELDS)
        http, headers = self._http(params, credentials)
        resp = http.put(
            f"/v2/profiles/{profile_id}/business-profile",
            json=body,
            headers=_json_headers(headers),
        ).json()
        return {"profile": resp}

    def _get_business_representative(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v3/profiles/{profile_id}/business-profile/business-representative",
            headers=headers,
        )
        return {"business_representative": resp}

    def _update_business_representative(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = _camel_fields(params, _REPRESENTATIVE_FIELDS)
        http, headers = self._http(params, credentials)
        resp = http.put(
            f"/v3/profiles/{profile_id}/business-profile/business-representative",
            json=body,
            headers=_json_headers(headers),
        )
        return {"business_representative": _body(resp)}

    def _people(self, params: dict, credentials: dict, method: str, kind: str):
        profile_id = _seg(params, "profile_id")
        http, headers = self._http(params, credentials)
        path = f"/v1/profiles/{profile_id}/{kind}"
        if method == "GET":
            return http.get_json(path, headers=headers) or []
        people = _required(params, kind)
        if not isinstance(people, list):
            raise ExecutionError(BAD_REQUEST, f"{kind} must be a list")
        return http.request(
            method, path, json=people, headers=_json_headers(headers)
        ).json()

    def _list_directors(self, params: dict, credentials: dict) -> dict:
        return {"directors": self._people(params, credentials, "GET", "directors")}

    def _add_directors(self, params: dict, credentials: dict) -> dict:
        return {"directors": self._people(params, credentials, "POST", "directors")}

    def _replace_directors(self, params: dict, credentials: dict) -> dict:
        return {"directors": self._people(params, credentials, "PUT", "directors")}

    def _list_ubos(self, params: dict, credentials: dict) -> dict:
        return {"ubos": self._people(params, credentials, "GET", "ubos")}

    def _add_ubos(self, params: dict, credentials: dict) -> dict:
        return {"ubos": self._people(params, credentials, "POST", "ubos")}

    def _replace_ubos(self, params: dict, credentials: dict) -> dict:
        return {"ubos": self._people(params, credentials, "PUT", "ubos")}

    def _open_profile_update_window(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        http, headers = self._http(params, credentials)
        resp = http.post(f"/v1/profiles/{profile_id}/update-window", headers=headers)
        return {"update_window": _body(resp)}

    def _close_profile_update_window(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        http, headers = self._http(params, credentials)
        resp = http.delete(f"/v1/profiles/{profile_id}/update-window", headers=headers)
        return {"update_window": _body(resp)}

    def _create_verification_document(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        _required(params, "type")
        body = _camel_fields(params, _DOCUMENT_FIELDS)
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v1/profiles/{profile_id}/verification-documents",
            json=body,
            headers=_json_headers(headers),
        )
        return {"document": _body(resp)}

    def _update_verification_document(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        _required(params, "type")
        body = _camel_fields(params, _DOCUMENT_FIELDS + ("sex", "place_of_birth"))
        body["clientId"] = _required(params, "client_id")
        http, headers = self._http(params, credentials)
        resp = http.put(
            f"/v1/profiles/{profile_id}/verification-documents",
            json=body,
            headers=_json_headers(headers),
        )
        return {"document": _body(resp)}

    # -- Verification / KYC ---------------------------------------------------

    def _check_verification_status(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        currencies = _required(params, "source_currencies")
        if isinstance(currencies, list):
            currencies = ",".join(currencies)
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v3/profiles/{profile_id}/verification-status/bank-transfer",
            params={"source_currencies": currencies},
            headers=headers,
        ).json()
        return {"verification_status": resp}

    def _list_required_evidences(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v3/profiles/{profile_id}/verification-status/required-evidences",
            headers=headers,
        )
        return {"required_evidences": resp}

    def _submit_verification_evidences(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = _camel_fields(params, _EVIDENCE_FIELDS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one evidence field is required")
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v5/profiles/{profile_id}/additional-verification/upload-evidences",
            json=body,
            headers=_json_headers(headers),
        )
        return {"result": _body(resp)}

    def _list_kyc_reviews(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        query = {
            "pageNumber": str(max(1, int(params.get("page_number", 1)))),
            "pageSize": str(_clamp(params.get("page_size", 10), 1, 100)),
        }
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v1/profiles/{profile_id}/kyc-reviews", params=query, headers=headers
        )
        return {"kyc_reviews": resp or []}

    def _get_kyc_review(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        review_id = _seg(params, "kyc_review_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v2/profiles/{profile_id}/kyc-reviews/{review_id}", headers=headers
        )
        return {"kyc_review": resp}

    def _create_kyc_review(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = {"type": _required(params, "type")}
        if params.get("trigger_id"):
            body["triggerData"] = {"id": str(params["trigger_id"])}
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"/v1/profiles/{profile_id}/kyc-reviews",
            json=body,
            headers=_json_headers(headers),
        )
        return {"kyc_review": _body(resp)}

    def _update_kyc_review(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        review_id = _seg(params, "kyc_review_id")
        redirect_url = _required(params, "redirect_url")
        if not str(redirect_url).startswith("https://"):
            raise ExecutionError(BAD_REQUEST, "redirect_url must use https")
        http, headers = self._http(params, credentials)
        resp = http.patch(
            f"/v1/profiles/{profile_id}/kyc-reviews/{review_id}",
            json={"redirectUrl": redirect_url},
            headers=_json_headers(headers),
        ).json()
        return {"kyc_review": resp}

    # -- Sandbox simulation ---------------------------------------------------

    def _sandbox(self, params: dict, credentials: dict) -> tuple[HTTPClient, dict]:
        env = (
            params.get("environment") or credentials.get("environment") or "sandbox"
        ).lower()
        if env == "live":
            raise ExecutionError(BAD_REQUEST, "simulation endpoints are sandbox only")
        return self._http(params, credentials)

    def _simulate_post(self, params, credentials, path, body=None) -> Any:
        http, headers = self._sandbox(params, credentials)
        resp = http.post(path, json=body or {}, headers=_json_headers(headers))
        return _body(resp)

    def _simulate_balance_topup(self, params: dict, credentials: dict) -> dict:
        body = {
            "profileId": _required(params, "profile_id"),
            "balanceId": _required(params, "balance_id"),
            "currency": _required(params, "currency"),
            "amount": float(_required(params, "amount")),
        }
        body.update(_pick(params, (("channel", "channel"),)))
        resp = self._simulate_post(
            params, credentials, "/v1/simulation/balance/topup", body
        )
        return {"topup": resp}

    def _simulate_transfer_state(self, params: dict, credentials: dict) -> dict:
        transfer_id = _seg(params, "transfer_id")
        status = _seg(params, "status")
        http, headers = self._sandbox(params, credentials)
        resp = http.get_json(
            f"/v1/simulation/transfers/{transfer_id}/{status}", headers=headers
        )
        return {"transfer": _strip_transfer(resp or {})}

    def _simulate_transfer_payout_failure(
        self, params: dict, credentials: dict
    ) -> dict:
        transfer_id = _seg(params, "transfer_id")
        body = _pick(params, (("failure_reason_code", "failure_reason_code"),))
        resp = self._simulate_post(
            params,
            credentials,
            f"/v1/simulation/transfers/{transfer_id}/payout-failure",
            body,
        )
        return {"transfer": resp}

    def _simulate_incoming_bank_transfer(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = {
            "currency": _required(params, "currency"),
            "amount": float(_required(params, "amount")),
        }
        body.update(
            _camel_fields(
                params,
                (
                    "reference",
                    "sender_name",
                    "sender_bank_code",
                    "sender_account_number",
                    "beneficiary_name",
                    "sender_address",
                    "beneficiary_address",
                ),
            )
        )
        resp = self._simulate_post(
            params,
            credentials,
            f"/v1/simulation/profiles/{profile_id}/bank-transactions/import",
            body,
        )
        return {"transaction": resp}

    def _simulate_incoming_swift(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = {
            "currencyCode": _required(params, "currency"),
            "amount": float(_required(params, "amount")),
        }
        body.update(
            _camel_fields(
                params,
                (
                    "beneficiary_name",
                    "beneficiary_account",
                    "sender_name",
                    "sender_bic",
                    "sender_account",
                    "payment_reference",
                ),
            )
        )
        resp = self._simulate_post(
            params,
            credentials,
            f"/v1/simulation/profiles/{profile_id}/swift-in",
            body,
        )
        return {"swift_in": resp}

    def _simulate_profile_verification(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        resp = self._simulate_post(
            params, credentials, f"/v1/simulation/profiles/{profile_id}/verifications"
        )
        return {"verification": resp}

    def _simulate_verify_all_profiles(self, params: dict, credentials: dict) -> dict:
        resp = self._simulate_post(params, credentials, "/v1/simulation/verify-profile")
        return {"verification": resp}

    def _sim_card_path(self, params: dict) -> str:
        return f"/simulation{self._card_path(params)}"

    def _simulate_card_production(self, params: dict, credentials: dict) -> dict:
        path = self._sim_card_path(params)
        body = _pick(params, (("status", "status"), ("error_code", "errorCode")))
        resp = self._simulate_post(params, credentials, f"/v1{path}/production", body)
        return {"production": resp}

    def _simulate_card_authorisation(self, params: dict, credentials: dict) -> dict:
        path = self._sim_card_path(params)
        body = {
            "amount": {
                "value": float(_required(params, "amount")),
                "currency": _required(params, "currency"),
            }
        }
        body.update(
            _pick(
                params,
                (
                    ("transaction_type", "transactionType"),
                    ("pos", "pos"),
                    ("mcc", "mcc"),
                ),
            )
        )
        resp = self._simulate_post(
            params, credentials, f"/v2{path}/transactions/authorisation", body
        )
        return {"authorisation": resp}

    def _simulate_card_settlement(self, params, credentials, action) -> Any:
        path = self._sim_card_path(params)
        body = {
            "amount": {
                "value": float(_required(params, "amount")),
                "currency": _required(params, "currency"),
            },
            "ref": _required(params, "ref"),
        }
        body.update(_pick(params, (("transaction_type", "transactionType"),)))
        return self._simulate_post(
            params, credentials, f"/v1{path}/transactions/{action}", body
        )

    def _simulate_card_clearing(self, params: dict, credentials: dict) -> dict:
        return {
            "clearing": self._simulate_card_settlement(params, credentials, "clearing")
        }

    def _simulate_card_reversal(self, params: dict, credentials: dict) -> dict:
        return {
            "reversal": self._simulate_card_settlement(params, credentials, "reversal")
        }

    def _list_simulated_card_transactions(
        self, params: dict, credentials: dict
    ) -> dict:
        path = self._sim_card_path(params)
        query = {"limit": str(_clamp(params.get("limit", 10), 1, 100))}
        http, headers = self._sandbox(params, credentials)
        resp = http.get_json(f"/v2{path}/transactions", params=query, headers=headers)
        return {"transactions": resp or []}

    def _sim_kyc_path(self, params: dict) -> str:
        profile_id = _seg(params, "profile_id")
        review_id = _seg(params, "kyc_review_id")
        return f"/v2/simulation/profiles/{profile_id}/kyc-reviews/{review_id}"

    def _list_simulated_kyc_requirements(self, params: dict, credentials: dict) -> dict:
        path = self._sim_kyc_path(params)
        http, headers = self._sandbox(params, credentials)
        resp = http.get_json(f"{path}/requirements", headers=headers)
        return {"requirements": resp or []}

    def _simulate_kyc_requirement_add(self, params: dict, credentials: dict) -> dict:
        path = self._sim_kyc_path(params)
        body = _pick(
            params,
            (("requirement", "requirement"), ("requested_action", "requestedAction")),
        )
        resp = self._simulate_post(
            params, credentials, f"{path}/requirements/add", body
        )
        return {"kyc_review": resp}

    def _simulate_kyc_requirement_submit(self, params: dict, credentials: dict) -> dict:
        path = self._sim_kyc_path(params)
        body = {"requirement": _required(params, "requirement")}
        resp = self._simulate_post(
            params, credentials, f"{path}/requirements/submit", body
        )
        return {"kyc_review": resp}

    def _simulate_kyc_review_verify(self, params: dict, credentials: dict) -> dict:
        path = self._sim_kyc_path(params)
        body = _pick(
            params,
            (("requested_action", "requestedAction"), ("requirements", "requirements")),
        )
        resp = self._simulate_post(params, credentials, f"{path}/verify", body)
        return {"kyc_review": resp}

    def _get_account_details(self, params: dict, credentials: dict) -> dict:
        details_id = _seg(params, "account_details_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"{CALVER}/balances/account-details/{details_id}", headers=headers
        )
        return {"account_details": resp}

    def _cardholder_limits_path(self, params: dict) -> str:
        profile_id = _seg(params, "profile_id")
        holder_id = _seg(params, "card_holder_profile_id")
        return (
            f"{CALVER}/spend/profiles/{profile_id}"
            f"/card-holder-profiles/{holder_id}/spend-limits"
        )

    def _get_cardholder_spend_limits(self, params: dict, credentials: dict) -> dict:
        path = self._cardholder_limits_path(params)
        http, headers = self._http(params, credentials)
        resp = http.get_json(path, headers=headers) or {}
        return {"spend_limits": resp.get("spendLimits", [])}

    def _update_cardholder_spend_limits(self, params: dict, credentials: dict) -> dict:
        path = self._cardholder_limits_path(params)
        currency = _required(params, "currency")
        window = {
            name: {"value": {"amount": float(params[name]), "currency": currency}}
            for name in ("daily", "monthly")
            if params.get(name) is not None
        }
        if not window:
            raise ExecutionError(
                BAD_REQUEST, "update_cardholder_spend_limits requires daily or monthly"
            )
        body = {"type": "PURCHASE", "aggregateWindow": window}
        http, headers = self._http(params, credentials)
        resp = _body(http.patch(path, json=body, headers=_json_headers(headers)))
        return {"spend_limits": resp.get("spendLimits", [])}

    def _delete_cardholder_spend_limits(self, params: dict, credentials: dict) -> dict:
        path = self._cardholder_limits_path(params)
        http, headers = self._http(params, credentials)
        http.delete(path, headers=headers)
        return {
            "deleted": True,
            "card_holder_profile_id": params["card_holder_profile_id"],
        }

    # -- Payment instruments (direct debit) ------------------------------------

    def _instrument_path(self, params: dict) -> str:
        profile_id = _seg(params, "profile_id")
        instrument_id = _seg(params, "payment_instrument_id")
        return f"/profiles/{profile_id}/payment-instruments/{instrument_id}"

    def _create_payment_instrument(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body = {
            "type": _required(params, "type"),
            "accountNumber": _required(params, "account_number"),
        }
        body.update(
            _camel_fields(
                params,
                (
                    "account_holder_name",
                    "branch_code",
                    "bank_code",
                    "account_type",
                    "reference",
                    "account_owner_details",
                ),
            )
        )
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"{CALVER}/profiles/{profile_id}/payment-instruments",
            json=body,
            headers=_json_headers(headers),
        )
        return {"payment_instrument": _body(resp)}

    def _get_payment_instrument(self, params: dict, credentials: dict) -> dict:
        path = self._instrument_path(params)
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"{CALVER}{path}", headers=headers)
        return {"payment_instrument": resp}

    def _confirm_payment_instrument(self, params: dict, credentials: dict) -> dict:
        path = self._instrument_path(params)
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"{CALVER}{path}/manual-confirmation",
            json={},
            headers=_json_headers(headers),
        )
        return {"payment_instrument": _body(resp)}

    def _list_payment_instrument_payins(self, params: dict, credentials: dict) -> dict:
        path = self._instrument_path(params)
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"{CALVER}{path}/payins", headers=headers) or {}
        return {"payins": resp.get("payins", [])}

    def _create_payment_instrument_payin(self, params: dict, credentials: dict) -> dict:
        path = self._instrument_path(params)
        body = {"payinSessionId": _required(params, "payin_session_id")}
        body.update(_pick(params, (("reference", "reference"),)))
        http, headers = self._http(params, credentials, retry=False)
        resp = http.post(
            f"{CALVER}{path}/payins", json=body, headers=_json_headers(headers)
        )
        return {"payin": _body(resp)}

    def _simulate_payment_instrument_status(
        self, params: dict, credentials: dict
    ) -> dict:
        path = self._instrument_path(params)
        scenario = _required(params, "scenario")
        self._simulate_post(
            params, credentials, f"{CALVER}/simulation{path}", {"scenario": scenario}
        )
        return {"simulated": True, "scenario": scenario}

    def _simulate_payin_status(self, params: dict, credentials: dict) -> dict:
        path = self._instrument_path(params)
        payin_id = _seg(params, "payin_id")
        scenario = _required(params, "scenario")
        resp = self._simulate_post(
            params,
            credentials,
            f"{CALVER}/simulation{path}/payins/{payin_id}",
            {"scenario": scenario},
        )
        return {"payin": resp}

    # -- Embedded flow link requests -------------------------------------------

    def _create_link_request(self, params, credentials, flow, body) -> dict:
        profile_id = _seg(params, "profile_id")
        redirect_url = _required(params, "redirect_url")
        if not str(redirect_url).startswith("https://"):
            raise ExecutionError(BAD_REQUEST, "redirect_url must use https")
        body = {"redirectUrl": redirect_url, **body}
        http, headers = self._http(params, credentials)
        resp = http.post(
            f"{CALVER}/profiles/{profile_id}/embedded-flows/link-requests/{flow}",
            json=body,
            headers=_json_headers(headers),
        )
        data = _body(resp)
        return {"url": data.get("url"), "expires_at": data.get("expiresAt")}

    def _create_recipient_link_request(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, (("target_currency", "targetCurrency"),))
        return self._create_link_request(params, credentials, "recipients", body)

    def _create_payment_instrument_link_request(
        self, params: dict, credentials: dict
    ) -> dict:
        body = {"method": _required(params, "method")}
        return self._create_link_request(
            params, credentials, "payment-instrument", body
        )

    def _create_kyc_review_link_request(self, params: dict, credentials: dict) -> dict:
        body = {"kycReviewId": _required(params, "kyc_review_id")}
        return self._create_link_request(params, credentials, "kyc-reviews", body)

    def _get_embedded_link_request(self, params: dict, credentials: dict) -> dict:
        request_id = _seg(params, "link_request_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"{CALVER}/embedded-flows/link-requests/{request_id}", headers=headers
        )
        return {"link_request": resp}

    def _simulate_transfer_delivery_update(
        self, params: dict, credentials: dict
    ) -> dict:
        transfer_id = _seg(params, "transfer_id")
        update = _required(params, "delivery_update")
        if update not in _DELIVERY_UPDATES:
            raise ExecutionError(BAD_REQUEST, "invalid value for delivery_update")
        path = params.get("delivery_update_path") or list(
            _DELIVERY_UPDATES[: _DELIVERY_UPDATES.index(update) + 1]
        )
        body = {"delivery_update": update, "delivery_update_path": path}
        body.update(
            _pick(
                params,
                (
                    ("scheme", "scheme"),
                    ("estimated_delivery_at", "estimated_delivery_at"),
                ),
            )
        )
        resp = self._simulate_post(
            params,
            credentials,
            f"{CALVER}/simulation/transfers/{transfer_id}/delivery-update",
            body,
        )
        return {"observation": resp}

    def _simulate_sanction_case(self, params: dict, credentials: dict) -> dict:
        status = _required(params, "status")
        body = {
            "transferId": _required(params, "transfer_id"),
            "profileId": _required(params, "profile_id"),
            "sanctionType": "SANCTION",
            "status": status,
        }
        body.update(
            _pick(
                params,
                (
                    ("sub_type", "simulationSanctionSubType"),
                    ("case_id", "caseId"),
                    ("closing_reason", "closingReason"),
                ),
            )
        )
        if status == "OPEN" and "simulationSanctionSubType" not in body:
            raise ExecutionError(BAD_REQUEST, "sub_type is required to open a case")
        if status == "CLOSE" and not {"caseId", "closingReason"} <= body.keys():
            raise ExecutionError(
                BAD_REQUEST, "case_id and closing_reason are required to close a case"
            )
        resp = self._simulate_post(
            params, credentials, f"{CALVER}/simulation/sanction-cases", body
        )
        return {"sanction_case": resp}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _strip_transfer(t: dict) -> dict:
    return {
        "id": t.get("id"),
        "user": t.get("user"),
        "target_account": t.get("targetAccount"),
        "source_account": t.get("sourceAccount"),
        "quote_uuid": t.get("quoteUuid"),
        "status": t.get("status"),
        "reference": t.get("reference"),
        "rate": t.get("rate"),
        "created": t.get("created"),
        "source_value": t.get("sourceValue"),
        "source_currency": t.get("sourceCurrency"),
        "target_value": t.get("targetValue"),
        "target_currency": t.get("targetCurrency"),
        "customer_transaction_id": t.get("customerTransactionId"),
        "payin_session_id": t.get("payinSessionId"),
    }


def _seg(params: dict, name: str) -> str:
    text = str(_required(params, name))
    if text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid value for {name}")
    return quote(text, safe="")


def _idempotency_key(params: dict) -> str:
    """Dedup token for X-idempotence-uuid; generated when the caller omits one."""
    key = params.get("idempotency_key")
    if key is None:
        return str(uuid.uuid4())
    if not isinstance(key, str) or not key:
        raise ExecutionError(BAD_REQUEST, "idempotency_key must be a non-empty string")
    return key


def _pick(params: dict, mapping: tuple[tuple[str, str], ...]) -> dict:
    return {
        dst: params[src]
        for src, dst in mapping
        if params.get(src) is not None and params.get(src) != ""
    }


def _json_headers(headers: dict, **extra: str) -> dict:
    return {**headers, "Content-Type": "application/json", **extra}


def _body(resp) -> Any:
    return resp.json() if resp.content else {}


def _document(resp) -> dict:
    content = resp.content or b""
    if len(content) > MAX_DOCUMENT_BYTES:
        raise ExecutionError(UPSTREAM_ERROR, "document exceeds 10 MiB limit")
    return {
        "content_type": resp.headers.get("Content-Type", "application/pdf"),
        "size_bytes": len(content),
        "content_base64": base64.b64encode(content).decode("ascii"),
    }


_PERSONAL_REQUIRED = (
    "first_name",
    "last_name",
    "date_of_birth",
    "address",
    "contact_details",
)
_PERSONAL_FIELDS = _PERSONAL_REQUIRED + (
    "preferred_name",
    "first_name_in_kana",
    "last_name_in_kana",
    "nationality",
    "external_customer_id",
    "occupations",
)
_BUSINESS_REQUIRED = ("business_name", "company_type", "address")
_BUSINESS_FIELDS = _BUSINESS_REQUIRED + (
    "business_name_in_katakana",
    "business_free_form_description",
    "registration_number",
    "acn",
    "abn",
    "arbn",
    "company_role",
    "contact_details",
    "external_customer_id",
    "first_level_category",
    "second_level_category",
    "operational_addresses",
    "webpage",
)
_REPRESENTATIVE_FIELDS = (
    "update_context",
    "first_name",
    "last_name",
    "preferred_name",
    "address",
    "contact_details",
    "date_of_birth",
    "actor_email",
)
_DOCUMENT_FIELDS = (
    "type",
    "first_name",
    "last_name",
    "unique_identifier",
    "issue_date",
    "issuer_country",
    "issuer_state",
    "expiry_date",
    "nationality",
)
_EVIDENCE_FIELDS = (
    "account_purpose",
    "account_purpose_explanation",
    "intended_countries",
    "yearly_anticipated_volume",
    "monthly_anticipated_volume",
    "main_source_of_income",
    "annual_income",
    "income_explanation",
    "business_use_case",
    "main_source_of_funding",
)


def _camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(part.capitalize() for part in rest)


def _camel_fields(params: dict, names: tuple[str, ...]) -> dict:
    return _pick(params, tuple((n, _camel(n)) for n in names))


_DELIVERY_UPDATES = (
    "partner_accepted",
    "recipient_provider_accepted",
    "scheme_settled",
    "account_credited",
    "funds_available",
)
