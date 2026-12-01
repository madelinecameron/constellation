"""Tesla Fleet API provider adapter — pure business logic.

Phase 1 (read-only) and Phase 2 (vehicle commands) capabilities for Tesla
Fleet API + the optional Tesla `vehicle-command` HTTP proxy.

Architectural notes
-------------------

* **Auth.** Standard OAuth 2.0 (authorization code) at
  ``auth.tesla.com``; tokens issued by ``fleet-auth.prd.vn.cloud.tesla.com``.
  The backend stores ``access_token`` (and refresh token) in the encrypted
  credentials JSON. The adapter just reads ``credentials["access_token"]``.

* **Regional base URL.** Tesla shards the Fleet API by user region (NA, EU,
  AP). The OAuth response indicates which region a user lives in, so the
  backend stores the resolved base URL alongside tokens as
  ``credentials["fleet_api_base_url"]``. We default to NA when missing.

* **Vehicle-command proxy.** All commands under ``vehicle_cmds`` and
  ``vehicle_charging_cmds`` scopes must be signed with the partner's
  EC private key (secp256r1) and routed through Tesla's ``vehicle-command``
  HTTP proxy (https://github.com/teslamotors/vehicle-command). We don't
  sign requests in-process; instead we POST to the proxy at
  ``TESLA_COMMAND_PROXY_URL`` (default ``http://tesla-proxy:4443``) and
  let the proxy do the signing. If the env var is unset, write capabilities
  return a structured ``tesla_command_proxy_unconfigured`` error.

* **Reads.** Go directly to the regional Fleet API base URL — no proxy.

* **wake_up.** Exempt from signing per Tesla's docs; routes directly to
  the Fleet API rather than the proxy.
"""

import base64
import os
from typing import Any, Optional

import requests
import urllib3

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

from capabilities import PARENTAL_CONTROLS_SETTINGS

DEFAULT_FLEET_API_BASE = "https://fleet-api.prd.na.vn.cloud.tesla.com"
DEFAULT_PROXY_URL = "http://tesla-proxy:4443"


class TeslaAdapter:
    def __init__(self):
        # Factory pattern lets tests substitute a session-bound HTTPClient
        # without monkey-patching the requests module.
        self._http_factory = lambda base, session=None: HTTPClient(
            base_url=base, session=session
        )

    # -- Dispatch --------------------------------------------------------

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handler = _HANDLERS.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(self, params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "tesla.get_user_profile", credentials)

    # -- HTTP helpers ----------------------------------------------------

    def _fleet_http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        token = _required_token(credentials)
        base = credentials.get("fleet_api_base_url") or DEFAULT_FLEET_API_BASE
        http = self._http_factory(base.rstrip("/"))
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        return http, headers

    def _proxy_http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        proxy = os.environ.get("TESLA_COMMAND_PROXY_URL")
        if not proxy:
            raise ExecutionError(
                BAD_REQUEST,
                "tesla_command_proxy_unconfigured: set TESLA_COMMAND_PROXY_URL "
                "to the URL of a running Tesla vehicle-command HTTP proxy. "
                "See connector-tesla/README.md.",
            )
        token = _required_token(credentials)
        http = self._http_factory(proxy.rstrip("/"), session=_proxy_session())
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        return http, headers

    # -- Reads: vehicles -------------------------------------------------

    def _list_vehicles(self, params: dict, credentials: dict) -> dict:
        http, headers = self._fleet_http(credentials)
        query = {}
        if params.get("page"):
            query["page"] = str(params["page"])
        if params.get("per_page"):
            query["per_page"] = str(params["per_page"])
        resp = http.get_json("/api/1/vehicles", params=query or None, headers=headers)
        return {
            "vehicles": (resp or {}).get("response", []),
            "count": (resp or {}).get("count"),
        }

    def _get_vehicle(self, params: dict, credentials: dict) -> dict:
        tag = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        resp = http.get_json(f"/api/1/vehicles/{tag}", headers=headers)
        return {"vehicle": (resp or {}).get("response")}

    def _vehicle_data(
        self, params: dict, credentials: dict, *, force_endpoints: Optional[str] = None
    ) -> dict:
        tag = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        query: dict[str, str] = {}
        endpoints = force_endpoints or params.get("endpoints")
        if endpoints:
            query["endpoints"] = endpoints
        resp = http.get_json(
            f"/api/1/vehicles/{tag}/vehicle_data",
            params=query or None,
            headers=headers,
        )
        return {"vehicle_data": (resp or {}).get("response")}

    def _get_vehicle_data(self, params: dict, credentials: dict) -> dict:
        return self._vehicle_data(params, credentials)

    def _get_vehicle_data_cached(self, params: dict, credentials: dict) -> dict:
        tag = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        resp = http.get_json(
            f"/api/1/vehicles/{tag}/vehicle_data_cached", headers=headers
        )
        return {"vehicle_data": (resp or {}).get("response")}

    def _get_charge_state(self, params: dict, credentials: dict) -> dict:
        return self._vehicle_data(params, credentials, force_endpoints="charge_state")

    def _get_climate_state(self, params: dict, credentials: dict) -> dict:
        return self._vehicle_data(params, credentials, force_endpoints="climate_state")

    def _get_drive_state(self, params: dict, credentials: dict) -> dict:
        return self._vehicle_data(params, credentials, force_endpoints="drive_state")

    def _get_location(self, params: dict, credentials: dict) -> dict:
        # location_data is a privileged endpoints set behind vehicle_location.
        return self._vehicle_data(params, credentials, force_endpoints="location_data")

    def _get_eligible_upgrades(self, params: dict, credentials: dict) -> dict:
        # Tesla migrated the path in 2024: the old /dx/vehicles/{tag}/upgrades
        # 404s now. New form is the upgrades/eligibility query-param shape.
        vin = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        resp = http.get_json(
            "/api/1/dx/vehicles/upgrades/eligibility",
            params={"vin": vin},
            headers=headers,
        )
        return {"upgrades": (resp or {}).get("response")}

    def _get_nearby_superchargers(self, params: dict, credentials: dict) -> dict:
        tag = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        resp = http.get_json(
            f"/api/1/vehicles/{tag}/nearby_charging_sites", headers=headers
        )
        return {"sites": (resp or {}).get("response")}

    def _get_service_data(self, params: dict, credentials: dict) -> dict:
        tag = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        resp = http.get_json(f"/api/1/vehicles/{tag}/service_data", headers=headers)
        return {"service_data": (resp or {}).get("response")}

    # -- Reads: vehicle metadata ----------------------------------------

    def _get_mobile_enabled(self, params: dict, credentials: dict) -> dict:
        tag = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        resp = http.get_json(f"/api/1/vehicles/{tag}/mobile_enabled", headers=headers)
        return {"mobile_enabled": (resp or {}).get("response")}

    def _get_recent_alerts(self, params: dict, credentials: dict) -> dict:
        tag = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        resp = http.get_json(f"/api/1/vehicles/{tag}/recent_alerts", headers=headers)
        return {"alerts": (resp or {}).get("response")}

    def _get_release_notes(self, params: dict, credentials: dict) -> dict:
        tag = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        query = {}
        if params.get("staged"):
            query["staged"] = "true"
        if params.get("language"):
            query["language"] = str(params["language"])
        resp = http.get_json(
            f"/api/1/vehicles/{tag}/release_notes",
            params=query or None,
            headers=headers,
        )
        return {"release_notes": (resp or {}).get("response")}

    def _list_drivers(self, params: dict, credentials: dict) -> dict:
        tag = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        resp = http.get_json(f"/api/1/vehicles/{tag}/drivers", headers=headers)
        return {"drivers": (resp or {}).get("response", [])}

    def _list_invitations(self, params: dict, credentials: dict) -> dict:
        tag = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        query = {}
        if params.get("page"):
            query["page"] = str(params["page"])
        if params.get("per_page"):
            query["per_page"] = str(params["per_page"])
        resp = http.get_json(
            f"/api/1/vehicles/{tag}/invitations",
            params=query or None,
            headers=headers,
        )
        return {"invitations": (resp or {}).get("response", [])}

    def _get_eligible_subscriptions(self, params: dict, credentials: dict) -> dict:
        vin = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        resp = http.get_json(
            "/api/1/dx/vehicles/subscriptions/eligibility",
            params={"vin": vin},
            headers=headers,
        )
        return {"subscriptions": (resp or {}).get("response")}

    def _get_vehicle_options(self, params: dict, credentials: dict) -> dict:
        vin = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        resp = http.get_json(
            "/api/1/dx/vehicles/options",
            params={"vin": vin},
            headers=headers,
        )
        return {"options": (resp or {}).get("response")}

    def _get_warranty_details(self, params: dict, credentials: dict) -> dict:
        http, headers = self._fleet_http(credentials)
        resp = http.get_json("/api/1/dx/warranty/details", headers=headers)
        return {"warranty": (resp or {}).get("response")}

    # -- Reads: fleet status / telemetry config -------------------------

    def _get_fleet_status(self, params: dict, credentials: dict) -> dict:
        vins = _required(params, "vins")
        if not isinstance(vins, list) or not all(
            isinstance(v, str) and v for v in vins
        ):
            raise ExecutionError(BAD_REQUEST, "vins must be a non-empty array of VINs")
        http, headers = self._fleet_http(credentials)
        headers["Content-Type"] = "application/json"
        resp = http.post_json(
            "/api/1/vehicles/fleet_status", json={"vins": vins}, headers=headers
        )
        return {"fleet_status": (resp or {}).get("response")}

    def _get_fleet_telemetry_config(self, params: dict, credentials: dict) -> dict:
        tag = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        resp = http.get_json(
            f"/api/1/vehicles/{tag}/fleet_telemetry_config", headers=headers
        )
        return {"telemetry_config": (resp or {}).get("response")}

    def _get_fleet_telemetry_errors(self, params: dict, credentials: dict) -> dict:
        tag = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        resp = http.get_json(
            f"/api/1/vehicles/{tag}/fleet_telemetry_errors", headers=headers
        )
        return {"telemetry_errors": (resp or {}).get("response")}

    def _delete_fleet_telemetry_config(self, params: dict, credentials: dict) -> dict:
        tag = _vehicle_tag(params)
        _require_confirm(params, "delete_fleet_telemetry_config")
        http, headers = self._fleet_http(credentials)
        resp = http.request(
            "DELETE", f"/api/1/vehicles/{tag}/fleet_telemetry_config", headers=headers
        )
        body = resp.json() if resp.content else {}
        return {"result": body.get("response", body)}

    # -- Reads: user / products -----------------------------------------

    def _get_user_profile(self, params: dict, credentials: dict) -> dict:
        http, headers = self._fleet_http(credentials)
        resp = http.get_json("/api/1/users/me", headers=headers)
        return {"user": (resp or {}).get("response")}

    def _get_user_feature_config(self, params: dict, credentials: dict) -> dict:
        http, headers = self._fleet_http(credentials)
        resp = http.get_json("/api/1/users/feature_config", headers=headers)
        return {"feature_config": (resp or {}).get("response")}

    def _get_user_orders(self, params: dict, credentials: dict) -> dict:
        http, headers = self._fleet_http(credentials)
        resp = http.get_json("/api/1/users/orders", headers=headers)
        return {"orders": (resp or {}).get("response", [])}

    def _get_user_region(self, params: dict, credentials: dict) -> dict:
        # Region discovery: the backend already calls this during connect to
        # store fleet_api_base_url in encrypted credentials. Exposing it as a
        # capability lets the user/operator re-check region from the agent.
        http, headers = self._fleet_http(credentials)
        resp = http.get_json("/api/1/users/region", headers=headers)
        return {"region": (resp or {}).get("response")}

    def _list_products(self, params: dict, credentials: dict) -> dict:
        http, headers = self._fleet_http(credentials)
        resp = http.get_json("/api/1/products", headers=headers)
        return {"products": (resp or {}).get("response", [])}

    # -- Reads: charging history ----------------------------------------

    def _list_charging_history(self, params: dict, credentials: dict) -> dict:
        http, headers = self._fleet_http(credentials)
        query: dict[str, str] = {}
        for src in (
            "vin",
            "startTime",
            "endTime",
            "sortBy",
            "sortOrder",
            "pageNo",
            "pageSize",
        ):
            if params.get(src) is not None:
                query[src] = str(params[src])
        resp = http.get_json(
            "/api/1/dx/charging/history",
            params=query or None,
            headers=headers,
        )
        return {"history": (resp or {}).get("response", [])}

    def _get_charging_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _path_id(params, "invoice_id")
        http, headers = self._fleet_http(credentials)
        headers["Accept"] = "application/pdf, application/json"
        resp = http.get(f"/api/1/dx/charging/invoice/{invoice_id}", headers=headers)
        content_type = resp.headers.get("Content-Type", "").split(";")[0].strip()
        if content_type == "application/json":
            return {"invoice": (resp.json() or {}).get("response")}
        data = resp.content or b""
        if len(data) > MAX_INVOICE_BYTES:
            raise ExecutionError(
                BAD_REQUEST,
                f"invoice {invoice_id} is {len(data)} bytes, over the "
                f"{MAX_INVOICE_BYTES} byte limit for inline download",
            )
        return {
            "invoice": {
                "invoice_id": invoice_id,
                "content_type": content_type or "application/pdf",
                "size_bytes": len(data),
                "content_base64": base64.b64encode(data).decode("ascii"),
            }
        }

    # -- Reads: energy ---------------------------------------------------

    def _energy_live_status(self, params: dict, credentials: dict) -> dict:
        site_id = _path_id(params, "site_id")
        http, headers = self._fleet_http(credentials)
        resp = http.get_json(
            f"/api/1/energy_sites/{site_id}/live_status", headers=headers
        )
        return {"live_status": (resp or {}).get("response")}

    def _energy_history(self, params: dict, credentials: dict) -> dict:
        # Tesla renamed /history -> /calendar_history (kind=energy by default).
        site_id = _path_id(params, "site_id")
        http, headers = self._fleet_http(credentials)
        query: dict[str, str] = {}
        for src in ("kind", "period", "start_date", "end_date", "time_zone"):
            if params.get(src):
                query[src] = str(params[src])
        if "kind" not in query:
            query["kind"] = "energy"
        resp = http.get_json(
            f"/api/1/energy_sites/{site_id}/calendar_history",
            params=query,
            headers=headers,
        )
        return {"history": (resp or {}).get("response")}

    def _energy_backup_history(self, params: dict, credentials: dict) -> dict:
        site_id = _path_id(params, "site_id")
        http, headers = self._fleet_http(credentials)
        query: dict[str, str] = {"kind": "backup"}
        for src in ("period", "start_date", "end_date", "time_zone"):
            if params.get(src):
                query[src] = str(params[src])
        resp = http.get_json(
            f"/api/1/energy_sites/{site_id}/calendar_history",
            params=query,
            headers=headers,
        )
        return {"history": (resp or {}).get("response")}

    def _energy_charge_history(self, params: dict, credentials: dict) -> dict:
        # Wall-connector charging history uses the *telemetry* history path,
        # not calendar_history.
        site_id = _path_id(params, "site_id")
        http, headers = self._fleet_http(credentials)
        query: dict[str, str] = {"kind": "charge"}
        for src in ("start_date", "end_date", "time_zone"):
            if params.get(src):
                query[src] = str(params[src])
        resp = http.get_json(
            f"/api/1/energy_sites/{site_id}/telemetry_history",
            params=query,
            headers=headers,
        )
        return {"history": (resp or {}).get("response")}

    def _energy_site_info(self, params: dict, credentials: dict) -> dict:
        site_id = _path_id(params, "site_id")
        http, headers = self._fleet_http(credentials)
        resp = http.get_json(
            f"/api/1/energy_sites/{site_id}/site_info", headers=headers
        )
        return {"site_info": (resp or {}).get("response")}

    # -- Writes: helper --------------------------------------------------

    def _command(
        self,
        params: dict,
        credentials: dict,
        cmd: str,
        body: Optional[dict] = None,
        *,
        through_proxy: bool = True,
    ) -> dict:
        tag = _vehicle_tag(params)
        if through_proxy:
            http, headers = self._proxy_http(credentials)
        else:
            http, headers = self._fleet_http(credentials)
            headers["Content-Type"] = "application/json"
        path = f"/api/1/vehicles/{tag}/command/{cmd}"
        resp = http.post_json(path, json=body or {}, headers=headers)
        return {"result": (resp or {}).get("response", resp)}

    def _wake_up(self, params: dict, credentials: dict) -> dict:
        # wake_up is exempt from signing — direct to Fleet API.
        tag = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        resp = http.post_json(f"/api/1/vehicles/{tag}/wake_up", headers=headers)
        return {"result": (resp or {}).get("response", resp)}

    # -- Writes: charging ------------------------------------------------

    def _charge_start(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "charge_start")

    def _charge_stop(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "charge_stop")

    def _set_charge_limit(self, params: dict, credentials: dict) -> dict:
        percent = _required(params, "percent")
        return self._command(
            params, credentials, "set_charge_limit", {"percent": int(percent)}
        )

    def _set_charging_amps(self, params: dict, credentials: dict) -> dict:
        amps = _required(params, "charging_amps")
        return self._command(
            params, credentials, "set_charging_amps", {"charging_amps": int(amps)}
        )

    def _add_charge_schedule(self, params: dict, credentials: dict) -> dict:
        body = {
            "time": _required(params, "time"),
            "days_of_week": _required(params, "days"),
            "charging_state": _required(params, "charging_state"),
        }
        for opt in (
            "lat",
            "lon",
            "one_time",
            "enabled",
            "start_enabled",
            "end_enabled",
        ):
            if opt in params:
                body[opt] = params[opt]
        return self._command(params, credentials, "add_charge_schedule", body)

    def _remove_charge_schedule(self, params: dict, credentials: dict) -> dict:
        return self._command(
            params,
            credentials,
            "remove_charge_schedule",
            {"id": _required(params, "id")},
        )

    def _set_scheduled_charging(self, params: dict, credentials: dict) -> dict:
        enable = bool(_required(params, "enable"))
        body: dict[str, Any] = {"enable": enable}
        if enable:
            body["time"] = int(_required(params, "time"))
        elif params.get("time") is not None:
            body["time"] = int(params["time"])
        return self._command(params, credentials, "set_scheduled_charging", body)

    def _set_scheduled_departure(self, params: dict, credentials: dict) -> dict:
        enable = bool(_required(params, "enable"))
        body: dict[str, Any] = {"enable": enable}
        if enable:
            _required(params, "departure_time")
        for opt in ("departure_time", "end_off_peak_time"):
            if params.get(opt) is not None:
                body[opt] = int(params[opt])
        for flag in (
            "preconditioning_enabled",
            "preconditioning_weekdays_only",
            "off_peak_charging_enabled",
            "off_peak_charging_weekdays_only",
        ):
            if flag in params:
                body[flag] = bool(params[flag])
        return self._command(params, credentials, "set_scheduled_departure", body)

    def _charge_port_door_open(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "charge_port_door_open")

    def _charge_port_door_close(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "charge_port_door_close")

    def _charge_max_range(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "charge_max_range")

    def _charge_standard(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "charge_standard")

    # -- Writes: vehicle commands ---------------------------------------

    def _lock(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "door_lock")

    def _unlock(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "door_unlock")

    def _actuate_trunk(self, params: dict, credentials: dict) -> dict:
        which = _required(params, "which_trunk")
        if which not in ("front", "rear"):
            raise ExecutionError(BAD_REQUEST, "which_trunk must be 'front' or 'rear'")
        return self._command(
            params, credentials, "actuate_trunk", {"which_trunk": which}
        )

    def _honk_horn(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "honk_horn")

    def _flash_lights(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "flash_lights")

    def _climate_start(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "auto_conditioning_start")

    def _climate_stop(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "auto_conditioning_stop")

    def _set_temps(self, params: dict, credentials: dict) -> dict:
        body = {
            "driver_temp": float(_required(params, "driver_temp")),
            "passenger_temp": float(_required(params, "passenger_temp")),
        }
        return self._command(params, credentials, "set_temps", body)

    def _heated_seat_request(self, params: dict, credentials: dict) -> dict:
        body = {
            "heater": int(_required(params, "heater")),
            "level": int(_required(params, "level")),
        }
        return self._command(params, credentials, "remote_seat_heater_request", body)

    def _add_precondition_schedule(self, params: dict, credentials: dict) -> dict:
        body = dict(params)
        body.pop("vehicle_tag", None)
        body.pop("vehicle_id", None)
        body.pop("id_s", None)
        return self._command(params, credentials, "add_precondition_schedule", body)

    def _remove_precondition_schedule(self, params: dict, credentials: dict) -> dict:
        return self._command(
            params,
            credentials,
            "remove_precondition_schedule",
            {"id": _required(params, "id")},
        )

    def _window_control(self, params: dict, credentials: dict) -> dict:
        cmd = _required(params, "command")
        if cmd not in ("vent", "close"):
            raise ExecutionError(BAD_REQUEST, "command must be 'vent' or 'close'")
        # Tesla expects lat/lon=0 for close; safe default if not supplied.
        body = {
            "command": cmd,
            "lat": params.get("lat", 0),
            "lon": params.get("lon", 0),
        }
        return self._command(params, credentials, "window_control", body)

    def _sunroof_control(self, params: dict, credentials: dict) -> dict:
        state = _required(params, "state")
        if state not in ("vent", "close", "stop"):
            raise ExecutionError(BAD_REQUEST, "state must be 'vent', 'close' or 'stop'")
        return self._rest_command(
            params, credentials, "sun_roof_control", {"state": state}
        )

    def _set_valet_mode(self, params: dict, credentials: dict) -> dict:
        on = bool(_required(params, "on"))
        body: dict[str, Any] = {"on": on}
        if params.get("password") is not None:
            pw = str(params["password"])
            if not (pw.isdigit() and len(pw) == 4):
                raise ExecutionError(BAD_REQUEST, "password must be a 4-digit PIN")
            body["password"] = pw
        return self._command(params, credentials, "set_valet_mode", body)

    def _reset_valet_pin(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "reset_valet_pin")

    def _set_sentry_mode(self, params: dict, credentials: dict) -> dict:
        on = bool(_required(params, "on"))
        return self._command(params, credentials, "set_sentry_mode", {"on": on})

    def _adjust_volume(self, params: dict, credentials: dict) -> dict:
        return self._command(
            params,
            credentials,
            "adjust_volume",
            {"volume": float(_required(params, "volume"))},
        )

    def _media_next_track(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "media_next_track")

    def _media_prev_track(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "media_prev_track")

    def _media_toggle_playback(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "media_toggle_playback")

    def _nav_command(
        self, params: dict, credentials: dict, cmd: str, body: Optional[dict] = None
    ) -> dict:
        """Send a navigation command direct to the Fleet REST API.

        The proxy does not implement navigation (it bounces
        ``navigation_request`` with "use the REST API" and rejects the others as
        ``invalid_command``). ``navigation_gps_request`` is signing-exempt.
        """
        return self._rest_command(
            params,
            credentials,
            cmd,
            body,
            hint="Use set_navigation_gps with 'lat,lon' coordinates.",
        )

    def _rest_command(
        self,
        params: dict,
        credentials: dict,
        cmd: str,
        body: Optional[dict] = None,
        *,
        hint: str = "Older vehicles accept it over REST; newer ones may not.",
    ) -> dict:
        """Send a command the proxy does not implement direct to the Fleet API.

        The proxy answers these with ``invalid_command``. Sent direct, a vehicle
        that insists on the Vehicle Command protocol returns 403, which is a
        command rejection rather than a revoked token, so it maps to BAD_REQUEST.
        """
        tag = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        headers["Content-Type"] = "application/json"
        path = f"/api/1/vehicles/{tag}/command/{cmd}"
        resp = http.post_json(
            path, json=body or {}, headers=headers, extra_ok_statuses={403}
        )
        if isinstance(resp, dict) and resp.get("error") and not resp.get("response"):
            raise ExecutionError(
                BAD_REQUEST,
                f"tesla rejected {cmd}: {resp['error']}. This is a command-level "
                "rejection, not an expired credential — Tesla requires the Vehicle "
                "Command protocol for this endpoint and the proxy does not sign "
                f"it. {hint}",
            )
        return {"result": (resp or {}).get("response", resp)}

    def _set_navigation_destination(self, params: dict, credentials: dict) -> dict:
        dest = _required(params, "destination")
        # Prefer the signing-exempt GPS endpoint when coordinates are supplied.
        # Tesla's free-text navigation_request does server-side geocoding and
        # routinely returns upstream 500s, so coordinates are far more reliable.
        latlon = _parse_latlon(dest)
        if latlon:
            return self._nav_command(
                params,
                credentials,
                "navigation_gps_request",
                {"lat": latlon[0], "lon": latlon[1]},
            )
        return self._nav_command(
            params, credentials, "navigation_request", {"destination": str(dest)}
        )

    def _set_navigation_gps(self, params: dict, credentials: dict) -> dict:
        latlon = _parse_latlon(_required(params, "gps_destination"))
        if not latlon:
            raise ExecutionError(BAD_REQUEST, "gps_destination must be 'lat,lon'")
        body: dict[str, Any] = {"lat": latlon[0], "lon": latlon[1]}
        if "order" in params:
            body["order"] = int(params["order"])
        return self._nav_command(params, credentials, "navigation_gps_request", body)

    def _set_navigation_route(self, params: dict, credentials: dict) -> dict:
        waypoints = _required(params, "waypoints")
        if not isinstance(waypoints, list) or not waypoints:
            raise ExecutionError(BAD_REQUEST, "waypoints must be a non-empty array")
        # navigation_waypoints_request requires the Vehicle Command protocol,
        # which the proxy does not implement — sent direct it returns 403. The
        # only reliable multi-stop path is to push each stop through the
        # signing-exempt GPS endpoint in order, so route waypoints must be
        # 'lat,lon' coordinates (geocode addresses before calling).
        stops: list[tuple[int, tuple[float, float]]] = []
        for i, wp in enumerate(waypoints):
            raw = wp.get("destination") if isinstance(wp, dict) else wp
            latlon = _parse_latlon(raw)
            if not latlon:
                raise ExecutionError(
                    BAD_REQUEST,
                    "navigation_route requires each waypoint 'destination' to be "
                    f"'lat,lon' coordinates; got {raw!r}. Geocode addresses to "
                    "coordinates first — Tesla's waypoints endpoint is not "
                    "reachable through the command proxy.",
                )
            order = int(wp.get("order", i)) if isinstance(wp, dict) else i
            stops.append((order, latlon))
        results = [
            self._nav_command(
                params,
                credentials,
                "navigation_gps_request",
                {"lat": lat, "lon": lon, "order": order},
            )["result"]
            for order, (lat, lon) in stops
        ]
        return {"result": results}

    def _set_navigation_waypoints(self, params: dict, credentials: dict) -> dict:
        place_ids = _required(params, "waypoints")
        if not isinstance(place_ids, list) or not place_ids:
            raise ExecutionError(BAD_REQUEST, "waypoints must be a non-empty array")
        refs = []
        for place_id in place_ids:
            place_id = str(place_id).strip()
            if not place_id or "," in place_id:
                raise ExecutionError(
                    BAD_REQUEST, f"invalid Google Place ID: {place_id!r}"
                )
            refs.append(f"refId:{place_id}")
        return self._rest_command(
            params,
            credentials,
            "navigation_waypoints_request",
            {"waypoints": ",".join(refs)},
            hint="Use set_navigation_route with 'lat,lon' stops instead.",
        )

    def _send_signed_command(self, params: dict, credentials: dict) -> dict:
        message = str(_required(params, "routable_message")).strip()
        try:
            base64.b64decode(message, validate=True)
        except ValueError:
            raise ExecutionError(
                BAD_REQUEST, "routable_message must be base64-encoded"
            ) from None
        tag = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        headers["Content-Type"] = "application/json"
        resp = http.post_json(
            f"/api/1/vehicles/{tag}/signed_command",
            json={"routable_message": message},
            headers=headers,
        )
        return {"response": (resp or {}).get("response", resp)}

    def _set_navigation_supercharger(self, params: dict, credentials: dict) -> dict:
        return self._nav_command(
            params,
            credentials,
            "navigation_sc_request",
            {"id": _required(params, "id"), "order": int(params.get("order", 0))},
        )

    def _trigger_homelink(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "lat": float(_required(params, "lat")),
            "lon": float(_required(params, "lon")),
        }
        if params.get("token"):
            body["token"] = str(params["token"])
        return self._command(params, credentials, "trigger_homelink", body)

    def _remote_start_drive(self, params: dict, credentials: dict) -> dict:
        _require_confirm(params, "remote_start_drive")
        return self._command(params, credentials, "remote_start_drive")

    def _set_vehicle_name(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "vehicle_name")
        return self._command(
            params, credentials, "set_vehicle_name", {"vehicle_name": str(name)}
        )

    # -- Writes: Cybertruck tonneau / power modes ------------------------

    def _open_tonneau(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "open_tonneau")

    def _close_tonneau(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "close_tonneau")

    def _stop_tonneau(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "stop_tonneau")

    def _set_low_power_mode(self, params: dict, credentials: dict) -> dict:
        body = {"enable": bool(_required(params, "enable"))}
        return self._command(params, credentials, "set_low_power_mode", body)

    def _keep_accessory_power_mode(self, params: dict, credentials: dict) -> dict:
        body = {"enable": bool(_required(params, "enable"))}
        return self._command(params, credentials, "keep_accessory_power_mode", body)

    # -- Writes: climate extras ------------------------------------------

    def _seat_cooler_request(self, params: dict, credentials: dict) -> dict:
        body = {
            "seat_position": int(_required(params, "seat_position")),
            "seat_cooler_level": int(_required(params, "seat_cooler_level")),
        }
        return self._command(params, credentials, "remote_seat_cooler_request", body)

    def _steering_wheel_heater_request(self, params: dict, credentials: dict) -> dict:
        body = {"on": bool(_required(params, "on"))}
        return self._command(
            params, credentials, "remote_steering_wheel_heater_request", body
        )

    def _steering_wheel_heat_level_request(
        self, params: dict, credentials: dict
    ) -> dict:
        body = {"level": int(_required(params, "level"))}
        return self._rest_command(
            params, credentials, "remote_steering_wheel_heat_level_request", body
        )

    def _auto_seat_climate_request(self, params: dict, credentials: dict) -> dict:
        body = {
            "auto_seat_position": int(_required(params, "auto_seat_position")),
            "auto_climate_on": bool(_required(params, "auto_climate_on")),
        }
        return self._command(
            params, credentials, "remote_auto_seat_climate_request", body
        )

    def _auto_steering_wheel_heat_climate_request(
        self, params: dict, credentials: dict
    ) -> dict:
        body = {"on": bool(_required(params, "on"))}
        return self._rest_command(
            params,
            credentials,
            "remote_auto_steering_wheel_heat_climate_request",
            body,
        )

    def _set_climate_keeper_mode(self, params: dict, credentials: dict) -> dict:
        mode = int(_required(params, "climate_keeper_mode"))
        if mode not in (0, 1, 2, 3):
            raise ExecutionError(
                BAD_REQUEST,
                "climate_keeper_mode must be 0 (off), 1 (keep), 2 (dog), or 3 (camp)",
            )
        return self._command(
            params,
            credentials,
            "set_climate_keeper_mode",
            {"climate_keeper_mode": mode},
        )

    def _set_bioweapon_mode(self, params: dict, credentials: dict) -> dict:
        body = {
            "on": bool(_required(params, "on")),
            "manual_override": bool(params.get("manual_override", True)),
        }
        return self._command(params, credentials, "set_bioweapon_mode", body)

    def _set_cabin_overheat_protection(self, params: dict, credentials: dict) -> dict:
        body = {
            "on": bool(_required(params, "on")),
            "fan_only": bool(params.get("fan_only", False)),
        }
        return self._command(params, credentials, "set_cabin_overheat_protection", body)

    def _set_cop_temp(self, params: dict, credentials: dict) -> dict:
        # 0=Low (90F/32C), 1=Medium (95F/35C), 2=High (100F/38C)
        level = int(_required(params, "cop_temp"))
        if level not in (0, 1, 2):
            raise ExecutionError(
                BAD_REQUEST, "cop_temp must be 0 (low), 1 (medium), or 2 (high)"
            )
        return self._command(params, credentials, "set_cop_temp", {"cop_temp": level})

    def _set_preconditioning_max(self, params: dict, credentials: dict) -> dict:
        body = {
            "on": bool(_required(params, "on")),
            "manual_override": bool(params.get("manual_override", False)),
        }
        return self._command(params, credentials, "set_preconditioning_max", body)

    # -- Writes: media extras --------------------------------------------

    def _media_volume_down(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "media_volume_down")

    def _media_volume_up(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "media_volume_up")

    def _media_next_fav(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "media_next_fav")

    def _media_prev_fav(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "media_prev_fav")

    def _remote_boombox(self, params: dict, credentials: dict) -> dict:
        # sound: 0=random, 2000=locate ping (others undocumented)
        sound = int(params.get("sound", 0))
        return self._command(params, credentials, "remote_boombox", {"sound": sound})

    # -- Writes: software updates ----------------------------------------

    def _schedule_software_update(self, params: dict, credentials: dict) -> dict:
        return self._command(
            params,
            credentials,
            "schedule_software_update",
            {"offset_sec": int(_required(params, "offset_sec"))},
        )

    def _cancel_software_update(self, params: dict, credentials: dict) -> dict:
        return self._command(params, credentials, "cancel_software_update")

    # -- Writes: speed limit ---------------------------------------------

    def _speed_limit_set_limit(self, params: dict, credentials: dict) -> dict:
        return self._command(
            params,
            credentials,
            "speed_limit_set_limit",
            {"limit_mph": float(_required(params, "limit_mph"))},
        )

    def _speed_limit_activate(self, params: dict, credentials: dict) -> dict:
        pin = _required(params, "pin")
        if not (str(pin).isdigit() and len(str(pin)) == 4):
            raise ExecutionError(BAD_REQUEST, "pin must be a 4-digit PIN")
        return self._command(
            params, credentials, "speed_limit_activate", {"pin": str(pin)}
        )

    def _speed_limit_deactivate(self, params: dict, credentials: dict) -> dict:
        pin = _required(params, "pin")
        if not (str(pin).isdigit() and len(str(pin)) == 4):
            raise ExecutionError(BAD_REQUEST, "pin must be a 4-digit PIN")
        return self._command(
            params, credentials, "speed_limit_deactivate", {"pin": str(pin)}
        )

    def _speed_limit_clear_pin(self, params: dict, credentials: dict) -> dict:
        pin = _required(params, "pin")
        if not (str(pin).isdigit() and len(str(pin)) == 4):
            raise ExecutionError(BAD_REQUEST, "pin must be a 4-digit PIN")
        return self._command(
            params, credentials, "speed_limit_clear_pin", {"pin": str(pin)}
        )

    def _speed_limit_clear_pin_admin(self, params: dict, credentials: dict) -> dict:
        # Fleet manager / owner only — no PIN required.
        _require_confirm(params, "speed_limit_clear_pin_admin")
        return self._command(params, credentials, "speed_limit_clear_pin_admin")

    # -- Writes: parental controls ---------------------------------------

    def _parental_controls_activate(self, params: dict, credentials: dict) -> dict:
        pin = _four_digit_pin(params, "pin")
        return self._command(
            params, credentials, "parental_controls_activate", {"pin": pin}
        )

    def _parental_controls_deactivate(self, params: dict, credentials: dict) -> dict:
        pin = _four_digit_pin(params, "pin")
        return self._command(
            params, credentials, "parental_controls_deactivate", {"pin": pin}
        )

    def _parental_controls_enable_setting(
        self, params: dict, credentials: dict
    ) -> dict:
        setting = _required(params, "setting")
        if setting not in PARENTAL_CONTROLS_SETTINGS:
            raise ExecutionError(
                BAD_REQUEST,
                "setting must be one of " + ", ".join(PARENTAL_CONTROLS_SETTINGS),
            )
        body = {"setting": setting, "enable": bool(_required(params, "enable"))}
        return self._command(
            params, credentials, "parental_controls_enable_setting", body
        )

    def _parental_controls_set_speed_limit(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._command(
            params,
            credentials,
            "parental_controls_set_speed_limit",
            {"limit_mph": float(_required(params, "limit_mph"))},
        )

    def _parental_controls_clear_pin_admin(
        self, params: dict, credentials: dict
    ) -> dict:
        _require_confirm(params, "parental_controls_clear_pin_admin")
        return self._command(params, credentials, "parental_controls_clear_pin_admin")

    # -- Writes: PIN to Drive --------------------------------------------

    def _set_pin_to_drive(self, params: dict, credentials: dict) -> dict:
        pin = _required(params, "pin")
        if not (str(pin).isdigit() and len(str(pin)) == 4):
            raise ExecutionError(BAD_REQUEST, "pin must be a 4-digit PIN")
        body = {
            "on": bool(_required(params, "on")),
            "password": str(pin),
        }
        return self._command(params, credentials, "set_pin_to_drive", body)

    def _reset_pin_to_drive_pin(self, params: dict, credentials: dict) -> dict:
        _require_confirm(params, "reset_pin_to_drive_pin")
        return self._command(params, credentials, "reset_pin_to_drive_pin")

    def _clear_pin_to_drive_admin(self, params: dict, credentials: dict) -> dict:
        # Fleet manager / owner only — no user PIN required.
        _require_confirm(params, "clear_pin_to_drive_admin")
        return self._command(params, credentials, "clear_pin_to_drive_admin")

    # -- Writes: guest mode / data ---------------------------------------

    def _set_guest_mode(self, params: dict, credentials: dict) -> dict:
        return self._command(
            params,
            credentials,
            "guest_mode",
            {"enable": bool(_required(params, "enable"))},
        )

    def _erase_user_data(self, params: dict, credentials: dict) -> dict:
        _require_confirm(params, "erase_user_data")
        # reason is required by Tesla even though semantically optional —
        # default to a generic string when not provided.
        body = {"reason": str(params.get("reason") or "user requested")}
        return self._command(params, credentials, "erase_user_data", body)

    # -- Writes: calendar ------------------------------------------------

    def _upcoming_calendar_entries(self, params: dict, credentials: dict) -> dict:
        entries = _required(params, "calendar_data")
        if not isinstance(entries, (str, dict)):
            raise ExecutionError(
                BAD_REQUEST,
                "calendar_data must be the calendar payload Tesla expects (string or object)",
            )
        return self._rest_command(
            params,
            credentials,
            "upcoming_calendar_entries",
            {"calendar_data": entries},
        )

    # -- Writes: drivers / invitations -----------------------------------

    def _remove_driver(self, params: dict, credentials: dict) -> dict:
        # Direct DELETE — not a signed proxy command.
        tag = _vehicle_tag(params)
        share_user_id = _required(params, "share_user_id")
        _require_confirm(params, "remove_driver")
        http, headers = self._fleet_http(credentials)
        headers["Content-Type"] = "application/json"
        resp = http.request(
            "DELETE",
            f"/api/1/vehicles/{tag}/drivers",
            json={"share_user_id": int(share_user_id)},
            headers=headers,
        )
        return {"result": resp.json() if resp.content else {}}

    def _create_invitation(self, params: dict, credentials: dict) -> dict:
        tag = _vehicle_tag(params)
        http, headers = self._fleet_http(credentials)
        resp = http.post_json(
            f"/api/1/vehicles/{tag}/invitations", json={}, headers=headers
        )
        return {"invitation": (resp or {}).get("response")}

    def _revoke_invitation(self, params: dict, credentials: dict) -> dict:
        tag = _vehicle_tag(params)
        invitation_id = _path_id(params, "invitation_id")
        _require_confirm(params, "revoke_invitation")
        http, headers = self._fleet_http(credentials)
        resp = http.post_json(
            f"/api/1/vehicles/{tag}/invitations/{invitation_id}/revoke",
            json={},
            headers=headers,
        )
        return {"result": (resp or {}).get("response")}

    def _redeem_invitation(self, params: dict, credentials: dict) -> dict:
        code = _required(params, "code")
        http, headers = self._fleet_http(credentials)
        resp = http.post_json(
            "/api/1/invitations/redeem", json={"code": str(code)}, headers=headers
        )
        return {"result": (resp or {}).get("response")}

    # -- Writes: energy --------------------------------------------------

    def _energy_command(
        self, params: dict, credentials: dict, path: str, body: dict
    ) -> dict:
        # Energy commands also flow through the proxy.
        http, headers = self._proxy_http(credentials)
        resp = http.post_json(path, json=body, headers=headers)
        return {"result": (resp or {}).get("response", resp)}

    def _set_backup_reserve(self, params: dict, credentials: dict) -> dict:
        site_id = _path_id(params, "site_id")
        return self._energy_command(
            params,
            credentials,
            f"/api/1/energy_sites/{site_id}/backup",
            {
                "backup_reserve_percent": int(
                    _required(params, "backup_reserve_percent")
                )
            },
        )

    def _set_operation_mode(self, params: dict, credentials: dict) -> dict:
        site_id = _path_id(params, "site_id")
        return self._energy_command(
            params,
            credentials,
            f"/api/1/energy_sites/{site_id}/operation",
            {"default_real_mode": _required(params, "default_real_mode")},
        )

    def _set_storm_mode(self, params: dict, credentials: dict) -> dict:
        site_id = _path_id(params, "site_id")
        return self._energy_command(
            params,
            credentials,
            f"/api/1/energy_sites/{site_id}/storm_mode",
            {"enabled": bool(_required(params, "enabled"))},
        )

    def _set_grid_import_export(self, params: dict, credentials: dict) -> dict:
        site_id = _path_id(params, "site_id")
        body: dict[str, Any] = {}
        # Tesla accepts disallow_charge_from_grid_with_solar_installed
        # and customer_preferred_export_rule (PV-only | battery-ok | never).
        if "disallow_charge_from_grid_with_solar_installed" in params:
            body["disallow_charge_from_grid_with_solar_installed"] = bool(
                params["disallow_charge_from_grid_with_solar_installed"]
            )
        if "customer_preferred_export_rule" in params:
            body["customer_preferred_export_rule"] = str(
                params["customer_preferred_export_rule"]
            )
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "set_grid_import_export needs at least one of "
                "disallow_charge_from_grid_with_solar_installed or "
                "customer_preferred_export_rule",
            )
        return self._energy_command(
            params,
            credentials,
            f"/api/1/energy_sites/{site_id}/grid_import_export",
            body,
        )

    def _set_off_grid_vehicle_charging_reserve(
        self, params: dict, credentials: dict
    ) -> dict:
        site_id = _path_id(params, "site_id")
        return self._energy_command(
            params,
            credentials,
            f"/api/1/energy_sites/{site_id}/off_grid_vehicle_charging_reserve",
            {
                "off_grid_vehicle_charging_reserve_percent": int(
                    _required(params, "off_grid_vehicle_charging_reserve_percent")
                )
            },
        )

    def _set_time_of_use_settings(self, params: dict, credentials: dict) -> dict:
        site_id = _path_id(params, "site_id")
        tariff = _required(params, "tariff_content_v2")
        if not isinstance(tariff, dict):
            raise ExecutionError(
                BAD_REQUEST, "tariff_content_v2 must be the TOU tariff object"
            )
        return self._energy_command(
            params,
            credentials,
            f"/api/1/energy_sites/{site_id}/time_of_use_settings",
            {"tou_settings": {"tariff_content_v2": tariff}},
        )


# ---- Capability dispatch table ---------------------------------------------

_HANDLERS = {
    # reads — vehicle_device_data
    "tesla.list_vehicles": TeslaAdapter._list_vehicles,
    "tesla.get_vehicle": TeslaAdapter._get_vehicle,
    "tesla.get_vehicle_data": TeslaAdapter._get_vehicle_data,
    "tesla.get_vehicle_data_cached": TeslaAdapter._get_vehicle_data_cached,
    "tesla.get_fleet_status": TeslaAdapter._get_fleet_status,
    "tesla.get_fleet_telemetry_config": TeslaAdapter._get_fleet_telemetry_config,
    "tesla.get_fleet_telemetry_errors": TeslaAdapter._get_fleet_telemetry_errors,
    "tesla.delete_fleet_telemetry_config": TeslaAdapter._delete_fleet_telemetry_config,
    "tesla.get_charge_state": TeslaAdapter._get_charge_state,
    "tesla.get_climate_state": TeslaAdapter._get_climate_state,
    "tesla.get_drive_state": TeslaAdapter._get_drive_state,
    "tesla.get_eligible_upgrades": TeslaAdapter._get_eligible_upgrades,
    "tesla.get_eligible_subscriptions": TeslaAdapter._get_eligible_subscriptions,
    "tesla.get_vehicle_options": TeslaAdapter._get_vehicle_options,
    "tesla.get_warranty_details": TeslaAdapter._get_warranty_details,
    "tesla.get_nearby_superchargers": TeslaAdapter._get_nearby_superchargers,
    "tesla.get_service_data": TeslaAdapter._get_service_data,
    "tesla.get_mobile_enabled": TeslaAdapter._get_mobile_enabled,
    "tesla.get_recent_alerts": TeslaAdapter._get_recent_alerts,
    "tesla.get_release_notes": TeslaAdapter._get_release_notes,
    "tesla.list_drivers": TeslaAdapter._list_drivers,
    "tesla.list_invitations": TeslaAdapter._list_invitations,
    # reads — vehicle_location
    "tesla.get_location": TeslaAdapter._get_location,
    # reads — user_data
    "tesla.get_user_profile": TeslaAdapter._get_user_profile,
    "tesla.get_user_feature_config": TeslaAdapter._get_user_feature_config,
    "tesla.get_user_orders": TeslaAdapter._get_user_orders,
    "tesla.get_user_region": TeslaAdapter._get_user_region,
    "tesla.list_products": TeslaAdapter._list_products,
    "tesla.list_charging_history": TeslaAdapter._list_charging_history,
    "tesla.get_charging_invoice": TeslaAdapter._get_charging_invoice,
    # reads — energy_device_data
    "tesla.energy_live_status": TeslaAdapter._energy_live_status,
    "tesla.energy_history": TeslaAdapter._energy_history,
    "tesla.energy_backup_history": TeslaAdapter._energy_backup_history,
    "tesla.energy_charge_history": TeslaAdapter._energy_charge_history,
    "tesla.energy_site_info": TeslaAdapter._energy_site_info,
    # writes — vehicle_charging_cmds
    "tesla.charge_start": TeslaAdapter._charge_start,
    "tesla.charge_stop": TeslaAdapter._charge_stop,
    "tesla.set_charge_limit": TeslaAdapter._set_charge_limit,
    "tesla.set_charging_amps": TeslaAdapter._set_charging_amps,
    "tesla.charge_max_range": TeslaAdapter._charge_max_range,
    "tesla.charge_standard": TeslaAdapter._charge_standard,
    "tesla.charge_port_door_open": TeslaAdapter._charge_port_door_open,
    "tesla.charge_port_door_close": TeslaAdapter._charge_port_door_close,
    "tesla.add_charge_schedule": TeslaAdapter._add_charge_schedule,
    "tesla.remove_charge_schedule": TeslaAdapter._remove_charge_schedule,
    "tesla.set_scheduled_charging": TeslaAdapter._set_scheduled_charging,
    "tesla.set_scheduled_departure": TeslaAdapter._set_scheduled_departure,
    # writes — vehicle_cmds
    "tesla.wake_up": TeslaAdapter._wake_up,
    "tesla.lock": TeslaAdapter._lock,
    "tesla.unlock": TeslaAdapter._unlock,
    "tesla.actuate_trunk": TeslaAdapter._actuate_trunk,
    "tesla.honk_horn": TeslaAdapter._honk_horn,
    "tesla.flash_lights": TeslaAdapter._flash_lights,
    "tesla.remote_start_drive": TeslaAdapter._remote_start_drive,
    "tesla.trigger_homelink": TeslaAdapter._trigger_homelink,
    "tesla.set_vehicle_name": TeslaAdapter._set_vehicle_name,
    "tesla.open_tonneau": TeslaAdapter._open_tonneau,
    "tesla.close_tonneau": TeslaAdapter._close_tonneau,
    "tesla.stop_tonneau": TeslaAdapter._stop_tonneau,
    "tesla.set_low_power_mode": TeslaAdapter._set_low_power_mode,
    "tesla.keep_accessory_power_mode": TeslaAdapter._keep_accessory_power_mode,
    "tesla.climate_start": TeslaAdapter._climate_start,
    "tesla.climate_stop": TeslaAdapter._climate_stop,
    "tesla.set_temps": TeslaAdapter._set_temps,
    "tesla.heated_seat_request": TeslaAdapter._heated_seat_request,
    "tesla.seat_cooler_request": TeslaAdapter._seat_cooler_request,
    "tesla.steering_wheel_heater_request": TeslaAdapter._steering_wheel_heater_request,
    "tesla.steering_wheel_heat_level_request": TeslaAdapter._steering_wheel_heat_level_request,
    "tesla.auto_seat_climate_request": TeslaAdapter._auto_seat_climate_request,
    "tesla.auto_steering_wheel_heat_climate_request": TeslaAdapter._auto_steering_wheel_heat_climate_request,
    "tesla.set_climate_keeper_mode": TeslaAdapter._set_climate_keeper_mode,
    "tesla.set_bioweapon_mode": TeslaAdapter._set_bioweapon_mode,
    "tesla.set_cabin_overheat_protection": TeslaAdapter._set_cabin_overheat_protection,
    "tesla.set_cop_temp": TeslaAdapter._set_cop_temp,
    "tesla.set_preconditioning_max": TeslaAdapter._set_preconditioning_max,
    "tesla.add_precondition_schedule": TeslaAdapter._add_precondition_schedule,
    "tesla.remove_precondition_schedule": TeslaAdapter._remove_precondition_schedule,
    "tesla.window_control": TeslaAdapter._window_control,
    "tesla.sunroof_control": TeslaAdapter._sunroof_control,
    "tesla.set_valet_mode": TeslaAdapter._set_valet_mode,
    "tesla.reset_valet_pin": TeslaAdapter._reset_valet_pin,
    "tesla.set_pin_to_drive": TeslaAdapter._set_pin_to_drive,
    "tesla.reset_pin_to_drive_pin": TeslaAdapter._reset_pin_to_drive_pin,
    "tesla.clear_pin_to_drive_admin": TeslaAdapter._clear_pin_to_drive_admin,
    "tesla.set_guest_mode": TeslaAdapter._set_guest_mode,
    "tesla.erase_user_data": TeslaAdapter._erase_user_data,
    "tesla.upcoming_calendar_entries": TeslaAdapter._upcoming_calendar_entries,
    "tesla.set_sentry_mode": TeslaAdapter._set_sentry_mode,
    "tesla.adjust_volume": TeslaAdapter._adjust_volume,
    "tesla.media_volume_down": TeslaAdapter._media_volume_down,
    "tesla.media_volume_up": TeslaAdapter._media_volume_up,
    "tesla.media_next_track": TeslaAdapter._media_next_track,
    "tesla.media_prev_track": TeslaAdapter._media_prev_track,
    "tesla.media_next_fav": TeslaAdapter._media_next_fav,
    "tesla.media_prev_fav": TeslaAdapter._media_prev_fav,
    "tesla.media_toggle_playback": TeslaAdapter._media_toggle_playback,
    "tesla.remote_boombox": TeslaAdapter._remote_boombox,
    "tesla.set_navigation_destination": TeslaAdapter._set_navigation_destination,
    "tesla.set_navigation_gps": TeslaAdapter._set_navigation_gps,
    "tesla.set_navigation_route": TeslaAdapter._set_navigation_route,
    "tesla.set_navigation_supercharger": TeslaAdapter._set_navigation_supercharger,
    "tesla.set_navigation_waypoints": TeslaAdapter._set_navigation_waypoints,
    "tesla.send_signed_command": TeslaAdapter._send_signed_command,
    "tesla.schedule_software_update": TeslaAdapter._schedule_software_update,
    "tesla.cancel_software_update": TeslaAdapter._cancel_software_update,
    "tesla.speed_limit_set_limit": TeslaAdapter._speed_limit_set_limit,
    "tesla.speed_limit_activate": TeslaAdapter._speed_limit_activate,
    "tesla.speed_limit_deactivate": TeslaAdapter._speed_limit_deactivate,
    "tesla.speed_limit_clear_pin": TeslaAdapter._speed_limit_clear_pin,
    "tesla.speed_limit_clear_pin_admin": TeslaAdapter._speed_limit_clear_pin_admin,
    "tesla.parental_controls_activate": TeslaAdapter._parental_controls_activate,
    "tesla.parental_controls_deactivate": TeslaAdapter._parental_controls_deactivate,
    "tesla.parental_controls_enable_setting": TeslaAdapter._parental_controls_enable_setting,
    "tesla.parental_controls_set_speed_limit": TeslaAdapter._parental_controls_set_speed_limit,
    "tesla.parental_controls_clear_pin_admin": TeslaAdapter._parental_controls_clear_pin_admin,
    # drivers / invitations (NOT through proxy — plain Fleet API)
    "tesla.remove_driver": TeslaAdapter._remove_driver,
    "tesla.create_invitation": TeslaAdapter._create_invitation,
    "tesla.revoke_invitation": TeslaAdapter._revoke_invitation,
    "tesla.redeem_invitation": TeslaAdapter._redeem_invitation,
    # writes — energy_cmds
    "tesla.set_backup_reserve": TeslaAdapter._set_backup_reserve,
    "tesla.set_operation_mode": TeslaAdapter._set_operation_mode,
    "tesla.set_storm_mode": TeslaAdapter._set_storm_mode,
    "tesla.set_grid_import_export": TeslaAdapter._set_grid_import_export,
    "tesla.set_off_grid_vehicle_charging_reserve": TeslaAdapter._set_off_grid_vehicle_charging_reserve,
    "tesla.set_time_of_use_settings": TeslaAdapter._set_time_of_use_settings,
}


# ---- Module helpers --------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _require_confirm(params: dict, action: str) -> None:
    """Backstop gate for destructive/sensitive commands.

    Capabilities flagged ``destructive``/``confirm_action`` expect the backend
    to inject ``confirm=true`` once the user has approved. We enforce it here so
    a missing confirmation can never silently execute an irreversible command.
    """
    if not params.get("confirm"):
        raise ExecutionError(
            BAD_REQUEST,
            f"confirm must be true to {action.replace('_', ' ')}: this action is "
            "destructive or sensitive — pass confirm=true to proceed.",
        )


MAX_INVOICE_BYTES = 3_000_000


def _path_id(params: dict, name: str) -> str:
    value = str(_required(params, name))
    bare = value.replace("-", "").replace("_", "")
    if not (len(value) <= 128 and bare.isascii() and bare.isalnum()):
        raise ExecutionError(
            BAD_REQUEST, f"{name} must contain only letters, digits, '-' or '_'"
        )
    return value


def _four_digit_pin(params: dict, name: str) -> str:
    pin = str(_required(params, name))
    if not (pin.isdigit() and len(pin) == 4):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a 4-digit PIN")
    return pin


def _parse_latlon(value: Any) -> Optional[tuple[float, float]]:
    """Parse a ``'lat,lon'`` string into a float pair, or None if it isn't one."""
    if not isinstance(value, str) or "," not in value:
        return None
    lat_s, lon_s = value.split(",", 1)
    try:
        return float(lat_s.strip()), float(lon_s.strip())
    except ValueError:
        return None


def _required_token(credentials: dict) -> str:
    token = credentials.get("access_token")
    if not token:
        raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
    return token


def _proxy_session() -> requests.Session:
    """Session for the in-cluster proxy hop. Tesla's tesla-http-proxy is
    HTTPS-only (no plain-HTTP mode); we run it behind a Service with a
    self-signed cert generated per-pod. TLS verification on that hop is
    theater — the proxy URL is internal cluster traffic only. Cert
    verification on the *outbound* Tesla Fleet API call is unaffected:
    that's a separate connection made by the proxy itself.
    """
    s = requests.Session()
    s.verify = False
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    return s


def _vehicle_tag(params: dict) -> str:
    """Tesla accepts either VIN or numeric id as the URL path tag."""
    keys = ["vehicle_tag", "vin", "id_s", "vehicle_id"]
    # Some commands use `id` for a schedule or Supercharger id, so it only
    # names the vehicle when neither vehicle_tag nor vin is given.
    if not (params.get("vehicle_tag") or params.get("vin")):
        keys.append("id")
    tags = {str(params[k]) for k in keys if params.get(k)}
    if not tags:
        raise ExecutionError(
            BAD_REQUEST,
            "missing vehicle_tag (or vin / id / id_s / vehicle_id)",
        )
    if len(tags) > 1:
        raise ExecutionError(
            BAD_REQUEST,
            "vehicle_tag, vin, id_s and vehicle_id name different vehicles",
        )
    tag = tags.pop()
    if not (tag.isascii() and tag.isalnum()):
        raise ExecutionError(BAD_REQUEST, "vehicle_tag must be a VIN or numeric id")
    return tag
