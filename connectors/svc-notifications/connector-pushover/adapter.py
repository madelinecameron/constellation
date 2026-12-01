"""Pushover provider adapter — pure business logic.

Capability map:
    pushover.send_message       -> POST /1/messages.json
    pushover.send_glance        -> POST /1/glances.json (Apple Watch widget)
    pushover.validate_user      -> POST /1/users/validate.json
    pushover.list_sounds        -> GET  /1/sounds.json
    pushover.get_app_limits     -> GET  /1/apps/limits.json
    pushover.get_receipt        -> GET  /1/receipts/{receipt}.json (priority=2)
    pushover.cancel_emergency   -> POST /1/receipts/{receipt}/cancel.json
    pushover.cancel_emergency_by_tag -> POST /1/receipts/cancel_by_tag/{tag}.json
    pushover.list_groups        -> GET  /1/groups.json
    pushover.get_group          -> GET  /1/groups/{group}.json
    pushover.create_group       -> POST /1/groups.json
    pushover.rename_group       -> POST /1/groups/{group}/rename.json
    pushover.add_group_user     -> POST /1/groups/{group}/add_user.json
    pushover.remove_group_user  -> POST /1/groups/{group}/remove_user.json
    pushover.disable_group_user -> POST /1/groups/{group}/disable_user.json
    pushover.enable_group_user  -> POST /1/groups/{group}/enable_user.json
    pushover.get_license_credits -> GET /1/licenses.json
    pushover.assign_license     -> POST /1/licenses/assign.json
    pushover.migrate_subscription -> POST /1/subscriptions/migrate.json

Auth model:
    Pushover uses two static credentials passed as form fields:
      - ``token`` — the application API token (per-app, owner-issued)
      - ``user``  — the recipient user or group key (per-recipient)

    Both are stored in the credentials dict as:
      credentials["access_token"] -> Pushover app token
      credentials["user_key"]     -> default Pushover user/group key

    The ``user`` value is also accepted as a per-call param (``user``) which
    overrides the credential default when present. The app token is never
    overridable per call.

Error model:
    Pushover returns ``{ status: 1, ... }`` on success and HTTP 400 with
    ``{ status: 0, errors: [...] }`` on invalid input. The adapter reads that
    body and raises INVALID_TOKEN for a rejected app token and BAD_REQUEST for
    everything else. 429, 5xx and network failures are mapped to retryable
    errors by the shared HTTPClient, except for assign_license, which is
    never retryable.
"""

import re
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
    probe_verify,
)

API_BASE = "https://api.pushover.net"
LICENSE_OS = ("Android", "iOS", "Desktop")

_KEY_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
# Pushover answers invalid input with HTTP 400 and a {status: 0, errors} body.
_BODY_ERROR_STATUSES = {400}


class PushoverAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self,
            "pushover.validate_user",
            credentials,
            check=lambda r: None if r["valid"] else "pushover: user key is not valid",
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "pushover.send_message": self._send_message,
            "pushover.send_glance": self._send_glance,
            "pushover.validate_user": self._validate_user,
            "pushover.list_sounds": self._list_sounds,
            "pushover.get_app_limits": self._get_app_limits,
            "pushover.get_receipt": self._get_receipt,
            "pushover.cancel_emergency": self._cancel_emergency,
            "pushover.cancel_emergency_by_tag": self._cancel_emergency_by_tag,
            "pushover.list_groups": self._list_groups,
            "pushover.get_group": self._get_group,
            "pushover.create_group": self._create_group,
            "pushover.rename_group": self._rename_group,
            "pushover.add_group_user": self._add_group_user,
            "pushover.remove_group_user": self._remove_group_user,
            "pushover.disable_group_user": self._disable_group_user,
            "pushover.enable_group_user": self._enable_group_user,
            "pushover.get_license_credits": self._get_license_credits,
            "pushover.assign_license": self._assign_license,
            "pushover.migrate_subscription": self._migrate_subscription,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- Helpers --------------------------------------------------------------

    def _app_token(self, credentials: dict) -> str:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(
                BAD_REQUEST, "missing access_token (Pushover app token) in credentials"
            )
        return token

    def _user_key(self, params: dict, credentials: dict) -> str:
        user = params.get("user") or credentials.get("user_key")
        if not user:
            raise ExecutionError(
                BAD_REQUEST,
                "missing user key (param 'user' or credentials.user_key required)",
            )
        return user

    def _key_segment(self, params: dict, name: str) -> str:
        value = params.get(name)
        if not value:
            raise ExecutionError(BAD_REQUEST, f"{name} is required")
        if not isinstance(value, str) or not _KEY_RE.match(value):
            raise ExecutionError(
                BAD_REQUEST, f"{name} must contain only letters, digits, - or _"
            )
        return value

    def _require_confirm(self, params: dict) -> None:
        if params.get("confirm") is not True:
            raise ExecutionError(
                BAD_REQUEST, "destructive operation requires confirm=true"
            )

    def _error_text(self, payload: dict) -> str:
        errs = payload.get("errors") or [payload.get("error", "unknown error")]
        if isinstance(errs, dict):
            errs = [f"{k}: {v}" for k, v in errs.items()]
        return "; ".join(str(e) for e in errs)

    def _is_token_error(self, msg: str) -> bool:
        lowered = msg.lower()
        return "token" in lowered and "invalid" in lowered

    def _check_status(self, status_code: int, payload: dict) -> dict:
        if payload.get("status") != 1:
            msg = self._error_text(payload)
            if self._is_token_error(msg):
                raise ExecutionError(INVALID_TOKEN, f"pushover: {msg}")
            code = BAD_REQUEST if 400 <= status_code < 500 else UPSTREAM_ERROR
            raise ExecutionError(code, f"pushover: {msg}")
        return payload

    def _send(
        self, http: HTTPClient, method: str, path: str, token: str, **kwargs
    ) -> tuple:
        try:
            resp = http.request(
                method, path, extra_ok_statuses=_BODY_ERROR_STATUSES, **kwargs
            )
        except ExecutionError as e:
            # Network errors quote the request URL, which carries ?token= on GETs.
            raise ExecutionError(
                e.code, e.message.replace(token, "***"), retryable=e.retryable
            ) from None
        try:
            return resp.status_code, resp.json()
        except ValueError:
            raise ExecutionError(
                UPSTREAM_ERROR, f"pushover {resp.status_code}: non-JSON response"
            ) from None

    def _post_form(
        self, http: HTTPClient, path: str, data: dict, check: bool = True
    ) -> dict:
        # Pushover is form-encoded; strip None entries before sending.
        body = {k: v for k, v in data.items() if v is not None}
        status_code, payload = self._send(http, "POST", path, body["token"], data=body)
        return self._check_status(status_code, payload) if check else payload

    def _get_token_json(self, path: str, credentials: dict) -> dict:
        token = self._app_token(credentials)
        status_code, payload = self._send(
            self._http_factory(), "GET", path, token, params={"token": token}
        )
        return self._check_status(status_code, payload)

    # -- Capabilities ---------------------------------------------------------

    def _send_message(self, params: dict, credentials: dict) -> dict:
        message = params.get("message")
        if not message:
            raise ExecutionError(BAD_REQUEST, "message is required")
        self._require_confirm(params)
        if params.get("html") and params.get("monospace"):
            raise ExecutionError(
                BAD_REQUEST, "html and monospace are mutually exclusive"
            )

        http = self._http_factory()
        form = {
            "token": self._app_token(credentials),
            "user": self._user_key(params, credentials),
            "message": message,
            "title": params.get("title"),
            "priority": params.get("priority"),
            "sound": params.get("sound"),
            "device": params.get("device"),
            "url": params.get("url"),
            "url_title": params.get("url_title"),
            "html": 1 if params.get("html") else None,
            "monospace": 1 if params.get("monospace") else None,
            "timestamp": params.get("timestamp"),
            "ttl": params.get("ttl"),
        }

        # Emergency priority (=2) requires retry + expire.
        priority = params.get("priority")
        if priority == 2 or priority == "2":
            form["retry"] = params.get("retry", 60)
            form["expire"] = params.get("expire", 3600)
            if params.get("callback"):
                form["callback"] = params["callback"]
            if params.get("tags"):
                form["tags"] = params["tags"]

        # Attachments are sent as base64 in a separate field; Pushover also
        # accepts multipart uploads. base64 keeps the adapter request-only.
        if params.get("attachment_base64"):
            form["attachment_base64"] = params["attachment_base64"]
            form["attachment_type"] = params.get("attachment_type", "image/jpeg")

        payload = self._post_form(http, "/1/messages.json", form)
        # Successful sends echo a request id; priority=2 also returns receipt.
        result = {"request": payload.get("request")}
        if payload.get("receipt"):
            result["receipt"] = payload["receipt"]
        return result

    def _send_glance(self, params: dict, credentials: dict) -> dict:
        http = self._http_factory()
        form = {
            "token": self._app_token(credentials),
            "user": self._user_key(params, credentials),
            "title": params.get("title"),
            "text": params.get("text"),
            "subtext": params.get("subtext"),
            "count": params.get("count"),
            "percent": params.get("percent"),
            "device": params.get("device"),
        }
        payload = self._post_form(http, "/1/glances.json", form)
        return {"request": payload.get("request")}

    def _validate_user(self, params: dict, credentials: dict) -> dict:
        http = self._http_factory()
        form = {
            "token": self._app_token(credentials),
            "user": self._user_key(params, credentials),
            "device": params.get("device"),
        }
        payload = self._post_form(http, "/1/users/validate.json", form, check=False)
        # An unknown user is surfaced as valid=False so callers can act on it;
        # a rejected app token is still an auth failure.
        if payload.get("status") != 1:
            msg = self._error_text(payload)
            if self._is_token_error(msg):
                raise ExecutionError(INVALID_TOKEN, f"pushover: {msg}")
        return {
            "valid": payload.get("status") == 1,
            "request": payload.get("request"),
            "devices": payload.get("devices", []),
            "licenses": payload.get("licenses", []),
            "group": payload.get("group", 0),
            "errors": payload.get("errors", []),
        }

    def _list_sounds(self, params: dict, credentials: dict) -> dict:
        payload = self._get_token_json("/1/sounds.json", credentials)
        sounds = payload.get("sounds", {})
        return {"sounds": [{"id": k, "label": v} for k, v in sounds.items()]}

    def _get_app_limits(self, params: dict, credentials: dict) -> dict:
        payload = self._get_token_json("/1/apps/limits.json", credentials)
        return {
            "limit": payload.get("limit"),
            "remaining": payload.get("remaining"),
            "reset": payload.get("reset"),
            "request": payload.get("request"),
        }

    def _get_receipt(self, params: dict, credentials: dict) -> dict:
        receipt = self._key_segment(params, "receipt")
        payload = self._get_token_json(f"/1/receipts/{receipt}.json", credentials)
        return {
            "receipt": receipt,
            "acknowledged": bool(payload.get("acknowledged")),
            "acknowledged_at": payload.get("acknowledged_at"),
            "acknowledged_by": payload.get("acknowledged_by"),
            "acknowledged_by_device": payload.get("acknowledged_by_device"),
            "last_delivered_at": payload.get("last_delivered_at"),
            "expired": bool(payload.get("expired")),
            "expires_at": payload.get("expires_at"),
            "called_back": bool(payload.get("called_back")),
            "called_back_at": payload.get("called_back_at"),
        }

    def _cancel_emergency(self, params: dict, credentials: dict) -> dict:
        receipt = self._key_segment(params, "receipt")
        http = self._http_factory()
        form = {"token": self._app_token(credentials)}
        payload = self._post_form(http, f"/1/receipts/{receipt}/cancel.json", form)
        return {
            "receipt": receipt,
            "cancelled": True,
            "request": payload.get("request"),
        }

    def _cancel_emergency_by_tag(self, params: dict, credentials: dict) -> dict:
        tag = params.get("tag")
        if not tag or not isinstance(tag, str):
            raise ExecutionError(BAD_REQUEST, "tag is required")
        self._require_confirm(params)
        http = self._http_factory()
        form = {"token": self._app_token(credentials)}
        path = f"/1/receipts/cancel_by_tag/{quote(tag, safe='')}.json"
        payload = self._post_form(http, path, form)
        return {
            "tag": tag,
            "cancelled_count": payload.get("canceled"),
            "request": payload.get("request"),
        }

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        payload = self._get_token_json("/1/groups.json", credentials)
        return {
            "groups": [
                {"group": g.get("group"), "name": g.get("name")}
                for g in payload.get("groups") or []
            ]
        }

    def _get_group(self, params: dict, credentials: dict) -> dict:
        group = self._key_segment(params, "group")
        payload = self._get_token_json(f"/1/groups/{group}.json", credentials)
        return {
            "group": group,
            "name": payload.get("name"),
            "users": payload.get("users") or [],
        }

    def _create_group(self, params: dict, credentials: dict) -> dict:
        name = params.get("name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")
        self._require_confirm(params)
        http = self._http_factory()
        form = {"token": self._app_token(credentials), "name": name}
        payload = self._post_form(http, "/1/groups.json", form)
        return {
            "group": payload.get("group"),
            "name": name,
            "request": payload.get("request"),
        }

    def _rename_group(self, params: dict, credentials: dict) -> dict:
        group = self._key_segment(params, "group")
        name = params.get("name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")
        self._require_confirm(params)
        http = self._http_factory()
        form = {"token": self._app_token(credentials), "name": name}
        payload = self._post_form(http, f"/1/groups/{group}/rename.json", form)
        return {"group": group, "name": name, "request": payload.get("request")}

    def _group_member_action(
        self, action: str, params: dict, credentials: dict, extra: dict = None
    ) -> dict:
        group = self._key_segment(params, "group")
        user = self._key_segment(params, "user")
        self._require_confirm(params)
        http = self._http_factory()
        form = {
            "token": self._app_token(credentials),
            "user": user,
            "device": params.get("device"),
            **(extra or {}),
        }
        payload = self._post_form(http, f"/1/groups/{group}/{action}.json", form)
        return {
            "group": group,
            "user": user,
            "device": params.get("device"),
            "request": payload.get("request"),
        }

    def _add_group_user(self, params: dict, credentials: dict) -> dict:
        return self._group_member_action(
            "add_user", params, credentials, {"memo": params.get("memo")}
        )

    def _remove_group_user(self, params: dict, credentials: dict) -> dict:
        return self._group_member_action("remove_user", params, credentials)

    def _disable_group_user(self, params: dict, credentials: dict) -> dict:
        return self._group_member_action("disable_user", params, credentials)

    def _enable_group_user(self, params: dict, credentials: dict) -> dict:
        return self._group_member_action("enable_user", params, credentials)

    def _get_license_credits(self, params: dict, credentials: dict) -> dict:
        payload = self._get_token_json("/1/licenses.json", credentials)
        return {"credits": payload.get("credits"), "request": payload.get("request")}

    def _assign_license(self, params: dict, credentials: dict) -> dict:
        user = params.get("user")
        email = params.get("email")
        if bool(user) == bool(email):
            raise ExecutionError(
                BAD_REQUEST, "exactly one of user or email is required"
            )
        os_name = params.get("os")
        if os_name and os_name not in LICENSE_OS:
            raise ExecutionError(
                BAD_REQUEST, f"os must be one of {', '.join(LICENSE_OS)}"
            )
        self._require_confirm(params)
        http = self._http_factory()
        # Pushover has no idempotency key, so a retried assign can spend a
        # second credit. Neither this client nor the platform may retry it.
        http.max_retries = 0
        form = {
            "token": self._app_token(credentials),
            "user": user,
            "email": email,
            "os": os_name,
        }
        try:
            payload = self._post_form(http, "/1/licenses/assign.json", form)
        except ExecutionError as e:
            if not e.retryable:
                raise
            raise ExecutionError(
                e.code,
                f"{e.message}; the credit may already be spent, check "
                "pushover.get_license_credits before trying again",
                retryable=False,
            ) from None
        return {"credits": payload.get("credits"), "request": payload.get("request")}

    def _migrate_subscription(self, params: dict, credentials: dict) -> dict:
        subscription = params.get("subscription")
        if not subscription:
            raise ExecutionError(BAD_REQUEST, "subscription is required")
        self._require_confirm(params)
        http = self._http_factory()
        form = {
            "token": self._app_token(credentials),
            "subscription": subscription,
            "user": self._user_key(params, credentials),
            "device_name": params.get("device_name"),
            "sound": params.get("sound"),
        }
        payload = self._post_form(http, "/1/subscriptions/migrate.json", form)
        return {
            "subscribed_user_key": payload.get("subscribed_user_key"),
            "request": payload.get("request"),
        }
