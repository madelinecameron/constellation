"""UniFi connector adapter.

Every call goes to the Site Manager API at https://api.ui.com with an
``X-API-KEY`` header. Network and Protect calls are proxied by its cloud
connector to one console, at
``/v1/connector/consoles/{console_id}/proxy/{network|protect}/integration``,
so the sat needs only ``api.ui.com`` as an egress host and no route to the
console's LAN. The console must run UniFi OS 5.0.3 or later and be online.

The routes live in ``operations.py``.
"""

import base64
import re

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    path_segment,
    probe_verify,
)

from operations import OPS

API_BASE = "https://api.ui.com"

_APP_PREFIX = {
    "net": "/proxy/network/integration",
    "pro": "/proxy/protect/integration",
}

_PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")


class UnifiAdapter:
    def __init__(self, session=None):
        self._http_factory = lambda session=session: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "unifi.list_hosts", credentials, params={"pageSize": "1"}
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        op = OPS.get(capability)
        if op is None:
            raise ExecutionError(BAD_REQUEST, f"unknown capability {capability}")
        key = credentials.get("api_key") or credentials.get("access_token")
        if not key:
            raise ExecutionError(BAD_REQUEST, "missing api_key in credentials")

        params = dict(params)
        prefix = ""
        if op.app in _APP_PREFIX:
            console = path_segment(_take(params, "console_id"))
            prefix = f"/v1/connector/consoles/{console}{_APP_PREFIX[op.app]}"
        path = _PLACEHOLDER.sub(
            lambda m: path_segment(_take(params, m.group(1))), op.path
        )

        query = {}
        for spec in op.query:
            local, _, wire = spec.partition(":")
            if local in params:
                query[wire or local] = _query_value(params.pop(local))

        body = None
        if op.body:
            body = {**(op.fixed or {}), **params}
        elif params:
            raise ExecutionError(
                BAD_REQUEST, f"unexpected parameters: {', '.join(sorted(params))}"
            )

        headers = {"X-API-KEY": key}
        headers["Accept"] = "image/jpeg" if op.binary else "application/json"
        kwargs = {"headers": headers}
        if query:
            kwargs["params"] = query
        if body is not None:
            kwargs["json"] = body
        resp = self._http_factory().request(op.method, prefix + path, **kwargs)

        if op.binary:
            return {
                "content_type": resp.headers.get("Content-Type", "image/jpeg"),
                "data_base64": base64.b64encode(resp.content).decode("ascii"),
            }
        if not resp.content:
            return {"ok": True}
        data = resp.json()
        return data if isinstance(data, dict) else {"data": data}


def _take(params: dict, name: str):
    value = params.pop(name, None)
    if value is None or value == "":
        raise ExecutionError(BAD_REQUEST, f"missing required parameter {name}")
    return value


def _query_value(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return [_query_value(v) for v in value]
    return value
