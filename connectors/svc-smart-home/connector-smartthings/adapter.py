"""Samsung SmartThings connector adapter — pure business logic.

SmartThings REST API v1 (``https://api.smartthings.com/v1``). Auth is a
Personal Access Token (PAT) minted at account.smartthings.com/tokens with a
scope set selected at creation time (PAT scopes are sticky — only way to
expand is to mint a new token). Adapter sends ``Authorization: Bearer
<token>`` on every call.

Capability map mirrors ``../docs/smartthings.md``::

    smartthings.list_locations         -> GET  /locations
    smartthings.get_location           -> GET  /locations/{id}
    smartthings.create_location        -> POST /locations
    smartthings.update_location        -> PUT  /locations/{id}
    smartthings.delete_location        -> DELETE /locations/{id}
    smartthings.list_rooms             -> GET  /locations/{id}/rooms
    smartthings.get_room               -> GET  /locations/{id}/rooms/{room}
    smartthings.create_room            -> POST /locations/{id}/rooms
    smartthings.update_room            -> PUT  /locations/{id}/rooms/{room}
    smartthings.delete_room            -> DELETE /locations/{id}/rooms/{room}
    smartthings.list_modes             -> GET  /locations/{id}/modes
    smartthings.get_mode               -> GET  /locations/{id}/modes/{mode}
    smartthings.create_mode            -> POST /locations/{id}/modes
    smartthings.update_mode            -> PUT  /locations/{id}/modes/{mode}
    smartthings.delete_mode            -> DELETE /locations/{id}/modes/{mode}
    smartthings.get_current_mode       -> GET  /locations/{id}/modes/current
    smartthings.set_current_mode       -> PUT  /locations/{id}/modes/current
    smartthings.list_devices           -> GET  /devices
    smartthings.get_device             -> GET  /devices/{id}
    smartthings.update_device          -> PUT  /devices/{id}
    smartthings.delete_device          -> DELETE /devices/{id}
    smartthings.get_device_status      -> GET  /devices/{id}/status
    smartthings.get_component_status   -> GET  /devices/{id}/components/{c}/status
    smartthings.get_capability_status  -> GET  /devices/{id}/components/{c}/capabilities/{cap}/status
    smartthings.execute_device_command -> POST /devices/{id}/commands
    smartthings.get_device_health      -> GET  /devices/{id}/health
    smartthings.get_device_preferences -> GET  /devices/{id}/preferences
    smartthings.get_device_presentation -> GET /presentation?deviceId={id}
    smartthings.list_virtual_devices   -> GET  /virtualdevices
    smartthings.create_virtual_device  -> POST /virtualdevices/prototypes
    smartthings.create_virtual_device_from_profile -> POST /virtualdevices
    smartthings.create_virtual_device_events -> POST /virtualdevices/{id}/events
    smartthings.list_scenes            -> GET  /scenes
    smartthings.execute_scene          -> POST /scenes/{id}/execute
    smartthings.list_capabilities      -> GET  /capabilities
    smartthings.list_namespaced_capabilities -> GET /capabilities/namespaces/{ns}
    smartthings.list_capability_versions -> GET /capabilities/{id}
    smartthings.get_capability         -> GET  /capabilities/{id}/{version}
    smartthings.get_capability_presentation -> GET /capabilities/{id}/{version}/presentation
    smartthings.list_capability_localizations -> GET /capabilities/{id}/{version}/i18n
    smartthings.get_capability_localization -> GET /capabilities/{id}/{version}/i18n/{locale}
    smartthings.list_device_history    -> GET  /history/devices/{id}/events
    smartthings.list_rules             -> GET  /rules
    smartthings.get_rule               -> GET  /rules/{id}
    smartthings.create_rule            -> POST /rules
    smartthings.update_rule            -> PUT  /rules/{id}
    smartthings.delete_rule            -> DELETE /rules/{id}
    smartthings.execute_rule           -> POST /rules/execute/{id}
    smartthings.list_installed_apps    -> GET  /installedapps
    smartthings.get_installed_app      -> GET  /installedapps/{id}
    smartthings.delete_installed_app   -> DELETE /installedapps/{id}
    smartthings.list_installed_app_configs -> GET /installedapps/{id}/configs
    smartthings.get_installed_app_config -> GET /installedapps/{id}/configs/{cfg}
    smartthings.list_device_profiles   -> GET  /deviceprofiles
    smartthings.get_device_profile     -> GET  /deviceprofiles/{id}
    smartthings.create_device_profile  -> POST /deviceprofiles
    smartthings.update_device_profile  -> PUT  /deviceprofiles/{id}
    smartthings.delete_device_profile  -> DELETE /deviceprofiles/{id}
    smartthings.list_drivers           -> GET  /drivers
    smartthings.list_default_drivers   -> GET  /drivers/default
    smartthings.get_driver             -> GET  /drivers/{id}
    smartthings.get_driver_revision    -> GET  /drivers/{id}/versions/{version}
    smartthings.delete_driver          -> DELETE /drivers/{id}
    smartthings.list_channels          -> GET  /distchannels
    smartthings.get_channel            -> GET  /distchannels/{id}
    smartthings.create_channel         -> POST /distchannels
    smartthings.update_channel         -> PUT  /distchannels/{id}
    smartthings.delete_channel         -> DELETE /distchannels/{id}
    smartthings.list_channel_drivers   -> GET  /distchannels/{id}/drivers
    smartthings.get_channel_driver     -> GET  /distchannels/{id}/drivers/{driver}
    smartthings.assign_channel_driver  -> POST /distchannels/{id}/drivers
    smartthings.update_channel_driver  -> PUT  /distchannels/{id}/drivers/{driver}
    smartthings.remove_channel_driver  -> DELETE /distchannels/{id}/drivers/{driver}
    smartthings.enroll_hub             -> POST /distchannels/{id}/hubs/{hub}
    smartthings.unenroll_hub           -> DELETE /distchannels/{id}/hubs/{hub}
    smartthings.get_hub                -> GET  /hubdevices/{hub}
    smartthings.get_hub_characteristics -> GET /hubdevices/{hub}/characteristics
    smartthings.list_hub_channels      -> GET  /hubdevices/{hub}/channels
    smartthings.list_hub_drivers       -> GET  /hubdevices/{hub}/drivers
    smartthings.get_hub_driver         -> GET  /hubdevices/{hub}/drivers/{driver}
    smartthings.install_hub_driver     -> PUT  /hubdevices/{hub}/drivers/{driver}
    smartthings.uninstall_hub_driver   -> DELETE /hubdevices/{hub}/drivers/{driver}
    smartthings.switch_device_driver   -> PATCH /hubdevices/{hub}/childdevice/{device}
    smartthings.list_location_history  -> GET  /history/devices?locationId={id}
    smartthings.list_smart_apps        -> GET  /apps
    smartthings.get_smart_app          -> GET  /apps/{app}
    smartthings.create_smart_app       -> POST /apps
    smartthings.update_smart_app       -> PUT  /apps/{app}
    smartthings.delete_smart_app       -> DELETE /apps/{app}
    smartthings.get_smart_app_oauth    -> GET  /apps/{app}/oauth
    smartthings.update_smart_app_oauth -> PUT  /apps/{app}/oauth
    smartthings.get_smart_app_tags     -> GET  /apps/{app}/tags
    smartthings.replace_smart_app_tags -> PUT  /apps/{app}/tags
    smartthings.update_smart_app_tags  -> PATCH /apps/{app}/tags
    smartthings.register_smart_app     -> PUT  /apps/{app}/register
    smartthings.update_smart_app_signature_type -> PUT /apps/{app}/signature-type
    smartthings.list_custom_preferences -> GET /devicepreferences
    smartthings.get_custom_preference  -> GET  /devicepreferences/{id}
    smartthings.create_custom_preference -> POST /devicepreferences
    smartthings.update_custom_preference -> PUT /devicepreferences/{id}
    smartthings.list_custom_preference_localizations -> GET /devicepreferences/{id}/i18n
    smartthings.get_custom_preference_localization -> GET /devicepreferences/{id}/i18n/{locale}
    smartthings.create_custom_preference_localization -> POST /devicepreferences/{id}/i18n
    smartthings.update_custom_preference_localization -> PUT /devicepreferences/{id}/i18n/{locale}
    smartthings.create_capability      -> POST /capabilities
    smartthings.update_capability      -> PUT  /capabilities/{id}/{version}
    smartthings.delete_capability      -> DELETE /capabilities/{id}/{version}
    smartthings.create_capability_localization -> POST /capabilities/{id}/{version}/i18n
    smartthings.update_capability_localization -> PUT /capabilities/{id}/{version}/i18n/{locale}
    smartthings.merge_capability_localization -> PATCH /capabilities/{id}/{version}/i18n/{locale}
    smartthings.create_capability_presentation -> POST /capabilities/{id}/{version}/presentation
    smartthings.update_capability_presentation -> PUT /capabilities/{id}/{version}/presentation
    smartthings.get_presentation       -> GET  /presentation?presentationId={vid}
    smartthings.get_device_config      -> GET  /presentation/deviceconfig
    smartthings.create_device_config   -> POST /presentation/deviceconfig

Notes:
    - Errors: 401/403 map to INVALID_TOKEN (HTTPClient default). 403 frequently
      means the PAT lacks the right scope (see provider notes in the spec).
    - History API is gated to Plus/Pro tiers; a 404 there is surfaced as
      BAD_REQUEST with a hint to upgrade.
    - Commands return ACCEPTED before the hub finishes the work; callers
      should re-read ``get_device_status`` to confirm side effects.
"""

from typing import Any, Optional
from urllib.parse import parse_qs, quote, urlparse

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://api.smartthings.com/v1"
_MAX_PAGES = 20
_PREFERENCES_MEDIA_TYPE = "application/vnd.smartthings+json;v=20170916"


class SmartThingsAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "smartthings.list_locations", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "smartthings.list_locations": self._list_locations,
            "smartthings.get_location": self._get_location,
            "smartthings.create_location": self._create_location,
            "smartthings.update_location": self._update_location,
            "smartthings.delete_location": self._delete_location,
            "smartthings.list_rooms": self._list_rooms,
            "smartthings.get_room": self._get_room,
            "smartthings.create_room": self._create_room,
            "smartthings.update_room": self._update_room,
            "smartthings.delete_room": self._delete_room,
            "smartthings.list_modes": self._list_modes,
            "smartthings.get_mode": self._get_mode,
            "smartthings.create_mode": self._create_mode,
            "smartthings.update_mode": self._update_mode,
            "smartthings.delete_mode": self._delete_mode,
            "smartthings.get_current_mode": self._get_current_mode,
            "smartthings.set_current_mode": self._set_current_mode,
            "smartthings.list_devices": self._list_devices,
            "smartthings.get_device": self._get_device,
            "smartthings.update_device": self._update_device,
            "smartthings.delete_device": self._delete_device,
            "smartthings.get_device_status": self._get_device_status,
            "smartthings.get_component_status": self._get_component_status,
            "smartthings.get_capability_status": self._get_capability_status,
            "smartthings.execute_device_command": self._execute_device_command,
            "smartthings.get_device_health": self._get_device_health,
            "smartthings.get_device_preferences": self._get_device_preferences,
            "smartthings.get_device_presentation": self._get_device_presentation,
            "smartthings.list_virtual_devices": self._list_virtual_devices,
            "smartthings.create_virtual_device": self._create_virtual_device,
            "smartthings.create_virtual_device_from_profile": (
                self._create_virtual_device_from_profile
            ),
            "smartthings.create_virtual_device_events": (
                self._create_virtual_device_events
            ),
            "smartthings.list_scenes": self._list_scenes,
            "smartthings.execute_scene": self._execute_scene,
            "smartthings.list_capabilities": self._list_capabilities,
            "smartthings.list_namespaced_capabilities": (
                self._list_namespaced_capabilities
            ),
            "smartthings.list_capability_versions": self._list_capability_versions,
            "smartthings.get_capability": self._get_capability,
            "smartthings.get_capability_presentation": (
                self._get_capability_presentation
            ),
            "smartthings.list_capability_localizations": (
                self._list_capability_localizations
            ),
            "smartthings.get_capability_localization": (
                self._get_capability_localization
            ),
            "smartthings.list_device_history": self._list_device_history,
            "smartthings.list_rules": self._list_rules,
            "smartthings.get_rule": self._get_rule,
            "smartthings.create_rule": self._create_rule,
            "smartthings.update_rule": self._update_rule,
            "smartthings.delete_rule": self._delete_rule,
            "smartthings.execute_rule": self._execute_rule,
            "smartthings.list_installed_apps": self._list_installed_apps,
            "smartthings.get_installed_app": self._get_installed_app,
            "smartthings.delete_installed_app": self._delete_installed_app,
            "smartthings.list_installed_app_configs": (
                self._list_installed_app_configs
            ),
            "smartthings.get_installed_app_config": self._get_installed_app_config,
            "smartthings.list_device_profiles": self._list_device_profiles,
            "smartthings.get_device_profile": self._get_device_profile,
            "smartthings.create_device_profile": self._create_device_profile,
            "smartthings.update_device_profile": self._update_device_profile,
            "smartthings.delete_device_profile": self._delete_device_profile,
            "smartthings.list_drivers": self._list_drivers,
            "smartthings.list_default_drivers": self._list_default_drivers,
            "smartthings.get_driver": self._get_driver,
            "smartthings.get_driver_revision": self._get_driver_revision,
            "smartthings.delete_driver": self._delete_driver,
            "smartthings.list_channels": self._list_channels,
            "smartthings.get_channel": self._get_channel,
            "smartthings.create_channel": self._create_channel,
            "smartthings.update_channel": self._update_channel,
            "smartthings.delete_channel": self._delete_channel,
            "smartthings.list_channel_drivers": self._list_channel_drivers,
            "smartthings.get_channel_driver": self._get_channel_driver,
            "smartthings.assign_channel_driver": self._assign_channel_driver,
            "smartthings.update_channel_driver": self._update_channel_driver,
            "smartthings.remove_channel_driver": self._remove_channel_driver,
            "smartthings.enroll_hub": self._enroll_hub,
            "smartthings.unenroll_hub": self._unenroll_hub,
            "smartthings.get_hub": self._get_hub,
            "smartthings.get_hub_characteristics": self._get_hub_characteristics,
            "smartthings.list_hub_channels": self._list_hub_channels,
            "smartthings.list_hub_drivers": self._list_hub_drivers,
            "smartthings.get_hub_driver": self._get_hub_driver,
            "smartthings.install_hub_driver": self._install_hub_driver,
            "smartthings.uninstall_hub_driver": self._uninstall_hub_driver,
            "smartthings.switch_device_driver": self._switch_device_driver,
            "smartthings.list_location_history": self._list_location_history,
            "smartthings.list_smart_apps": self._list_smart_apps,
            "smartthings.get_smart_app": self._get_smart_app,
            "smartthings.create_smart_app": self._create_smart_app,
            "smartthings.update_smart_app": self._update_smart_app,
            "smartthings.delete_smart_app": self._delete_smart_app,
            "smartthings.get_smart_app_oauth": self._get_smart_app_oauth,
            "smartthings.update_smart_app_oauth": self._update_smart_app_oauth,
            "smartthings.get_smart_app_tags": self._get_smart_app_tags,
            "smartthings.replace_smart_app_tags": self._replace_smart_app_tags,
            "smartthings.update_smart_app_tags": self._update_smart_app_tags,
            "smartthings.register_smart_app": self._register_smart_app,
            "smartthings.update_smart_app_signature_type": (
                self._update_smart_app_signature_type
            ),
            "smartthings.list_custom_preferences": self._list_custom_preferences,
            "smartthings.get_custom_preference": self._get_custom_preference,
            "smartthings.create_custom_preference": self._create_custom_preference,
            "smartthings.update_custom_preference": self._update_custom_preference,
            "smartthings.list_custom_preference_localizations": (
                self._list_custom_preference_localizations
            ),
            "smartthings.get_custom_preference_localization": (
                self._get_custom_preference_localization
            ),
            "smartthings.create_custom_preference_localization": (
                self._create_custom_preference_localization
            ),
            "smartthings.update_custom_preference_localization": (
                self._update_custom_preference_localization
            ),
            "smartthings.create_capability": self._create_capability,
            "smartthings.update_capability": self._update_capability,
            "smartthings.delete_capability": self._delete_capability,
            "smartthings.create_capability_localization": (
                self._create_capability_localization
            ),
            "smartthings.update_capability_localization": (
                self._update_capability_localization
            ),
            "smartthings.merge_capability_localization": (
                self._merge_capability_localization
            ),
            "smartthings.create_capability_presentation": (
                self._create_capability_presentation
            ),
            "smartthings.update_capability_presentation": (
                self._update_capability_presentation
            ),
            "smartthings.get_presentation": self._get_presentation,
            "smartthings.get_device_config": self._get_device_config,
            "smartthings.create_device_config": self._create_device_config,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- Transport ------------------------------------------------------------

    def _client(self, credentials: dict) -> tuple[HTTPClient, dict]:
        token = credentials.get("personal_access_token") or credentials.get(
            "access_token"
        )
        if not token:
            raise ExecutionError(
                BAD_REQUEST,
                "missing personal_access_token in credentials",
            )
        http = self._http_factory()
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        return http, headers

    def _get(
        self,
        credentials: dict,
        path: str,
        params: Optional[dict] = None,
        accept: Optional[str] = None,
    ) -> Any:
        http, headers = self._client(credentials)
        if accept:
            headers = {**headers, "Accept": accept}
        kwargs: dict[str, Any] = {"headers": headers}
        if params:
            kwargs["params"] = {k: v for k, v in params.items() if v is not None}
        return http.get_json(path, **kwargs)

    def _get_all(
        self, credentials: dict, path: str, params: Optional[dict] = None
    ) -> dict:
        payload = self._get(credentials, path, params=params)
        items = list(_items(payload)["items"])
        for _ in range(_MAX_PAGES - 1):
            next_path = _next_path(payload)
            if not next_path:
                return {"items": items}
            payload = self._get(credentials, next_path)
            items.extend(_items(payload)["items"])
        result: dict[str, Any] = {"items": items}
        if _next_path(payload):
            result["truncated"] = True
        return result

    def _post(
        self,
        credentials: dict,
        path: str,
        body: Optional[dict] = None,
        params: Optional[dict] = None,
    ) -> Any:
        return self._send("POST", credentials, path, body or {}, params)

    def _put(
        self,
        credentials: dict,
        path: str,
        body: Optional[dict] = None,
        params: Optional[dict] = None,
    ) -> Any:
        return self._send("PUT", credentials, path, body or {}, params)

    def _patch(
        self,
        credentials: dict,
        path: str,
        body: Optional[dict] = None,
        params: Optional[dict] = None,
    ) -> Any:
        return self._send("PATCH", credentials, path, body or {}, params)

    def _delete(
        self, credentials: dict, path: str, params: Optional[dict] = None
    ) -> Any:
        result = self._send("DELETE", credentials, path, None, params)
        return result if result else {"deleted": True}

    def _send(
        self,
        method: str,
        credentials: dict,
        path: str,
        body: Optional[dict],
        params: Optional[dict],
    ) -> Any:
        http, headers = self._client(credentials)
        kwargs: dict[str, Any] = {"headers": headers}
        if body is not None:
            kwargs["headers"] = {**headers, "Content-Type": "application/json"}
            kwargs["json"] = body
        if params:
            kwargs["params"] = {k: v for k, v in params.items() if v is not None}
        resp = http.request(method, path, **kwargs)
        return resp.json() if resp.content else {}

    # -- Locations / Rooms ----------------------------------------------------

    def _list_locations(self, params: dict, credentials: dict) -> dict:
        payload = self._get(credentials, "/locations")
        return {"items": payload.get("items", []) if isinstance(payload, dict) else []}

    def _get_location(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        return self._get(credentials, f"/locations/{location_id}")

    def _create_location(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            {
                "name": "name",
                "country_code": "countryCode",
                "latitude": "latitude",
                "longitude": "longitude",
                "region_radius": "regionRadius",
                "temperature_scale": "temperatureScale",
                "time_zone_id": "timeZoneId",
                "locale": "locale",
            },
            required=["name", "country_code"],
        )
        return self._post(credentials, "/locations", body=body)

    def _update_location(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        body = _body(
            params,
            {
                "name": "name",
                "latitude": "latitude",
                "longitude": "longitude",
                "region_radius": "regionRadius",
                "temperature_scale": "temperatureScale",
                "time_zone_id": "timeZoneId",
                "locale": "locale",
            },
            required=["name"],
        )
        return self._put(credentials, f"/locations/{location_id}", body=body)

    def _delete_location(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        return self._delete(credentials, f"/locations/{location_id}")

    def _list_rooms(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        payload = self._get(credentials, f"/locations/{location_id}/rooms")
        return {"items": payload.get("items", []) if isinstance(payload, dict) else []}

    def _get_room(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        room_id = _seg(params, "room_id")
        return self._get(credentials, f"/locations/{location_id}/rooms/{room_id}")

    def _create_room(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        body = {"name": _required(params, "name")}
        return self._post(credentials, f"/locations/{location_id}/rooms", body=body)

    def _update_room(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        room_id = _seg(params, "room_id")
        body = {"name": _required(params, "name")}
        return self._put(
            credentials, f"/locations/{location_id}/rooms/{room_id}", body=body
        )

    def _delete_room(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        room_id = _seg(params, "room_id")
        return self._delete(credentials, f"/locations/{location_id}/rooms/{room_id}")

    # -- Modes ----------------------------------------------------------------

    def _list_modes(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        return self._get_all(credentials, f"/locations/{location_id}/modes")

    def _get_mode(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        mode_id = _seg(params, "mode_id")
        return self._get(credentials, f"/locations/{location_id}/modes/{mode_id}")

    def _create_mode(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        body = {"label": _required(params, "label")}
        return self._post(credentials, f"/locations/{location_id}/modes", body=body)

    def _update_mode(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        mode_id = _seg(params, "mode_id")
        body = {"label": _required(params, "label")}
        return self._put(
            credentials, f"/locations/{location_id}/modes/{mode_id}", body=body
        )

    def _delete_mode(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        mode_id = _seg(params, "mode_id")
        return self._delete(
            credentials,
            f"/locations/{location_id}/modes/{mode_id}",
            params={"requestId": params.get("confirmation_request_id")},
        )

    def _get_current_mode(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        return self._get(credentials, f"/locations/{location_id}/modes/current")

    def _set_current_mode(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        body = {"modeId": _required(params, "mode_id")}
        return self._put(
            credentials, f"/locations/{location_id}/modes/current", body=body
        )

    # -- Devices --------------------------------------------------------------

    def _list_devices(self, params: dict, credentials: dict) -> dict:
        query = {
            "locationId": params.get("location_id"),
            "capability": params.get("capability"),
            "type": params.get("device_type"),
            "deviceId": params.get("device_ids") or None,
            "includeStatus": _flag(params, "include_status"),
            "includeHealth": _flag(params, "include_health"),
            "includeHiddenDevices": _flag(params, "include_hidden_devices"),
        }
        payload = self._get(credentials, "/devices", params=query)
        items = payload.get("items", []) if isinstance(payload, dict) else []
        # SmartApp-installed devices carry an ``app`` block referencing the
        # OAuth client/installed-app ids that minted them. Those identifiers
        # plus a stolen PAT could be combined to call SmartApp endpoints
        # outside this gateway; strip them. The non-secret identity fields
        # (deviceId, label, components, etc.) stay.
        return {"items": [scrub.drop(d, ["app"]) for d in items]}

    def _get_device(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        payload = self._get(credentials, f"/devices/{device_id}")
        # See list_devices: drop the ``app`` block on the device payload too.
        return scrub.drop(payload, ["app"]) if isinstance(payload, dict) else payload

    def _update_device(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        body = _body(params, {"label": "label", "room_id": "roomId"})
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide label and/or room_id")
        payload = self._put(credentials, f"/devices/{device_id}", body=body)
        # Same ``app`` block as get_device.
        return scrub.drop(payload, ["app"])

    def _delete_device(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        return self._delete(credentials, f"/devices/{device_id}")

    def _get_device_status(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        return self._get(credentials, f"/devices/{device_id}/status")

    def _get_component_status(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        component_id = _seg(params, "component_id", "main")
        return self._get(
            credentials, f"/devices/{device_id}/components/{component_id}/status"
        )

    def _get_capability_status(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        capability_id = _seg(params, "capability_id")
        component_id = _seg(params, "component_id", "main")
        return self._get(
            credentials,
            f"/devices/{device_id}/components/{component_id}"
            f"/capabilities/{capability_id}/status",
        )

    def _execute_device_command(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        commands = params.get("commands")
        if not isinstance(commands, list) or not commands:
            raise ExecutionError(BAD_REQUEST, "commands must be a non-empty array")
        normalized = [_normalize_command(c) for c in commands]
        body = {"commands": normalized}
        return self._post(credentials, f"/devices/{device_id}/commands", body=body)

    def _get_device_health(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        return self._get(credentials, f"/devices/{device_id}/health")

    def _get_device_preferences(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        return self._get(
            credentials,
            f"/devices/{device_id}/preferences",
            accept=_PREFERENCES_MEDIA_TYPE,
        )

    def _get_device_presentation(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        return self._get(credentials, "/presentation", params={"deviceId": device_id})

    # -- Virtual devices ------------------------------------------------------

    def _list_virtual_devices(self, params: dict, credentials: dict) -> dict:
        query = {"locationId": params.get("location_id")}
        result = self._get_all(credentials, "/virtualdevices", params=query)
        result["items"] = [scrub.drop(d, ["app"]) for d in result["items"]]
        return result

    def _virtual_device_body(self, params: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "owner": {
                "ownerType": "LOCATION",
                "ownerId": _required(params, "location_id"),
            },
        }
        body.update(
            _body(
                params,
                {
                    "room_id": "roomId",
                    "execution_target": "executionTarget",
                    "hub_id": "hubId",
                    "driver_id": "driverId",
                    "channel_id": "channelId",
                },
            )
        )
        return body

    def _create_virtual_device(self, params: dict, credentials: dict) -> dict:
        body = self._virtual_device_body(params)
        body["prototype"] = _required(params, "prototype")
        payload = self._post(credentials, "/virtualdevices/prototypes", body=body)
        return scrub.drop(payload, ["app"])

    def _create_virtual_device_from_profile(
        self, params: dict, credentials: dict
    ) -> dict:
        body = self._virtual_device_body(params)
        body["deviceProfileId"] = _required(params, "device_profile_id")
        payload = self._post(credentials, "/virtualdevices", body=body)
        return scrub.drop(payload, ["app"])

    def _create_virtual_device_events(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        events = params.get("events")
        if not isinstance(events, list) or not events:
            raise ExecutionError(BAD_REQUEST, "events must be a non-empty array")
        body = {"deviceEvents": [_normalize_event(e) for e in events]}
        return self._post(credentials, f"/virtualdevices/{device_id}/events", body=body)

    # -- Scenes ---------------------------------------------------------------

    def _list_scenes(self, params: dict, credentials: dict) -> dict:
        query = {"locationId": params.get("location_id")}
        payload = self._get(credentials, "/scenes", params=query)
        return {"items": payload.get("items", []) if isinstance(payload, dict) else []}

    def _execute_scene(self, params: dict, credentials: dict) -> dict:
        scene_id = _seg(params, "scene_id")
        return self._post(credentials, f"/scenes/{scene_id}/execute")

    # -- Capability catalog ---------------------------------------------------

    def _list_capabilities(self, params: dict, credentials: dict) -> dict:
        query = {"page": params.get("page")}
        return self._get(credentials, "/capabilities", params=query)

    def _list_namespaced_capabilities(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(params, "namespace")
        return self._get_all(credentials, f"/capabilities/namespaces/{namespace}")

    def _list_capability_versions(self, params: dict, credentials: dict) -> dict:
        capability_id = _seg(params, "capability_id")
        return self._get_all(credentials, f"/capabilities/{capability_id}")

    def _capability_path(self, params: dict) -> str:
        capability_id = _seg(params, "capability_id")
        version = _seg(params, "version", 1)
        return f"/capabilities/{capability_id}/{version}"

    def _get_capability(self, params: dict, credentials: dict) -> dict:
        return self._get(credentials, self._capability_path(params))

    def _get_capability_presentation(self, params: dict, credentials: dict) -> dict:
        return self._get(credentials, f"{self._capability_path(params)}/presentation")

    def _list_capability_localizations(self, params: dict, credentials: dict) -> dict:
        payload = self._get(credentials, f"{self._capability_path(params)}/i18n")
        return _items(payload)

    def _get_capability_localization(self, params: dict, credentials: dict) -> dict:
        locale = _seg(params, "locale")
        return self._get(credentials, f"{self._capability_path(params)}/i18n/{locale}")

    # -- History --------------------------------------------------------------

    def _list_device_history(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        query = {
            "limit": params.get("limit"),
            "oldestEventTime": params.get("oldest_event_time"),
        }
        payload = self._get_history(
            credentials, f"/history/devices/{device_id}/events", query
        )
        return {"items": payload.get("items", []) if isinstance(payload, dict) else []}

    def _list_location_history(self, params: dict, credentials: dict) -> dict:
        query = {
            "locationId": _required(params, "location_id"),
            "deviceId": params.get("device_ids") or None,
            "limit": params.get("limit"),
            "oldestFirst": _flag(params, "oldest_first"),
        }
        for name, api_key in _HISTORY_CURSOR.items():
            query[api_key] = params.get(name)
        payload = self._get_history(credentials, "/history/devices", query)
        result = _items(payload)
        cursor = _next_query(payload)
        next_page = {
            name: int(cursor[api_key])
            for name, api_key in _HISTORY_CURSOR.items()
            if cursor.get(api_key, "").lstrip("-").isdigit()
        }
        if next_page:
            result["next"] = next_page
        return result

    def _get_history(self, credentials: dict, path: str, query: dict) -> Any:
        try:
            return self._get(credentials, path, params=query)
        except ExecutionError as e:
            # History endpoint is gated to Plus/Pro tiers in some regions;
            # surface a 404 as BAD_REQUEST with an upgrade hint rather than
            # the generic NOT_FOUND, which implies a missing device.
            if e.code == "NOT_FOUND":
                raise ExecutionError(
                    BAD_REQUEST,
                    "SmartThings History API is not available for this account "
                    "(requires Plus/Pro tier in supported regions)",
                ) from e
            raise

    # -- Rules ----------------------------------------------------------------

    def _list_rules(self, params: dict, credentials: dict) -> dict:
        query = {
            "locationId": _required(params, "location_id"),
            "max": params.get("max"),
            "offset": params.get("offset"),
        }
        payload = self._get(credentials, "/rules", params=query)
        result = _items(payload)
        offset = _next_query(payload).get("offset", "")
        if offset.isdigit():
            result["next_offset"] = int(offset)
        return result

    def _get_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _seg(params, "rule_id")
        query = {"locationId": _required(params, "location_id")}
        return self._get(credentials, f"/rules/{rule_id}", params=query)

    def _rule_body(self, params: dict) -> dict:
        actions = params.get("actions")
        if not isinstance(actions, list) or not actions:
            raise ExecutionError(BAD_REQUEST, "actions must be a non-empty array")
        body = {"name": _required(params, "name"), "actions": actions}
        body.update(_body(params, {"time_zone_id": "timeZoneId"}))
        return body

    def _create_rule(self, params: dict, credentials: dict) -> dict:
        query = {"locationId": _required(params, "location_id")}
        return self._post(
            credentials, "/rules", body=self._rule_body(params), params=query
        )

    def _update_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _seg(params, "rule_id")
        query = {"locationId": _required(params, "location_id")}
        return self._put(
            credentials, f"/rules/{rule_id}", body=self._rule_body(params), params=query
        )

    def _delete_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _seg(params, "rule_id")
        query = {"locationId": _required(params, "location_id")}
        return self._delete(credentials, f"/rules/{rule_id}", params=query)

    def _execute_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _seg(params, "rule_id")
        location_id = _required(params, "location_id")
        return self._post(
            credentials,
            f"/rules/execute/{rule_id}",
            params={"locationId": location_id},
        )

    # -- Installed apps -------------------------------------------------------

    def _list_installed_apps(self, params: dict, credentials: dict) -> dict:
        query = {
            "locationId": params.get("location_id"),
            "installedAppStatus": params.get("status"),
            "installedAppType": params.get("app_type"),
            "deviceId": params.get("device_id"),
            "modeId": params.get("mode_id"),
        }
        return self._get_all(credentials, "/installedapps", params=query)

    def _get_installed_app(self, params: dict, credentials: dict) -> dict:
        installed_app_id = _seg(params, "installed_app_id")
        return self._get(credentials, f"/installedapps/{installed_app_id}")

    def _delete_installed_app(self, params: dict, credentials: dict) -> dict:
        installed_app_id = _seg(params, "installed_app_id")
        return self._delete(credentials, f"/installedapps/{installed_app_id}")

    def _list_installed_app_configs(self, params: dict, credentials: dict) -> dict:
        installed_app_id = _seg(params, "installed_app_id")
        query = {"configurationStatus": params.get("status")}
        return self._get_all(
            credentials, f"/installedapps/{installed_app_id}/configs", params=query
        )

    def _get_installed_app_config(self, params: dict, credentials: dict) -> dict:
        installed_app_id = _seg(params, "installed_app_id")
        configuration_id = _seg(params, "configuration_id")
        return self._get(
            credentials,
            f"/installedapps/{installed_app_id}/configs/{configuration_id}",
        )

    # -- Device profiles ------------------------------------------------------

    def _list_device_profiles(self, params: dict, credentials: dict) -> dict:
        return self._get_all(credentials, "/deviceprofiles")

    def _get_device_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "device_profile_id")
        return self._get(credentials, f"/deviceprofiles/{profile_id}")

    def _create_device_profile(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "components": _components(params),
        }
        body.update(
            _body(
                params,
                {
                    "metadata": "metadata",
                    "preferences": "preferences",
                    "presentation_id": "presentationId",
                },
            )
        )
        return self._post(credentials, "/deviceprofiles", body=body)

    def _update_device_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "device_profile_id")
        body = {"components": _components(params)}
        body.update(
            _body(
                params,
                {
                    "metadata": "metadata",
                    "preferences": "preferences",
                    "presentation_id": "presentationId",
                },
            )
        )
        return self._put(credentials, f"/deviceprofiles/{profile_id}", body=body)

    def _delete_device_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "device_profile_id")
        return self._delete(credentials, f"/deviceprofiles/{profile_id}")

    # -- Drivers --------------------------------------------------------------

    def _list_drivers(self, params: dict, credentials: dict) -> dict:
        return self._get_all(credentials, "/drivers")

    def _list_default_drivers(self, params: dict, credentials: dict) -> dict:
        return _items(self._get(credentials, "/drivers/default"))

    def _get_driver(self, params: dict, credentials: dict) -> dict:
        driver_id = _seg(params, "driver_id")
        return self._get(credentials, f"/drivers/{driver_id}")

    def _get_driver_revision(self, params: dict, credentials: dict) -> dict:
        driver_id = _seg(params, "driver_id")
        version = _seg(params, "version")
        return self._get(credentials, f"/drivers/{driver_id}/versions/{version}")

    def _delete_driver(self, params: dict, credentials: dict) -> dict:
        driver_id = _seg(params, "driver_id")
        return self._delete(credentials, f"/drivers/{driver_id}")

    # -- Driver channels ------------------------------------------------------

    def _list_channels(self, params: dict, credentials: dict) -> dict:
        query = {
            "type": "HUB" if params.get("hub_id") else None,
            "subscriberId": params.get("hub_id"),
            "includeReadOnly": "true" if params.get("include_read_only") else None,
        }
        return self._get_all(credentials, "/distchannels", params=query)

    def _get_channel(self, params: dict, credentials: dict) -> dict:
        channel_id = _seg(params, "channel_id")
        return self._get(credentials, f"/distchannels/{channel_id}")

    def _create_channel(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name"), "type": "DRIVER"}
        body.update(
            _body(
                params,
                {
                    "description": "description",
                    "terms_of_service_url": "termsOfServiceUrl",
                },
            )
        )
        return self._post(credentials, "/distchannels", body=body)

    def _update_channel(self, params: dict, credentials: dict) -> dict:
        channel_id = _seg(params, "channel_id")
        body = _body(
            params,
            {
                "name": "name",
                "description": "description",
                "terms_of_service_url": "termsOfServiceUrl",
            },
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "provide name, description or terms_of_service_url"
            )
        return self._put(credentials, f"/distchannels/{channel_id}", body=body)

    def _delete_channel(self, params: dict, credentials: dict) -> dict:
        channel_id = _seg(params, "channel_id")
        return self._delete(credentials, f"/distchannels/{channel_id}")

    def _list_channel_drivers(self, params: dict, credentials: dict) -> dict:
        channel_id = _seg(params, "channel_id")
        return self._get_all(credentials, f"/distchannels/{channel_id}/drivers")

    def _get_channel_driver(self, params: dict, credentials: dict) -> dict:
        channel_id = _seg(params, "channel_id")
        driver_id = _seg(params, "driver_id")
        return self._get(credentials, f"/distchannels/{channel_id}/drivers/{driver_id}")

    def _assign_channel_driver(self, params: dict, credentials: dict) -> dict:
        channel_id = _seg(params, "channel_id")
        body = {
            "driverId": _required(params, "driver_id"),
            "version": _required(params, "version"),
        }
        return self._post(credentials, f"/distchannels/{channel_id}/drivers", body=body)

    def _update_channel_driver(self, params: dict, credentials: dict) -> dict:
        channel_id = _seg(params, "channel_id")
        driver_id = _seg(params, "driver_id")
        body = {"version": _required(params, "version")}
        return self._put(
            credentials, f"/distchannels/{channel_id}/drivers/{driver_id}", body=body
        )

    def _remove_channel_driver(self, params: dict, credentials: dict) -> dict:
        channel_id = _seg(params, "channel_id")
        driver_id = _seg(params, "driver_id")
        return self._delete(
            credentials, f"/distchannels/{channel_id}/drivers/{driver_id}"
        )

    def _enroll_hub(self, params: dict, credentials: dict) -> dict:
        channel_id = _seg(params, "channel_id")
        hub_id = _seg(params, "hub_id")
        return self._post(credentials, f"/distchannels/{channel_id}/hubs/{hub_id}")

    def _unenroll_hub(self, params: dict, credentials: dict) -> dict:
        channel_id = _seg(params, "channel_id")
        hub_id = _seg(params, "hub_id")
        return self._delete(credentials, f"/distchannels/{channel_id}/hubs/{hub_id}")

    # -- Hubs -----------------------------------------------------------------

    def _get_hub(self, params: dict, credentials: dict) -> dict:
        hub_id = _seg(params, "hub_id")
        return self._get(credentials, f"/hubdevices/{hub_id}")

    def _get_hub_characteristics(self, params: dict, credentials: dict) -> dict:
        hub_id = _seg(params, "hub_id")
        return self._get(credentials, f"/hubdevices/{hub_id}/characteristics")

    def _list_hub_channels(self, params: dict, credentials: dict) -> dict:
        hub_id = _seg(params, "hub_id")
        payload = self._get(
            credentials,
            f"/hubdevices/{hub_id}/channels",
            params={"channelType": "DRIVERS"},
        )
        return _items(payload)

    def _list_hub_drivers(self, params: dict, credentials: dict) -> dict:
        hub_id = _seg(params, "hub_id")
        payload = self._get(
            credentials,
            f"/hubdevices/{hub_id}/drivers",
            params={"deviceId": params.get("device_id")},
        )
        return _items(payload)

    def _get_hub_driver(self, params: dict, credentials: dict) -> dict:
        hub_id = _seg(params, "hub_id")
        driver_id = _seg(params, "driver_id")
        return self._get(credentials, f"/hubdevices/{hub_id}/drivers/{driver_id}")

    def _install_hub_driver(self, params: dict, credentials: dict) -> dict:
        hub_id = _seg(params, "hub_id")
        driver_id = _seg(params, "driver_id")
        body = {"channelId": _required(params, "channel_id")}
        return self._put(
            credentials, f"/hubdevices/{hub_id}/drivers/{driver_id}", body=body
        )

    def _uninstall_hub_driver(self, params: dict, credentials: dict) -> dict:
        hub_id = _seg(params, "hub_id")
        driver_id = _seg(params, "driver_id")
        return self._delete(credentials, f"/hubdevices/{hub_id}/drivers/{driver_id}")

    def _switch_device_driver(self, params: dict, credentials: dict) -> dict:
        hub_id = _seg(params, "hub_id")
        device_id = _seg(params, "device_id")
        body = {"driverId": _required(params, "driver_id")}
        query = {"forceUpdate": "true"} if params.get("force_update") else None
        return self._patch(
            credentials,
            f"/hubdevices/{hub_id}/childdevice/{device_id}",
            body=body,
            params=query,
        )

    # -- SmartApps ------------------------------------------------------------

    def _list_smart_apps(self, params: dict, credentials: dict) -> dict:
        query = {
            "appType": params.get("app_type"),
            "classification": params.get("classification"),
        }
        return self._get_all(credentials, "/apps", params=query)

    def _get_smart_app(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        return self._get(credentials, f"/apps/{app_id}")

    def _create_smart_app(self, params: dict, credentials: dict) -> dict:
        body = {"appName": _required(params, "app_name"), **_smart_app_body(params)}
        body.update(_body(params, {"principal_type": "principalType"}))
        oauth = _body(
            params,
            {
                "oauth_client_name": "clientName",
                "oauth_scopes": "scope",
                "redirect_uris": "redirectUris",
            },
        )
        if oauth:
            body["oauth"] = oauth
        payload = self._post(credentials, "/apps", body=body)
        return scrub.drop(payload, ["oauthClientSecret"])

    def _update_smart_app(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        query = {
            "signatureType": params.get("signature_type"),
            "requireConfirmation": _flag(params, "require_confirmation"),
        }
        return self._put(
            credentials,
            f"/apps/{app_id}",
            body=_smart_app_body(params),
            params=query,
        )

    def _delete_smart_app(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        return self._delete(credentials, f"/apps/{app_id}")

    def _get_smart_app_oauth(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        return self._get(credentials, f"/apps/{app_id}/oauth")

    def _update_smart_app_oauth(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        body = {
            "clientName": _required(params, "client_name"),
            "scope": _list_param(params, "scopes"),
            "redirectUris": _list_param(params, "redirect_uris", allow_empty=True),
        }
        return self._put(credentials, f"/apps/{app_id}/oauth", body=body)

    def _get_smart_app_tags(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        return self._get(credentials, f"/apps/{app_id}/tags")

    def _replace_smart_app_tags(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        tags = params.get("tags")
        if not isinstance(tags, dict):
            raise ExecutionError(BAD_REQUEST, "tags must be an object")
        return self._put(credentials, f"/apps/{app_id}/tags", body={"tags": tags})

    def _update_smart_app_tags(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        body = _body(params, {"upserts": "upserts", "removals": "removals"})
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide upserts and/or removals")
        return self._patch(credentials, f"/apps/{app_id}/tags", body=body)

    def _register_smart_app(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        return self._put(credentials, f"/apps/{app_id}/register", body={})

    def _update_smart_app_signature_type(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        body = {"signatureType": _required(params, "signature_type")}
        return self._put(credentials, f"/apps/{app_id}/signature-type", body=body)

    # -- Custom device preferences --------------------------------------------

    def _list_custom_preferences(self, params: dict, credentials: dict) -> dict:
        query = {
            "namespace": params.get("namespace"),
            "pageSize": params.get("page_size"),
            "startKey": params.get("start_key"),
        }
        payload = self._get(credentials, "/devicepreferences", params=query)
        result = _items(payload)
        start_key = _next_query(payload).get("startKey")
        if start_key:
            result["next_start_key"] = start_key
        return result

    def _get_custom_preference(self, params: dict, credentials: dict) -> dict:
        preference_id = _seg(params, "preference_id")
        return self._get(credentials, f"/devicepreferences/{preference_id}")

    def _create_custom_preference(self, params: dict, credentials: dict) -> dict:
        return self._post(
            credentials, "/devicepreferences", body=_preference_body(params)
        )

    def _update_custom_preference(self, params: dict, credentials: dict) -> dict:
        preference_id = _seg(params, "preference_id")
        return self._put(
            credentials,
            f"/devicepreferences/{preference_id}",
            body=_preference_body(params),
        )

    def _list_custom_preference_localizations(
        self, params: dict, credentials: dict
    ) -> dict:
        preference_id = _seg(params, "preference_id")
        return self._get_all(credentials, f"/devicepreferences/{preference_id}/i18n")

    def _get_custom_preference_localization(
        self, params: dict, credentials: dict
    ) -> dict:
        preference_id = _seg(params, "preference_id")
        locale = _seg(params, "locale")
        return self._get(
            credentials, f"/devicepreferences/{preference_id}/i18n/{locale}"
        )

    def _create_custom_preference_localization(
        self, params: dict, credentials: dict
    ) -> dict:
        preference_id = _seg(params, "preference_id")
        return self._post(
            credentials,
            f"/devicepreferences/{preference_id}/i18n",
            body=_preference_localization_body(params),
        )

    def _update_custom_preference_localization(
        self, params: dict, credentials: dict
    ) -> dict:
        preference_id = _seg(params, "preference_id")
        locale = _seg(params, "locale")
        return self._put(
            credentials,
            f"/devicepreferences/{preference_id}/i18n/{locale}",
            body=_preference_localization_body(params),
        )

    # -- Custom capabilities --------------------------------------------------

    def _create_capability(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name")}
        body.update(
            _body(
                params,
                {
                    "attributes": "attributes",
                    "commands": "commands",
                    "ephemeral": "ephemeral",
                },
            )
        )
        query = {"namespace": params.get("namespace")}
        return self._post(credentials, "/capabilities", body=body, params=query)

    def _update_capability(self, params: dict, credentials: dict) -> dict:
        path = self._capability_path(params)
        body = _body(params, {"attributes": "attributes", "commands": "commands"})
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide attributes and/or commands")
        return self._put(credentials, path, body=body)

    def _delete_capability(self, params: dict, credentials: dict) -> dict:
        return self._delete(credentials, self._capability_path(params))

    def _create_capability_localization(self, params: dict, credentials: dict) -> dict:
        path = f"{self._capability_path(params)}/i18n"
        return self._post(credentials, path, body=_capability_localization_body(params))

    def _update_capability_localization(self, params: dict, credentials: dict) -> dict:
        locale = _seg(params, "locale")
        path = f"{self._capability_path(params)}/i18n/{locale}"
        return self._put(credentials, path, body=_capability_localization_body(params))

    def _merge_capability_localization(self, params: dict, credentials: dict) -> dict:
        locale = _seg(params, "locale")
        path = f"{self._capability_path(params)}/i18n/{locale}"
        return self._patch(
            credentials, path, body=_capability_localization_body(params)
        )

    def _create_capability_presentation(self, params: dict, credentials: dict) -> dict:
        path = f"{self._capability_path(params)}/presentation"
        body = {
            "id": _required(params, "capability_id"),
            "version": params.get("version") or 1,
            **_capability_presentation_body(params),
        }
        return self._post(credentials, path, body=body)

    def _update_capability_presentation(self, params: dict, credentials: dict) -> dict:
        path = f"{self._capability_path(params)}/presentation"
        return self._put(credentials, path, body=_capability_presentation_body(params))

    # -- Presentations --------------------------------------------------------

    def _presentation_query(self, params: dict) -> dict:
        return {
            "presentationId": _required(params, "presentation_id"),
            "manufacturerName": params.get("manufacturer_name"),
        }

    def _get_presentation(self, params: dict, credentials: dict) -> dict:
        return self._get(
            credentials, "/presentation", params=self._presentation_query(params)
        )

    def _get_device_config(self, params: dict, credentials: dict) -> dict:
        return self._get(
            credentials,
            "/presentation/deviceconfig",
            params=self._presentation_query(params),
        )

    def _create_device_config(self, params: dict, credentials: dict) -> dict:
        body = {"type": params.get("config_type") or "profile"}
        body.update(
            _body(
                params,
                {
                    "device_profile_id": "deviceProfileId",
                    "icon_url": "iconUrl",
                    "dashboard": "dashboard",
                    "detail_view": "detailView",
                    "automation": "automation",
                },
            )
        )
        if len(body) == 1:
            raise ExecutionError(
                BAD_REQUEST,
                "provide device_profile_id or dashboard, detail_view, automation",
            )
        return self._post(credentials, "/presentation/deviceconfig", body=body)


# ---- Module helpers ---------------------------------------------------------

_HISTORY_CURSOR = {
    "before_epoch": "pagingBeforeEpoch",
    "before_hash": "pagingBeforeHash",
    "after_epoch": "pagingAfterEpoch",
    "after_hash": "pagingAfterHash",
}


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(params: dict, name: str, default: Any = None) -> str:
    """Return a param as a single URL-encoded path segment."""
    if default is not None and params.get(name) in (None, ""):
        value = str(default)
    else:
        value = str(_required(params, name))
    if value in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid {name}")
    return quote(value, safe="")


def _body(params: dict, mapping: dict, required: Optional[list] = None) -> dict:
    for name in required or []:
        _required(params, name)
    return {
        api_key: params[name]
        for name, api_key in mapping.items()
        if params.get(name) is not None
    }


def _flag(params: dict, name: str) -> Optional[str]:
    value = params.get(name)
    if value is None:
        return None
    return "true" if value else "false"


def _list_param(params: dict, name: str, allow_empty: bool = False) -> list:
    value = params.get(name)
    if not isinstance(value, list) or (not value and not allow_empty):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty array")
    return value


def _next_query(payload: Any) -> dict:
    if not isinstance(payload, dict):
        return {}
    links = payload.get("_links") or {}
    href = (links.get("next") or {}).get("href") if isinstance(links, dict) else None
    if not href:
        return {}
    return {k: v[0] for k, v in parse_qs(urlparse(href).query).items() if v}


def _next_path(payload: Any) -> Optional[str]:
    if not isinstance(payload, dict):
        return None
    links = payload.get("_links") or {}
    href = (links.get("next") or {}).get("href") if isinstance(links, dict) else None
    if not href:
        return None
    base = urlparse(API_BASE)
    url = urlparse(href)
    if url.netloc and (url.scheme, url.netloc) != (base.scheme, base.netloc):
        return None
    if not url.path.startswith(f"{base.path}/"):
        return None
    path = url.path[len(base.path) :]
    return f"{path}?{url.query}" if url.query else path


def _smart_app_body(params: dict) -> dict:
    app_type = _required(params, "app_type")
    body = {
        "appType": app_type,
        "displayName": _required(params, "display_name"),
        "description": _required(params, "description"),
        "classifications": _list_param(params, "classifications"),
    }
    body.update(_body(params, {"single_instance": "singleInstance"}))
    if params.get("icon_image_url"):
        body["iconImage"] = {"url": params["icon_image_url"]}
    if app_type == "API_ONLY":
        api_only = _body(
            params,
            {"target_url": "targetUrl", "privacy_policy_url": "privacyPolicyUrl"},
        )
        if api_only:
            body["apiOnly"] = api_only
    elif app_type == "WEBHOOK_SMART_APP":
        body["webhookSmartApp"] = {"targetUrl": _required(params, "target_url")}
    elif app_type == "LAMBDA_SMART_APP":
        body["lambdaSmartApp"] = {"functions": _list_param(params, "lambda_functions")}
    return body


def _preference_body(params: dict) -> dict:
    definition = params.get("definition")
    if not isinstance(definition, dict):
        raise ExecutionError(BAD_REQUEST, "definition must be an object")
    body = {
        "name": _required(params, "name"),
        "title": _required(params, "title"),
        "preferenceType": _required(params, "preference_type"),
        "definition": definition,
    }
    body.update(_body(params, {"description": "description", "required": "required"}))
    return body


def _preference_localization_body(params: dict) -> dict:
    body = {"tag": _required(params, "locale"), "label": _required(params, "label")}
    body.update(_body(params, {"description": "description", "options": "options"}))
    return body


def _capability_localization_body(params: dict) -> dict:
    body = {"tag": _required(params, "locale")}
    body.update(
        _body(
            params,
            {
                "label": "label",
                "description": "description",
                "attributes": "attributes",
                "commands": "commands",
            },
        )
    )
    return body


def _capability_presentation_body(params: dict) -> dict:
    body = _body(
        params,
        {
            "dashboard": "dashboard",
            "detail_view": "detailView",
            "automation": "automation",
            "presentation_settings": "presentationSettings",
        },
    )
    if not body:
        raise ExecutionError(
            BAD_REQUEST, "provide dashboard, detail_view, automation or settings"
        )
    return body


def _items(payload: Any) -> dict:
    if isinstance(payload, list):
        return {"items": payload}
    if isinstance(payload, dict):
        return {"items": payload.get("items", [])}
    return {"items": []}


def _components(params: dict) -> list:
    components = params.get("components")
    if not isinstance(components, list) or not components:
        raise ExecutionError(BAD_REQUEST, "components must be a non-empty array")
    return components


def _normalize_command(cmd: Any) -> dict:
    if not isinstance(cmd, dict):
        raise ExecutionError(BAD_REQUEST, "each command must be an object")
    capability = cmd.get("capability")
    command = cmd.get("command")
    if not capability or not command:
        raise ExecutionError(
            BAD_REQUEST, "each command requires 'capability' and 'command'"
        )
    return {
        "component": cmd.get("component", "main"),
        "capability": capability,
        "command": command,
        "arguments": cmd.get("arguments", []),
    }


def _normalize_event(event: Any) -> dict:
    if not isinstance(event, dict):
        raise ExecutionError(BAD_REQUEST, "each event must be an object")
    for key in ("capability", "attribute", "value"):
        if event.get(key) is None:
            raise ExecutionError(
                BAD_REQUEST, "each event requires 'capability', 'attribute', 'value'"
            )
    out = {
        "component": event.get("component", "main"),
        "capability": event["capability"],
        "attribute": event["attribute"],
        "value": event["value"],
    }
    if event.get("unit") is not None:
        out["unit"] = event["unit"]
    return out
