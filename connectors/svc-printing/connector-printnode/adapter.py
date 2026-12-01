"""PrintNode connector adapter — cloud printing for physical printers.

PrintNode REST API. Auth: HTTP Basic with API key as username, empty password.
Optional ``X-Child-Account-By-Id`` / ``-Email`` / ``-CreatorRef`` header lets a
parent account act on behalf of a child account (multi-tenant partners).

Docs: https://www.printnode.com/en/docs/api
"""

import re
import uuid
from typing import Any, Optional
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://api.printnode.com"

_CONTENT_TYPES = {"pdf_uri", "pdf_base64", "raw_uri", "raw_base64"}
_CONTENT_AUTH_TYPES = {"BasicAuth", "DigestAuth"}
_WEBHOOK_MESSAGES = {"*", "computer state", "print job state"}
_CLIENT_OSES = {"osx", "windows"}
_TAG_NAME = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


class PrintNodeAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "printnode.get_account", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "printnode.list_computers": self._list_computers,
            "printnode.get_computer": self._get_computer,
            "printnode.delete_computer": self._delete_computer,
            "printnode.list_printers": self._list_printers,
            "printnode.get_printer": self._get_printer,
            "printnode.list_print_jobs": self._list_print_jobs,
            "printnode.get_print_job": self._get_print_job,
            "printnode.create_print_job": self._create_print_job,
            "printnode.cancel_print_job": self._cancel_print_job,
            "printnode.cancel_printer_jobs": self._cancel_printer_jobs,
            "printnode.list_print_job_states": self._list_print_job_states,
            "printnode.list_scales": self._list_scales,
            "printnode.get_scale": self._get_scale,
            "printnode.list_webhooks": self._list_webhooks,
            "printnode.create_webhook": self._create_webhook,
            "printnode.update_webhook": self._update_webhook,
            "printnode.delete_webhook": self._delete_webhook,
            "printnode.get_latest_client_download": self._get_latest_client_download,
            "printnode.list_client_downloads": self._list_client_downloads,
            "printnode.set_client_download_enabled": self._set_client_download_enabled,
            "printnode.get_account": self._get_account,
            "printnode.list_child_accounts": self._list_child_accounts,
            "printnode.list_controllable_accounts": self._list_controllable_accounts,
            "printnode.create_child_account": self._create_child_account,
            "printnode.update_child_account": self._update_child_account,
            "printnode.delete_child_account": self._delete_child_account,
            "printnode.get_child_account_state": self._get_child_account_state,
            "printnode.set_child_account_state": self._set_child_account_state,
            "printnode.get_account_tag": self._get_account_tag,
            "printnode.set_account_tag": self._set_account_tag,
            "printnode.delete_account_tag": self._delete_account_tag,
            "printnode.delete_api_key": self._delete_api_key,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(
        self, credentials: dict, params: Optional[dict] = None
    ) -> tuple[HTTPClient, tuple[str, str], dict]:
        api_key = credentials.get("api_key")
        if not api_key:
            raise ExecutionError(BAD_REQUEST, "missing api_key in credentials")
        headers = {"Accept": "application/json"}
        child_id = (params or {}).get("child_account_id") or credentials.get(
            "child_account_id"
        )
        child_email = (params or {}).get("child_account_email") or credentials.get(
            "child_account_email"
        )
        if child_id:
            headers["X-Child-Account-By-Id"] = str(child_id)
        elif child_email:
            headers["X-Child-Account-By-Email"] = str(child_email)
        elif credentials.get("child_account_creator_ref"):
            headers["X-Child-Account-By-CreatorRef"] = str(
                credentials["child_account_creator_ref"]
            )
        return self._http_factory(), (api_key, ""), headers

    # -- Computers ------------------------------------------------------------

    def _list_computers(self, params: dict, credentials: dict) -> dict:
        http, auth, headers = self._http(credentials, params)
        payload = http.get_json(
            "/computers", params=_page_query(params) or None, headers=headers, auth=auth
        )
        return {"computers": payload if isinstance(payload, list) else []}

    def _get_computer(self, params: dict, credentials: dict) -> dict:
        computer_id = _id_segment(params, "computer_id")
        http, auth, headers = self._http(credentials)
        payload = http.get_json(f"/computers/{computer_id}", headers=headers, auth=auth)
        if isinstance(payload, list):
            payload = payload[0] if payload else {}
        return {"computer": payload or {}}

    def _delete_computer(self, params: dict, credentials: dict) -> dict:
        computer_id = _id_segment(params, "computer_id")
        http, auth, headers = self._http(credentials)
        resp = http.delete(f"/computers/{computer_id}", headers=headers, auth=auth)
        return {"deleted": _json_or(resp, [])}

    # -- Printers -------------------------------------------------------------

    def _list_printers(self, params: dict, credentials: dict) -> dict:
        http, auth, headers = self._http(credentials, params)
        computer_id = params.get("computer_id")
        path = (
            f"/computers/{_id_segment(params, 'computer_id')}/printers"
            if computer_id
            else "/printers"
        )
        payload = http.get_json(
            path, params=_page_query(params) or None, headers=headers, auth=auth
        )
        return {"printers": payload if isinstance(payload, list) else []}

    def _get_printer(self, params: dict, credentials: dict) -> dict:
        printer_id = _id_segment(params, "printer_id")
        http, auth, headers = self._http(credentials, params)
        payload = http.get_json(f"/printers/{printer_id}", headers=headers, auth=auth)
        if isinstance(payload, list):
            payload = payload[0] if payload else {}
        return {"printer": payload or {}}

    # -- Print jobs -----------------------------------------------------------

    def _list_print_jobs(self, params: dict, credentials: dict) -> dict:
        http, auth, headers = self._http(credentials, params)
        query: dict[str, str] = {}
        query.update(_page_query(params))
        path = (
            f"/printers/{_id_segment(params, 'printer_id')}/printjobs"
            if params.get("printer_id")
            else "/printjobs"
        )
        payload = http.get_json(path, params=query or None, headers=headers, auth=auth)
        return {"print_jobs": payload if isinstance(payload, list) else []}

    def _list_print_job_states(self, params: dict, credentials: dict) -> dict:
        http, auth, headers = self._http(credentials)
        path = (
            f"/printjobs/{_id_segment(params, 'job_id')}/states"
            if params.get("job_id")
            else "/printjobs/states"
        )
        payload = http.get_json(
            path, params=_page_query(params) or None, headers=headers, auth=auth
        )
        return {"states": payload if isinstance(payload, list) else []}

    def _get_print_job(self, params: dict, credentials: dict) -> dict:
        job_id = _id_segment(params, "job_id")
        http, auth, headers = self._http(credentials, params)
        payload = http.get_json(f"/printjobs/{job_id}", headers=headers, auth=auth)
        if isinstance(payload, list):
            payload = payload[0] if payload else {}
        return {"print_job": payload or {}}

    def _create_print_job(self, params: dict, credentials: dict) -> dict:
        printer_id = _required(params, "printer_id")
        title = _required(params, "title")
        content_type = _required(params, "content_type")
        if content_type not in _CONTENT_TYPES:
            raise ExecutionError(
                BAD_REQUEST,
                f"content_type must be one of {sorted(_CONTENT_TYPES)}",
            )
        content = _required(params, "content")
        source = params.get("source", "constellation")

        body: dict[str, Any] = {
            "printerId": int(printer_id) if str(printer_id).isdigit() else printer_id,
            "title": title,
            "contentType": content_type,
            "content": content,
            "source": source,
        }
        if params.get("options") is not None:
            body["options"] = params["options"]
        if params.get("expire_after") is not None:
            body["expireAfter"] = int(params["expire_after"])
        if params.get("qty") is not None:
            body["qty"] = int(params["qty"])
        if params.get("content_authentication") is not None:
            body["authentication"] = _content_authentication(
                params["content_authentication"]
            )
        idempotency_key = str(params.get("idempotency_key") or uuid.uuid4())

        http, auth, headers = self._http(credentials, params)
        headers["X-Idempotency-Key"] = idempotency_key
        resp = http.post(
            "/printjobs",
            json=body,
            headers=headers,
            auth=auth,
            extra_ok_statuses=[409],
        )
        already_submitted = resp.status_code == 409
        return {
            "job_id": None if already_submitted else _json_or(resp, None),
            "already_submitted": already_submitted,
            "idempotency_key": idempotency_key,
            # authentication: credentials PrintNode uses to fetch content.
            "request": scrub.drop(body, ["authentication"]),
        }

    def _cancel_print_job(self, params: dict, credentials: dict) -> dict:
        job_id = _id_segment(params, "job_id")
        http, auth, headers = self._http(credentials, params)
        resp = http.request(
            "DELETE", f"/printjobs/{job_id}", headers=headers, auth=auth
        )
        deleted: Any
        try:
            deleted = resp.json() if resp.content else []
        except ValueError:
            deleted = []
        return {"deleted": deleted}

    def _cancel_printer_jobs(self, params: dict, credentials: dict) -> dict:
        printer_id = _id_segment(params, "printer_id")
        http, auth, headers = self._http(credentials)
        resp = http.delete(
            f"/printers/{printer_id}/printjobs", headers=headers, auth=auth
        )
        return {"deleted": _json_or(resp, [])}

    # -- Scales ---------------------------------------------------------------

    def _list_scales(self, params: dict, credentials: dict) -> dict:
        http, auth, headers = self._http(credentials, params)
        computer_id = params.get("computer_id")
        if computer_id:
            path = f"/computer/{_id_segment(params, 'computer_id')}/scales"
            if params.get("device_name"):
                path += f"/{_name_segment(params, 'device_name')}"
        elif params.get("device_name"):
            raise ExecutionError(BAD_REQUEST, "device_name requires computer_id")
        else:
            path = "/scales"
        payload = http.get_json(path, headers=headers, auth=auth)
        return {"scales": payload if isinstance(payload, list) else []}

    def _get_scale(self, params: dict, credentials: dict) -> dict:
        computer_id = _id_segment(params, "computer_id")
        device_name = _name_segment(params, "device_name")
        device_number = params.get("device_number")
        device_number = str(0 if device_number is None else device_number).strip()
        if not device_number.isdigit():
            raise ExecutionError(BAD_REQUEST, "device_number must be an integer >= 0")
        http, auth, headers = self._http(credentials)
        payload = http.get_json(
            f"/computer/{computer_id}/scale/{device_name}/{device_number}",
            headers=headers,
            auth=auth,
        )
        return {"scale": payload or {}}

    # -- Webhooks -------------------------------------------------------------

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        http, auth, headers = self._http(credentials)
        payload = http.get_json("/webhooks", headers=headers, auth=auth)
        return {"webhooks": _scrub_webhooks(payload)}

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        body = {
            "url": _webhook_url(_required(params, "url")),
            "secret": str(_required(params, "secret")),
            "messages": _webhook_messages(_required(params, "messages")),
        }
        http, auth, headers = self._http(credentials)
        payload = http.post_json("/webhook", json=body, headers=headers, auth=auth)
        return {"webhooks": _scrub_webhooks(payload)}

    def _update_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _id_segment(params, "webhook_id")
        body: dict[str, Any] = {}
        if params.get("url"):
            body["url"] = _webhook_url(params["url"])
        if params.get("secret"):
            body["secret"] = str(params["secret"])
        if params.get("messages"):
            body["messages"] = _webhook_messages(params["messages"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "provide at least one of url, secret, messages"
            )
        http, auth, headers = self._http(credentials)
        resp = http.patch(
            f"/webhook/{webhook_id}", json=body, headers=headers, auth=auth
        )
        return {"webhooks": _scrub_webhooks(_json_or(resp, []))}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _id_segment(params, "webhook_id")
        http, auth, headers = self._http(credentials)
        resp = http.delete(f"/webhook/{webhook_id}", headers=headers, auth=auth)
        return {"webhooks": _scrub_webhooks(_json_or(resp, []))}

    # -- Client downloads -----------------------------------------------------

    def _get_latest_client_download(self, params: dict, credentials: dict) -> dict:
        os_name = _required(params, "os")
        if os_name not in _CLIENT_OSES:
            raise ExecutionError(
                BAD_REQUEST, f"os must be one of {sorted(_CLIENT_OSES)}"
            )
        http, auth, headers = self._http(credentials)
        payload = http.get_json(
            f"/download/client/{os_name}", headers=headers, auth=auth
        )
        return {"download": payload or {}}

    def _list_client_downloads(self, params: dict, credentials: dict) -> dict:
        path = "/download/clients"
        if params.get("download_id"):
            path += f"/{_id_segment(params, 'download_id')}"
        http, auth, headers = self._http(credentials)
        payload = http.get_json(path, headers=headers, auth=auth)
        return {"downloads": payload if isinstance(payload, list) else []}

    def _set_client_download_enabled(self, params: dict, credentials: dict) -> dict:
        download_id = _id_segment(params, "download_id")
        enabled = _required(params, "enabled")
        if not isinstance(enabled, bool):
            raise ExecutionError(BAD_REQUEST, "enabled must be true or false")
        http, auth, headers = self._http(credentials)
        resp = http.patch(
            f"/download/clients/{download_id}",
            json={"enabled": enabled},
            headers=headers,
            auth=auth,
        )
        return {"updated": _json_or(resp, []), "enabled": enabled}

    # -- Account --------------------------------------------------------------

    def _get_account(self, params: dict, credentials: dict) -> dict:
        http, auth, headers = self._http(credentials, params)
        payload = http.get_json("/whoami", headers=headers, auth=auth)
        return {"account": _scrub_account(payload)}

    def _list_child_accounts(self, params: dict, credentials: dict) -> dict:
        http, auth, headers = self._http(credentials, params)
        payload = http.get_json("/accounts", headers=headers, auth=auth)
        accounts = payload if isinstance(payload, list) else []
        return {"child_accounts": [_scrub_account(a) for a in accounts]}

    def _list_controllable_accounts(self, params: dict, credentials: dict) -> dict:
        http, auth, headers = self._http(credentials)
        payload = http.get_json("/account/controllable", headers=headers, auth=auth)
        if isinstance(payload, dict):
            payload = [payload]
        accounts = payload if isinstance(payload, list) else []
        return {"accounts": [_scrub_account(a) for a in accounts]}

    def _create_child_account(self, params: dict, credentials: dict) -> dict:
        password = str(_required(params, "password"))
        if len(password.encode()) < 8:
            raise ExecutionError(BAD_REQUEST, "password must be at least 8 bytes")
        account: dict[str, Any] = {
            "firstname": params.get("firstname") or "-",
            "lastname": params.get("lastname") or "-",
            "email": str(_required(params, "email")),
            "password": password,
        }
        if params.get("creator_ref"):
            account["creatorRef"] = str(params["creator_ref"])
        body: dict[str, Any] = {"Account": account}
        if params.get("tags"):
            body["Tags"] = _tags(params["tags"])
        http, auth, headers = self._http(credentials)
        payload = http.post_json("/account", json=body, headers=headers, auth=auth)
        return {"account": _scrub_account(payload)}

    def _update_child_account(self, params: dict, credentials: dict) -> dict:
        _require_child_account(credentials)
        fields = {
            "firstname": "firstname",
            "lastname": "lastname",
            "email": "email",
            "password": "password",
            "creator_ref": "creatorRef",
        }
        body = {
            api: str(params[name]) for name, api in fields.items() if params.get(name)
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST, f"provide at least one of {sorted(fields)}"
            )
        if "password" in body and len(body["password"].encode()) < 8:
            raise ExecutionError(BAD_REQUEST, "password must be at least 8 bytes")
        http, auth, headers = self._http(credentials)
        resp = http.patch("/account", json=body, headers=headers, auth=auth)
        return {"account": _scrub_account(_json_or(resp, {}))}

    def _delete_child_account(self, params: dict, credentials: dict) -> dict:
        _require_child_account(credentials)
        http, auth, headers = self._http(credentials)
        http.delete("/account", headers=headers, auth=auth)
        return {"deleted": True}

    def _get_child_account_state(self, params: dict, credentials: dict) -> dict:
        _require_child_account(credentials)
        http, auth, headers = self._http(credentials)
        payload = http.get_json("/account/state", headers=headers, auth=auth)
        return {"state": payload}

    def _set_child_account_state(self, params: dict, credentials: dict) -> dict:
        _require_child_account(credentials)
        state = _required(params, "state")
        if state not in ("active", "suspended"):
            raise ExecutionError(BAD_REQUEST, "state must be 'active' or 'suspended'")
        http, auth, headers = self._http(credentials)
        http.put("/account/state", json=state, headers=headers, auth=auth)
        return {"state": state}

    def _get_account_tag(self, params: dict, credentials: dict) -> dict:
        name = _tag_name(params)
        http, auth, headers = self._http(credentials)
        payload = http.get_json(f"/account/tag/{name}", headers=headers, auth=auth)
        return {"name": name, "value": payload}

    def _set_account_tag(self, params: dict, credentials: dict) -> dict:
        name = _tag_name(params)
        value = str(_required(params, "value"))
        if len(value.encode()) > 1024:
            raise ExecutionError(BAD_REQUEST, "value must be at most 1024 bytes")
        http, auth, headers = self._http(credentials)
        payload = http.post_json(
            f"/account/tag/{name}", json=value, headers=headers, auth=auth
        )
        return {"name": name, "value": value, "result": payload}

    def _delete_account_tag(self, params: dict, credentials: dict) -> dict:
        name = _tag_name(params)
        http, auth, headers = self._http(credentials)
        resp = http.delete(f"/account/tag/{name}", headers=headers, auth=auth)
        return {"name": name, "deleted": bool(_json_or(resp, True))}

    def _delete_api_key(self, params: dict, credentials: dict) -> dict:
        _require_child_account(credentials)
        description = _name_segment(params, "description")
        http, auth, headers = self._http(credentials)
        resp = http.delete(f"/account/apikey/{description}", headers=headers, auth=auth)
        return {"deleted": bool(_json_or(resp, True))}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _content_authentication(value: Any) -> dict:
    if not isinstance(value, dict):
        raise ExecutionError(BAD_REQUEST, "content_authentication must be an object")
    auth_type = value.get("type")
    if auth_type not in _CONTENT_AUTH_TYPES:
        raise ExecutionError(
            BAD_REQUEST,
            f"content_authentication.type must be one of {sorted(_CONTENT_AUTH_TYPES)}",
        )
    return {
        "type": auth_type,
        "credentials": {
            "user": str(value.get("user") or ""),
            "pass": str(value.get("password") or ""),
        },
    }


def _webhook_url(value: Any) -> str:
    url = str(value).strip()
    if not url.lower().startswith(("https://", "http://")):
        raise ExecutionError(BAD_REQUEST, "url must start with http:// or https://")
    return url


def _webhook_messages(value: Any) -> list[str]:
    messages = [value] if isinstance(value, str) else list(value or [])
    unknown = [m for m in messages if m not in _WEBHOOK_MESSAGES]
    if unknown or not messages:
        raise ExecutionError(
            BAD_REQUEST, f"messages must be from {sorted(_WEBHOOK_MESSAGES)}"
        )
    if "*" in messages and len(messages) > 1:
        raise ExecutionError(BAD_REQUEST, "'*' cannot be combined with other messages")
    return messages


def _scrub_webhooks(payload: Any) -> list:
    # secret: shared signing secret PrintNode sends to the webhook target.
    return [scrub.drop(w, ["secret"]) for w in payload or [] if isinstance(w, dict)]


def _scrub_account(payload: Any) -> dict:
    # ApiKeys: live API key values for the account, keyed by description.
    return scrub.drop(payload or {}, ["ApiKeys"])


def _require_child_account(credentials: dict) -> None:
    if not any(
        credentials.get(k)
        for k in (
            "child_account_id",
            "child_account_email",
            "child_account_creator_ref",
        )
    ):
        raise ExecutionError(
            BAD_REQUEST,
            "this capability needs a child_account_id, child_account_email or "
            "child_account_creator_ref credential",
        )


def _tag_name(params: dict) -> str:
    name = str(_required(params, "name"))
    if not _TAG_NAME.match(name) or name in (".", ".."):
        raise ExecutionError(
            BAD_REQUEST,
            "tag name must be 1-64 letters, digits, '.', '-' or '_', "
            "and not '.' or '..'",
        )
    return name


def _tags(value: Any) -> dict[str, str]:
    if not isinstance(value, dict):
        raise ExecutionError(BAD_REQUEST, "tags must be an object of name to value")
    tags = {}
    for name, tag_value in value.items():
        _tag_name({"name": name})
        if len(str(tag_value).encode()) > 1024:
            raise ExecutionError(BAD_REQUEST, f"tag {name!r} exceeds 1024 bytes")
        tags[name] = str(tag_value)
    return tags


def _id_segment(params: dict, name: str) -> str:
    value = str(_required(params, name)).strip()
    if not value.isdigit():
        raise ExecutionError(BAD_REQUEST, f"{name} must be a positive integer id")
    return value


def _name_segment(params: dict, name: str) -> str:
    value = str(_required(params, name))
    if value in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"{name} cannot be '.' or '..'")
    return quote(value, safe="")


def _page_query(params: dict) -> dict[str, str]:
    query: dict[str, str] = {}
    if params.get("limit") is not None:
        query["limit"] = str(_clamp(params["limit"], 1, 500))
    if params.get("dir"):
        direction = str(params["dir"]).lower()
        if direction not in ("asc", "desc"):
            raise ExecutionError(BAD_REQUEST, "dir must be 'asc' or 'desc'")
        query["dir"] = direction
    if params.get("after") is not None:
        query["after"] = str(params["after"])
    return query


def _json_or(resp, default: Any) -> Any:
    if not resp.content:
        return default
    try:
        return resp.json()
    except ValueError:
        return default


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))
