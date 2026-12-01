"""Home Assistant connector adapter — pure business logic, no gRPC/proto.

Talks to a user's self-hosted Home Assistant instance via the REST API at
``{instance_url}/api``. Auth is a Long-Lived Access Token (LLAT) minted from
the HA user profile (``<your HA URL>/profile`` → "Long-Lived Access Tokens").
Adapter sends ``Authorization: Bearer <llat>`` on every call.

SSRF: instance URL is user-supplied. The platform-wide SSRF wrapper
(spec: ``_platform-changes.md`` §4) is not yet in the shared HTTPClient, so
``_validate_instance_url`` enforces the rules locally — https-only,
deny-list of cloud-metadata / loopback / link-local hosts, host
re-resolution at request time (defeats DNS rebinding), and we disable
HTTP-level redirects so a 30x response can't bounce us into the deny-list
after the initial host check.

Capability map mirrors ``../docs/home_assistant.md``.

HA REST docs: https://developers.home-assistant.io/docs/api/rest/
"""

from __future__ import annotations

import ipaddress
import re
import socket
from functools import partial
from typing import Any
from urllib.parse import quote, urlparse

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    NOT_FOUND,
    UPSTREAM_ERROR,
    probe_verify,
)

API_PATH = "/api"
_DATETIME_RE = re.compile(
    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})"
)

# Hostnames that resolve to cloud-metadata or loopback services. The IP
# deny-list catches resolved addresses; this catches direct hits and
# common typos before DNS even runs.
DENY_HOSTS = frozenset(
    {
        "metadata.google.internal",
        "metadata.goog",
        "localhost",
        "ip6-localhost",
        "ip6-loopback",
    }
)


class HomeAssistantAdapter:
    def __init__(self):
        self._http_factory = lambda base_url, session=None: HTTPClient(
            base_url=base_url, session=session
        )
        # Hook for tests to stub DNS resolution.
        self._resolve_host = socket.getaddrinfo

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "home_assistant.get_config", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "home_assistant.api_status": self._api_status,
            "home_assistant.get_config": self._get_config,
            "home_assistant.list_states": self._list_states,
            "home_assistant.list_entities": self._list_entities,
            "home_assistant.get_state": self._get_state,
            "home_assistant.set_state": self._set_state,
            "home_assistant.list_services": self._list_services,
            "home_assistant.call_service": self._call_service,
            "home_assistant.list_areas": self._list_areas,
            "home_assistant.list_devices": self._list_devices,
            "home_assistant.get_history": self._get_history,
            "home_assistant.get_logbook": self._get_logbook,
            "home_assistant.list_events": self._list_events,
            "home_assistant.fire_event": self._fire_event,
            "home_assistant.render_template": self._render_template,
            "home_assistant.check_config": self._check_config,
            "home_assistant.reload_core_config": self._reload_core_config,
            "home_assistant.restart": self._restart,
            "home_assistant.list_calendars": self._list_calendars,
            "home_assistant.list_calendar_events": self._list_calendar_events,
            "home_assistant.get_error_log": self._get_error_log,
            "home_assistant.list_scenes": self._list_scenes,
            "home_assistant.activate_scene": self._activate_scene,
            "home_assistant.list_automations": self._list_automations,
            "home_assistant.trigger_automation": self._trigger_automation,
            "home_assistant.list_scripts": self._list_scripts,
            "home_assistant.run_script": self._run_script,
            "home_assistant.get_core_state": self._get_core_state,
            "home_assistant.list_components": self._list_components,
            "home_assistant.delete_state": self._delete_state,
            "home_assistant.handle_intent": self._handle_intent,
            "home_assistant.process_conversation": self._process_conversation,
            "home_assistant.get_tts_url": self._get_tts_url,
            "home_assistant.trigger_webhook": self._trigger_webhook,
            "home_assistant.list_shopping_list_items": self._list_shopping_list_items,
            "home_assistant.add_shopping_list_item": self._add_shopping_list_item,
            "home_assistant.update_shopping_list_item": (
                self._update_shopping_list_item
            ),
            "home_assistant.clear_completed_shopping_list_items": (
                self._clear_completed_shopping_list_items
            ),
            "home_assistant.list_todo_lists": self._list_todo_lists,
            "home_assistant.list_todo_items": self._list_todo_items,
            "home_assistant.add_todo_item": self._add_todo_item,
            "home_assistant.update_todo_item": self._update_todo_item,
            "home_assistant.remove_todo_item": self._remove_todo_item,
            "home_assistant.remove_completed_todo_items": (
                self._remove_completed_todo_items
            ),
            "home_assistant.get_weather_forecast": self._get_weather_forecast,
            "home_assistant.create_calendar_event": self._create_calendar_event,
            "home_assistant.send_notification": self._send_notification,
            "home_assistant.list_config_entries": self._list_config_entries,
            "home_assistant.reload_config_entry": self._reload_config_entry,
            "home_assistant.delete_config_entry": self._delete_config_entry,
            "home_assistant.list_config_flow_handlers": (
                self._list_config_flow_handlers
            ),
            "home_assistant.get_diagnostics": self._get_diagnostics,
        }
        for kind in _FLOW_PATHS:
            handlers[f"home_assistant.start_{kind}_flow"] = partial(
                self._start_flow, kind
            )
            handlers[f"home_assistant.get_{kind}_flow"] = partial(self._get_flow, kind)
            handlers[f"home_assistant.submit_{kind}_flow_step"] = partial(
                self._submit_flow_step, kind
            )
            handlers[f"home_assistant.abort_{kind}_flow"] = partial(
                self._abort_flow, kind
            )
        for kind, id_name in _CONFIG_EDITORS.items():
            handlers[f"home_assistant.get_{kind}_config"] = partial(
                self._get_editor_config, kind, id_name
            )
            handlers[f"home_assistant.save_{kind}_config"] = partial(
                self._save_editor_config, kind, id_name
            )
            handlers[f"home_assistant.delete_{kind}_config"] = partial(
                self._delete_editor_config, kind, id_name
            )
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # ---- Credentials / HTTP ------------------------------------------------

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        instance = (credentials.get("instance_url") or "").rstrip("/")
        if not instance:
            raise ExecutionError(BAD_REQUEST, "missing instance_url in credentials")
        token = credentials.get("long_lived_access_token") or credentials.get(
            "access_token"
        )
        if not token:
            raise ExecutionError(
                BAD_REQUEST, "missing long_lived_access_token in credentials"
            )
        self._validate_instance_url(instance)
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        return self._http_factory(f"{instance}{API_PATH}"), headers

    def _validate_instance_url(self, instance: str) -> None:
        parsed = urlparse(instance)
        if parsed.scheme != "https":
            raise ExecutionError(
                BAD_REQUEST,
                "instance_url must use https:// (http is not allowed)",
            )
        host = (parsed.hostname or "").lower()
        if not host:
            raise ExecutionError(BAD_REQUEST, "instance_url has no host")
        if host in DENY_HOSTS:
            raise ExecutionError(
                BAD_REQUEST, f"instance_url host {host!r} is not allowed"
            )
        # Resolve at request time (defeats DNS rebinding) and reject if any
        # resolved address is in a dangerous range. See specs/connectors/
        # _platform-changes.md §4 for the deny-list rationale.
        try:
            infos = self._resolve_host(host, None)
        except OSError as exc:
            raise ExecutionError(
                BAD_REQUEST, f"cannot resolve instance_url host: {exc}"
            ) from exc
        for info in infos:
            addr = info[4][0]
            try:
                ip = ipaddress.ip_address(addr)
            except ValueError:
                continue
            if _is_denied_ip(ip):
                raise ExecutionError(
                    BAD_REQUEST,
                    f"instance_url resolves to disallowed address {addr}",
                )

    # ---- Helpers -----------------------------------------------------------

    def _get_json(
        self, credentials: dict, path: str, params: dict | None = None
    ) -> Any:
        http, headers = self._http(credentials)
        kwargs: dict[str, Any] = {"headers": headers, "allow_redirects": False}
        if params:
            kwargs["params"] = {k: v for k, v in params.items() if v is not None}
        return http.get_json(path, **kwargs)

    def _post_json(
        self,
        credentials: dict,
        path: str,
        body: dict | None = None,
        params: dict | None = None,
    ) -> Any:
        http, headers = self._http(credentials)
        headers = {**headers, "Content-Type": "application/json"}
        kwargs: dict[str, Any] = {
            "headers": headers,
            "json": body if body is not None else {},
            "allow_redirects": False,
        }
        if params:
            kwargs["params"] = {k: v for k, v in params.items() if v is not None}
        resp = http.post(path, **kwargs)
        if not resp.content:
            return {}
        try:
            return resp.json()
        except ValueError:
            # HA endpoints occasionally return plain text (e.g. /api/template).
            # Surface it as `raw` so the caller still sees the body.
            return {"raw": resp.text}

    def _delete_json(self, credentials: dict, path: str) -> Any:
        http, headers = self._http(credentials)
        resp = http.delete(path, headers=headers, allow_redirects=False)
        if not resp.content:
            return {}
        try:
            return resp.json()
        except ValueError:
            return {"raw": resp.text}

    def _get_text(self, credentials: dict, path: str) -> str:
        http, headers = self._http(credentials)
        resp = http.get(path, headers=headers, allow_redirects=False)
        return resp.text

    # ---- Core read endpoints -----------------------------------------------

    def _api_status(self, params: dict, credentials: dict) -> dict:
        # GET /api/ returns {"message": "API running."}, passed through unchanged.
        payload = self._get_json(credentials, "/")
        if isinstance(payload, dict):
            return payload
        return {"message": str(payload)}

    def _get_config(self, params: dict, credentials: dict) -> dict:
        payload = self._get_json(credentials, "/config")
        return payload if isinstance(payload, dict) else {}

    def _list_states(self, params: dict, credentials: dict) -> dict:
        payload = self._get_json(credentials, "/states")
        if not isinstance(payload, list):
            return {"states": []}
        return {"states": payload}

    def _list_entities(self, params: dict, credentials: dict) -> dict:
        # Projection of /states — returns only the entity id, friendly name,
        # and domain. Drives the entity dropdown resolver.
        domain_filter = params.get("domain")
        payload = self._get_json(credentials, "/states")
        if not isinstance(payload, list):
            return {"entities": []}
        entities = []
        for state in payload:
            if not isinstance(state, dict):
                continue
            entity_id = state.get("entity_id")
            if not entity_id or "." not in entity_id:
                continue
            domain = entity_id.split(".", 1)[0]
            if domain_filter and domain != domain_filter:
                continue
            attrs = state.get("attributes") or {}
            entities.append(
                {
                    "entity_id": entity_id,
                    "friendly_name": attrs.get("friendly_name") or entity_id,
                    "domain": domain,
                }
            )
        return {"entities": entities}

    def _get_state(self, params: dict, credentials: dict) -> dict:
        entity_id = _required(params, "entity_id")
        _safe_segment("entity_id", entity_id)
        payload = self._get_json(credentials, f"/states/{quote(entity_id, safe='._-')}")
        return payload if isinstance(payload, dict) else {}

    def _set_state(self, params: dict, credentials: dict) -> dict:
        entity_id = _required(params, "entity_id")
        _safe_segment("entity_id", entity_id)
        state = _required(params, "state")
        body: dict[str, Any] = {"state": state}
        if params.get("attributes") is not None:
            body["attributes"] = params["attributes"]
        if params.get("force_update") is not None:
            body["force_update"] = bool(params["force_update"])
        payload = self._post_json(
            credentials, f"/states/{quote(entity_id, safe='._-')}", body=body
        )
        return payload if isinstance(payload, dict) else {}

    # ---- Services ----------------------------------------------------------

    def _list_services(self, params: dict, credentials: dict) -> dict:
        # HA returns a list of {"domain": "...", "services": {...}}.
        payload = self._get_json(credentials, "/services")
        if not isinstance(payload, list):
            return {"domains": []}
        return {"domains": payload}

    def _call_service(self, params: dict, credentials: dict) -> dict:
        domain = _path_id(params, "domain")
        service = _path_id(params, "service")
        body: dict[str, Any] = {}
        target = params.get("target")
        if target is not None:
            if not isinstance(target, dict):
                raise ExecutionError(BAD_REQUEST, "target must be an object")
            body["target"] = target
        service_data = params.get("service_data")
        if service_data is not None:
            if not isinstance(service_data, dict):
                raise ExecutionError(BAD_REQUEST, "service_data must be an object")
            # Newer HA accepts the data inline alongside target. Both shapes
            # work; we merge service_data at the top level to support older
            # integrations that still expect that.
            body.update(service_data)
        return self._service(
            credentials,
            domain,
            service,
            body,
            return_response=bool(params.get("return_response")),
        )

    def _service(
        self,
        credentials: dict,
        domain: str,
        service: str,
        body: dict,
        return_response: bool = False,
    ) -> dict:
        query = {"return_response": ""} if return_response else None
        payload = self._post_json(
            credentials, f"/services/{domain}/{service}", body=body, params=query
        )
        if isinstance(payload, list):
            return {"changed_states": payload}
        if isinstance(payload, dict):
            return payload
        return {"changed_states": []}

    # ---- Registries (REST only — websocket fallback is deferred) -----------

    def _list_areas(self, params: dict, credentials: dict) -> dict:
        # HA 2024.4+ added /api/config/area_registry/list. Older instances
        # return 404; surface that as BAD_REQUEST with an upgrade hint so
        # the operator knows the failure isn't a missing area.
        try:
            payload = self._get_json(credentials, "/config/area_registry/list")
        except ExecutionError as exc:
            if exc.code == NOT_FOUND:
                raise ExecutionError(
                    BAD_REQUEST,
                    "list_areas requires Home Assistant 2024.4+ "
                    "(websocket fallback is not yet implemented)",
                ) from exc
            raise
        if not isinstance(payload, list):
            return {"areas": []}
        return {"areas": payload}

    def _list_devices(self, params: dict, credentials: dict) -> dict:
        try:
            payload = self._get_json(credentials, "/config/device_registry/list")
        except ExecutionError as exc:
            if exc.code == NOT_FOUND:
                raise ExecutionError(
                    BAD_REQUEST,
                    "list_devices requires Home Assistant 2024.4+ "
                    "(websocket fallback is not yet implemented)",
                ) from exc
            raise
        if not isinstance(payload, list):
            return {"devices": []}
        return {"devices": payload}

    # ---- History / Logbook -------------------------------------------------

    def _get_history(self, params: dict, credentials: dict) -> dict:
        entity_ids = _required(params, "entity_ids")
        if not isinstance(entity_ids, list) or not entity_ids:
            raise ExecutionError(
                BAD_REQUEST, "entity_ids must be a non-empty array of strings"
            )
        start = _datetime(params, "start")
        query: dict[str, Any] = {
            "filter_entity_id": ",".join(str(e) for e in entity_ids),
        }
        if params.get("end") is not None:
            query["end_time"] = params["end"]
        if params.get("minimal_response", True):
            query["minimal_response"] = ""
        if params.get("no_attributes", True):
            query["no_attributes"] = ""
        if params.get("significant_changes_only") is False:
            query["significant_changes_only"] = "0"
        if params.get("skip_initial_state"):
            query["skip_initial_state"] = ""
        payload = self._get_json(
            credentials,
            f"/history/period/{quote(str(start), safe=':-.')}",
            params=query,
        )
        if not isinstance(payload, list):
            return {"series": []}
        return {"series": payload}

    def _get_logbook(self, params: dict, credentials: dict) -> dict:
        start = _datetime(params, "start")
        query: dict[str, Any] = {}
        if params.get("end") is not None:
            query["end_time"] = params["end"]
        if params.get("entity_id"):
            query["entity"] = params["entity_id"]
        if params.get("period") is not None:
            query["period"] = params["period"]
        if params.get("context_id"):
            if params.get("entity_id"):
                raise ExecutionError(
                    BAD_REQUEST, "context_id cannot be combined with entity_id"
                )
            query["context_id"] = params["context_id"]
        payload = self._get_json(
            credentials, f"/logbook/{quote(str(start), safe=':-.')}", params=query
        )
        if not isinstance(payload, list):
            return {"items": []}
        return {"items": payload}

    # ---- Events ------------------------------------------------------------

    def _list_events(self, params: dict, credentials: dict) -> dict:
        payload = self._get_json(credentials, "/events")
        if not isinstance(payload, list):
            return {"events": []}
        return {"events": payload}

    def _fire_event(self, params: dict, credentials: dict) -> dict:
        event_type = _path_id(params, "event_type")
        event_data = params.get("event_data") or {}
        if not isinstance(event_data, dict):
            raise ExecutionError(BAD_REQUEST, "event_data must be an object")
        payload = self._post_json(credentials, f"/events/{event_type}", body=event_data)
        return payload if isinstance(payload, dict) else {"message": "Event fired."}

    # ---- Templates / Config ------------------------------------------------

    def _render_template(self, params: dict, credentials: dict) -> dict:
        template = _required(params, "template")
        http, headers = self._http(credentials)
        # /api/template returns plain text, not JSON. Use raw post + text.
        resp = http.post(
            "/template",
            json={"template": template},
            headers={**headers, "Content-Type": "application/json"},
            allow_redirects=False,
        )
        return {"rendered": resp.text}

    def _check_config(self, params: dict, credentials: dict) -> dict:
        payload = self._post_json(credentials, "/config/core/check_config")
        return payload if isinstance(payload, dict) else {}

    def _reload_core_config(self, params: dict, credentials: dict) -> dict:
        payload = self._post_json(
            credentials, "/services/homeassistant/reload_core_config"
        )
        if isinstance(payload, list):
            return {"changed_states": payload}
        return payload if isinstance(payload, dict) else {"changed_states": []}

    def _restart(self, params: dict, credentials: dict) -> dict:
        try:
            payload = self._post_json(credentials, "/services/homeassistant/restart")
        except ExecutionError as exc:
            # Restart cuts the connection — a transport error within seconds
            # of the request is the expected case, not a real failure.
            if exc.code == UPSTREAM_ERROR and exc.retryable:
                return {
                    "changed_states": [],
                    "note": "restart issued; connection dropped",
                }
            raise
        if isinstance(payload, list):
            return {"changed_states": payload}
        return payload if isinstance(payload, dict) else {"changed_states": []}

    # ---- Calendars ---------------------------------------------------------

    def _list_calendars(self, params: dict, credentials: dict) -> dict:
        payload = self._get_json(credentials, "/calendars")
        if not isinstance(payload, list):
            return {"calendars": []}
        return {"calendars": payload}

    def _list_calendar_events(self, params: dict, credentials: dict) -> dict:
        entity_id = _required(params, "entity_id")
        _safe_segment("entity_id", entity_id)
        start = _required(params, "start")
        end = _required(params, "end")
        query = {"start": start, "end": end}
        payload = self._get_json(
            credentials, f"/calendars/{quote(entity_id, safe='._-')}", params=query
        )
        if not isinstance(payload, list):
            return {"events": []}
        return {"events": payload}

    # ---- Logs --------------------------------------------------------------

    def _get_error_log(self, params: dict, credentials: dict) -> dict:
        # /api/error_log returns plain text.
        text = self._get_text(credentials, "/error_log")
        return {"log": text}

    # ---- Scenes / Automations / Scripts -------------------------------------

    def _project_domain(self, credentials: dict, domain: str, key: str) -> dict:
        """Filter /states down to a single domain and project the common fields."""
        payload = self._get_json(credentials, "/states")
        if not isinstance(payload, list):
            return {key: []}
        items = []
        for state in payload:
            if not isinstance(state, dict):
                continue
            entity_id = state.get("entity_id")
            if not entity_id or not entity_id.startswith(f"{domain}."):
                continue
            attrs = state.get("attributes") or {}
            item = {
                "entity_id": entity_id,
                "friendly_name": attrs.get("friendly_name") or entity_id,
            }
            if domain in ("automation", "scene") and attrs.get("id") is not None:
                item["id"] = attrs["id"]
            if domain == "automation":
                item["state"] = state.get("state")
                if attrs.get("last_triggered") is not None:
                    item["last_triggered"] = attrs["last_triggered"]
            if domain == "todo":
                item["state"] = state.get("state")
            items.append(item)
        return {key: items}

    def _list_scenes(self, params: dict, credentials: dict) -> dict:
        return self._project_domain(credentials, "scene", "scenes")

    def _activate_scene(self, params: dict, credentials: dict) -> dict:
        entity_id = _required(params, "entity_id")
        payload = self._post_json(
            credentials,
            "/services/scene/turn_on",
            body={"entity_id": entity_id},
        )
        if isinstance(payload, list):
            return {"changed_states": payload}
        return payload if isinstance(payload, dict) else {"changed_states": []}

    def _list_automations(self, params: dict, credentials: dict) -> dict:
        return self._project_domain(credentials, "automation", "automations")

    def _trigger_automation(self, params: dict, credentials: dict) -> dict:
        entity_id = _required(params, "entity_id")
        body: dict[str, Any] = {"entity_id": entity_id}
        if "skip_condition" in params and params["skip_condition"] is not None:
            body["skip_condition"] = bool(params["skip_condition"])
        payload = self._post_json(
            credentials, "/services/automation/trigger", body=body
        )
        if isinstance(payload, list):
            return {"changed_states": payload}
        return payload if isinstance(payload, dict) else {"changed_states": []}

    def _list_scripts(self, params: dict, credentials: dict) -> dict:
        return self._project_domain(credentials, "script", "scripts")

    def _run_script(self, params: dict, credentials: dict) -> dict:
        entity_id = _required(params, "entity_id")
        body: dict[str, Any] = {"entity_id": entity_id}
        variables = params.get("variables")
        if variables is not None:
            if not isinstance(variables, dict):
                raise ExecutionError(BAD_REQUEST, "variables must be an object")
            body["variables"] = variables
        payload = self._post_json(credentials, "/services/script/turn_on", body=body)
        if isinstance(payload, list):
            return {"changed_states": payload}
        return payload if isinstance(payload, dict) else {"changed_states": []}

    # ---- Core extras -------------------------------------------------------

    def _get_core_state(self, params: dict, credentials: dict) -> dict:
        payload = self._get_json(credentials, "/core/state")
        return payload if isinstance(payload, dict) else {}

    def _list_components(self, params: dict, credentials: dict) -> dict:
        payload = self._get_json(credentials, "/components")
        if not isinstance(payload, list):
            return {"components": []}
        return {"components": payload}

    def _delete_state(self, params: dict, credentials: dict) -> dict:
        entity_id = _required(params, "entity_id")
        _safe_segment("entity_id", entity_id)
        payload = self._delete_json(
            credentials, f"/states/{quote(entity_id, safe='._-')}"
        )
        return payload if isinstance(payload, dict) else {}

    # ---- Intents / Conversation / TTS / Webhooks ---------------------------

    def _handle_intent(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": _required(params, "name")}
        data = params.get("data")
        if data is not None:
            if not isinstance(data, dict):
                raise ExecutionError(BAD_REQUEST, "data must be an object")
            body["data"] = data
        if params.get("language"):
            body["language"] = params["language"]
        payload = self._post_json(credentials, "/intent/handle", body=body)
        return payload if isinstance(payload, dict) else {}

    def _process_conversation(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"text": _required(params, "text")}
        for key in ("language", "conversation_id", "agent_id"):
            if params.get(key):
                body[key] = params[key]
        payload = self._post_json(credentials, "/conversation/process", body=body)
        return payload if isinstance(payload, dict) else {}

    def _get_tts_url(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "engine_id": _required(params, "engine_id"),
            "message": _required(params, "message"),
        }
        if params.get("language"):
            body["language"] = params["language"]
        if params.get("cache") is not None:
            body["cache"] = bool(params["cache"])
        options = params.get("options")
        if options is not None:
            if not isinstance(options, dict):
                raise ExecutionError(BAD_REQUEST, "options must be an object")
            body["options"] = options
        payload = self._post_json(credentials, "/tts_get_url", body=body)
        return payload if isinstance(payload, dict) else {}

    def _trigger_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _required(params, "webhook_id")
        _safe_segment("webhook_id", webhook_id)
        body = params.get("payload") or {}
        if not isinstance(body, dict):
            raise ExecutionError(BAD_REQUEST, "payload must be an object")
        payload = self._post_json(
            credentials, f"/webhook/{quote(webhook_id, safe='-_')}", body=body
        )
        return payload if isinstance(payload, dict) else {"response": payload}

    # ---- Shopping list -----------------------------------------------------

    def _list_shopping_list_items(self, params: dict, credentials: dict) -> dict:
        payload = self._get_json(credentials, "/shopping_list")
        if not isinstance(payload, list):
            return {"items": []}
        return {"items": payload}

    def _add_shopping_list_item(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        payload = self._post_json(
            credentials, "/shopping_list/item", body={"name": name}
        )
        return payload if isinstance(payload, dict) else {}

    def _update_shopping_list_item(self, params: dict, credentials: dict) -> dict:
        item_id = _required(params, "item_id")
        _safe_segment("item_id", item_id)
        body: dict[str, Any] = {}
        if params.get("name"):
            body["name"] = params["name"]
        if params.get("complete") is not None:
            body["complete"] = bool(params["complete"])
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide name or complete to update")
        payload = self._post_json(
            credentials, f"/shopping_list/item/{quote(item_id, safe='')}", body=body
        )
        return payload if isinstance(payload, dict) else {}

    def _clear_completed_shopping_list_items(
        self, params: dict, credentials: dict
    ) -> dict:
        payload = self._post_json(credentials, "/shopping_list/clear_completed")
        return payload if isinstance(payload, dict) else {}

    # ---- To-do / Weather / Calendar / Notify (service wrappers) -----------

    def _list_todo_lists(self, params: dict, credentials: dict) -> dict:
        return self._project_domain(credentials, "todo", "todo_lists")

    def _list_todo_items(self, params: dict, credentials: dict) -> dict:
        entity_id = _required(params, "entity_id")
        body: dict[str, Any] = {"entity_id": entity_id}
        status = params.get("status")
        if status:
            if not isinstance(status, list):
                raise ExecutionError(BAD_REQUEST, "status must be an array")
            body["status"] = status
        result = self._service(
            credentials, "todo", "get_items", body, return_response=True
        )
        response = (result.get("service_response") or {}).get(entity_id) or {}
        return {"entity_id": entity_id, "items": response.get("items") or []}

    def _add_todo_item(self, params: dict, credentials: dict) -> dict:
        body = {
            "entity_id": _required(params, "entity_id"),
            "item": _required(params, "item"),
        }
        _copy_present(params, body, ("due_date", "due_datetime", "description"))
        return self._service(credentials, "todo", "add_item", body)

    def _update_todo_item(self, params: dict, credentials: dict) -> dict:
        body = {
            "entity_id": _required(params, "entity_id"),
            "item": _required(params, "item"),
        }
        fields = ("rename", "status", "due_date", "due_datetime", "description")
        _copy_present(params, body, fields)
        if len(body) == 2:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to update")
        return self._service(credentials, "todo", "update_item", body)

    def _remove_todo_item(self, params: dict, credentials: dict) -> dict:
        items = _required(params, "items")
        if not isinstance(items, list) or not items:
            raise ExecutionError(BAD_REQUEST, "items must be a non-empty array")
        body = {"entity_id": _required(params, "entity_id"), "item": items}
        return self._service(credentials, "todo", "remove_item", body)

    def _remove_completed_todo_items(self, params: dict, credentials: dict) -> dict:
        body = {"entity_id": _required(params, "entity_id")}
        return self._service(credentials, "todo", "remove_completed_items", body)

    def _get_weather_forecast(self, params: dict, credentials: dict) -> dict:
        entity_id = _required(params, "entity_id")
        forecast_type = _required(params, "type")
        result = self._service(
            credentials,
            "weather",
            "get_forecasts",
            {"entity_id": entity_id, "type": forecast_type},
            return_response=True,
        )
        response = (result.get("service_response") or {}).get(entity_id) or {}
        return {
            "entity_id": entity_id,
            "type": forecast_type,
            "forecast": response.get("forecast") or [],
        }

    def _create_calendar_event(self, params: dict, credentials: dict) -> dict:
        body = {
            "entity_id": _required(params, "entity_id"),
            "summary": _required(params, "summary"),
        }
        timed = params.get("start_date_time") or params.get("end_date_time")
        all_day = params.get("start_date") or params.get("end_date")
        if timed and all_day:
            raise ExecutionError(
                BAD_REQUEST, "use start/end_date_time or start/end_date, not both"
            )
        if timed:
            body["start_date_time"] = _required(params, "start_date_time")
            body["end_date_time"] = _required(params, "end_date_time")
        elif all_day:
            body["start_date"] = _required(params, "start_date")
            body["end_date"] = _required(params, "end_date")
        else:
            raise ExecutionError(
                BAD_REQUEST, "provide start/end_date_time or start/end_date"
            )
        _copy_present(params, body, ("description", "location"))
        return self._service(credentials, "calendar", "create_event", body)

    def _send_notification(self, params: dict, credentials: dict) -> dict:
        service = _path_id(params, "service")
        body: dict[str, Any] = {"message": _required(params, "message")}
        _copy_present(params, body, ("title",))
        target = params.get("target")
        if target is not None:
            if not isinstance(target, list):
                raise ExecutionError(BAD_REQUEST, "target must be an array")
            body["target"] = target
        data = params.get("data")
        if data is not None:
            if not isinstance(data, dict):
                raise ExecutionError(BAD_REQUEST, "data must be an object")
            body["data"] = data
        return self._service(credentials, "notify", service, body)

    # ---- Config entries / flows / diagnostics ------------------------------

    def _list_config_entries(self, params: dict, credentials: dict) -> dict:
        query = {"domain": params.get("domain"), "type": params.get("type")}
        payload = self._get_json(
            credentials, "/config/config_entries/entry", params=query
        )
        if not isinstance(payload, list):
            return {"entries": []}
        return {"entries": payload}

    def _reload_config_entry(self, params: dict, credentials: dict) -> dict:
        entry_id = _path_id(params, "entry_id")
        payload = self._post_json(
            credentials, f"/config/config_entries/entry/{entry_id}/reload"
        )
        return payload if isinstance(payload, dict) else {}

    def _delete_config_entry(self, params: dict, credentials: dict) -> dict:
        entry_id = _path_id(params, "entry_id")
        payload = self._delete_json(
            credentials, f"/config/config_entries/entry/{entry_id}"
        )
        return payload if isinstance(payload, dict) else {}

    def _list_config_flow_handlers(self, params: dict, credentials: dict) -> dict:
        payload = self._get_json(
            credentials,
            "/config/config_entries/flow_handlers",
            params={"type": params.get("type")},
        )
        if not isinstance(payload, list):
            return {"handlers": []}
        return {"handlers": payload}

    def _get_diagnostics(self, params: dict, credentials: dict) -> dict:
        entry_id = _path_id(params, "entry_id")
        path = f"/diagnostics/config_entry/{entry_id}"
        if params.get("device_id"):
            path += f"/device/{_path_id(params, 'device_id')}"
        payload = self._get_json(credentials, path)
        return payload if isinstance(payload, dict) else {}

    def _start_flow(self, kind: str, params: dict, credentials: dict) -> dict:
        if kind == "config":
            handler: Any = _required(params, "handler")
        elif kind == "options":
            handler = _required(params, "entry_id")
        elif kind == "subentry":
            handler = [
                _required(params, "entry_id"),
                _required(params, "subentry_type"),
            ]
        else:
            handler = _required(params, "handler")
        body: dict[str, Any] = {"handler": handler}
        if kind == "repair":
            body["issue_id"] = _required(params, "issue_id")
        if kind == "config" and params.get("entry_id"):
            body["entry_id"] = params["entry_id"]
        if kind == "subentry" and params.get("subentry_id"):
            body["subentry_id"] = params["subentry_id"]
        payload = self._post_json(credentials, _FLOW_PATHS[kind], body=body)
        return payload if isinstance(payload, dict) else {}

    def _get_flow(self, kind: str, params: dict, credentials: dict) -> dict:
        flow_id = _path_id(params, "flow_id")
        payload = self._get_json(credentials, f"{_FLOW_PATHS[kind]}/{flow_id}")
        return payload if isinstance(payload, dict) else {}

    def _submit_flow_step(self, kind: str, params: dict, credentials: dict) -> dict:
        flow_id = _path_id(params, "flow_id")
        user_input = params.get("user_input") or {}
        if not isinstance(user_input, dict):
            raise ExecutionError(BAD_REQUEST, "user_input must be an object")
        payload = self._post_json(
            credentials, f"{_FLOW_PATHS[kind]}/{flow_id}", body=user_input
        )
        return payload if isinstance(payload, dict) else {}

    def _abort_flow(self, kind: str, params: dict, credentials: dict) -> dict:
        flow_id = _path_id(params, "flow_id")
        payload = self._delete_json(credentials, f"{_FLOW_PATHS[kind]}/{flow_id}")
        return payload if isinstance(payload, dict) else {}

    # ---- Automation / script / scene config editor -------------------------

    def _get_editor_config(
        self, kind: str, id_name: str, params: dict, credentials: dict
    ) -> dict:
        config_id = _path_id(params, id_name)
        payload = self._get_json(credentials, f"/config/{kind}/config/{config_id}")
        return {id_name: params[id_name], "config": payload}

    def _save_editor_config(
        self, kind: str, id_name: str, params: dict, credentials: dict
    ) -> dict:
        config_id = _path_id(params, id_name)
        config = _required(params, "config")
        if not isinstance(config, dict):
            raise ExecutionError(BAD_REQUEST, "config must be an object")
        payload = self._post_json(
            credentials, f"/config/{kind}/config/{config_id}", body=config
        )
        return payload if isinstance(payload, dict) else {}

    def _delete_editor_config(
        self, kind: str, id_name: str, params: dict, credentials: dict
    ) -> dict:
        config_id = _path_id(params, id_name)
        payload = self._delete_json(credentials, f"/config/{kind}/config/{config_id}")
        return payload if isinstance(payload, dict) else {}


# ---- Module helpers --------------------------------------------------------

_CONFIG_EDITORS = {
    "automation": "automation_id",
    "script": "script_id",
    "scene": "scene_id",
}

_FLOW_PATHS = {
    "config": "/config/config_entries/flow",
    "options": "/config/config_entries/options/flow",
    "subentry": "/config/config_entries/subentries/flow",
    "repair": "/repairs/issues/fix",
}


def _path_id(params: dict, name: str) -> str:
    value = _required(params, name)
    _safe_segment(name, value)
    return quote(value, safe="")


def _copy_present(params: dict, body: dict, keys: tuple[str, ...]) -> None:
    for key in keys:
        if params.get(key) is not None and params.get(key) != "":
            body[key] = params[key]


def _required(params: dict, name: str) -> Any:
    value = params.get(name)
    if name not in params or value is None or value == "":
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return value


def _datetime(params: dict, name: str) -> str:
    value = _required(params, name)
    if not isinstance(value, str) or not _DATETIME_RE.fullmatch(value):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an RFC 3339 date-time")
    return value


def _safe_segment(name: str, value: Any) -> None:
    # HA service/domain/event-type names are constrained to lowercase a-z0-9
    # and underscores; reject anything that could break out of the path.
    if not isinstance(value, str) or not value:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty string")
    if "/" in value or value.startswith(".") or " " in value:
        raise ExecutionError(BAD_REQUEST, f"{name} contains illegal characters")


_DENY_NETS = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("::/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]


def _is_denied_ip(ip: ipaddress._BaseAddress) -> bool:
    for net in _DENY_NETS:
        if ip.version == net.version and ip in net:
            return True
    return False
