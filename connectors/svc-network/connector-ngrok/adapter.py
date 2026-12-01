"""ngrok connector adapter — pure business logic, no gRPC/proto.

ngrok REST API at https://api.ngrok.com/. Auth is a bearer API key
(``Authorization: Bearer <api_key>``) plus a MANDATORY ``Ngrok-Version: 2``
header on every request — omitting it returns 426 with an empty body.

Docs: https://ngrok.com/docs/api
"""

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://api.ngrok.com"
NGROK_VERSION = "2"
DEFAULT_LIMIT = 50
MAX_LIMIT = 100

_REGIONS = {"us", "us-cal-1", "eu", "ap", "au", "sa", "jp", "in"}
_EDGE_TYPES = {"https", "tcp", "tls"}
_PATH_PARAM = re.compile(r"\{(\w+)\}")


class NgrokAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "ngrok.list_tunnels", credentials, params={"limit": 1}
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            # tunnels (live agent connections)
            "ngrok.list_tunnels": self._list_tunnels,
            "ngrok.get_tunnel": self._get_tunnel,
            "ngrok.stop_tunnel": self._stop_tunnel,
            # endpoints (modern abstraction)
            "ngrok.list_endpoints": self._list_endpoints,
            "ngrok.get_endpoint": self._get_endpoint,
            # reserved domains
            "ngrok.list_reserved_domains": self._list_reserved_domains,
            "ngrok.create_reserved_domain": self._create_reserved_domain,
            "ngrok.delete_reserved_domain": self._delete_reserved_domain,
            # reserved TCP addresses
            "ngrok.list_reserved_addrs": self._list_reserved_addrs,
            "ngrok.create_reserved_addr": self._create_reserved_addr,
            "ngrok.delete_reserved_addr": self._delete_reserved_addr,
            # API keys
            "ngrok.list_api_keys": self._list_api_keys,
            "ngrok.create_api_key": self._create_api_key,
            "ngrok.delete_api_key": self._delete_api_key,
            # authtokens (tunnel credentials)
            "ngrok.list_authtokens": self._list_authtokens,
            "ngrok.create_authtoken": self._create_authtoken,
            "ngrok.delete_authtoken": self._delete_authtoken,
            # agents (tunnel sessions)
            "ngrok.list_agents": self._list_agents,
            "ngrok.restart_agent": self._restart_agent,
            "ngrok.stop_agent": self._stop_agent,
            # edges
            "ngrok.list_edges": self._list_edges,
            "ngrok.get_edge": self._get_edge,
            # IP policies
            "ngrok.list_ip_policies": self._list_ip_policies,
            "ngrok.list_ip_policy_rules": self._list_ip_policy_rules,
            "ngrok.add_ip_policy_rule": self._add_ip_policy_rule,
            "ngrok.delete_ip_policy_rule": self._delete_ip_policy_rule,
        }
        handler = handlers.get(capability)
        if handler:
            return handler(params, credentials)
        route = _ROUTES.get(capability)
        if route:
            return self._call_route(route, params, credentials)
        raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")

    # ---- Auth / HTTP -------------------------------------------------------

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        token = credentials.get("api_key")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing api_key in credentials")
        headers = {
            "Authorization": f"Bearer {token}",
            "Ngrok-Version": NGROK_VERSION,
            "Accept": "application/json",
        }
        return self._http_factory(), headers

    def _page_params(self, params: dict) -> dict:
        out: dict[str, Any] = {}
        limit = _clamp_limit(params.get("limit"))
        out["limit"] = limit
        before_id = params.get("before_id")
        if before_id:
            out["before_id"] = str(before_id)
        if params.get("filter"):
            out["filter"] = str(params["filter"])
        return out

    def _call_route(self, route: "_Route", params: dict, credentials: dict) -> dict:
        path = _fill_path(route.path, params)
        http, headers = self._http(credentials)
        if route.list_key:
            query = self._page_params(params) if route.paged else {}
            for name in route.query:
                if params.get(name):
                    query[name] = str(params[name])
            payload = http.get_json(path, params=query, headers=headers) or {}
            items = payload.get(route.list_key) or []
            if route.shape:
                items = [route.shape(i) for i in items]
            out: dict[str, Any] = {route.list_key: items}
            if route.paged:
                out["next_page_uri"] = payload.get("next_page_uri")
            return out
        if route.method == "GET":
            result = http.get_json(path, headers=headers) or {}
        elif route.method == "DELETE":
            http.delete(path, headers=headers)
            return {"ok": True}
        else:
            for name in route.required:
                _required(params, name)
            for name, allowed in route.choices:
                if params.get(name) is not None and params[name] not in allowed:
                    raise ExecutionError(
                        BAD_REQUEST, f"{name} must be one of {sorted(allowed)}"
                    )
            body = {**route.defaults, **_body_fields(params, route.body)}
            resp = http.request(route.method, path, json=body, headers=headers)
            if not resp.content:
                return {"ok": True}
            result = resp.json() or {}
        return route.shape(result) if route.shape else result

    # ---- Tunnels -----------------------------------------------------------

    def _list_tunnels(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = (
            http.get_json("/tunnels", params=self._page_params(params), headers=headers)
            or {}
        )
        return {
            "tunnels": payload.get("tunnels") or [],
            "next_page_uri": payload.get("next_page_uri"),
        }

    def _get_tunnel(self, params: dict, credentials: dict) -> dict:
        tunnel_id = _required(params, "tunnel_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/tunnels/{_quote(tunnel_id)}", headers=headers) or {}

    def _stop_tunnel(self, params: dict, credentials: dict) -> dict:
        _required(params, "tunnel_id")
        raise ExecutionError(
            BAD_REQUEST,
            "ngrok tunnels are read-only and cannot be stopped one at a time; "
            "use ngrok.stop_agent for the agent session or "
            "ngrok.delete_endpoint for a cloud endpoint",
        )

    # ---- Endpoints ---------------------------------------------------------

    def _list_endpoints(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = (
            http.get_json(
                "/endpoints", params=self._page_params(params), headers=headers
            )
            or {}
        )
        return {
            "endpoints": payload.get("endpoints") or [],
            "next_page_uri": payload.get("next_page_uri"),
        }

    def _get_endpoint(self, params: dict, credentials: dict) -> dict:
        endpoint_id = _required(params, "endpoint_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/endpoints/{_quote(endpoint_id)}", headers=headers) or {}

    # ---- Reserved domains --------------------------------------------------

    def _list_reserved_domains(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = (
            http.get_json(
                "/reserved_domains", params=self._page_params(params), headers=headers
            )
            or {}
        )
        return {
            "reserved_domains": payload.get("reserved_domains") or [],
            "next_page_uri": payload.get("next_page_uri"),
        }

    def _create_reserved_domain(self, params: dict, credentials: dict) -> dict:
        domain = _required(params, "domain")
        http, headers = self._http(credentials)
        body: dict[str, Any] = {"domain": domain}
        if params.get("region"):
            _validate_region(params["region"])
            body["region"] = params["region"]
        if params.get("description") is not None:
            body["description"] = params["description"]
        if params.get("metadata") is not None:
            body["metadata"] = params["metadata"]
        body.update(_body_fields(params, _RESERVED_DOMAIN_EXTRA_FIELDS))
        return http.post_json("/reserved_domains", json=body, headers=headers) or {}

    def _delete_reserved_domain(self, params: dict, credentials: dict) -> dict:
        domain_id = _required(params, "domain_id")
        http, headers = self._http(credentials)
        http.delete(f"/reserved_domains/{_quote(domain_id)}", headers=headers)
        return {"ok": True}

    # ---- Reserved TCP addresses --------------------------------------------

    def _list_reserved_addrs(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = (
            http.get_json(
                "/reserved_addrs", params=self._page_params(params), headers=headers
            )
            or {}
        )
        return {
            "reserved_addrs": payload.get("reserved_addrs") or [],
            "next_page_uri": payload.get("next_page_uri"),
        }

    def _create_reserved_addr(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        body: dict[str, Any] = {}
        if params.get("region"):
            _validate_region(params["region"])
            body["region"] = params["region"]
        if params.get("description") is not None:
            body["description"] = params["description"]
        if params.get("metadata") is not None:
            body["metadata"] = params["metadata"]
        return http.post_json("/reserved_addrs", json=body, headers=headers) or {}

    def _delete_reserved_addr(self, params: dict, credentials: dict) -> dict:
        addr_id = _required(params, "addr_id")
        http, headers = self._http(credentials)
        http.delete(f"/reserved_addrs/{_quote(addr_id)}", headers=headers)
        return {"ok": True}

    # ---- API keys ----------------------------------------------------------

    def _list_api_keys(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = (
            http.get_json(
                "/api_keys", params=self._page_params(params), headers=headers
            )
            or {}
        )
        # List endpoint returns key metadata only. Be defensive: drop "token"
        # per-item in case a future API version ever leaks the secret here —
        # otherwise a narrow `list_api_keys` capability would become a
        # credential-extraction primitive. See connector-response-scrubbing.md.
        keys = [scrub.drop(k, ["token"]) for k in (payload.get("keys") or [])]
        return {"keys": keys, "next_page_uri": payload.get("next_page_uri")}

    def _create_api_key(self, params: dict, credentials: dict) -> dict:
        description = _required(params, "description")
        http, headers = self._http(credentials)
        body: dict[str, Any] = {"description": description}
        if params.get("metadata") is not None:
            body["metadata"] = params["metadata"]
        if params.get("owner_id"):
            body["owner_id"] = str(params["owner_id"])
        # `token` is the one-time secret. Spec requires surfacing it to the
        # caller; the backend audit log redacts it downstream. Do NOT scrub.
        return http.post_json("/api_keys", json=body, headers=headers) or {}

    def _delete_api_key(self, params: dict, credentials: dict) -> dict:
        key_id = _required(params, "key_id")
        http, headers = self._http(credentials)
        http.delete(f"/api_keys/{_quote(key_id)}", headers=headers)
        return {"ok": True}

    # ---- Authtokens (tunnel credentials) -----------------------------------

    def _list_authtokens(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = (
            http.get_json(
                "/credentials", params=self._page_params(params), headers=headers
            )
            or {}
        )
        # Defensive: drop "token" per-item if the list endpoint ever leaks the
        # tunnel credential secret. Metadata-only is the intent.
        creds = [scrub.drop(c, ["token"]) for c in (payload.get("credentials") or [])]
        return {"credentials": creds, "next_page_uri": payload.get("next_page_uri")}

    def _create_authtoken(self, params: dict, credentials: dict) -> dict:
        description = _required(params, "description")
        http, headers = self._http(credentials)
        body: dict[str, Any] = {"description": description}
        if params.get("metadata") is not None:
            body["metadata"] = params["metadata"]
        if params.get("acl") is not None:
            if not isinstance(params["acl"], list):
                raise ExecutionError(BAD_REQUEST, "acl must be an array of strings")
            body["acl"] = list(params["acl"])
        if params.get("owner_id"):
            body["owner_id"] = str(params["owner_id"])
        # `token` is the one-time secret — spec explicitly requires returning
        # it. Audit log redacts downstream. Do NOT scrub.
        return http.post_json("/credentials", json=body, headers=headers) or {}

    def _delete_authtoken(self, params: dict, credentials: dict) -> dict:
        cred_id = _required(params, "cred_id")
        http, headers = self._http(credentials)
        http.delete(f"/credentials/{_quote(cred_id)}", headers=headers)
        return {"ok": True}

    # ---- Agents (tunnel sessions) ------------------------------------------

    def _list_agents(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = (
            http.get_json(
                "/tunnel_sessions", params=self._page_params(params), headers=headers
            )
            or {}
        )
        return {
            "tunnel_sessions": payload.get("tunnel_sessions") or [],
            "next_page_uri": payload.get("next_page_uri"),
        }

    def _restart_agent(self, params: dict, credentials: dict) -> dict:
        session_id = _required(params, "session_id")
        http, headers = self._http(credentials)
        http.post(f"/tunnel_sessions/{_quote(session_id)}/restart", headers=headers)
        return {"ok": True}

    def _stop_agent(self, params: dict, credentials: dict) -> dict:
        session_id = _required(params, "session_id")
        http, headers = self._http(credentials)
        http.post(f"/tunnel_sessions/{_quote(session_id)}/stop", headers=headers)
        return {"ok": True}

    # ---- Edges -------------------------------------------------------------

    def _list_edges(self, params: dict, credentials: dict) -> dict:
        edge_type = (params.get("edge_type") or "https").lower()
        _validate_edge_type(edge_type)
        http, headers = self._http(credentials)
        payload = (
            http.get_json(
                f"/edges/{edge_type}", params=self._page_params(params), headers=headers
            )
            or {}
        )
        return {
            "edges": payload.get("edges")
            or payload.get("https_edges")
            or payload.get("tcp_edges")
            or payload.get("tls_edges")
            or [],
            "next_page_uri": payload.get("next_page_uri"),
        }

    def _get_edge(self, params: dict, credentials: dict) -> dict:
        edge_type = (_required(params, "edge_type")).lower()
        _validate_edge_type(edge_type)
        edge_id = _required(params, "edge_id")
        http, headers = self._http(credentials)
        return (
            http.get_json(f"/edges/{edge_type}/{_quote(edge_id)}", headers=headers)
            or {}
        )

    # ---- IP policies -------------------------------------------------------

    def _list_ip_policies(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = (
            http.get_json(
                "/ip_policies", params=self._page_params(params), headers=headers
            )
            or {}
        )
        return {
            "ip_policies": payload.get("ip_policies") or [],
            "next_page_uri": payload.get("next_page_uri"),
        }

    def _list_ip_policy_rules(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = self._page_params(params)
        # ip_policy_id is a client-side filter; ngrok's list endpoint is
        # account-wide. We pass through the param if the upstream ever adds
        # native filtering, and otherwise filter on the response.
        ip_policy_id = params.get("ip_policy_id")
        if ip_policy_id:
            query["ip_policy_id"] = str(ip_policy_id)
        payload = http.get_json("/ip_policy_rules", params=query, headers=headers) or {}
        rules = payload.get("ip_policy_rules") or []
        if ip_policy_id:
            rules = [
                r for r in rules if (r.get("ip_policy") or {}).get("id") == ip_policy_id
            ]
        return {
            "ip_policy_rules": rules,
            "next_page_uri": payload.get("next_page_uri"),
        }

    def _add_ip_policy_rule(self, params: dict, credentials: dict) -> dict:
        ip_policy_id = _required(params, "ip_policy_id")
        cidr = _required(params, "cidr")
        action = _required(params, "action")
        if action not in ("allow", "deny"):
            raise ExecutionError(BAD_REQUEST, "action must be 'allow' or 'deny'")
        http, headers = self._http(credentials)
        body: dict[str, Any] = {
            "ip_policy_id": ip_policy_id,
            "cidr": cidr,
            "action": action,
        }
        if params.get("description") is not None:
            body["description"] = params["description"]
        if params.get("metadata") is not None:
            body["metadata"] = params["metadata"]
        return http.post_json("/ip_policy_rules", json=body, headers=headers) or {}

    def _delete_ip_policy_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _required(params, "rule_id")
        http, headers = self._http(credentials)
        http.delete(f"/ip_policy_rules/{_quote(rule_id)}", headers=headers)
        return {"ok": True}


# ---- Module helpers --------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp_limit(raw: Any) -> int:
    if raw is None:
        return DEFAULT_LIMIT
    try:
        v = int(raw)
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, "limit must be an integer")
    if v < 1:
        raise ExecutionError(BAD_REQUEST, "limit must be >= 1")
    if v > MAX_LIMIT:
        return MAX_LIMIT
    return v


def _validate_region(region: str) -> None:
    if region not in _REGIONS:
        raise ExecutionError(
            BAD_REQUEST,
            f"unsupported region: {region}",
        )


def _validate_edge_type(edge_type: str) -> None:
    if edge_type not in _EDGE_TYPES:
        raise ExecutionError(
            BAD_REQUEST,
            f"edge_type must be one of {sorted(_EDGE_TYPES)}",
        )


def _quote(value: Any) -> str:
    if str(value) in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, "invalid path segment")
    return quote(str(value), safe="")


def _fill_path(template: str, params: dict) -> str:
    def segment(match: re.Match) -> str:
        value = str(_required(params, match.group(1)))
        if value in (".", ".."):
            raise ExecutionError(BAD_REQUEST, f"invalid {match.group(1)}")
        return _quote(value)

    return _PATH_PARAM.sub(segment, template)


def _body_fields(params: dict, fields: tuple[tuple[str, type], ...]) -> dict:
    body: dict[str, Any] = {}
    for name, kind in fields:
        value = params.get(name)
        if value is None:
            continue
        valid = isinstance(value, kind)
        if kind is int and isinstance(value, bool):
            valid = False
        if not valid:
            raise ExecutionError(
                BAD_REQUEST, f"{name} must be of type {_TYPE_NAMES[kind]}"
            )
        body[name] = value
    return body


_TYPE_NAMES = {
    str: "string",
    bool: "boolean",
    int: "integer",
    list: "array",
    dict: "object",
}


def _drop_token(item: Any) -> Any:
    # token: one-time key secret, only meant to be returned by create.
    return scrub.drop(item, ["token"])


def _drop_value(item: Any) -> Any:
    # value: write-only secret material.
    return scrub.drop(item, ["value"])


_AWS_EVENT_TARGETS = ("firehose", "kinesis", "cloudwatch_logs")


def _scrub_event_destination(item: Any) -> Any:
    if not isinstance(item, dict) or not isinstance(item.get("target"), dict):
        return item
    target = dict(item["target"])
    for kind in _AWS_EVENT_TARGETS:
        conf = target.get(kind)
        if isinstance(conf, dict) and isinstance(conf.get("auth"), dict):
            auth = conf["auth"]
            if isinstance(auth.get("creds"), dict):
                # auth.creds.aws_secret_access_key: AWS secret key echoed back.
                creds = scrub.drop(auth["creds"], ["aws_secret_access_key"])
                target[kind] = {**conf, "auth": {**auth, "creds": creds}}
    if isinstance(target.get("datadog"), dict):
        # datadog.api_key: Datadog API key echoed back.
        target["datadog"] = scrub.drop(target["datadog"], ["api_key"])
    if isinstance(target.get("azure_logs_ingestion"), dict):
        # azure_logs_ingestion.client_secret: Azure app secret echoed back.
        target["azure_logs_ingestion"] = scrub.drop(
            target["azure_logs_ingestion"], ["client_secret"]
        )
    return {**item, "target": target}


@dataclass(frozen=True)
class _Route:
    method: str
    path: str
    list_key: str | None = None
    paged: bool = True
    query: tuple[str, ...] = ()
    body: tuple[tuple[str, type], ...] = ()
    required: tuple[str, ...] = ()
    choices: tuple[tuple[str, frozenset], ...] = ()
    defaults: dict = field(default_factory=dict)
    shape: Callable[[Any], Any] | None = None


_DM = (("description", str), ("metadata", str))
_RESERVED_DOMAIN_EXTRA_FIELDS = (
    ("certificate_id", str),
    ("certificate_management_policy", dict),
    ("resolves_to", list),
)
_ENDPOINT_FIELDS = (
    ("url", str),
    ("traffic_policy", str),
    *_DM,
    ("bindings", list),
    ("pooling_enabled", bool),
)
_EVENT_DESTINATION_FIELDS = (*_DM, ("format", str), ("target", dict))
_EVENT_SUBSCRIPTION_FIELDS = (*_DM, ("sources", list), ("destination_ids", list))
_USER_FIELDS = (("name", str), ("active", bool))
_SSH_CERT_FIELDS = (
    ("ssh_certificate_authority_id", str),
    ("public_key", str),
    ("principals", list),
    ("valid_after", str),
    ("valid_until", str),
    *_DM,
)


def _crud(
    prefix: str,
    plural: str,
    path: str,
    id_param: str,
    list_key: str,
    create_fields: tuple[tuple[str, type], ...],
    update_fields: tuple[tuple[str, type], ...],
    create_required: tuple[str, ...] = (),
    choices: tuple[tuple[str, frozenset], ...] = (),
    shape: Callable[[Any], Any] | None = None,
    create_shape: Callable[[Any], Any] | None = None,
    list_query: tuple[str, ...] = (),
) -> dict[str, _Route]:
    item = f"{path}/{{{id_param}}}"
    return {
        f"ngrok.list_{plural}": _Route(
            "GET", path, list_key=list_key, query=list_query, shape=shape
        ),
        f"ngrok.create_{prefix}": _Route(
            "POST",
            path,
            body=create_fields,
            required=create_required,
            choices=choices,
            shape=create_shape,
        ),
        f"ngrok.get_{prefix}": _Route("GET", item, shape=shape),
        f"ngrok.update_{prefix}": _Route(
            "PATCH", item, body=update_fields, choices=choices, shape=shape
        ),
        f"ngrok.delete_{prefix}": _Route("DELETE", item),
    }


_ROUTES: dict[str, _Route] = {
    # API keys
    "ngrok.get_api_key": _Route("GET", "/api_keys/{key_id}", shape=_drop_token),
    "ngrok.update_api_key": _Route(
        "PATCH", "/api_keys/{key_id}", body=_DM, shape=_drop_token
    ),
    # authtokens (tunnel credentials)
    "ngrok.get_authtoken": _Route("GET", "/credentials/{cred_id}", shape=_drop_token),
    "ngrok.update_authtoken": _Route(
        "PATCH",
        "/credentials/{cred_id}",
        body=(*_DM, ("acl", list)),
        shape=_drop_token,
    ),
    # agents (tunnel sessions)
    "ngrok.get_agent": _Route("GET", "/tunnel_sessions/{session_id}"),
    "ngrok.update_agent": _Route("POST", "/tunnel_sessions/{session_id}/update"),
    # endpoints
    "ngrok.create_endpoint": _Route(
        "POST",
        "/endpoints",
        body=(("type", str), *_ENDPOINT_FIELDS),
        required=("url", "traffic_policy"),
        choices=(("type", frozenset({"cloud"})),),
        defaults={"type": "cloud"},
    ),
    "ngrok.update_endpoint": _Route(
        "PATCH", "/endpoints/{endpoint_id}", body=_ENDPOINT_FIELDS
    ),
    "ngrok.delete_endpoint": _Route("DELETE", "/endpoints/{endpoint_id}"),
    # reserved domains
    "ngrok.get_reserved_domain": _Route("GET", "/reserved_domains/{domain_id}"),
    "ngrok.update_reserved_domain": _Route(
        "PATCH",
        "/reserved_domains/{domain_id}",
        body=(*_DM, *_RESERVED_DOMAIN_EXTRA_FIELDS),
    ),
    "ngrok.delete_reserved_domain_certificate": _Route(
        "DELETE", "/reserved_domains/{domain_id}/certificate"
    ),
    "ngrok.delete_reserved_domain_certificate_management_policy": _Route(
        "DELETE", "/reserved_domains/{domain_id}/certificate_management_policy"
    ),
    # reserved TCP addresses
    "ngrok.get_reserved_addr": _Route("GET", "/reserved_addrs/{addr_id}"),
    "ngrok.update_reserved_addr": _Route(
        "PATCH", "/reserved_addrs/{addr_id}", body=_DM
    ),
    # IP policies
    "ngrok.create_ip_policy": _Route("POST", "/ip_policies", body=_DM),
    "ngrok.get_ip_policy": _Route("GET", "/ip_policies/{ip_policy_id}"),
    "ngrok.update_ip_policy": _Route("PATCH", "/ip_policies/{ip_policy_id}", body=_DM),
    "ngrok.delete_ip_policy": _Route("DELETE", "/ip_policies/{ip_policy_id}"),
    "ngrok.get_ip_policy_rule": _Route("GET", "/ip_policy_rules/{rule_id}"),
    "ngrok.update_ip_policy_rule": _Route(
        "PATCH", "/ip_policy_rules/{rule_id}", body=(*_DM, ("cidr", str))
    ),
    **_crud(
        "ip_restriction",
        "ip_restrictions",
        "/ip_restrictions",
        "ip_restriction_id",
        "ip_restrictions",
        create_fields=(
            *_DM,
            ("enforced", bool),
            ("type", str),
            ("ip_policy_ids", list),
        ),
        update_fields=(*_DM, ("enforced", bool), ("ip_policy_ids", list)),
        create_required=("type", "ip_policy_ids"),
        choices=(("type", frozenset({"dashboard", "api", "agent", "endpoints"})),),
    ),
    # agent ingresses
    **_crud(
        "agent_ingress",
        "agent_ingresses",
        "/agent_ingresses",
        "ingress_id",
        "ingresses",
        create_fields=(
            *_DM,
            ("domain", str),
            ("certificate_management_policy", dict),
        ),
        update_fields=(*_DM, ("certificate_management_policy", dict)),
        create_required=("domain",),
    ),
    # certificates
    **_crud(
        "tls_certificate",
        "tls_certificates",
        "/tls_certificates",
        "tls_certificate_id",
        "tls_certificates",
        create_fields=(*_DM, ("certificate_pem", str), ("private_key_pem", str)),
        update_fields=_DM,
        create_required=("certificate_pem", "private_key_pem"),
    ),
    **_crud(
        "certificate_authority",
        "certificate_authorities",
        "/certificate_authorities",
        "ca_id",
        "certificate_authorities",
        create_fields=(*_DM, ("ca_pem", str)),
        update_fields=_DM,
        create_required=("ca_pem",),
    ),
    # SSH
    **_crud(
        "ssh_certificate_authority",
        "ssh_certificate_authorities",
        "/ssh_certificate_authorities",
        "ssh_ca_id",
        "ssh_certificate_authorities",
        create_fields=(
            *_DM,
            ("private_key_type", str),
            ("elliptic_curve", str),
            ("key_size", int),
        ),
        update_fields=_DM,
        choices=(
            ("private_key_type", frozenset({"rsa", "ecdsa", "ed25519"})),
            ("key_size", frozenset({2048, 4096})),
        ),
    ),
    **_crud(
        "ssh_credential",
        "ssh_credentials",
        "/ssh_credentials",
        "ssh_credential_id",
        "ssh_credentials",
        create_fields=(
            *_DM,
            ("acl", list),
            ("public_key", str),
            ("owner_id", str),
        ),
        update_fields=(*_DM, ("acl", list)),
        create_required=("public_key",),
    ),
    **_crud(
        "ssh_host_certificate",
        "ssh_host_certificates",
        "/ssh_host_certificates",
        "ssh_host_certificate_id",
        "ssh_host_certificates",
        create_fields=_SSH_CERT_FIELDS,
        update_fields=_DM,
        create_required=("ssh_certificate_authority_id", "public_key"),
    ),
    **_crud(
        "ssh_user_certificate",
        "ssh_user_certificates",
        "/ssh_user_certificates",
        "ssh_user_certificate_id",
        "ssh_user_certificates",
        create_fields=(
            *_SSH_CERT_FIELDS,
            ("critical_options", dict),
            ("extensions", dict),
        ),
        update_fields=_DM,
        create_required=("ssh_certificate_authority_id", "public_key"),
    ),
    # event streaming
    **_crud(
        "event_destination",
        "event_destinations",
        "/event_destinations",
        "event_destination_id",
        "event_destinations",
        create_fields=_EVENT_DESTINATION_FIELDS,
        update_fields=_EVENT_DESTINATION_FIELDS,
        create_required=("target",),
        shape=_scrub_event_destination,
        create_shape=_scrub_event_destination,
    ),
    **_crud(
        "event_subscription",
        "event_subscriptions",
        "/event_subscriptions",
        "subscription_id",
        "event_subscriptions",
        create_fields=_EVENT_SUBSCRIPTION_FIELDS,
        update_fields=_EVENT_SUBSCRIPTION_FIELDS,
    ),
    "ngrok.list_event_sources": _Route(
        "GET",
        "/event_subscriptions/{subscription_id}/sources",
        list_key="sources",
        paged=False,
    ),
    "ngrok.create_event_source": _Route(
        "POST",
        "/event_subscriptions/{subscription_id}/sources",
        body=(("type", str),),
        required=("type",),
    ),
    "ngrok.get_event_source": _Route(
        "GET", "/event_subscriptions/{subscription_id}/sources/{source_type}"
    ),
    "ngrok.delete_event_source": _Route(
        "DELETE", "/event_subscriptions/{subscription_id}/sources/{source_type}"
    ),
    # vaults and secrets
    **_crud(
        "vault",
        "vaults",
        "/vaults",
        "vault_id",
        "vaults",
        create_fields=(("name", str), *_DM),
        update_fields=(("name", str), *_DM),
        create_required=("name",),
    ),
    "ngrok.list_vault_secrets": _Route(
        "GET", "/vaults/{vault_id}/secrets", list_key="secrets", shape=_drop_value
    ),
    **_crud(
        "secret",
        "secrets",
        "/vault_secrets",
        "secret_id",
        "secrets",
        create_fields=(
            ("name", str),
            ("value", str),
            *_DM,
            ("vault_id", str),
            ("vault_name", str),
        ),
        update_fields=(("name", str), ("value", str), *_DM),
        create_required=("name", "value"),
        shape=_drop_value,
        create_shape=_drop_value,
    ),
    # users
    **_crud(
        "service_user",
        "service_users",
        "/service_users",
        "service_user_id",
        "service_users",
        create_fields=_USER_FIELDS,
        update_fields=_USER_FIELDS,
        create_required=("name",),
    ),
    **_crud(
        "bot_user",
        "bot_users",
        "/bot_users",
        "bot_user_id",
        "bot_users",
        create_fields=_USER_FIELDS,
        update_fields=_USER_FIELDS,
        create_required=("name",),
    ),
    # traffic identities (OAuth/OIDC/SAML app sessions and users)
    "ngrok.list_app_sessions": _Route(
        "GET", "/app/sessions", list_key="application_sessions"
    ),
    "ngrok.get_app_session": _Route("GET", "/app/sessions/{app_session_id}"),
    "ngrok.delete_app_session": _Route("DELETE", "/app/sessions/{app_session_id}"),
    "ngrok.list_app_users": _Route("GET", "/app/users", list_key="application_users"),
    "ngrok.get_app_user": _Route("GET", "/app/users/{app_user_id}"),
    "ngrok.delete_app_user": _Route("DELETE", "/app/users/{app_user_id}"),
    # AI gateway
    **_crud(
        "ai_gateway_api_key",
        "ai_gateway_api_keys",
        "/ai_gateway_api_keys",
        "ai_gateway_api_key_id",
        "ai_gateway_api_keys",
        create_fields=(*_DM, ("endpoint_id", str), ("provider_keys", list)),
        update_fields=(*_DM, ("endpoint_id", str)),
        create_required=("endpoint_id",),
        shape=_drop_token,
        # create keeps the one-time `token`, matching create_api_key.
    ),
    **_crud(
        "ai_gateway_provider_key",
        "ai_gateway_provider_keys",
        "/ai_gateway_provider_keys",
        "provider_key_id",
        "ai_gateway_provider_keys",
        create_fields=(
            ("ai_gateway_api_key_id", str),
            ("provider_id", str),
            ("value", str),
            *_DM,
        ),
        update_fields=_DM,
        create_required=("ai_gateway_api_key_id", "provider_id", "value"),
        shape=_drop_value,
        create_shape=_drop_value,
        list_query=("ai_gateway_api_key_id",),
    ),
}
