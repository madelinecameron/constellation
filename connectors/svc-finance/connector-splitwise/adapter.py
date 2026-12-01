"""Splitwise provider adapter — pure business logic.

Capability map (Splitwise API v3.0):
    splitwise.get_current_user      -> GET  /get_current_user
    splitwise.get_user              -> GET  /get_user/{user_id}
    splitwise.update_user           -> POST /update_user/{user_id}
    splitwise.list_groups           -> GET  /get_groups
    splitwise.get_group             -> GET  /get_group/{group_id}
    splitwise.create_group          -> POST /create_group
    splitwise.delete_group          -> POST /delete_group/{group_id}
    splitwise.undelete_group        -> POST /undelete_group/{group_id}
    splitwise.add_user_to_group     -> POST /add_user_to_group
    splitwise.remove_user_from_group-> POST /remove_user_from_group
    splitwise.list_friends          -> GET  /get_friends
    splitwise.get_friend            -> GET  /get_friend/{friend_id}
    splitwise.create_friend         -> POST /create_friend
    splitwise.create_friends        -> POST /create_friends
    splitwise.delete_friend         -> POST /delete_friend/{friend_id}
    splitwise.list_expenses         -> GET  /get_expenses
    splitwise.get_expense           -> GET  /get_expense/{expense_id}
    splitwise.create_expense        -> POST /create_expense
    splitwise.update_expense        -> POST /update_expense/{expense_id}
    splitwise.delete_expense        -> POST /delete_expense/{expense_id}
    splitwise.undelete_expense      -> POST /undelete_expense/{expense_id}
    splitwise.record_payment        -> POST /create_expense (with payment=true)
    splitwise.list_comments         -> GET  /get_comments?expense_id={id}
    splitwise.create_comment        -> POST /create_comment
    splitwise.delete_comment        -> POST /delete_comment/{comment_id}
    splitwise.list_categories       -> GET  /get_categories
    splitwise.list_currencies       -> GET  /get_currencies
    splitwise.get_notifications     -> GET  /get_notifications

Notes:
    - Auth: OAuth 2.0 Bearer token. Splitwise tokens are long-lived and
      do not expire — there is no refresh flow. A 401 is terminal and
      surfaces as INVALID_TOKEN to force a re-auth.
    - Cost / share fields are decimal strings ("23.45"), not numbers.
    - Multi-currency: Splitwise itself supports many currencies. Per
      Constellation v1 policy, USD is the only blessed currency but the
      adapter passes the user's currency_code through unmodified so
      reads of existing non-USD groups still work.
    - Writes and deletes are marked `destructive` in the capability
      declarations; approval happens at the grant layer.
    - group_id == 0 is Splitwise's magic value for "non-group friend
      expense". The adapter passes 0 through.
"""

from typing import Any

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

API_BASE = "https://secure.splitwise.com/api/v3.0"


class SplitwiseAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "splitwise.get_current_user": self._get_current_user,
            "splitwise.get_user": self._get_user,
            "splitwise.update_user": self._update_user,
            "splitwise.list_groups": self._list_groups,
            "splitwise.get_group": self._get_group,
            "splitwise.create_group": self._create_group,
            "splitwise.delete_group": self._delete_group,
            "splitwise.undelete_group": self._undelete_group,
            "splitwise.add_user_to_group": self._add_user_to_group,
            "splitwise.remove_user_from_group": self._remove_user_from_group,
            "splitwise.list_friends": self._list_friends,
            "splitwise.get_friend": self._get_friend,
            "splitwise.create_friend": self._create_friend,
            "splitwise.create_friends": self._create_friends,
            "splitwise.delete_friend": self._delete_friend,
            "splitwise.list_expenses": self._list_expenses,
            "splitwise.get_expense": self._get_expense,
            "splitwise.create_expense": self._create_expense,
            "splitwise.update_expense": self._update_expense,
            "splitwise.delete_expense": self._delete_expense,
            "splitwise.undelete_expense": self._undelete_expense,
            "splitwise.record_payment": self._record_payment,
            "splitwise.list_comments": self._list_comments,
            "splitwise.create_comment": self._create_comment,
            "splitwise.delete_comment": self._delete_comment,
            "splitwise.list_categories": self._list_categories,
            "splitwise.list_currencies": self._list_currencies,
            "splitwise.get_notifications": self._get_notifications,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "splitwise.get_current_user", credentials)

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        return self._http_factory(), headers

    # -- Identity / lookups ---------------------------------------------------

    def _get_current_user(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/get_current_user", headers=headers)
        return {"user": (payload or {}).get("user") or {}}

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user_id = _required(params, "user_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/get_user/{int(user_id)}", headers=headers)
        return {"user": (payload or {}).get("user") or {}}

    def _update_user(self, params: dict, credentials: dict) -> dict:
        user_id = _required(params, "user_id")
        body: dict[str, Any] = {}
        for src in ("first_name", "last_name", "email", "locale", "default_currency"):
            if params.get(src) is not None:
                body[src] = params[src]
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_user requires at least one field")
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/update_user/{int(user_id)}",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        payload = payload or {}
        if "user" in payload:
            user = payload["user"] or {}
        else:
            user = {k: v for k, v in payload.items() if k != "errors"}
        return {"user": user, "errors": payload.get("errors") or {}}

    def _list_categories(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/get_categories", headers=headers)
        return {
            "categories": _flatten_categories((payload or {}).get("categories", []))
        }

    def _list_currencies(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/get_currencies", headers=headers)
        return {"currencies": (payload or {}).get("currencies") or []}

    # -- Groups ---------------------------------------------------------------

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/get_groups", headers=headers)
        return {"groups": (payload or {}).get("groups") or []}

    def _get_group(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/get_group/{int(group_id)}", headers=headers)
        return {"group": (payload or {}).get("group") or {}}

    def _create_group(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        http, headers = self._http(credentials)
        body: dict[str, Any] = {"name": name}
        for src in ("group_type", "simplify_by_default"):
            if params.get(src) is not None:
                body[src] = params[src]
        if params.get("users"):
            body.update(
                _flatten_users(
                    params["users"],
                    ("user_id", "first_name", "last_name", "email"),
                    identity=("user_id", "email"),
                )
            )
        payload = http.post_json(
            "/create_group",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        return {
            "group": (payload or {}).get("group") or {},
            "errors": (payload or {}).get("errors") or {},
        }

    def _delete_group(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/delete_group/{int(group_id)}", json={}, headers=headers
        )
        return _success(payload)

    def _undelete_group(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/undelete_group/{int(group_id)}", json={}, headers=headers
        )
        return _success(payload)

    def _add_user_to_group(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        if not params.get("user_id") and not params.get("email"):
            raise ExecutionError(
                BAD_REQUEST,
                "add_user_to_group requires user_id or email",
            )
        http, headers = self._http(credentials)
        body: dict[str, Any] = {"group_id": int(group_id)}
        for src in ("user_id", "first_name", "last_name", "email"):
            if params.get(src) is not None:
                body[src] = params[src]
        payload = http.post_json(
            "/add_user_to_group",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        return {
            "success": bool((payload or {}).get("success")),
            "user": (payload or {}).get("user") or {},
            "errors": (payload or {}).get("errors") or {},
        }

    def _remove_user_from_group(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        user_id = _required(params, "user_id")
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/remove_user_from_group",
            json={"group_id": int(group_id), "user_id": int(user_id)},
            headers={**headers, "Content-Type": "application/json"},
        )
        return _success(payload)

    # -- Friends --------------------------------------------------------------

    def _list_friends(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/get_friends", headers=headers)
        return {"friends": (payload or {}).get("friends") or []}

    def _get_friend(self, params: dict, credentials: dict) -> dict:
        friend_id = _required(params, "friend_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/get_friend/{int(friend_id)}", headers=headers)
        return {"friend": (payload or {}).get("friend") or {}}

    def _create_friend(self, params: dict, credentials: dict) -> dict:
        email = _required(params, "email")
        body: dict[str, Any] = {"user_email": email}
        for src, dst in (
            ("first_name", "user_first_name"),
            ("last_name", "user_last_name"),
        ):
            if params.get(src) is not None:
                body[dst] = params[src]
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/create_friend",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        return {
            "friend": (payload or {}).get("friend") or {},
            "errors": (payload or {}).get("errors") or {},
        }

    def _create_friends(self, params: dict, credentials: dict) -> dict:
        users = _required(params, "users")
        if isinstance(users, list) and not users:
            raise ExecutionError(BAD_REQUEST, "users must not be empty")
        body = _flatten_users(
            users, ("first_name", "last_name", "email"), identity=("email",)
        )
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/create_friends",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        return {
            "users": (payload or {}).get("users") or [],
            "errors": (payload or {}).get("errors") or {},
        }

    def _delete_friend(self, params: dict, credentials: dict) -> dict:
        friend_id = _required(params, "friend_id")
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/delete_friend/{int(friend_id)}", json={}, headers=headers
        )
        return _success(payload)

    # -- Expenses -------------------------------------------------------------

    def _list_expenses(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 20), 1, 100)),
            "offset": str(int(params.get("offset", 0))),
        }
        for src in (
            "group_id",
            "friend_id",
            "dated_after",
            "dated_before",
            "updated_after",
            "updated_before",
        ):
            if params.get(src) is not None:
                query[src] = str(params[src])
        payload = http.get_json("/get_expenses", params=query, headers=headers)
        return {"expenses": (payload or {}).get("expenses") or []}

    def _get_expense(self, params: dict, credentials: dict) -> dict:
        expense_id = _required(params, "expense_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/get_expense/{int(expense_id)}", headers=headers)
        return {"expense": (payload or {}).get("expense") or {}}

    def _create_expense(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        body = _build_expense_body(params)
        payload = http.post_json(
            "/create_expense",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        return {
            "expenses": (payload or {}).get("expenses") or [],
            "errors": (payload or {}).get("errors") or {},
        }

    def _update_expense(self, params: dict, credentials: dict) -> dict:
        expense_id = _required(params, "expense_id")
        http, headers = self._http(credentials)
        body = _build_expense_body(params, partial=True)
        payload = http.post_json(
            f"/update_expense/{int(expense_id)}",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        return {
            "expenses": (payload or {}).get("expenses") or [],
            "errors": (payload or {}).get("errors") or {},
        }

    def _delete_expense(self, params: dict, credentials: dict) -> dict:
        expense_id = _required(params, "expense_id")
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/delete_expense/{int(expense_id)}", json={}, headers=headers
        )
        return _success(payload)

    def _undelete_expense(self, params: dict, credentials: dict) -> dict:
        expense_id = _required(params, "expense_id")
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/undelete_expense/{int(expense_id)}", json={}, headers=headers
        )
        return _success(payload)

    def _record_payment(self, params: dict, credentials: dict) -> dict:
        """Wrap create_expense for the most common write: marking a settle-up.

        Splitwise has no dedicated payment endpoint — the convention is a
        two-user expense with ``payment: true``, one user paying the full
        amount and the other owing the full amount.
        """
        cost = _required(params, "cost")
        from_user_id = _required(params, "from_user_id")
        to_user_id = _required(params, "to_user_id")
        if int(from_user_id) == int(to_user_id):
            raise ExecutionError(BAD_REQUEST, "from_user_id and to_user_id must differ")
        cost_str = str(cost)
        body: dict[str, Any] = {
            "payment": True,
            "cost": cost_str,
            "description": params.get("description") or "Payment",
            "currency_code": params.get("currency_code") or "USD",
            "users": [
                {
                    "user_id": int(from_user_id),
                    "paid_share": cost_str,
                    "owed_share": "0.00",
                },
                {
                    "user_id": int(to_user_id),
                    "paid_share": "0.00",
                    "owed_share": cost_str,
                },
            ],
        }
        if params.get("group_id") is not None:
            body["group_id"] = int(params["group_id"])
        if params.get("date"):
            body["date"] = params["date"]
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/create_expense",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        return {
            "expenses": (payload or {}).get("expenses") or [],
            "errors": (payload or {}).get("errors") or {},
        }

    # -- Comments -------------------------------------------------------------

    def _list_comments(self, params: dict, credentials: dict) -> dict:
        expense_id = _required(params, "expense_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/get_comments",
            params={"expense_id": str(int(expense_id))},
            headers=headers,
        )
        return {"comments": (payload or {}).get("comments") or []}

    def _create_comment(self, params: dict, credentials: dict) -> dict:
        expense_id = _required(params, "expense_id")
        content = _required(params, "content")
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/create_comment",
            json={"expense_id": int(expense_id), "content": content},
            headers={**headers, "Content-Type": "application/json"},
        )
        return {"comment": (payload or {}).get("comment") or {}}

    def _delete_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = _required(params, "comment_id")
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/delete_comment/{int(comment_id)}", json={}, headers=headers
        )
        return {
            "comment": (payload or {}).get("comment") or {},
            "errors": (payload or {}).get("errors") or {},
        }

    # -- Notifications --------------------------------------------------------

    def _get_notifications(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 20), 1, 100)),
        }
        if params.get("updated_after"):
            query["updated_after"] = str(params["updated_after"])
        payload = http.get_json("/get_notifications", params=query, headers=headers)
        return {"notifications": (payload or {}).get("notifications") or []}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _success(payload: dict | None) -> dict:
    payload = payload or {}
    errors = payload.get("errors") or {}
    if isinstance(errors, list):
        errors = {"base": errors}
    return {"success": bool(payload.get("success")), "errors": errors}


def _flatten_users(users: Any, fields: tuple, *, identity: tuple) -> dict:
    """Encode a user list as Splitwise's ``users__{index}__{field}`` keys."""
    if not isinstance(users, list):
        raise ExecutionError(BAD_REQUEST, "users must be a list")
    body: dict[str, Any] = {}
    for index, user in enumerate(users):
        if not isinstance(user, dict) or not any(user.get(k) for k in identity):
            raise ExecutionError(
                BAD_REQUEST, f"users[{index}] requires {' or '.join(identity)}"
            )
        for field in fields:
            if user.get(field) is not None:
                body[f"users__{index}__{field}"] = user[field]
    return body


def _build_expense_body(params: dict, *, partial: bool = False) -> dict:
    """Translate parameter dict into a Splitwise create/update_expense body.

    When ``partial`` is True (update), only fields present in ``params`` are
    sent — everything else is left untouched by the upstream API.
    """
    body: dict[str, Any] = {}
    if not partial:
        cost = _required(params, "cost")
        description = _required(params, "description")
        body["cost"] = str(cost)
        body["description"] = description
    else:
        if params.get("cost") is not None:
            body["cost"] = str(params["cost"])
        if params.get("description") is not None:
            body["description"] = params["description"]

    body["currency_code"] = params.get("currency_code") or "USD"
    if params.get("group_id") is not None:
        body["group_id"] = int(params["group_id"])
    elif not partial:
        body["group_id"] = 0  # non-group friend expense by default

    for src in ("details", "date", "repeat_interval", "category_id"):
        if params.get(src) is not None:
            body[src] = params[src]

    split_equally = params.get("split_equally")
    users = params.get("users")

    if split_equally:
        if not body.get("group_id"):
            raise ExecutionError(
                BAD_REQUEST,
                "split_equally requires a non-zero group_id",
            )
        body["split_equally"] = True
        return body

    if users is not None:
        body["users"] = [_clean_user_share(u) for u in users]
        if not partial:
            _validate_shares(body["cost"], body["users"])
    elif not partial:
        raise ExecutionError(
            BAD_REQUEST,
            "create_expense requires split_equally=true (with group_id) or an explicit users[] split",
        )

    return body


def _clean_user_share(user: dict) -> dict:
    out: dict[str, Any] = {}
    for src in ("user_id", "first_name", "last_name", "email"):
        if user.get(src) is not None:
            out[src] = user[src]
    for src in ("paid_share", "owed_share"):
        if user.get(src) is not None:
            out[src] = str(user[src])
    return out


def _validate_shares(cost: str, users: list[dict]) -> None:
    """Cheap sanity check before Splitwise rejects the call."""
    try:
        from decimal import Decimal

        total = Decimal(cost)
        paid = sum((Decimal(u.get("paid_share", "0")) for u in users), Decimal("0"))
        owed = sum((Decimal(u.get("owed_share", "0")) for u in users), Decimal("0"))
    except Exception as e:
        raise ExecutionError(BAD_REQUEST, f"invalid decimal in shares: {e}") from e
    if paid != total or owed != total:
        raise ExecutionError(
            BAD_REQUEST,
            f"sum(paid_share)={paid} and sum(owed_share)={owed} must each equal cost={total}",
        )


def _flatten_categories(categories: list[dict]) -> list[dict]:
    """Splitwise returns categories with nested ``subcategories``. Flatten to a
    single list with ``parent / child`` labels so resolver UIs can present a
    clean enum without recursion. The top-level entries are preserved too —
    they act as bucket headers that the agent can pick if it wants the
    broad category.
    """
    flat: list[dict] = []
    for top in categories or []:
        flat.append(
            {
                "id": top.get("id"),
                "name": top.get("name"),
                "icon": top.get("icon"),
                "parent_id": None,
            }
        )
        for sub in top.get("subcategories") or []:
            flat.append(
                {
                    "id": sub.get("id"),
                    "name": f"{top.get('name')} / {sub.get('name')}",
                    "icon": sub.get("icon"),
                    "parent_id": top.get("id"),
                }
            )
    return flat
