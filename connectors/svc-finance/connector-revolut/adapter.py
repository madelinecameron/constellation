"""Revolut provider adapter — pure business logic, no gRPC or protobuf.

Covers the Revolut Business API (https://b2b.revolut.com/api/1.0): accounts,
counterparties, transfers and FX, transactions, cards and card invitations,
expenses, payment drafts, payout links, team members and departments,
accounting categories, labels, tax rates, and webhooks (served from /api/2.0).
docs/revolut.md lists every capability with its endpoint.

Notes:
    - Auth: OAuth 2.0 Bearer token in ``Authorization`` header.
    - Money movers (``create_payment``, ``create_transfer``,
      ``exchange_currency``, ``create_payout_link``) always send a
      ``request_id`` dedup token in the body; the adapter generates a UUID4
      when the caller omits one. We mirror it into the ``Idempotency-Key``
      header for safety. Revolut caps ``request_id`` at 40 characters.
    - 403 is mapped to INVALID_TOKEN (insufficient permissions / scope drift).
    - IDs interpolated into paths are validated by ``_seg``.
"""

import re
import uuid
from typing import Optional

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    scrub,
    probe_verify,
)


REQUEST_ID_MAX = 40


class _RevolutHTTPClient(HTTPClient):
    """Map 403 to INVALID_TOKEN; Revolut uses it for scope/perm errors."""

    def _classify_response(self, resp, extra_ok=None):
        if resp.status_code == 403:
            return ExecutionError(INVALID_TOKEN, "insufficient permissions")
        return super()._classify_response(resp, extra_ok)


class RevolutAdapter:
    def __init__(self, base_url: str = "https://b2b.revolut.com/api/1.0"):
        self.base_url = base_url
        self._v2_base = re.sub(r"/1\.0/?$", "/2.0", base_url.rstrip("/"))
        self._http_factory = lambda session=None: _RevolutHTTPClient(
            base_url=base_url, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "revolut.list_accounts", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "revolut.list_accounts": self._list_accounts,
            "revolut.get_account": self._get_account,
            "revolut.list_counterparties": self._list_counterparties,
            "revolut.create_counterparty": self._create_counterparty,
            "revolut.create_payment": self._create_payment,
            "revolut.create_transfer": self._create_transfer,
            "revolut.get_exchange_rate": self._get_exchange_rate,
            "revolut.exchange_currency": self._exchange_currency,
            "revolut.list_transactions": self._list_transactions,
            "revolut.get_transaction": self._get_transaction,
            "revolut.get_account_bank_details": self._get_account_bank_details,
            "revolut.get_counterparty": self._get_counterparty,
            "revolut.delete_counterparty": self._delete_counterparty,
            "revolut.list_counterparty_countries": self._list_counterparty_countries,
            "revolut.get_counterparty_fields": self._get_counterparty_fields,
            "revolut.update_counterparty_payment_method": self._update_counterparty_payment_method,
            "revolut.validate_account_name": self._validate_account_name,
            "revolut.get_transfer_quote": self._get_transfer_quote,
            "revolut.get_transfer_fields": self._get_transfer_fields,
            "revolut.list_transfer_reasons": self._list_transfer_reasons,
            "revolut.list_exchange_reasons": self._list_exchange_reasons,
            "revolut.list_cards": self._list_cards,
            "revolut.get_card": self._get_card,
            "revolut.create_card": self._create_card,
            "revolut.update_card": self._update_card,
            "revolut.terminate_card": self._terminate_card,
            "revolut.freeze_card": self._freeze_card,
            "revolut.unfreeze_card": self._unfreeze_card,
            "revolut.lock_card": self._lock_card,
            "revolut.unlock_card": self._unlock_card,
            "revolut.update_card_contacts": self._update_card_contacts,
            "revolut.update_card_references": self._update_card_references,
            "revolut.list_card_invitations": self._list_card_invitations,
            "revolut.get_card_invitation": self._get_card_invitation,
            "revolut.create_card_invitation": self._create_card_invitation,
            "revolut.update_card_invitation": self._update_card_invitation,
            "revolut.cancel_card_invitation": self._cancel_card_invitation,
            "revolut.list_expenses": self._list_expenses,
            "revolut.get_expense": self._get_expense,
            "revolut.list_payment_drafts": self._list_payment_drafts,
            "revolut.get_payment_draft": self._get_payment_draft,
            "revolut.create_payment_draft": self._create_payment_draft,
            "revolut.update_payment_draft": self._update_payment_draft,
            "revolut.delete_payment_draft": self._delete_payment_draft,
            "revolut.add_payment_draft_payment": self._add_payment_draft_payment,
            "revolut.update_payment_draft_payment": self._update_payment_draft_payment,
            "revolut.delete_payment_draft_payment": self._delete_payment_draft_payment,
            "revolut.list_payout_links": self._list_payout_links,
            "revolut.get_payout_link": self._get_payout_link,
            "revolut.create_payout_link": self._create_payout_link,
            "revolut.cancel_payout_link": self._cancel_payout_link,
            "revolut.list_team_members": self._list_team_members,
            "revolut.get_team_member": self._get_team_member,
            "revolut.invite_team_member": self._invite_team_member,
            "revolut.delete_team_member": self._delete_team_member,
            "revolut.assign_team_member_department": self._assign_team_member_department,
            "revolut.remove_team_member_department": self._remove_team_member_department,
            "revolut.assign_team_member_manager": self._assign_team_member_manager,
            "revolut.remove_team_member_manager": self._remove_team_member_manager,
            "revolut.update_team_member_role": self._update_team_member_role,
            "revolut.suspend_team_member": self._suspend_team_member,
            "revolut.unsuspend_team_member": self._unsuspend_team_member,
            "revolut.list_roles": self._list_roles,
            "revolut.list_departments": self._list_departments,
            "revolut.get_department": self._get_department,
            "revolut.create_department": self._create_department,
            "revolut.update_department": self._update_department,
            "revolut.delete_department": self._delete_department,
            "revolut.list_accounting_categories": self._list_accounting_categories,
            "revolut.get_accounting_category": self._get_accounting_category,
            "revolut.create_accounting_category": self._create_accounting_category,
            "revolut.update_accounting_category": self._update_accounting_category,
            "revolut.delete_accounting_category": self._delete_accounting_category,
            "revolut.list_label_groups": self._list_label_groups,
            "revolut.get_label_group": self._get_label_group,
            "revolut.create_label_group": self._create_label_group,
            "revolut.update_label_group": self._update_label_group,
            "revolut.delete_label_group": self._delete_label_group,
            "revolut.list_labels": self._list_labels,
            "revolut.create_label": self._create_label,
            "revolut.update_label": self._update_label,
            "revolut.delete_label": self._delete_label,
            "revolut.list_tax_rates": self._list_tax_rates,
            "revolut.get_tax_rate": self._get_tax_rate,
            "revolut.create_tax_rate": self._create_tax_rate,
            "revolut.update_tax_rate": self._update_tax_rate,
            "revolut.delete_tax_rate": self._delete_tax_rate,
            "revolut.list_webhooks": self._list_webhooks,
            "revolut.get_webhook": self._get_webhook,
            "revolut.create_webhook": self._create_webhook,
            "revolut.update_webhook": self._update_webhook,
            "revolut.delete_webhook": self._delete_webhook,
            "revolut.rotate_webhook_signing_secret": self._rotate_webhook_signing_secret,
            "revolut.list_webhook_failed_events": self._list_webhook_failed_events,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _do_request(
        self,
        method: str,
        endpoint: str,
        credentials: dict,
        params: Optional[dict] = None,
        body: Optional[dict] = None,
    ) -> dict:
        """Make an authenticated Revolut Business API call."""
        headers = {
            "Authorization": f"Bearer {credentials.get('access_token', '')}",
            "Content-Type": "application/json",
        }
        if isinstance(body, dict) and body.get("request_id"):
            headers["Idempotency-Key"] = body["request_id"]

        http = self._http_factory()
        kwargs = {"headers": headers, "params": params}
        if method in ("POST", "PUT", "PATCH"):
            kwargs["json"] = body
        resp = http.request(method, endpoint, **kwargs)

        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    # --- Accounts ---

    def _list_accounts(self, params: dict, credentials: dict) -> dict:
        """List all accounts for the business."""
        data = self._do_request("GET", "/accounts", credentials)

        accounts = []
        for acct in data if isinstance(data, list) else []:
            accounts.append(
                {
                    "id": acct.get("id"),
                    "name": acct.get("name"),
                    "currency": acct.get("currency"),
                    "balance": acct.get("balance"),
                    "state": acct.get("state"),
                    "public": acct.get("public"),
                    "created_at": acct.get("created_at"),
                    "updated_at": acct.get("updated_at"),
                }
            )

        return {"accounts": accounts}

    def _get_account(self, params: dict, credentials: dict) -> dict:
        """Get a single account by ID."""
        account_id = _seg(params, "account_id")
        data = self._do_request("GET", f"/accounts/{account_id}", credentials)

        return {
            "id": data.get("id"),
            "name": data.get("name"),
            "currency": data.get("currency"),
            "balance": data.get("balance"),
            "state": data.get("state"),
            "public": data.get("public"),
            "created_at": data.get("created_at"),
            "updated_at": data.get("updated_at"),
        }

    # --- Counterparties ---

    def _list_counterparties(self, params: dict, credentials: dict) -> dict:
        """List counterparties.

        Revolut paginates with ``created_before`` (timestamp cursor) and a
        ``limit`` (default 100, max 1000); both are passed through verbatim
        when supplied.
        """
        query: dict = {}
        if params.get("limit") is not None:
            query["limit"] = int(params["limit"])
        if params.get("created_before"):
            query["created_before"] = params["created_before"]
        query.update(_pick(params, "name", "account_no", "sort_code", "iban", "bic"))
        data = self._do_request(
            "GET", "/counterparties", credentials, params=query or None
        )

        counterparties = []
        for cp in data if isinstance(data, list) else []:
            counterparties.append(
                {
                    "id": cp.get("id"),
                    "name": cp.get("name"),
                    "phone": cp.get("phone"),
                    "email": cp.get("email"),
                    "state": cp.get("state"),
                    "created_at": cp.get("created_at"),
                    "updated_at": cp.get("updated_at"),
                }
            )

        return {"counterparties": counterparties}

    def _create_counterparty(self, params: dict, credentials: dict) -> dict:
        """Create a new counterparty, by Revtag or by bank details."""
        body = _pick(params, *_COUNTERPARTY_FIELDS)
        names = [n for n in ("name", "company_name", "individual_name") if n in body]
        if len(names) > 1:
            raise ExecutionError(
                BAD_REQUEST, "give only one of name, company_name or individual_name"
            )

        data = self._do_request("POST", "/counterparty", credentials, body=body)

        return {
            "id": data.get("id"),
            "name": data.get("name"),
            "state": data.get("state"),
            "created_at": data.get("created_at"),
        }

    # --- Payments ---

    def _create_payment(self, params: dict, credentials: dict) -> dict:
        """Create a payment to a counterparty."""
        if params.get("schedule_for"):
            raise ExecutionError(
                BAD_REQUEST,
                "/pay cannot schedule payments; use create_payment_draft",
            )
        body = {
            "account_id": _required(params, "account_id"),
            "receiver": _receiver(params),
            "amount": _required(params, "amount"),
            "currency": _required(params, "currency"),
            "request_id": _request_id(params),
        }
        if params.get("reference"):
            body["reference"] = params["reference"]
        body.update(
            _pick(
                params,
                "charge_bearer",
                "transfer_reason_code",
                "exchange_reason_code",
                "fiscal_code",
                "name_validation_id",
            )
        )

        data = self._do_request("POST", "/pay", credentials, body=body)

        return {
            "id": data.get("id"),
            "state": data.get("state"),
            "created_at": data.get("created_at"),
            "completed_at": data.get("completed_at"),
        }

    # --- Transfers ---

    def _create_transfer(self, params: dict, credentials: dict) -> dict:
        """Transfer between own accounts."""
        body = {
            "source_account_id": _required(params, "source_account_id"),
            "target_account_id": _required(params, "target_account_id"),
            "amount": _required(params, "amount"),
            "currency": _required(params, "currency"),
            "request_id": _request_id(params),
        }
        if params.get("reference"):
            body["reference"] = params["reference"]

        data = self._do_request("POST", "/transfer", credentials, body=body)

        return {
            "id": data.get("id"),
            "state": data.get("state"),
            "created_at": data.get("created_at"),
            "completed_at": data.get("completed_at"),
        }

    # --- Currency Exchange ---

    def _get_exchange_rate(self, params: dict, credentials: dict) -> dict:
        """Get live exchange rate."""
        query = {
            "from": _required(params, "from_currency"),
            "to": _required(params, "to_currency"),
        }
        if params.get("amount"):
            query["amount"] = params["amount"]

        data = self._do_request("GET", "/rate", credentials, params=query)

        return {
            "from_currency": data.get("from", {}).get("currency"),
            "to_currency": data.get("to", {}).get("currency"),
            "rate": data.get("rate"),
            "fee": data.get("fee", {}).get("amount"),
            "rate_date": data.get("rate_date"),
        }

    def _exchange_currency(self, params: dict, credentials: dict) -> dict:
        """Execute a currency exchange."""
        body = {
            "from": {
                "account_id": _required(params, "from_account_id"),
                "currency": _required(params, "from_currency"),
                "amount": _required(params, "amount"),
            },
            "to": {
                "account_id": _required(params, "to_account_id"),
                "currency": _required(params, "to_currency"),
            },
            "request_id": _request_id(params),
        }
        if params.get("reference"):
            body["reference"] = params["reference"]

        if params.get("exchange_reason_code"):
            body["exchange_reason_code"] = params["exchange_reason_code"]

        data = self._do_request("POST", "/exchange", credentials, body=body)

        return {
            "id": data.get("id"),
            "state": data.get("state"),
            "created_at": data.get("created_at"),
        }

    # --- Transactions ---

    def _list_transactions(self, params: dict, credentials: dict) -> dict:
        """List transactions with optional filters.

        GET /transactions has no counterparty filter, so ``counterparty_id`` is
        applied to the returned page by matching ``legs[].counterparty.id``.
        """
        query = {}
        if params.get("from_date"):
            query["from"] = params["from_date"]
        if params.get("to_date"):
            query["to"] = params["to_date"]
        if params.get("count"):
            query["count"] = params["count"]
        if params.get("type"):
            query["type"] = params["type"]
        if params.get("account_id"):
            query["account"] = params["account_id"]
        query.update(_pick(params, "request_id", "state"))

        data = self._do_request("GET", "/transactions", credentials, params=query)

        counterparty_id = params.get("counterparty_id")
        transactions = []
        for txn in data if isinstance(data, list) else []:
            if counterparty_id and not _has_counterparty(txn, counterparty_id):
                continue
            transactions.append(self._format_transaction(txn))

        return {"transactions": transactions}

    def _get_transaction(self, params: dict, credentials: dict) -> dict:
        """Get a single transaction by ID."""
        transaction_id = _seg(params, "transaction_id")
        data = self._do_request(
            "GET",
            f"/transaction/{transaction_id}",
            credentials,
            params=_pick(params, "id_type")
            if params.get("id_type") == "request_id"
            else None,
        )

        return self._format_transaction(data)

    # --- Account details ---

    def _get_account_bank_details(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        data = self._do_request(
            "GET", f"/accounts/{account_id}/bank-details", credentials
        )
        return {"account_id": account_id, "bank_details": _items(data)}

    # --- Counterparty management ---

    def _get_counterparty(self, params: dict, credentials: dict) -> dict:
        counterparty_id = _seg(params, "counterparty_id")
        return self._do_request("GET", f"/counterparty/{counterparty_id}", credentials)

    def _delete_counterparty(self, params: dict, credentials: dict) -> dict:
        counterparty_id = _seg(params, "counterparty_id")
        self._do_request("DELETE", f"/counterparty/{counterparty_id}", credentials)
        return {"counterparty_id": counterparty_id, "deleted": True}

    def _list_counterparty_countries(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/counterparties/countries", credentials)
        return {"countries": data.get("countries", [])}

    def _get_counterparty_fields(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "country", "currency", "recipient_type", "route")
        _require(query, "country", "currency", "recipient_type")
        data = self._do_request(
            "GET", "/counterparties/fields", credentials, params=query
        )
        return {"fields": data.get("fields", [])}

    def _update_counterparty_payment_method(
        self, params: dict, credentials: dict
    ) -> dict:
        counterparty_id = _seg(params, "counterparty_id")
        payment_method_id = _seg(params, "payment_method_id")
        body = _pick(params, "address")
        _require(body, "address")
        self._do_request(
            "PATCH",
            f"/counterparties/{counterparty_id}/payment-methods/{payment_method_id}",
            credentials,
            body=body,
        )
        return {
            "counterparty_id": counterparty_id,
            "payment_method_id": payment_method_id,
            "updated": True,
        }

    def _validate_account_name(self, params: dict, credentials: dict) -> dict:
        body = _pick(
            params,
            "account_no",
            "sort_code",
            "bsb",
            "iban",
            "bic",
            "recipient_country",
            "recipient_currency",
            "company_name",
            "individual_name",
        )
        if not body.get("company_name") and not body.get("individual_name"):
            raise ExecutionError(
                BAD_REQUEST, "company_name or individual_name is required"
            )
        return self._do_request(
            "POST", "/account-name-validation", credentials, body=body
        )

    # --- Transfer helpers ---

    def _get_transfer_quote(self, params: dict, credentials: dict) -> dict:
        body = {
            "account_id": _required(params, "account_id"),
            "receiver": _receiver(params),
            "amount": _required(params, "amount"),
            "currency": _required(params, "currency"),
            **_pick(
                params, "charge_bearer", "transfer_reason_code", "exchange_reason_code"
            ),
        }
        return self._do_request("POST", "/pay/indicative-quote", credentials, body=body)

    def _get_transfer_fields(self, params: dict, credentials: dict) -> dict:
        body = {
            "account_id": _required(params, "account_id"),
            "receiver": _receiver(params),
        }
        data = self._do_request("POST", "/pay/fields", credentials, body=body)
        return {"fields": data.get("fields", [])}

    def _list_transfer_reasons(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/transfer-reasons", credentials)
        return {"transfer_reasons": _items(data)}

    def _list_exchange_reasons(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/exchange-reasons", credentials)
        return {"exchange_reasons": _items(data)}

    # --- Cards ---

    def _list_cards(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "created_before", "limit")
        data = self._do_request("GET", "/cards", credentials, params=query or None)
        return {"cards": _items(data)}

    def _get_card(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        return self._do_request("GET", f"/cards/{card_id}", credentials)

    def _create_card(self, params: dict, credentials: dict) -> dict:
        has_holder = params.get("holder_id") not in (None, "")
        has_contacts = bool(params.get("contact_ids"))
        if has_holder == has_contacts:
            raise ExecutionError(
                BAD_REQUEST, "give holder_id for a team member card or contact_ids"
            )
        body = {
            "request_id": _request_id(params),
            "virtual": True,
            **_pick(params, "holder_id", "contact_ids", "references", *_CARD_CONTROLS),
        }
        return self._do_request("POST", "/cards", credentials, body=body)

    def _update_card(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        body = _pick(params, *_CARD_CONTROLS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one setting is required")
        return self._do_request("PATCH", f"/cards/{card_id}", credentials, body=body)

    def _terminate_card(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        self._do_request("DELETE", f"/cards/{card_id}", credentials)
        return {"card_id": card_id, "terminated": True}

    def _card_action(self, params: dict, credentials: dict, action: str) -> dict:
        card_id = _seg(params, "card_id")
        self._do_request("POST", f"/cards/{card_id}/{action}", credentials)
        return {"card_id": card_id, "action": action, "done": True}

    def _freeze_card(self, params: dict, credentials: dict) -> dict:
        return self._card_action(params, credentials, "freeze")

    def _unfreeze_card(self, params: dict, credentials: dict) -> dict:
        return self._card_action(params, credentials, "unfreeze")

    def _lock_card(self, params: dict, credentials: dict) -> dict:
        return self._card_action(params, credentials, "lock")

    def _unlock_card(self, params: dict, credentials: dict) -> dict:
        return self._card_action(params, credentials, "unlock")

    def _update_card_contacts(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        contact_ids = _required(params, "contact_ids")
        data = self._do_request(
            "PUT", f"/cards/{card_id}/contacts", credentials, body=contact_ids
        )
        return {"card_id": card_id, "contact_ids": _items(data)}

    def _update_card_references(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        references = _required(params, "references")
        data = self._do_request(
            "PUT", f"/cards/{card_id}/references", credentials, body=references
        )
        return {"card_id": card_id, "references": _items(data)}

    # --- Card invitations ---

    def _list_card_invitations(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "created_before", "limit", "state")
        if isinstance(query.get("state"), list):
            query["state"] = ",".join(query["state"])
        data = self._do_request(
            "GET", "/card-invitations", credentials, params=query or None
        )
        return {"card_invitations": _items(data)}

    def _get_card_invitation(self, params: dict, credentials: dict) -> dict:
        invitation_id = _seg(params, "card_invitation_id")
        return self._do_request(
            "GET", f"/card-invitations/{invitation_id}", credentials
        )

    def _create_card_invitation(self, params: dict, credentials: dict) -> dict:
        body = {
            "request_id": _request_id(params),
            "holder_id": _required(params, "holder_id"),
            "virtual": True,
            **_pick(params, "expiry_period", *_CARD_CONTROLS),
        }
        return self._do_request("POST", "/card-invitations", credentials, body=body)

    def _update_card_invitation(self, params: dict, credentials: dict) -> dict:
        invitation_id = _seg(params, "card_invitation_id")
        body = _pick(params, *_CARD_CONTROLS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one setting is required")
        return self._do_request(
            "PATCH", f"/card-invitations/{invitation_id}", credentials, body=body
        )

    def _cancel_card_invitation(self, params: dict, credentials: dict) -> dict:
        invitation_id = _seg(params, "card_invitation_id")
        self._do_request(
            "POST", f"/card-invitations/{invitation_id}/cancel", credentials
        )
        return {"card_invitation_id": invitation_id, "cancelled": True}

    # --- Expenses ---

    def _list_expenses(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "count", "state", "transaction_type")
        if params.get("from_date"):
            query["from"] = params["from_date"]
        if params.get("to_date"):
            query["to"] = params["to_date"]
        data = self._do_request("GET", "/expenses", credentials, params=query or None)
        return {"expenses": _items(data)}

    def _get_expense(self, params: dict, credentials: dict) -> dict:
        expense_id = _seg(params, "expense_id")
        return self._do_request("GET", f"/expenses/{expense_id}", credentials)

    # --- Payment drafts ---

    def _list_payment_drafts(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "source")
        data = self._do_request(
            "GET", "/payment-drafts", credentials, params=query or None
        )
        return {"payment_drafts": data.get("payment_orders", [])}

    def _get_payment_draft(self, params: dict, credentials: dict) -> dict:
        draft_id = _seg(params, "payment_draft_id")
        data = self._do_request("GET", f"/payment-drafts/{draft_id}", credentials)
        return {"id": draft_id, **data}

    def _create_payment_draft(self, params: dict, credentials: dict) -> dict:
        payments = _required(params, "payments")
        if not isinstance(payments, list) or not payments:
            raise ExecutionError(BAD_REQUEST, "payments must be a non-empty list")
        body = {
            "payments": [_draft_payment(p) for p in payments],
            **_pick(params, "title", "schedule_for"),
        }
        return self._do_request("POST", "/payment-drafts", credentials, body=body)

    def _update_payment_draft(self, params: dict, credentials: dict) -> dict:
        draft_id = _seg(params, "payment_draft_id")
        body = _pick(params, "title", "schedule_for")
        if not body:
            raise ExecutionError(BAD_REQUEST, "title or schedule_for is required")
        self._do_request("PATCH", f"/payment-drafts/{draft_id}", credentials, body=body)
        return {"payment_draft_id": draft_id, "updated": True}

    def _delete_payment_draft(self, params: dict, credentials: dict) -> dict:
        draft_id = _seg(params, "payment_draft_id")
        self._do_request("DELETE", f"/payment-drafts/{draft_id}", credentials)
        return {"payment_draft_id": draft_id, "deleted": True}

    def _add_payment_draft_payment(self, params: dict, credentials: dict) -> dict:
        draft_id = _seg(params, "payment_draft_id")
        body = _draft_payment(params)
        data = self._do_request(
            "POST", f"/payment-drafts/{draft_id}/payments", credentials, body=body
        )
        return {"payment_draft_id": draft_id, "payment_id": data.get("id")}

    def _update_payment_draft_payment(self, params: dict, credentials: dict) -> dict:
        draft_id = _seg(params, "payment_draft_id")
        payment_id = _seg(params, "payment_id")
        body = _pick(
            params,
            "amount",
            "currency",
            "reference",
            "charge_bearer",
            "transfer_reason_code",
        )
        if params.get("counterparty_id"):
            body["receiver"] = _receiver(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field is required")
        self._do_request(
            "PATCH",
            f"/payment-drafts/{draft_id}/payments/{payment_id}",
            credentials,
            body=body,
        )
        return {"payment_draft_id": draft_id, "payment_id": payment_id, "updated": True}

    def _delete_payment_draft_payment(self, params: dict, credentials: dict) -> dict:
        draft_id = _seg(params, "payment_draft_id")
        payment_id = _seg(params, "payment_id")
        self._do_request(
            "DELETE", f"/payment-drafts/{draft_id}/payments/{payment_id}", credentials
        )
        return {"payment_draft_id": draft_id, "payment_id": payment_id, "deleted": True}

    # --- Payout links ---

    def _list_payout_links(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "state", "created_before", "limit")
        data = self._do_request(
            "GET", "/payout-links", credentials, params=query or None
        )
        return {"payout_links": _items(data)}

    def _get_payout_link(self, params: dict, credentials: dict) -> dict:
        link_id = _seg(params, "payout_link_id")
        return self._do_request("GET", f"/payout-links/{link_id}", credentials)

    def _create_payout_link(self, params: dict, credentials: dict) -> dict:
        body = {
            "request_id": _request_id(params),
            "counterparty_name": _required(params, "counterparty_name"),
            "account_id": _required(params, "account_id"),
            "amount": _required(params, "amount"),
            "currency": _required(params, "currency"),
            "reference": _required(params, "reference"),
            **_pick(
                params,
                "save_counterparty",
                "payout_methods",
                "expiry_period",
                "transfer_reason_code",
            ),
        }
        return self._do_request("POST", "/payout-links", credentials, body=body)

    def _cancel_payout_link(self, params: dict, credentials: dict) -> dict:
        link_id = _seg(params, "payout_link_id")
        self._do_request("POST", f"/payout-links/{link_id}/cancel", credentials)
        return {"payout_link_id": link_id, "cancelled": True}

    # --- Team members and roles ---

    def _list_team_members(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "created_before", "limit")
        data = self._do_request(
            "GET", "/team-members", credentials, params=query or None
        )
        return {"team_members": _items(data)}

    def _get_team_member(self, params: dict, credentials: dict) -> dict:
        member_id = _seg(params, "team_member_id")
        return self._do_request("GET", f"/team-members/{member_id}", credentials)

    def _invite_team_member(self, params: dict, credentials: dict) -> dict:
        body = {
            "email": _required(params, "email"),
            "role_id": _required(params, "role_id"),
        }
        return self._do_request("POST", "/team-members", credentials, body=body)

    def _delete_team_member(self, params: dict, credentials: dict) -> dict:
        member_id = _seg(params, "team_member_id")
        self._do_request("DELETE", f"/team-members/{member_id}", credentials)
        return {"team_member_id": member_id, "deleted": True}

    def _assign_team_member_department(self, params: dict, credentials: dict) -> dict:
        member_id = _seg(params, "team_member_id")
        body = {"department_id": _required(params, "department_id")}
        self._do_request(
            "PUT", f"/team-members/{member_id}/department", credentials, body=body
        )
        return {"team_member_id": member_id, **body}

    def _remove_team_member_department(self, params: dict, credentials: dict) -> dict:
        member_id = _seg(params, "team_member_id")
        self._do_request("DELETE", f"/team-members/{member_id}/department", credentials)
        return {"team_member_id": member_id, "department_removed": True}

    def _assign_team_member_manager(self, params: dict, credentials: dict) -> dict:
        member_id = _seg(params, "team_member_id")
        body = {"manager_id": _required(params, "manager_id")}
        self._do_request(
            "PUT", f"/team-members/{member_id}/manager", credentials, body=body
        )
        return {"team_member_id": member_id, **body}

    def _remove_team_member_manager(self, params: dict, credentials: dict) -> dict:
        member_id = _seg(params, "team_member_id")
        self._do_request("DELETE", f"/team-members/{member_id}/manager", credentials)
        return {"team_member_id": member_id, "manager_removed": True}

    def _update_team_member_role(self, params: dict, credentials: dict) -> dict:
        member_id = _seg(params, "team_member_id")
        body = {"role_id": _required(params, "role_id")}
        self._do_request(
            "PUT", f"/team-members/{member_id}/role", credentials, body=body
        )
        return {"team_member_id": member_id, **body}

    def _suspend_team_member(self, params: dict, credentials: dict) -> dict:
        member_id = _seg(params, "team_member_id")
        self._do_request("POST", f"/team-members/{member_id}/suspend", credentials)
        return {"team_member_id": member_id, "suspended": True}

    def _unsuspend_team_member(self, params: dict, credentials: dict) -> dict:
        member_id = _seg(params, "team_member_id")
        self._do_request("POST", f"/team-members/{member_id}/unsuspend", credentials)
        return {"team_member_id": member_id, "suspended": False}

    def _list_roles(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "created_before", "limit")
        data = self._do_request("GET", "/roles", credentials, params=query or None)
        return {"roles": _items(data)}

    # --- Departments ---

    def _list_departments(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "limit", "page_token")
        data = self._do_request(
            "GET", "/departments", credentials, params=query or None
        )
        return {
            "departments": data.get("departments", []),
            "next_page_token": data.get("next_page_token"),
        }

    def _get_department(self, params: dict, credentials: dict) -> dict:
        department_id = _seg(params, "department_id")
        return self._do_request("GET", f"/departments/{department_id}", credentials)

    def _create_department(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name")}
        return self._do_request("POST", "/departments", credentials, body=body)

    def _update_department(self, params: dict, credentials: dict) -> dict:
        department_id = _seg(params, "department_id")
        body = {"name": _required(params, "name")}
        self._do_request(
            "PATCH", f"/departments/{department_id}", credentials, body=body
        )
        return {"department_id": department_id, "updated": True}

    def _delete_department(self, params: dict, credentials: dict) -> dict:
        department_id = _seg(params, "department_id")
        self._do_request("DELETE", f"/departments/{department_id}", credentials)
        return {"department_id": department_id, "deleted": True}

    # --- Accounting categories ---

    def _list_accounting_categories(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "limit", "page_token")
        data = self._do_request(
            "GET", "/accounting-categories", credentials, params=query or None
        )
        return {
            "accounting_categories": data.get("accounting_categories", []),
            "next_page_token": data.get("next_page_token"),
        }

    def _get_accounting_category(self, params: dict, credentials: dict) -> dict:
        category_id = _seg(params, "accounting_category_id")
        return self._do_request(
            "GET", f"/accounting-categories/{category_id}", credentials
        )

    def _create_accounting_category(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "code": _required(params, "code"),
            **_pick(params, "default_tax_rate_id"),
        }
        return self._do_request(
            "POST", "/accounting-categories", credentials, body=body
        )

    def _update_accounting_category(self, params: dict, credentials: dict) -> dict:
        category_id = _seg(params, "accounting_category_id")
        body = _pick(params, "name", "code", "default_tax_rate_id")
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field is required")
        self._do_request(
            "PATCH", f"/accounting-categories/{category_id}", credentials, body=body
        )
        return {"accounting_category_id": category_id, "updated": True}

    def _delete_accounting_category(self, params: dict, credentials: dict) -> dict:
        category_id = _seg(params, "accounting_category_id")
        self._do_request("DELETE", f"/accounting-categories/{category_id}", credentials)
        return {"accounting_category_id": category_id, "deleted": True}

    # --- Labels ---

    def _list_label_groups(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "limit", "page_token")
        data = self._do_request(
            "GET", "/label-groups", credentials, params=query or None
        )
        return {
            "label_groups": data.get("label_groups", []),
            "next_page_token": data.get("next_page_token"),
        }

    def _get_label_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        return self._do_request("GET", f"/label-groups/{group_id}", credentials)

    def _create_label_group(self, params: dict, credentials: dict) -> dict:
        labels = _required(params, "labels")
        if not isinstance(labels, list) or not labels:
            raise ExecutionError(BAD_REQUEST, "labels must be a non-empty list")
        body = {
            "name": _required(params, "name"),
            "labels": [{"name": name} for name in labels],
        }
        return self._do_request("POST", "/label-groups", credentials, body=body)

    def _update_label_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        body = {"name": _required(params, "name")}
        self._do_request("PATCH", f"/label-groups/{group_id}", credentials, body=body)
        return {"group_id": group_id, "updated": True}

    def _delete_label_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        self._do_request("DELETE", f"/label-groups/{group_id}", credentials)
        return {"group_id": group_id, "deleted": True}

    def _list_labels(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        query = _pick(params, "limit", "page_token")
        data = self._do_request(
            "GET",
            f"/label-groups/{group_id}/labels",
            credentials,
            params=query or None,
        )
        return {
            "group_id": group_id,
            "labels": data.get("labels", []),
            "next_page_token": data.get("next_page_token"),
        }

    def _create_label(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        body = {"name": _required(params, "name")}
        return self._do_request(
            "POST", f"/label-groups/{group_id}/labels", credentials, body=body
        )

    def _update_label(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        label_id = _seg(params, "label_id")
        body = {"name": _required(params, "name")}
        self._do_request(
            "PATCH",
            f"/label-groups/{group_id}/labels/{label_id}",
            credentials,
            body=body,
        )
        return {"group_id": group_id, "label_id": label_id, "updated": True}

    def _delete_label(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        label_id = _seg(params, "label_id")
        self._do_request(
            "DELETE", f"/label-groups/{group_id}/labels/{label_id}", credentials
        )
        return {"group_id": group_id, "label_id": label_id, "deleted": True}

    # --- Tax rates ---

    def _list_tax_rates(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "limit", "page_token")
        data = self._do_request("GET", "/tax-rates", credentials, params=query or None)
        return {
            "tax_rates": data.get("tax_rates", []),
            "next_page_token": data.get("next_page_token"),
        }

    def _get_tax_rate(self, params: dict, credentials: dict) -> dict:
        tax_rate_id = _seg(params, "tax_rate_id")
        return self._do_request("GET", f"/tax-rates/{tax_rate_id}", credentials)

    def _create_tax_rate(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "percentage": _required(params, "percentage"),
        }
        return self._do_request("POST", "/tax-rates", credentials, body=body)

    def _update_tax_rate(self, params: dict, credentials: dict) -> dict:
        tax_rate_id = _seg(params, "tax_rate_id")
        body = {"name": _required(params, "name")}
        self._do_request("PATCH", f"/tax-rates/{tax_rate_id}", credentials, body=body)
        return {"tax_rate_id": tax_rate_id, "updated": True}

    def _delete_tax_rate(self, params: dict, credentials: dict) -> dict:
        tax_rate_id = _seg(params, "tax_rate_id")
        self._do_request("DELETE", f"/tax-rates/{tax_rate_id}", credentials)
        return {"tax_rate_id": tax_rate_id, "deleted": True}

    # --- Webhooks (v2) ---

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", f"{self._v2_base}/webhooks", credentials)
        return {"webhooks": [_scrub_webhook(w) for w in _items(data)]}

    def _get_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        data = self._do_request(
            "GET", f"{self._v2_base}/webhooks/{webhook_id}", credentials
        )
        return _scrub_webhook(data)

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        body = {"url": _https_url(params), **_pick(params, "events")}
        data = self._do_request(
            "POST", f"{self._v2_base}/webhooks", credentials, body=body
        )
        return _scrub_webhook(data)

    def _update_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        body = _pick(params, "events")
        if params.get("url"):
            body["url"] = _https_url(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "url or events is required")
        data = self._do_request(
            "PATCH", f"{self._v2_base}/webhooks/{webhook_id}", credentials, body=body
        )
        return _scrub_webhook(data)

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        self._do_request(
            "DELETE", f"{self._v2_base}/webhooks/{webhook_id}", credentials
        )
        return {"webhook_id": webhook_id, "deleted": True}

    def _rotate_webhook_signing_secret(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        body = _pick(params, "expiration_period")
        data = self._do_request(
            "POST",
            f"{self._v2_base}/webhooks/{webhook_id}/rotate-signing-secret",
            credentials,
            body=body,
        )
        return {**_scrub_webhook(data), "secret_rotated": True}

    def _list_webhook_failed_events(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        query = _pick(params, "created_before", "limit")
        data = self._do_request(
            "GET",
            f"{self._v2_base}/webhooks/{webhook_id}/failed-events",
            credentials,
            params=query or None,
        )
        return {"webhook_id": webhook_id, "failed_events": _items(data)}

    def _format_transaction(self, txn: dict) -> dict:
        """Format a transaction response."""
        legs = []
        for leg in txn.get("legs", []):
            legs.append(
                {
                    "leg_id": leg.get("leg_id"),
                    "account_id": leg.get("account_id"),
                    "amount": leg.get("amount"),
                    "currency": leg.get("currency"),
                    "description": leg.get("description"),
                    "balance": leg.get("balance"),
                }
            )

        return {
            "id": txn.get("id"),
            "type": txn.get("type"),
            "state": txn.get("state"),
            "reference": txn.get("reference"),
            "legs": legs,
            "created_at": txn.get("created_at"),
            "completed_at": txn.get("completed_at"),
            "request_id": txn.get("request_id"),
        }


# ---- Module helpers ---------------------------------------------------------


def _request_id(params: dict) -> str:
    """Dedup token for money movers; generated when the caller omits one."""
    request_id = params.get("request_id")
    if request_id is None:
        return str(uuid.uuid4())
    if not isinstance(request_id, str) or not request_id:
        raise ExecutionError(BAD_REQUEST, "request_id must be a non-empty string")
    if len(request_id) > REQUEST_ID_MAX:
        raise ExecutionError(BAD_REQUEST, f"request_id exceeds {REQUEST_ID_MAX} chars")
    return request_id


_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

_CARD_CONTROLS = (
    "label",
    "spending_limits",
    "spending_period",
    "categories",
    "merchant_controls",
    "mcc_controls",
    "countries",
    "accounts",
)

_COUNTERPARTY_FIELDS = (
    "profile_type",
    "revtag",
    "name",
    "company_name",
    "individual_name",
    "phone",
    "bank_country",
    "currency",
    "account_no",
    "sort_code",
    "iban",
    "bic",
    "routing_number",
    "clabe",
    "ifsc",
    "bsb_code",
    "route",
    "bank_number",
    "branch_code",
    "account_type",
    "tax_id",
    "national_id",
    "business_registration_id",
    "address",
)

# Webhook secrets let a holder forge Revolut events to the receiving endpoint.
_WEBHOOK_SECRET_FIELDS = ("signing_secret",)


def _required(params: dict, name: str):
    if params.get(name) in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"{name} is required")
    return params[name]


def _require(values: dict, *names: str) -> None:
    for name in names:
        if values.get(name) in (None, ""):
            raise ExecutionError(BAD_REQUEST, f"{name} is required")


def _seg(params: dict, name: str) -> str:
    """Validate an ID that is interpolated into a URL path."""
    value = _required(params, name)
    if not isinstance(value, str) or not _ID_RE.fullmatch(value):
        raise ExecutionError(BAD_REQUEST, f"{name} is not a valid Revolut ID")
    return value


def _pick(params: dict, *names: str) -> dict:
    return {n: params[n] for n in names if params.get(n) not in (None, "")}


def _items(data) -> list:
    return data if isinstance(data, list) else []


def _receiver(params: dict) -> dict:
    receiver = {"counterparty_id": _required(params, "counterparty_id")}
    if params.get("receiver_account_id"):
        receiver["account_id"] = params["receiver_account_id"]
    if params.get("receiver_card_id"):
        receiver["card_id"] = params["receiver_card_id"]
    return receiver


def _has_counterparty(txn: dict, counterparty_id: str) -> bool:
    return any(
        (leg.get("counterparty") or {}).get("id") == counterparty_id
        for leg in txn.get("legs") or []
    )


def _draft_payment(params: dict) -> dict:
    if not isinstance(params, dict):
        raise ExecutionError(BAD_REQUEST, "each payment must be an object")
    return {
        "account_id": _required(params, "account_id"),
        "receiver": _receiver(params),
        "amount": _required(params, "amount"),
        "currency": _required(params, "currency"),
        "reference": _required(params, "reference"),
        **_pick(params, "charge_bearer", "transfer_reason_code"),
    }


def _https_url(params: dict) -> str:
    url = _required(params, "url")
    if not isinstance(url, str) or not url.startswith("https://"):
        raise ExecutionError(BAD_REQUEST, "url must be an https URL")
    return url


def _scrub_webhook(data) -> dict:
    return scrub.drop(data, _WEBHOOK_SECRET_FIELDS) if isinstance(data, dict) else {}
