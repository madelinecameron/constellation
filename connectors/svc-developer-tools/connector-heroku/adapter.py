"""Heroku Platform API (v3) provider adapter -- pure business logic.

Capability map:
    Apps:        list_apps, get_app, create_app, update_app, delete_app
    Config vars: get_config_vars, update_config_vars
    Dynos:       list_dynos, restart_dynos, run_one_off_dyno
    Formation:   scale_formation
    Releases:    list_releases, rollback_release
    Builds:      create_build, get_build
    Addons:      list_addons, provision_addon, destroy_addon
    Logs:        fetch_logs
    Domains:     list_domains, add_domain
    Collab:      list_collaborators
    Account:     get_account (also reused for verify)
    Routes:      _ROUTES sections for apps and platform; dynos, formation,
                 releases and builds; add-ons; domains, certificates, drains
                 and webhooks; collaborators, account, billing and OAuth;
                 pipelines, review apps and CI; enterprise accounts; teams;
                 private spaces and networking

Notes:
    - The ``Accept: application/vnd.heroku+json; version=3`` header is
      mandatory on every request, including verify. Omitting it returns 406.
    - OAuth2 access token is sent as ``Authorization: Bearer <token>``.
    - Range pagination uses the ``Range`` header (e.g. ``id ..; max=100;``).
      The adapter passes through caller-supplied ``range`` values and
      surfaces ``Next-Range`` from the response headers.
    - Config var values are the user's app secrets (database URLs, API keys
      for downstream services). The adapter scrubs them from responses so
      an agent with a narrow capability can't read them back to act outside
      the gateway.
    - ``fetch_logs`` does a two-step flow: POST to create a log session,
      then GET the short-lived ``logplex_url`` to download lines.
    - Most capabilities are plain request/response calls declared as
      ``_Route`` entries in ``_ROUTES``. Hand-written handlers cover the
      calls that need multi-step flows or bespoke validation.
"""

import re
from dataclasses import dataclass
from string import Formatter
from typing import Any, Callable, Optional
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://api.heroku.com"
ACCEPT_HEADER = "application/vnd.heroku+json; version=3"


class HerokuAdapter:
    def __init__(self) -> None:
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "heroku.list_apps": self._list_apps,
            "heroku.get_app": self._get_app,
            "heroku.create_app": self._create_app,
            "heroku.update_app": self._update_app,
            "heroku.delete_app": self._delete_app,
            "heroku.get_config_vars": self._get_config_vars,
            "heroku.update_config_vars": self._update_config_vars,
            "heroku.list_dynos": self._list_dynos,
            "heroku.restart_dynos": self._restart_dynos,
            "heroku.scale_formation": self._scale_formation,
            "heroku.list_releases": self._list_releases,
            "heroku.rollback_release": self._rollback_release,
            "heroku.create_build": self._create_build,
            "heroku.get_build": self._get_build,
            "heroku.list_addons": self._list_addons,
            "heroku.provision_addon": self._provision_addon,
            "heroku.destroy_addon": self._destroy_addon,
            "heroku.fetch_logs": self._fetch_logs,
            "heroku.run_one_off_dyno": self._run_one_off_dyno,
            "heroku.list_domains": self._list_domains,
            "heroku.add_domain": self._add_domain,
            "heroku.list_collaborators": self._list_collaborators,
            "heroku.get_account": self._get_account,
        }
        handler = handlers.get(capability)
        if handler:
            return handler(params, credentials)
        route = _ROUTES.get(capability)
        if route:
            return self._call_route(route, params, credentials)
        raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "heroku.get_account", credentials)

    # ---- request plumbing --------------------------------------------------

    def _auth_headers(self, credentials: dict, extra: Optional[dict] = None) -> dict:
        token = credentials.get("access_token") or credentials.get("api_key")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": ACCEPT_HEADER,
            "Content-Type": "application/json",
        }
        if extra:
            headers.update(extra)
        return headers

    def _request_json(
        self,
        method: str,
        path: str,
        credentials: dict,
        *,
        json_body: Any = None,
        range_header: Optional[str] = None,
        query: Optional[dict] = None,
    ) -> tuple[Any, dict]:
        extra = {"Range": range_header} if range_header else None
        headers = self._auth_headers(credentials, extra)
        http = self._http_factory()
        kwargs: dict = {"headers": headers}
        if json_body is not None:
            kwargs["json"] = json_body
        if query:
            kwargs["params"] = query
        resp = http.request(method, path, **kwargs)
        body = resp.json() if resp.content else None
        return body, dict(resp.headers or {})

    def _call_route(self, route: "_Route", params: dict, credentials: dict) -> dict:
        path = _build_path(route.path, params)
        for name in route.required:
            _required(params, name)
        json_body: Any = None
        if route.build_body:
            json_body = route.build_body(params)
        elif route.body:
            json_body = _pick(params, route.body)
        query = _pick(params, route.query) if route.query else None
        body, headers = self._request_json(
            route.method,
            path,
            credentials,
            json_body=json_body,
            range_header=params.get("range") if route.paginated else None,
            query=query,
        )
        if body is None:
            body = [] if route.paginated else {}
        if route.shape:
            body = route.shape(body)
        out = {route.result_key: body}
        if route.paginated:
            out["next_range"] = headers.get("Next-Range")
        return out

    # ---- apps --------------------------------------------------------------

    def _list_apps(self, params: dict, credentials: dict) -> dict:
        body, headers = self._request_json(
            "GET", "/apps", credentials, range_header=params.get("range")
        )
        return {
            "apps": body or [],
            "next_range": headers.get("Next-Range"),
        }

    def _get_app(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        body, _ = self._request_json("GET", f"/apps/{app}", credentials)
        return {"app": body or {}}

    def _create_app(self, params: dict, credentials: dict) -> dict:
        payload = _pick(params, ("name", "region", "stack", "team", "feature_flags"))
        body, _ = self._request_json("POST", "/apps", credentials, json_body=payload)
        return {"app": body or {}}

    def _update_app(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        payload = _pick(params, ("name", "maintenance", "build_stack"))
        body, _ = self._request_json(
            "PATCH", f"/apps/{app}", credentials, json_body=payload
        )
        return {"app": body or {}}

    def _delete_app(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        body, _ = self._request_json("DELETE", f"/apps/{app}", credentials)
        return {"app": body or {}}

    # ---- config vars -------------------------------------------------------

    def _get_config_vars(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        body, _ = self._request_json("GET", f"/apps/{app}/config-vars", credentials)
        # Config var values are the user's app secrets (DATABASE_URL, third-party
        # API keys, etc.). Mask values so an agent with a narrow read capability
        # can see which keys exist without being able to use them.
        return {"config_vars": _mask_config_vars(body or {})}

    def _update_config_vars(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        vars_payload = _required(params, "vars")
        if not isinstance(vars_payload, dict):
            raise ExecutionError(BAD_REQUEST, "vars must be an object")
        body, _ = self._request_json(
            "PATCH", f"/apps/{app}/config-vars", credentials, json_body=vars_payload
        )
        # Heroku echoes the full config var map back. Mask values so the
        # updated secret can't be read out of the response.
        return {"config_vars": _mask_config_vars(body or {})}

    # ---- dynos -------------------------------------------------------------

    def _list_dynos(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        body, _ = self._request_json("GET", f"/apps/{app}/dynos", credentials)
        return {"dynos": body or []}

    def _restart_dynos(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        dyno = _seg(params["dyno"]) if params.get("dyno") else None
        path = f"/apps/{app}/dynos/{dyno}" if dyno else f"/apps/{app}/dynos"
        self._request_json("DELETE", path, credentials)
        return {"restarted": True}

    def _run_one_off_dyno(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        _required(params, "command")
        payload = _pick(
            params,
            (
                "command",
                "attach",
                "size",
                "env",
                "time_to_live",
                "type",
                "force_no_tty",
            ),
        )
        body, _ = self._request_json(
            "POST", f"/apps/{app}/dynos", credentials, json_body=payload
        )
        # The attach_url is an ephemeral rendezvous URL that lets the holder
        # stream stdin/stdout from the dyno. It is not a long-lived credential,
        # but it is short-lived process access -- leave it in place since the
        # caller asked for attach=true.
        return {"dyno": body or {}}

    # ---- formation ---------------------------------------------------------

    def _scale_formation(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        updates = _required(params, "updates")
        if not isinstance(updates, list) or not updates:
            raise ExecutionError(BAD_REQUEST, "updates must be a non-empty array")
        body, _ = self._request_json(
            "PATCH",
            f"/apps/{app}/formation",
            credentials,
            json_body={"updates": updates},
        )
        return {"formation": body or []}

    # ---- releases ----------------------------------------------------------

    def _list_releases(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        body, headers = self._request_json(
            "GET",
            f"/apps/{app}/releases",
            credentials,
            range_header=params.get("range"),
        )
        return {
            "releases": body or [],
            "next_range": headers.get("Next-Range"),
        }

    def _rollback_release(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        release_id = _required(params, "release_id")
        body, _ = self._request_json(
            "POST",
            f"/apps/{app}/releases",
            credentials,
            json_body={"release": release_id},
        )
        return {"release": body or {}}

    # ---- builds ------------------------------------------------------------

    def _create_build(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        source_url = _required(params, "source_url")
        payload: dict = {"source_blob": {"url": source_url}}
        if params.get("version"):
            payload["source_blob"]["version"] = params["version"]
        if params.get("buildpacks"):
            payload["buildpacks"] = params["buildpacks"]
        body, _ = self._request_json(
            "POST", f"/apps/{app}/builds", credentials, json_body=payload
        )
        return {"build": body or {}}

    def _get_build(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        build_id = _seg(_required(params, "build_id"))
        body, _ = self._request_json(
            "GET", f"/apps/{app}/builds/{build_id}", credentials
        )
        return {"build": body or {}}

    # ---- addons ------------------------------------------------------------

    def _list_addons(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        body, _ = self._request_json("GET", f"/apps/{app}/addons", credentials)
        # Some addon list entries include a ``config_vars`` array (just the
        # names, not values) -- safe to return. The ``web_url`` is operator
        # UI, not a credential.
        return {"addons": body or []}

    def _provision_addon(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        plan = _required(params, "plan")
        payload: dict = {"plan": plan}
        if params.get("config") is not None:
            payload["config"] = params["config"]
        if params.get("name"):
            payload["name"] = params["name"]
        if params.get("attachment_name"):
            payload["attachment"] = {"name": params["attachment_name"]}
        if params.get("confirm"):
            payload["confirm"] = params["confirm"]
        body, _ = self._request_json(
            "POST", f"/apps/{app}/addons", credentials, json_body=payload
        )
        return {"addon": body or {}}

    def _destroy_addon(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        addon_id = _seg(_required(params, "addon_id"))
        body, _ = self._request_json(
            "DELETE", f"/apps/{app}/addons/{addon_id}", credentials
        )
        return {"addon": body or {}}

    # ---- logs --------------------------------------------------------------

    def _fetch_logs(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        session_body = _pick(params, ("lines", "source", "type"))
        if params.get("dyno"):
            session_body["dyno_name"] = params["dyno"]
        session, _ = self._request_json(
            "POST",
            f"/apps/{app}/log-sessions",
            credentials,
            json_body=session_body,
        )
        logplex_url = (session or {}).get("logplex_url")
        if not logplex_url:
            raise ExecutionError(BAD_REQUEST, "log session missing logplex_url")
        # logplex_url is a signed, short-lived (~5 min) URL. Fetch the raw
        # text directly without Accept/Authorization headers.
        http = self._http_factory()
        resp = http.get(logplex_url)
        text = resp.text or ""
        lines = [line for line in text.splitlines() if line]
        return {"lines": lines}

    # ---- domains -----------------------------------------------------------

    def _list_domains(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        body, _ = self._request_json("GET", f"/apps/{app}/domains", credentials)
        return {"domains": body or []}

    def _add_domain(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        hostname = _required(params, "hostname")
        payload: dict = {"hostname": hostname}
        if params.get("sni_endpoint"):
            payload["sni_endpoint"] = params["sni_endpoint"]
        body, _ = self._request_json(
            "POST", f"/apps/{app}/domains", credentials, json_body=payload
        )
        return {"domain": body or {}}

    # ---- collaborators -----------------------------------------------------

    def _list_collaborators(self, params: dict, credentials: dict) -> dict:
        app = _seg(_required(params, "app"))
        body, _ = self._request_json("GET", f"/apps/{app}/collaborators", credentials)
        return {"collaborators": body or []}

    # ---- account -----------------------------------------------------------

    def _get_account(self, params: dict, credentials: dict) -> dict:
        body, _ = self._request_json("GET", "/account", credentials)
        # Heroku's /account does not echo the OAuth access token, but some
        # account fields (sms_number, two_factor_authentication) are sensitive
        # identity material an agent shouldn't be able to harvest. Drop the
        # tightly-bound auth-related fields here as a defense in depth.
        return {
            "account": scrub.drop(
                body or {},
                ["sms_number", "two_factor_authentication"],
            )
        }


# ---- module helpers --------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _pick(params: dict, keys: tuple[str, ...]) -> dict:
    return {k: params[k] for k in keys if k in params and params[k] is not None}


def _mask_config_vars(payload: dict) -> dict:
    """Mask values of a flat ``{KEY: "value"}`` config var map.

    Config var values ARE the user's app secrets (DATABASE_URL, third-party
    API tokens, etc.). Returning them lets an agent with a narrow read
    capability extract production credentials and act outside the gateway.
    Keep keys (the agent needs to know what is set) and mask the last 4 of
    each value so the agent can correlate without being able to use it.
    """
    if not isinstance(payload, dict):
        return {}
    masked: dict = {}
    for k, v in payload.items():
        if v is None:
            masked[k] = None
        elif isinstance(v, str) and len(v) > 4:
            masked[k] = f"***{v[-4:]}"
        else:
            masked[k] = "***"
    return masked


def _seg(value: Any) -> str:
    text = str(value)
    if not text or text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="~")


def _build_path(template: str, params: dict) -> str:
    values = {
        name: _seg(_required(params, name))
        for _, name, _, _ in Formatter().parse(template)
        if name
    }
    return template.format(**values)


def _each(fn: Callable[[dict], dict]) -> Callable[[Any], Any]:
    def apply(payload: Any) -> Any:
        if isinstance(payload, list):
            return [fn(item) if isinstance(item, dict) else item for item in payload]
        if isinstance(payload, dict):
            return fn(payload)
        return payload

    return apply


def _ref_id(value: Any) -> Optional[dict]:
    return {"id": value} if value not in (None, "") else None


def _drop_none(payload: dict) -> dict:
    return {k: v for k, v in payload.items() if v is not None}


@dataclass(frozen=True)
class _Route:
    method: str
    path: str
    result_key: str
    body: tuple[str, ...] = ()
    required: tuple[str, ...] = ()
    query: tuple[str, ...] = ()
    paginated: bool = False
    build_body: Optional[Callable[[dict], Any]] = None
    shape: Optional[Callable[[Any], Any]] = None


def _get(path: str, key: str, **kw: Any) -> _Route:
    return _Route("GET", path, key, **kw)


def _list(path: str, key: str, **kw: Any) -> _Route:
    return _Route("GET", path, key, paginated=True, **kw)


def _post(path: str, key: str, *body: str, **kw: Any) -> _Route:
    return _Route("POST", path, key, body=body, **kw)


def _patch(path: str, key: str, *body: str, **kw: Any) -> _Route:
    return _Route("PATCH", path, key, body=body, **kw)


def _put(path: str, key: str, *body: str, **kw: Any) -> _Route:
    return _Route("PUT", path, key, body=body, **kw)


def _delete(path: str, key: str, **kw: Any) -> _Route:
    return _Route("DELETE", path, key, **kw)


_ROUTES: dict[str, _Route] = {}
# ---- apps and platform -----------------------------------------------------


def _app_setup_body(params: dict) -> dict:
    source_blob = _drop_none(
        {
            "url": params.get("source_url"),
            "version": params.get("source_version"),
            "checksum": params.get("source_checksum"),
        }
    )
    body: dict = {"source_blob": source_blob}
    body.update(_pick(params, ("app", "overrides")))
    return body


_ROUTES.update(
    {
        "heroku.list_user_apps": _list("/users/{user}/apps", "apps"),
        "heroku.filter_apps": _Route(
            "POST",
            "/filters/apps",
            "apps",
            required=("app_ids",),
            build_body=lambda p: {"in": {"id": p["app_ids"]}},
        ),
        "heroku.enable_acm": _post("/apps/{app}/acm", "app"),
        "heroku.disable_acm": _delete("/apps/{app}/acm", "app"),
        "heroku.refresh_acm": _patch("/apps/{app}/acm", "app"),
        "heroku.list_app_features": _list("/apps/{app}/features", "features"),
        "heroku.get_app_feature": _get("/apps/{app}/features/{feature}", "feature"),
        "heroku.update_app_feature": _patch(
            "/apps/{app}/features/{feature}",
            "feature",
            "enabled",
            required=("enabled",),
        ),
        "heroku.create_app_setup": _Route(
            "POST",
            "/app-setups",
            "app_setup",
            required=("source_url",),
            build_body=_app_setup_body,
        ),
        "heroku.get_app_setup": _get("/app-setups/{app_setup_id}", "app_setup"),
        "heroku.list_app_transfers": _list("/account/app-transfers", "app_transfers"),
        "heroku.get_app_transfer": _get(
            "/account/app-transfers/{transfer}", "app_transfer"
        ),
        "heroku.create_app_transfer": _post(
            "/account/app-transfers",
            "app_transfer",
            "app",
            "recipient",
            "silent",
            required=("app", "recipient"),
        ),
        "heroku.update_app_transfer": _patch(
            "/account/app-transfers/{transfer}",
            "app_transfer",
            "state",
            required=("state",),
        ),
        "heroku.delete_app_transfer": _delete(
            "/account/app-transfers/{transfer}", "app_transfer"
        ),
        "heroku.list_stacks": _list("/stacks", "stacks"),
        "heroku.get_stack": _get("/stacks/{stack}", "stack"),
        "heroku.list_app_available_stacks": _list(
            "/apps/{app}/available-stacks", "stacks"
        ),
        "heroku.list_regions": _list("/regions", "regions"),
        "heroku.get_region": _get("/regions/{region}", "region"),
        "heroku.list_generations": _list("/generations", "generations"),
        "heroku.get_generation": _get("/generations/{generation}", "generation"),
        "heroku.list_dyno_sizes": _list("/dyno-sizes", "dyno_sizes"),
        "heroku.get_dyno_size": _get("/dyno-sizes/{dyno_size}", "dyno_size"),
        "heroku.list_app_dyno_sizes": _list(
            "/apps/{app}/available-dyno-sizes", "dyno_sizes"
        ),
    }
)
# ---- dynos, formation, releases and builds ---------------------------------


def _formation_body(params: dict) -> dict:
    body = _pick(params, ("quantity",))
    if params.get("size"):
        body["dyno_size"] = {"name": params["size"]}
    if not body:
        raise ExecutionError(BAD_REQUEST, "provide quantity or size")
    return body


def _release_body(params: dict) -> dict:
    body = _pick(params, ("slug", "oci_image", "description"))
    if not body.get("slug") and not body.get("oci_image"):
        raise ExecutionError(BAD_REQUEST, "provide slug or oci_image")
    return body


def _buildpack_updates_body(params: dict) -> dict:
    buildpacks = params["buildpacks"]
    if not isinstance(buildpacks, list):
        raise ExecutionError(BAD_REQUEST, "buildpacks must be an array")
    return {"updates": [{"buildpack": b} for b in buildpacks]}


_ROUTES.update(
    {
        "heroku.get_dyno": _get("/apps/{app}/dynos/{dyno}", "dyno"),
        "heroku.stop_dyno": _post("/apps/{app}/dynos/{dyno}/actions/stop", "dyno"),
        "heroku.restart_process_type": _delete(
            "/apps/{app}/formations/{process_type}", "dynos"
        ),
        "heroku.stop_process_type": _post(
            "/apps/{app}/formations/{process_type}/actions/stop", "dynos"
        ),
        "heroku.list_formation": _list("/apps/{app}/formation", "formation"),
        "heroku.get_formation": _get(
            "/apps/{app}/formation/{process_type}", "formation"
        ),
        "heroku.update_formation": _Route(
            "PATCH",
            "/apps/{app}/formation/{process_type}",
            "formation",
            build_body=_formation_body,
        ),
        "heroku.get_release": _get("/apps/{app}/releases/{release}", "release"),
        "heroku.create_release": _Route(
            "POST", "/apps/{app}/releases", "release", build_body=_release_body
        ),
        # Release config vars are the app's secrets at that release; mask values.
        "heroku.get_release_config_vars": _get(
            "/apps/{app}/releases/{release}/config-vars",
            "config_vars",
            shape=_mask_config_vars,
        ),
        "heroku.list_builds": _list("/apps/{app}/builds", "builds"),
        "heroku.cancel_build": _delete("/apps/{app}/builds/{build_id}", "build"),
        "heroku.clear_build_cache": _delete("/apps/{app}/build-cache", "build_cache"),
        "heroku.list_buildpack_installations": _list(
            "/apps/{app}/buildpack-installations", "buildpack_installations"
        ),
        "heroku.update_buildpack_installations": _Route(
            "PUT",
            "/apps/{app}/buildpack-installations",
            "buildpack_installations",
            required=("buildpacks",),
            build_body=_buildpack_updates_body,
        ),
        "heroku.get_slug": _get("/apps/{app}/slugs/{slug_id}", "slug"),
        "heroku.create_slug": _post(
            "/apps/{app}/slugs",
            "slug",
            "process_types",
            "buildpack_provided_description",
            "checksum",
            "commit",
            "commit_description",
            "stack",
            required=("process_types",),
        ),
        "heroku.create_source": _post("/sources", "source"),
        "heroku.get_oci_image": _get("/apps/{app}/oci-images/{oci_image}", "oci_image"),
        "heroku.create_oci_image": _post(
            "/apps/{app}/oci-images",
            "oci_image",
            "architecture",
            "base_image_name",
            "base_top_layer",
            "buildpacks",
            "commit",
            "commit_description",
            "digest",
            "image_repo",
            "process_types",
            "stack",
        ),
    }
)


# ---- add-ons ---------------------------------------------------------------


def _mask_addon_config(payload: Any) -> Any:
    if not isinstance(payload, list):
        return []
    return [scrub.mask(item, "value") for item in payload]


_ROUTES.update(
    {
        "heroku.list_all_addons": _list("/addons", "addons"),
        "heroku.get_addon": _get("/addons/{addon}", "addon"),
        "heroku.get_app_addon": _get("/apps/{app}/addons/{addon}", "addon"),
        "heroku.update_addon": _patch(
            "/apps/{app}/addons/{addon}", "addon", "plan", "name", required=("plan",)
        ),
        "heroku.list_user_addons": _list("/users/{user}/addons", "addons"),
        "heroku.resolve_addon": _post(
            "/actions/addons/resolve",
            "addons",
            "addon",
            "addon_service",
            "app",
            required=("addon",),
        ),
        # Add-on config entries carry provider credentials (URLs, keys); mask value.
        "heroku.get_addon_config": _list(
            "/addons/{addon}/config", "config", shape=_mask_addon_config
        ),
        "heroku.list_addon_attachments": _list("/addon-attachments", "attachments"),
        "heroku.get_addon_attachment": _get(
            "/addon-attachments/{attachment}", "attachment"
        ),
        "heroku.create_addon_attachment": _post(
            "/addon-attachments",
            "attachment",
            "addon",
            "app",
            "name",
            "namespace",
            "confirm",
            required=("addon", "app"),
        ),
        "heroku.delete_addon_attachment": _delete(
            "/addon-attachments/{attachment}", "attachment"
        ),
        "heroku.list_addon_attachments_for_addon": _list(
            "/addons/{addon}/addon-attachments", "attachments"
        ),
        "heroku.list_app_addon_attachments": _list(
            "/apps/{app}/addon-attachments", "attachments"
        ),
        "heroku.get_app_addon_attachment": _get(
            "/apps/{app}/addon-attachments/{attachment}", "attachment"
        ),
        "heroku.resolve_addon_attachment": _post(
            "/actions/addon-attachments/resolve",
            "attachments",
            "addon_attachment",
            "addon_service",
            "app",
            required=("addon_attachment",),
        ),
        "heroku.list_addon_services": _list("/addon-services", "addon_services"),
        "heroku.get_addon_service": _get(
            "/addon-services/{addon_service}", "addon_service"
        ),
        "heroku.list_addon_plans": _list(
            "/addon-services/{addon_service}/plans", "plans"
        ),
        "heroku.get_addon_plan": _get(
            "/addon-services/{addon_service}/plans/{plan}", "plan"
        ),
        "heroku.get_plan": _get("/plans/{plan}", "plan"),
        "heroku.list_addon_region_capabilities": _list(
            "/addon-region-capabilities", "region_capabilities"
        ),
        "heroku.list_addon_service_region_capabilities": _list(
            "/addon-services/{addon_service}/region-capabilities",
            "region_capabilities",
        ),
        "heroku.list_region_addon_capabilities": _list(
            "/regions/{region}/addon-region-capabilities", "region_capabilities"
        ),
    }
)


# ---- domains, certificates, drains and webhooks ----------------------------


_TOKEN_LIKE_SEGMENT = re.compile(r"[A-Za-z0-9_\-+=.]{16,}")


def _redact_drain_url(url: Any) -> Any:
    if not isinstance(url, str):
        return url
    parts = urlsplit(url)
    if not parts.scheme or not parts.netloc:
        return url
    netloc = parts.netloc
    if parts.password is not None or parts.username is not None:
        host = parts.hostname or ""
        if parts.port:
            host = f"{host}:{parts.port}"
        netloc = f"***@{host}"
    path = "/".join(
        "***" if _TOKEN_LIKE_SEGMENT.fullmatch(seg) else seg
        for seg in parts.path.split("/")
    )
    query = urlencode(
        [(k, "***") for k, _ in parse_qsl(parts.query, keep_blank_values=True)],
        safe="*",
    )
    return urlunsplit((parts.scheme, netloc, path, query, ""))


def _scrub_log_drain(drain: dict) -> dict:
    # Drain URLs carry the log sink's credential in userinfo, query or path.
    return {**drain, "url": _redact_drain_url(drain.get("url"))}


def _scrub_telemetry_drain(drain: dict) -> dict:
    exporter = drain.get("exporter")
    if not isinstance(exporter, dict) or not isinstance(exporter.get("headers"), dict):
        return drain
    # Exporter headers carry the OTLP backend's API key; mask every value.
    headers = {k: "***" for k in exporter["headers"]}
    return {**drain, "exporter": {**exporter, "headers": headers}}


def _telemetry_exporter(params: dict) -> dict:
    return _drop_none(
        {
            "type": params.get("exporter_type"),
            "endpoint": params.get("endpoint"),
            "headers": params.get("headers"),
        }
    )


def _create_telemetry_body(params: dict) -> dict:
    return {
        "owner": {"id": params["owner_id"], "type": params["owner_type"]},
        "signals": params["signals"],
        "exporter": _telemetry_exporter(params),
    }


def _update_telemetry_body(params: dict) -> dict:
    body = _pick(params, ("signals",))
    exporter = _telemetry_exporter(params)
    if exporter:
        body["exporter"] = exporter
    return body


def _update_domain_body(params: dict) -> dict:
    if "sni_endpoint" not in params:
        raise ExecutionError(
            BAD_REQUEST, "missing required parameter: sni_endpoint (null to unbind)"
        )
    return {"sni_endpoint": params["sni_endpoint"]}


_LOG_DRAIN_SHAPE = _each(_scrub_log_drain)
_TELEMETRY_SHAPE = _each(_scrub_telemetry_drain)

_ROUTES.update(
    {
        "heroku.get_domain": _get("/apps/{app}/domains/{domain}", "domain"),
        "heroku.update_domain": _Route(
            "PATCH",
            "/apps/{app}/domains/{domain}",
            "domain",
            build_body=_update_domain_body,
        ),
        "heroku.delete_domain": _delete("/apps/{app}/domains/{domain}", "domain"),
        "heroku.list_sni_endpoints": _list(
            "/apps/{app}/sni-endpoints", "sni_endpoints"
        ),
        "heroku.get_sni_endpoint": _get(
            "/apps/{app}/sni-endpoints/{sni_endpoint}", "sni_endpoint"
        ),
        "heroku.create_sni_endpoint": _post(
            "/apps/{app}/sni-endpoints",
            "sni_endpoint",
            "certificate_chain",
            "private_key",
            required=("certificate_chain", "private_key"),
        ),
        "heroku.update_sni_endpoint": _patch(
            "/apps/{app}/sni-endpoints/{sni_endpoint}",
            "sni_endpoint",
            "certificate_chain",
            "private_key",
            required=("certificate_chain", "private_key"),
        ),
        "heroku.delete_sni_endpoint": _delete(
            "/apps/{app}/sni-endpoints/{sni_endpoint}", "sni_endpoint"
        ),
        "heroku.list_log_drains": _list(
            "/apps/{app}/log-drains", "log_drains", shape=_LOG_DRAIN_SHAPE
        ),
        "heroku.get_log_drain": _get(
            "/apps/{app}/log-drains/{log_drain}", "log_drain", shape=_LOG_DRAIN_SHAPE
        ),
        "heroku.create_log_drain": _post(
            "/apps/{app}/log-drains",
            "log_drain",
            "url",
            required=("url",),
            shape=_LOG_DRAIN_SHAPE,
        ),
        "heroku.delete_log_drain": _delete(
            "/apps/{app}/log-drains/{log_drain}", "log_drain", shape=_LOG_DRAIN_SHAPE
        ),
        "heroku.list_addon_log_drains": _list(
            "/addons/{addon}/log-drains", "log_drains", shape=_LOG_DRAIN_SHAPE
        ),
        "heroku.update_addon_log_drain": _put(
            "/addons/{addon}/log-drains/{log_drain}",
            "log_drain",
            "url",
            required=("url",),
            shape=_LOG_DRAIN_SHAPE,
        ),
        "heroku.create_telemetry_drain": _Route(
            "POST",
            "/telemetry-drains",
            "telemetry_drain",
            required=("owner_id", "owner_type", "signals", "exporter_type", "endpoint"),
            build_body=_create_telemetry_body,
            shape=_TELEMETRY_SHAPE,
        ),
        "heroku.list_app_telemetry_drains": _list(
            "/apps/{app}/telemetry-drains", "telemetry_drains", shape=_TELEMETRY_SHAPE
        ),
        "heroku.get_telemetry_drain": _get(
            "/telemetry-drains/{telemetry_drain}",
            "telemetry_drain",
            shape=_TELEMETRY_SHAPE,
        ),
        "heroku.update_telemetry_drain": _Route(
            "PATCH",
            "/telemetry-drains/{telemetry_drain}",
            "telemetry_drain",
            build_body=_update_telemetry_body,
            shape=_TELEMETRY_SHAPE,
        ),
        "heroku.delete_telemetry_drain": _delete(
            "/telemetry-drains/{telemetry_drain}",
            "telemetry_drain",
            shape=_TELEMETRY_SHAPE,
        ),
        "heroku.list_app_webhooks": _list("/apps/{app}/webhooks", "webhooks"),
        "heroku.get_app_webhook": _get("/apps/{app}/webhooks/{webhook_id}", "webhook"),
        "heroku.create_app_webhook": _post(
            "/apps/{app}/webhooks",
            "webhook",
            "url",
            "include",
            "level",
            "secret",
            "authorization",
            required=("url", "include", "level"),
        ),
        "heroku.update_app_webhook": _patch(
            "/apps/{app}/webhooks/{webhook_id}",
            "webhook",
            "url",
            "include",
            "level",
            "secret",
            "authorization",
        ),
        "heroku.delete_app_webhook": _delete(
            "/apps/{app}/webhooks/{webhook_id}", "webhook"
        ),
        "heroku.list_app_webhook_deliveries": _list(
            "/apps/{app}/webhook-deliveries", "deliveries"
        ),
        "heroku.get_app_webhook_delivery": _get(
            "/apps/{app}/webhook-deliveries/{delivery_id}", "delivery"
        ),
        "heroku.list_app_webhook_events": _list("/apps/{app}/webhook-events", "events"),
        "heroku.get_app_webhook_event": _get(
            "/apps/{app}/webhook-events/{event_id}", "event"
        ),
    }
)


# ---- collaborators, account, billing and OAuth -----------------------------

_ACCOUNT_SHAPE = _each(
    lambda account: scrub.drop(account, ["sms_number", "two_factor_authentication"])
)


def _scrub_oauth_authorization(auth: dict) -> dict:
    # Authorizations echo live access/refresh token values and the grant code.
    out = dict(auth)
    for key in ("access_token", "refresh_token"):
        if isinstance(out.get(key), dict):
            out[key] = scrub.drop(out[key], ["token"])
    if isinstance(out.get("grant"), dict):
        out["grant"] = scrub.drop(out["grant"], ["code"])
    if isinstance(out.get("client"), dict):
        out["client"] = scrub.drop(out["client"], ["secret"])
    return out


# OAuth clients echo their client secret.
_OAUTH_CLIENT_SHAPE = _each(lambda client: scrub.drop(client, ["secret"]))
_OAUTH_AUTH_SHAPE = _each(_scrub_oauth_authorization)

_USER_PREFERENCE_KEYS = (
    "timezone",
    "default_organization",
    "dismissed_getting_started",
    "dismissed_github_banner",
    "dismissed_org_access_controls",
    "dismissed_org_wizard_notification",
    "dismissed_pipelines_banner",
    "dismissed_pipelines_github_banner",
    "dismissed_pipelines_github_banners",
    "dismissed_sms_banner",
)


def _user_preferences_body(params: dict) -> dict:
    picked = _pick(params, _USER_PREFERENCE_KEYS)
    return {k.replace("_", "-"): v for k, v in picked.items()}


_ROUTES.update(
    {
        "heroku.get_collaborator": _get(
            "/apps/{app}/collaborators/{collaborator}", "collaborator"
        ),
        "heroku.add_collaborator": _post(
            "/apps/{app}/collaborators",
            "collaborator",
            "user",
            "silent",
            required=("user",),
        ),
        "heroku.remove_collaborator": _delete(
            "/apps/{app}/collaborators/{collaborator}", "collaborator"
        ),
        "heroku.update_account": _patch(
            "/account",
            "account",
            "name",
            "allow_tracking",
            "beta",
            shape=_ACCOUNT_SHAPE,
        ),
        "heroku.get_user": _get("/users/{user}", "account", shape=_ACCOUNT_SHAPE),
        "heroku.update_user": _patch(
            "/users/{user}",
            "account",
            "name",
            "allow_tracking",
            "beta",
            shape=_ACCOUNT_SHAPE,
        ),
        "heroku.list_account_features": _list("/account/features", "features"),
        "heroku.get_account_feature": _get("/account/features/{feature}", "feature"),
        "heroku.update_account_feature": _patch(
            "/account/features/{feature}", "feature", "enabled", required=("enabled",)
        ),
        "heroku.list_keys": _list("/account/keys", "keys"),
        "heroku.get_key": _get("/account/keys/{key}", "key"),
        "heroku.get_rate_limits": _get("/account/rate-limits", "rate_limit"),
        "heroku.get_account_delinquency": _get("/account/delinquency", "delinquency"),
        "heroku.list_invoices": _list("/account/invoices", "invoices"),
        "heroku.get_invoice": _get("/account/invoices/{invoice}", "invoice"),
        "heroku.get_invoice_address": _get(
            "/account/invoice-address", "invoice_address"
        ),
        "heroku.update_invoice_address": _put(
            "/account/invoice-address",
            "invoice_address",
            "address_1",
            "address_2",
            "city",
            "state",
            "postal_code",
            "country",
            "other",
            "use_invoice_address",
        ),
        "heroku.list_credits": _list("/account/credits", "credits"),
        "heroku.get_credit": _get("/account/credits/{credit}", "credit"),
        "heroku.create_credit": _post(
            "/account/credits", "credit", "code1", "code2", required=("code1",)
        ),
        "heroku.get_user_preferences": _get("/users/~/preferences", "preferences"),
        "heroku.update_user_preferences": _Route(
            "PATCH",
            "/users/~/preferences",
            "preferences",
            build_body=_user_preferences_body,
        ),
        "heroku.list_oauth_authorizations": _list(
            "/oauth/authorizations", "authorizations", shape=_OAUTH_AUTH_SHAPE
        ),
        "heroku.get_oauth_authorization": _get(
            "/oauth/authorizations/{authorization_id}",
            "authorization",
            shape=_OAUTH_AUTH_SHAPE,
        ),
        "heroku.delete_oauth_authorization": _delete(
            "/oauth/authorizations/{authorization_id}",
            "authorization",
            shape=_OAUTH_AUTH_SHAPE,
        ),
        "heroku.list_oauth_clients": _list(
            "/oauth/clients", "clients", shape=_OAUTH_CLIENT_SHAPE
        ),
        "heroku.get_oauth_client": _get(
            "/oauth/clients/{client_id}", "client", shape=_OAUTH_CLIENT_SHAPE
        ),
        "heroku.update_oauth_client": _patch(
            "/oauth/clients/{client_id}",
            "client",
            "name",
            "redirect_uri",
            shape=_OAUTH_CLIENT_SHAPE,
        ),
        "heroku.delete_oauth_client": _delete(
            "/oauth/clients/{client_id}", "client", shape=_OAUTH_CLIENT_SHAPE
        ),
        "heroku.list_oauth_sessions": _list("/oauth/sessions", "sessions"),
        "heroku.get_oauth_session": _get("/oauth/sessions/{session_id}", "session"),
        "heroku.delete_oauth_session": _delete(
            "/oauth/sessions/{session_id}", "session"
        ),
        "heroku.revoke_oauth_token": _delete(
            "/oauth/tokens/{token_id}", "token", shape=_OAUTH_AUTH_SHAPE
        ),
    }
)


# ---- pipelines, review apps and CI -----------------------------------------


def _owner(params: dict) -> Optional[dict]:
    if not params.get("owner_id"):
        return None
    return {"id": params["owner_id"], "type": params.get("owner_type") or "team"}


def _create_pipeline_body(params: dict) -> dict:
    return _drop_none({"name": params["name"], "owner": _owner(params)})


def _promotion_body(params: dict) -> dict:
    targets = params["target_app_ids"]
    if not isinstance(targets, list) or not targets:
        raise ExecutionError(BAD_REQUEST, "target_app_ids must be a non-empty array")
    source = _drop_none(
        {
            "app": {"id": params["source_app_id"]},
            "release": _ref_id(params.get("source_release_id")),
        }
    )
    return {
        "pipeline": {"id": params["pipeline"]},
        "source": source,
        "targets": [{"app": {"id": app_id}} for app_id in targets],
    }


def _pipeline_transfer_body(params: dict) -> dict:
    return {
        "pipeline": {"id": params["pipeline"]},
        "new_owner": {"id": params["owner_id"], "type": params["owner_type"]},
    }


def _pipeline_config_vars_body(params: dict) -> dict:
    vars_payload = params["vars"]
    if not isinstance(vars_payload, dict):
        raise ExecutionError(BAD_REQUEST, "vars must be an object")
    return vars_payload


def _review_app_body(params: dict) -> dict:
    body = _pick(
        params, ("branch", "pipeline", "pr_number", "environment", "fork_repo_id")
    )
    body["source_blob"] = _drop_none(
        {"url": params["source_url"], "version": params.get("source_version")}
    )
    return body


_REVIEW_APP_CONFIG_KEYS = (
    "automatic_review_apps",
    "destroy_stale_apps",
    "stale_days",
    "wait_for_ci",
    "base_name",
)


def _review_app_config_body(params: dict) -> dict:
    body = _pick(params, ("repo", *_REVIEW_APP_CONFIG_KEYS))
    if params.get("deploy_target_id"):
        body["deploy_target"] = {
            "id": params["deploy_target_id"],
            "type": params.get("deploy_target_type") or "region",
        }
    return body


_ROUTES.update(
    {
        "heroku.list_pipelines": _list("/pipelines", "pipelines"),
        "heroku.get_pipeline": _get("/pipelines/{pipeline}", "pipeline"),
        "heroku.create_pipeline": _Route(
            "POST",
            "/pipelines",
            "pipeline",
            required=("name",),
            build_body=_create_pipeline_body,
        ),
        "heroku.update_pipeline": _patch(
            "/pipelines/{pipeline}", "pipeline", "name", required=("name",)
        ),
        "heroku.delete_pipeline": _delete("/pipelines/{pipeline}", "pipeline"),
        "heroku.transfer_pipeline": _Route(
            "POST",
            "/pipeline-transfers",
            "transfer",
            required=("pipeline", "owner_id", "owner_type"),
            build_body=_pipeline_transfer_body,
        ),
        "heroku.get_pipeline_stack": _get(
            "/pipelines/{pipeline}/pipeline-stack", "stack"
        ),
        "heroku.list_pipeline_couplings": _list("/pipeline-couplings", "couplings"),
        "heroku.list_pipeline_couplings_for_pipeline": _list(
            "/pipelines/{pipeline}/pipeline-couplings", "couplings"
        ),
        "heroku.list_my_pipeline_couplings": _list(
            "/users/~/pipeline-couplings", "couplings"
        ),
        "heroku.get_pipeline_coupling": _get(
            "/pipeline-couplings/{coupling}", "coupling"
        ),
        "heroku.get_app_pipeline_coupling": _get(
            "/apps/{app}/pipeline-couplings", "coupling"
        ),
        "heroku.create_pipeline_coupling": _post(
            "/pipeline-couplings",
            "coupling",
            "app",
            "pipeline",
            "stage",
            required=("app", "pipeline", "stage"),
        ),
        "heroku.update_pipeline_coupling": _patch(
            "/pipeline-couplings/{coupling}", "coupling", "stage", required=("stage",)
        ),
        "heroku.delete_pipeline_coupling": _delete(
            "/pipeline-couplings/{coupling}", "coupling"
        ),
        "heroku.list_pipeline_latest_builds": _list(
            "/pipelines/{pipeline}/latest-builds", "builds"
        ),
        "heroku.list_pipeline_latest_deployments": _list(
            "/pipelines/{pipeline}/latest-deployments", "deployments"
        ),
        "heroku.list_pipeline_latest_releases": _list(
            "/pipelines/{pipeline}/latest-releases", "releases"
        ),
        "heroku.create_pipeline_promotion": _Route(
            "POST",
            "/pipeline-promotions",
            "promotion",
            required=("pipeline", "source_app_id", "target_app_ids"),
            build_body=_promotion_body,
        ),
        "heroku.get_pipeline_promotion": _get(
            "/pipeline-promotions/{promotion_id}", "promotion"
        ),
        "heroku.list_pipeline_promotion_targets": _list(
            "/pipeline-promotions/{promotion_id}/promotion-targets", "targets"
        ),
        # Pipeline stage config vars are app secrets for CI and review apps.
        "heroku.get_pipeline_config_vars": _get(
            "/pipelines/{pipeline}/stage/{stage}/config-vars",
            "config_vars",
            shape=_mask_config_vars,
        ),
        "heroku.update_pipeline_config_vars": _Route(
            "PATCH",
            "/pipelines/{pipeline}/stage/{stage}/config-vars",
            "config_vars",
            required=("vars",),
            build_body=_pipeline_config_vars_body,
            shape=_mask_config_vars,
        ),
        "heroku.list_review_apps": _list(
            "/pipelines/{pipeline}/review-apps", "review_apps"
        ),
        "heroku.get_review_app": _get("/review-apps/{review_app_id}", "review_app"),
        "heroku.get_app_review_app": _get("/apps/{app}/review-app", "review_app"),
        "heroku.create_review_app": _Route(
            "POST",
            "/review-apps",
            "review_app",
            required=("branch", "pipeline", "source_url"),
            build_body=_review_app_body,
        ),
        "heroku.delete_review_app": _delete(
            "/review-apps/{review_app_id}", "review_app"
        ),
        "heroku.get_review_app_config": _get(
            "/pipelines/{pipeline}/review-app-config", "review_app_config"
        ),
        "heroku.enable_review_app_config": _Route(
            "POST",
            "/pipelines/{pipeline}/review-app-config",
            "review_app_config",
            required=("repo",),
            build_body=_review_app_config_body,
        ),
        "heroku.update_review_app_config": _Route(
            "PATCH",
            "/pipelines/{pipeline}/review-app-config",
            "review_app_config",
            build_body=_review_app_config_body,
        ),
        "heroku.disable_review_app_config": _delete(
            "/pipelines/{pipeline}/review-app-config", "review_app_config"
        ),
        "heroku.create_test_run": _post(
            "/test-runs",
            "test_run",
            "commit_branch",
            "commit_message",
            "commit_sha",
            "pipeline",
            "source_blob_url",
            "debug",
            "organization",
            required=(
                "commit_branch",
                "commit_message",
                "commit_sha",
                "pipeline",
                "source_blob_url",
            ),
        ),
        "heroku.get_test_run": _get("/test-runs/{test_run_id}", "test_run"),
        "heroku.update_test_run": _patch(
            "/test-runs/{test_run_id}",
            "test_run",
            "status",
            "message",
            required=("status", "message"),
        ),
        "heroku.list_pipeline_test_runs": _list(
            "/pipelines/{pipeline}/test-runs", "test_runs"
        ),
        "heroku.get_pipeline_test_run": _get(
            "/pipelines/{pipeline}/test-runs/{number}", "test_run"
        ),
        "heroku.list_test_cases": _list(
            "/test-runs/{test_run_id}/test-cases", "test_cases"
        ),
        "heroku.list_test_nodes": _list(
            "/test-runs/{test_run_id}/test-nodes", "test_nodes"
        ),
    }
)


# ---- enterprise accounts ---------------------------------------------------

_ROUTES.update(
    {
        "heroku.list_enterprise_accounts": _list(
            "/enterprise-accounts", "enterprise_accounts"
        ),
        "heroku.get_enterprise_account": _get(
            "/enterprise-accounts/{enterprise_account}", "enterprise_account"
        ),
        "heroku.update_enterprise_account": _patch(
            "/enterprise-accounts/{enterprise_account}",
            "enterprise_account",
            "name",
            "required_email_domains",
        ),
        "heroku.list_enterprise_members": _list(
            "/enterprise-accounts/{enterprise_account}/members", "members"
        ),
        "heroku.add_enterprise_member": _post(
            "/enterprise-accounts/{enterprise_account}/members",
            "member",
            "user",
            "permissions",
            "federated",
            required=("user", "permissions"),
        ),
        "heroku.update_enterprise_member": _patch(
            "/enterprise-accounts/{enterprise_account}/members/{member}",
            "member",
            "permissions",
            required=("permissions",),
        ),
        "heroku.remove_enterprise_member": _delete(
            "/enterprise-accounts/{enterprise_account}/members/{member}", "member"
        ),
        "heroku.get_enterprise_daily_usage": _get(
            "/enterprise-accounts/{enterprise_account}/usage/daily",
            "usage",
            query=("start", "end"),
            required=("start",),
        ),
        "heroku.get_enterprise_monthly_usage": _get(
            "/enterprise-accounts/{enterprise_account}/usage/monthly",
            "usage",
            query=("start", "end"),
            required=("start",),
        ),
        "heroku.list_enterprise_archives": _list(
            "/enterprise-accounts/{enterprise_account}/archives", "archives"
        ),
        "heroku.get_enterprise_archive": _get(
            "/enterprise-accounts/{enterprise_account}/archives/{year}/{month}",
            "archive",
        ),
        "heroku.list_enterprise_events": _list(
            "/enterprise-accounts/{enterprise_account}/events",
            "events",
            query=("day", "order", "actor", "action", "type"),
        ),
    }
)


# ---- teams -----------------------------------------------------------------

_ROUTES.update(
    {
        "heroku.list_teams": _list("/teams", "teams"),
        "heroku.get_team": _get("/teams/{team}", "team"),
        "heroku.create_team": _post("/teams", "team", "name", required=("name",)),
        "heroku.update_team": _patch("/teams/{team}", "team", "name", "default"),
        "heroku.delete_team": _delete("/teams/{team}", "team"),
        "heroku.list_enterprise_teams": _list(
            "/enterprise-accounts/{enterprise_account}/teams", "teams"
        ),
        "heroku.create_enterprise_team": _post(
            "/enterprise-accounts/{enterprise_account}/teams",
            "team",
            "name",
            required=("name",),
        ),
        "heroku.list_team_apps": _list("/teams/{team}/apps", "apps"),
        "heroku.create_team_app": _post(
            "/teams/apps",
            "app",
            "name",
            "team",
            "region",
            "space",
            "stack",
            "locked",
            "personal",
            "internal_routing",
        ),
        "heroku.get_team_app": _get("/teams/apps/{app}", "app"),
        "heroku.lock_team_app": _patch(
            "/teams/apps/{app}", "app", "locked", required=("locked",)
        ),
        "heroku.transfer_team_app": _patch(
            "/teams/apps/{app}", "app", "owner", required=("owner",)
        ),
        "heroku.list_team_app_collaborators": _list(
            "/teams/apps/{app}/collaborators", "collaborators"
        ),
        "heroku.get_team_app_collaborator": _get(
            "/teams/apps/{app}/collaborators/{collaborator}", "collaborator"
        ),
        "heroku.add_team_app_collaborator": _post(
            "/teams/apps/{app}/collaborators",
            "collaborator",
            "user",
            "permissions",
            "silent",
            required=("user",),
        ),
        "heroku.update_team_app_collaborator": _patch(
            "/teams/apps/{app}/collaborators/{collaborator}",
            "collaborator",
            "permissions",
            required=("permissions",),
        ),
        "heroku.remove_team_app_collaborator": _delete(
            "/teams/apps/{app}/collaborators/{collaborator}", "collaborator"
        ),
        "heroku.list_team_app_permissions": _list("/teams/permissions", "permissions"),
        "heroku.list_team_members": _list("/teams/{team}/members", "members"),
        "heroku.add_team_member": _post(
            "/teams/{team}/members",
            "member",
            "email",
            "role",
            "federated",
            required=("email", "role"),
        ),
        "heroku.set_team_member": _put(
            "/teams/{team}/members",
            "member",
            "email",
            "role",
            "federated",
            required=("email", "role"),
        ),
        "heroku.update_team_member": _patch(
            "/teams/{team}/members",
            "member",
            "email",
            "role",
            "federated",
            required=("email", "role"),
        ),
        "heroku.remove_team_member": _delete(
            "/teams/{team}/members/{member}", "member"
        ),
        "heroku.list_team_member_apps": _list(
            "/teams/{team}/members/{member}/apps", "apps"
        ),
        "heroku.list_team_invitations": _list(
            "/teams/{team}/invitations", "invitations"
        ),
        "heroku.create_team_invitation": _put(
            "/teams/{team}/invitations",
            "invitation",
            "email",
            "role",
            required=("email", "role"),
        ),
        "heroku.revoke_team_invitation": _delete(
            "/teams/{team}/invitations/{invitation}", "invitation"
        ),
        "heroku.get_team_invitation": _get(
            "/teams/invitations/{invitation_token}", "invitation"
        ),
        "heroku.accept_team_invitation": _post(
            "/teams/invitations/{invitation_token}/accept", "member"
        ),
        "heroku.list_team_invoices": _list("/teams/{team}/invoices", "invoices"),
        "heroku.get_team_invoice": _get("/teams/{team}/invoices/{invoice}", "invoice"),
        "heroku.get_team_daily_usage": _get(
            "/teams/{team}/usage/daily",
            "usage",
            query=("start", "end"),
            required=("start",),
        ),
        "heroku.get_team_monthly_usage": _get(
            "/teams/{team}/usage/monthly",
            "usage",
            query=("start", "end"),
            required=("start",),
        ),
        "heroku.get_team_delinquency": _get("/teams/{team}/delinquency", "delinquency"),
        "heroku.list_team_features": _list("/teams/{team}/features", "features"),
        "heroku.get_team_feature": _get("/teams/{team}/features/{feature}", "feature"),
        "heroku.get_team_preferences": _get("/teams/{team}/preferences", "preferences"),
        "heroku.update_team_preferences": _Route(
            "PATCH",
            "/teams/{team}/preferences",
            "preferences",
            required=("addons_controls",),
            build_body=lambda p: {"addons-controls": p["addons_controls"]},
        ),
        "heroku.list_team_spaces": _list("/teams/{team}/spaces", "spaces"),
        "heroku.list_team_permissions": _list(
            "/teams/{team}/permissions", "permissions"
        ),
        "heroku.list_team_identity_providers": _list(
            "/teams/{team}/identity-providers", "identity_providers"
        ),
        "heroku.create_team_identity_provider": _post(
            "/teams/{team}/identity-providers",
            "identity_provider",
            "certificate",
            "entity_id",
            "sso_target_url",
            "slo_target_url",
            required=("certificate", "entity_id", "sso_target_url"),
        ),
        "heroku.update_team_identity_provider": _patch(
            "/teams/{team}/identity-providers/{identity_provider}",
            "identity_provider",
            "certificate",
            "entity_id",
            "sso_target_url",
            "slo_target_url",
        ),
        "heroku.delete_team_identity_provider": _delete(
            "/teams/{team}/identity-providers/{identity_provider}", "identity_provider"
        ),
        "heroku.list_team_addons": _list("/teams/{team}/addons", "addons"),
        "heroku.list_team_allowed_addon_services": _list(
            "/teams/{team}/allowed-addon-services", "allowed_addon_services"
        ),
        "heroku.add_team_allowed_addon_service": _post(
            "/teams/{team}/allowed-addon-services",
            "allowed_addon_services",
            "addon_service",
            required=("addon_service",),
        ),
        "heroku.remove_team_allowed_addon_service": _delete(
            "/teams/{team}/allowed-addon-services/{allowed_addon_service}",
            "allowed_addon_service",
        ),
        "heroku.list_team_pipeline_couplings": _list(
            "/teams/{team}/pipeline-couplings", "couplings"
        ),
        "heroku.list_team_generations": _list(
            "/teams/{team}/available-generations", "generations"
        ),
    }
)


# ---- private spaces and networking -----------------------------------------


def _scrub_vpn_connection(vpn: dict) -> dict:
    tunnels = vpn.get("tunnels")
    if not isinstance(tunnels, list):
        return vpn
    # Each tunnel echoes its IPsec pre-shared key.
    return {**vpn, "tunnels": [scrub.drop(t, ["pre_shared_key"]) for t in tunnels]}


def _space_member_permissions_body(params: dict) -> dict:
    names = params["permissions"]
    if not isinstance(names, list):
        raise ExecutionError(BAD_REQUEST, "permissions must be an array")
    return {"permissions": [{"name": name} for name in names]}


def _inbound_rules_body(params: dict) -> dict:
    rules = params["rules"]
    if not isinstance(rules, list):
        raise ExecutionError(BAD_REQUEST, "rules must be an array")
    return {"rules": rules}


_VPN_SHAPE = _each(_scrub_vpn_connection)

_ROUTES.update(
    {
        "heroku.list_spaces": _list("/spaces", "spaces"),
        "heroku.get_space": _get("/spaces/{space}", "space"),
        "heroku.create_space": _post(
            "/spaces",
            "space",
            "name",
            "team",
            "region",
            "shield",
            "cidr",
            "data_cidr",
            "log_drain_url",
            "generation",
            required=("name", "team"),
        ),
        "heroku.update_space": _patch(
            "/spaces/{space}", "space", "name", required=("name",)
        ),
        "heroku.delete_space": _delete("/spaces/{space}", "space"),
        "heroku.transfer_space": _post(
            "/spaces/{space}/transfer", "space", "new_owner", required=("new_owner",)
        ),
        "heroku.list_space_members": _list("/spaces/{space}/members", "members"),
        "heroku.get_space_member": _get("/spaces/{space}/members/{user}", "member"),
        "heroku.update_space_member": _Route(
            "PATCH",
            "/spaces/{space}/members/{user}",
            "member",
            required=("permissions",),
            build_body=_space_member_permissions_body,
        ),
        "heroku.get_space_nat": _get("/spaces/{space}/nat", "nat"),
        "heroku.get_space_topology": _get("/spaces/{space}/topology", "topology"),
        "heroku.get_space_inbound_ruleset": _get(
            "/spaces/{space}/inbound-ruleset", "inbound_ruleset"
        ),
        "heroku.list_space_inbound_rulesets": _list(
            "/spaces/{space}/inbound-rulesets", "inbound_rulesets"
        ),
        "heroku.get_space_inbound_ruleset_version": _get(
            "/spaces/{space}/inbound-rulesets/{ruleset_id}", "inbound_ruleset"
        ),
        "heroku.update_space_inbound_ruleset": _Route(
            "PUT",
            "/spaces/{space}/inbound-ruleset",
            "inbound_ruleset",
            required=("rules",),
            build_body=_inbound_rules_body,
        ),
        "heroku.get_space_peering_info": _get(
            "/spaces/{space}/peering-info", "peering_info"
        ),
        "heroku.list_space_peerings": _list("/spaces/{space}/peerings", "peerings"),
        "heroku.get_space_peering": _get(
            "/spaces/{space}/peerings/{pcx_id}", "peering"
        ),
        "heroku.accept_space_peering": _post(
            "/spaces/{space}/peerings/{pcx_id}/actions/accept", "peering"
        ),
        "heroku.delete_space_peering": _delete(
            "/spaces/{space}/peerings/{pcx_id}", "peering"
        ),
        "heroku.list_vpn_connections": _list(
            "/spaces/{space}/vpn-connections", "vpn_connections", shape=_VPN_SHAPE
        ),
        "heroku.get_vpn_connection": _get(
            "/spaces/{space}/vpn-connections/{vpn_connection}",
            "vpn_connection",
            shape=_VPN_SHAPE,
        ),
        "heroku.create_vpn_connection": _post(
            "/spaces/{space}/vpn-connections",
            "vpn_connection",
            "name",
            "public_ip",
            "routable_cidrs",
            required=("name", "public_ip", "routable_cidrs"),
            shape=_VPN_SHAPE,
        ),
        "heroku.update_vpn_connection": _patch(
            "/spaces/{space}/vpn-connections/{vpn_connection}",
            "vpn_connection",
            "routable_cidrs",
            required=("routable_cidrs",),
            shape=_VPN_SHAPE,
        ),
        "heroku.delete_vpn_connection": _delete(
            "/spaces/{space}/vpn-connections/{vpn_connection}",
            "vpn_connection",
            shape=_VPN_SHAPE,
        ),
        "heroku.list_space_telemetry_drains": _list(
            "/spaces/{space}/telemetry-drains",
            "telemetry_drains",
            shape=_TELEMETRY_SHAPE,
        ),
    }
)
