"""Privacy.com provider adapter — virtual cards.

Capability map:
    privacy.list_cards         -> GET /v1/cards
    privacy.get_card           -> GET /v1/cards/{token}
    privacy.create_card        -> POST /v1/cards
    privacy.update_card        -> PATCH /v1/cards/{token}
    privacy.share_card         -> POST /v1/cards/{token}/share
    privacy.list_transactions  -> GET /v1/transactions
    privacy.get_status         -> GET /v1/status

Notes:
    - Auth: ``Authorization: api-key <key>`` (lowercase scheme).
    - Premium / Commercial tier required for API access.
    - Card types: SINGLE_USE, MERCHANT_LOCKED, UNLOCKED, DIGITAL_WALLET.
"""

import re
from typing import Any

from constellation_connector import (
    BAD_REQUEST,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

API_BASE = "https://api.privacy.com"

CARD_TYPES = ("SINGLE_USE", "MERCHANT_LOCKED", "UNLOCKED", "DIGITAL_WALLET")
SHARE_THEMES = ("DEFAULT", "PRIVACY", "CONFETTI")
MAX_PAGE_SIZE = 100

_TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]+$")


class PrivacyAdapter:
    def __init__(self):
        self._http_factory = lambda session=None, **kw: HTTPClient(
            base_url=API_BASE, session=session, **kw
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "privacy.list_cards", credentials, params={"page_size": 1}
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "privacy.list_cards": self._list_cards,
            "privacy.get_card": self._get_card,
            "privacy.create_card": self._create_card,
            "privacy.update_card": self._update_card,
            "privacy.share_card": self._share_card,
            "privacy.list_transactions": self._list_transactions,
            "privacy.get_transaction": self._get_transaction,
            "privacy.list_funding_sources": self._list_funding_sources,
            "privacy.list_events": self._list_events,
            "privacy.get_event": self._get_event,
            "privacy.get_status": self._get_status,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(self, credentials: dict, **client_kw) -> tuple[HTTPClient, dict]:
        key = credentials.get("access_token") or credentials.get("api_key")
        if not key:
            raise ExecutionError(BAD_REQUEST, "missing api_key in credentials")
        return self._http_factory(**client_kw), {"Authorization": f"api-key {key}"}

    # -- Cards ----------------------------------------------------------------

    def _list_cards(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "page_size": str(_clamp(params.get("page_size", 50), 1, MAX_PAGE_SIZE)),
            "page": str(int(params.get("page", 1))),
        }
        for src in ("begin", "end", "account_token"):
            if params.get(src):
                query[src] = params[src]
        resp = http.get_json("/v1/cards", params=query, headers=headers)
        cards = resp.get("data", [])
        if params.get("state"):
            cards = [c for c in cards if c.get("state") == params["state"]]
        return {
            "cards": [_strip_card(c) for c in cards],
            "page": resp.get("page"),
            "total_entries": resp.get("total_entries"),
        }

    def _get_card(self, params: dict, credentials: dict) -> dict:
        token = _path_token(params, "token")
        http, headers = self._http(credentials)
        c = http.get_json(f"/v1/cards/{token}", headers=headers)
        return {"card": _strip_card(c)}

    def _create_card(self, params: dict, credentials: dict) -> dict:
        card_type = _required(params, "type")
        if card_type not in CARD_TYPES:
            raise ExecutionError(
                BAD_REQUEST,
                "type must be SINGLE_USE, MERCHANT_LOCKED, UNLOCKED, or DIGITAL_WALLET",
            )
        body: dict = {"type": card_type}
        for src, dst in (
            ("memo", "memo"),
            ("spend_limit", "spend_limit"),
            (
                "spend_limit_duration",
                "spend_limit_duration",
            ),  # TRANSACTION | MONTHLY | ANNUALLY | FOREVER
            ("state", "state"),
            ("funding_token", "funding_token"),
            ("exp_month", "exp_month"),
            ("exp_year", "exp_year"),
        ):
            if src in params:
                body[dst] = params[src]
        http, headers = self._http(credentials)
        resp = http.post(
            "/v1/cards",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"card": _strip_card(resp)}

    def _update_card(self, params: dict, credentials: dict) -> dict:
        token = _path_token(params, "token")
        body: dict = {}
        for src, dst in (
            ("memo", "memo"),
            ("spend_limit", "spend_limit"),
            ("spend_limit_duration", "spend_limit_duration"),
            ("state", "state"),
            ("funding_token", "funding_token"),
        ):
            if src in params:
                body[dst] = params[src]
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        http, headers = self._http(credentials)
        resp = http.patch(
            f"/v1/cards/{token}",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"card": _strip_card(resp)}

    def _share_card(self, params: dict, credentials: dict) -> dict:
        token = _path_token(params, "token")
        body: dict = {"recipient_email": _required(params, "recipient_email")}
        if params.get("theme"):
            if params["theme"] not in SHARE_THEMES:
                raise ExecutionError(
                    BAD_REQUEST, "theme must be DEFAULT, PRIVACY, or CONFETTI"
                )
            body["theme"] = params["theme"]
        http, headers = self._http(credentials, max_retries=0)
        try:
            resp = http.post(
                f"/v1/cards/{token}/share",
                json=body,
                headers={**headers, "Content-Type": "application/json"},
            ).json()
        except ExecutionError as e:
            if e.code != UPSTREAM_ERROR:
                raise
            raise ExecutionError(
                UPSTREAM_ERROR,
                f"{e.message}; the share email may already have been sent, "
                "so confirm with the recipient before retrying",
            ) from e
        # _strip_card drops the pan and cvv the share response echoes back.
        return {"card": _strip_card(resp), "shared_with": body["recipient_email"]}

    # -- Transactions ---------------------------------------------------------

    def _list_transactions(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "page_size": str(_clamp(params.get("page_size", 50), 1, MAX_PAGE_SIZE)),
            "page": str(int(params.get("page", 1))),
        }
        for src in ("approval_status", "result", "card_token", "begin", "end"):
            if params.get(src):
                query[src] = params[src]
        resp = http.get_json("/v1/transactions", params=query, headers=headers)
        return {
            "transactions": [_strip_txn(t) for t in resp.get("data", [])],
            "page": resp.get("page"),
            "total_entries": resp.get("total_entries"),
        }

    def _get_transaction(self, params: dict, credentials: dict) -> dict:
        token = _path_token(params, "transaction_token")
        http, headers = self._http(credentials)
        t = http.get_json(f"/v1/transactions/{token}", headers=headers)
        return {"transaction": _strip_txn(t)}

    # -- Funding sources & events --------------------------------------------

    def _list_funding_sources(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "page_size": str(_clamp(params.get("page_size", 50), 1, 1000)),
            "page": str(int(params.get("page", 1))),
        }
        if params.get("account_token"):
            query["account_token"] = params["account_token"]
        resp = http.get_json("/v1/funding_sources", params=query, headers=headers)
        return {
            "funding_sources": resp.get("data", []),
            "page": resp.get("page"),
            "total_entries": resp.get("total_entries"),
        }

    def _list_events(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict = {
            "page_size": str(_clamp(params.get("page_size", 50), 1, 1000)),
        }
        for src in ("begin", "end", "starting_after", "ending_before"):
            if params.get(src):
                query[src] = params[src]
        if params.get("event_types"):
            query["event_types[]"] = params["event_types"]
        resp = http.get_json("/v1/events", params=query, headers=headers)
        return {"events": resp.get("data", []), "page": resp.get("page")}

    def _get_event(self, params: dict, credentials: dict) -> dict:
        token = _path_token(params, "event_token")
        http, headers = self._http(credentials)
        e = http.get_json(f"/v1/events/{token}", headers=headers)
        return {"event": e}

    def _get_status(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get_json("/v1/status", headers=headers)
        return {"message": (resp or {}).get("message")}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _path_token(params: dict, name: str) -> str:
    value = str(_required(params, name))
    if not _TOKEN_RE.match(value):
        raise ExecutionError(BAD_REQUEST, f"invalid {name}")
    return value


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _strip_card(c: dict) -> dict:
    return {
        "token": c.get("token"),
        "type": c.get("type"),
        "state": c.get("state"),
        "memo": c.get("memo"),
        "last_four": c.get("last_four"),
        "exp_month": c.get("exp_month"),
        "exp_year": c.get("exp_year"),
        "spend_limit": c.get("spend_limit"),
        "spend_limit_duration": c.get("spend_limit_duration"),
        "created": c.get("created"),
        "merchant_token": c.get("merchant_token"),
        "hostname": c.get("hostname"),
        "funding": _strip_funding(c.get("funding")),
    }


def _strip_funding(f: Any) -> Any:
    if not isinstance(f, dict):
        return f
    return {
        k: f.get(k)
        for k in (
            "token",
            "type",
            "state",
            "nickname",
            "account_name",
            "last_four",
            "created",
        )
    }


def _strip_txn(t: dict) -> dict:
    return {
        "token": t.get("token"),
        "card_token": t.get("card_token") or (t.get("card") or {}).get("token"),
        "amount": t.get("amount"),
        "authorization_amount": t.get("authorization_amount"),
        "settled_amount": t.get("settled_amount"),
        "currency": t.get("currency"),
        "merchant": t.get("merchant"),
        "result": t.get("result"),
        "status": t.get("status"),
        "created": t.get("created"),
        "authorization_code": t.get("authorization_code"),
        "events": t.get("events"),
        "funding": t.get("funding"),
    }
