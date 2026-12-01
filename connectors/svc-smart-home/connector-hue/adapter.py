"""Philips Hue connector adapter — pure business logic, no gRPC/proto.

Hue CLIP v2 REST API, **cloud transport only**.

Credentials shape: ``{access_token, application_key}``. Requests are routed
through the Hue Remote API at
``https://api.meethue.com/route/clip/v2/resource/...`` with both
``Authorization: Bearer <token>`` and the ``hue-application-key`` header.

Local-bridge transport (direct LAN access to ``https://<bridge_ip>/clip/v2/``)
is intentionally **not** supported — SaaS Constellation cannot reach a user's LAN.
Operators who need local control should run a self-hosted connector instance
on the same network.

The ``hue-application-key`` (a.k.a. username) is generated on the bridge as
part of the cloud OAuth onboarding; that pairing flow is out of scope for
this adapter.

Docs: https://developers.meethue.com/develop/hue-api-v2/
"""

import re
from typing import Any

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

CLOUD_BASE = "https://api.meethue.com"
CLOUD_PATH_PREFIX = "/route/clip/v2/resource"

_RID_RE = re.compile(r"^[A-Za-z0-9-]{1,64}$")

_LIST_RESOURCES = {
    "hue.list_smart_scenes": ("smart_scene", "smart_scenes"),
    "hue.list_device_power": ("device_power", "device_power"),
    "hue.list_software_updates": ("device_software_update", "software_updates"),
    "hue.list_bridge_homes": ("bridge_home", "bridge_homes"),
    "hue.list_motion_sensors": ("motion", "motion_sensors"),
    "hue.list_camera_motion_sensors": ("camera_motion", "camera_motion_sensors"),
    "hue.list_grouped_motion_sensors": ("grouped_motion", "grouped_motion_sensors"),
    "hue.list_temperature_sensors": ("temperature", "temperature_sensors"),
    "hue.list_light_level_sensors": ("light_level", "light_level_sensors"),
    "hue.list_grouped_light_level_sensors": (
        "grouped_light_level",
        "grouped_light_level_sensors",
    ),
    "hue.list_contact_sensors": ("contact", "contact_sensors"),
    "hue.list_tamper_sensors": ("tamper", "tamper_sensors"),
    "hue.list_buttons": ("button", "buttons"),
    "hue.list_bell_buttons": ("bell_button", "bell_buttons"),
    "hue.list_rotaries": ("relative_rotary", "rotaries"),
    "hue.list_convenience_area_motion": (
        "convenience_area_motion",
        "convenience_area_motion",
    ),
    "hue.list_security_area_motion": ("security_area_motion", "security_area_motion"),
    "hue.list_motion_areas": ("motion_area_configuration", "motion_areas"),
    "hue.list_motion_area_candidates": (
        "motion_area_candidate",
        "motion_area_candidates",
    ),
    "hue.list_speakers": ("speaker", "speakers"),
    "hue.list_service_groups": ("service_group", "service_groups"),
    "hue.list_zigbee_connectivity": ("zigbee_connectivity", "zigbee_connectivity"),
    "hue.list_zgp_connectivity": ("zgp_connectivity", "zgp_connectivity"),
    "hue.list_wifi_connectivity": ("wifi_connectivity", "wifi_connectivity"),
    "hue.list_zigbee_device_discovery": (
        "zigbee_device_discovery",
        "zigbee_device_discovery",
    ),
    "hue.list_behavior_scripts": ("behavior_script", "behavior_scripts"),
    "hue.list_behavior_instances": ("behavior_instance", "behavior_instances"),
    "hue.list_geofence_clients": ("geofence_client", "geofence_clients"),
    "hue.list_geolocations": ("geolocation", "geolocations"),
    "hue.list_entertainment": ("entertainment", "entertainment"),
    "hue.list_entertainment_configurations": (
        "entertainment_configuration",
        "entertainment_configurations",
    ),
    "hue.list_homekit": ("homekit", "homekit"),
    "hue.list_matter": ("matter", "matter"),
    "hue.list_matter_fabrics": ("matter_fabric", "matter_fabrics"),
}

_RTYPE_RE = re.compile(r"^[a-z_]{1,40}$")

_GRADIENT_MODES = (
    "interpolated_palette",
    "interpolated_palette_mirrored",
    "random_pixelated",
)

_TIMED_EFFECTS = ("sunrise", "sunset", "no_effect")

_POWERUP_PRESETS = ("safety", "powerfail", "last_on_state", "custom")

_ZIGBEE_CHANNELS = ("channel_11", "channel_15", "channel_20", "channel_25")

_SIGNAL_COLOR_COUNTS = {"on_off_color": 1, "alternating": 2}

_GROUP_UNSUPPORTED = (
    "effect",
    "effect_speed",
    "gradient_points",
    "gradient_mode",
    "timed_effect",
    "timed_effect_duration_ms",
)

_SCENE_ACTION_UNSUPPORTED = (
    "brightness_step",
    "mirek_step",
    "alert",
    "signal",
    "signal_duration_ms",
    "signal_colors",
)

_ENABLE_RESOURCES = {
    "hue.update_motion_sensor": "motion",
    "hue.update_camera_motion_sensor": "camera_motion",
    "hue.update_grouped_motion_sensor": "grouped_motion",
    "hue.update_temperature_sensor": "temperature",
    "hue.update_light_level_sensor": "light_level",
    "hue.update_grouped_light_level_sensor": "grouped_light_level",
    "hue.update_contact_sensor": "contact",
    "hue.update_convenience_area_motion": "convenience_area_motion",
    "hue.update_security_area_motion": "security_area_motion",
    "hue.update_motion_area": "motion_area_configuration",
}

_GET_RESOURCES = {
    "hue.get_group": ("grouped_light", "group"),
    "hue.get_room": ("room", "room"),
    "hue.get_zone": ("zone", "zone"),
    "hue.get_scene": ("scene", "scene"),
    "hue.get_device": ("device", "device"),
    "hue.get_smart_scene": ("smart_scene", "smart_scene"),
    "hue.get_device_power": ("device_power", "device_power"),
    "hue.get_software_update": ("device_software_update", "software_update"),
    "hue.get_bridge_home": ("bridge_home", "bridge_home"),
    "hue.get_motion_sensor": ("motion", "motion_sensor"),
    "hue.get_camera_motion_sensor": ("camera_motion", "camera_motion_sensor"),
    "hue.get_grouped_motion_sensor": ("grouped_motion", "grouped_motion_sensor"),
    "hue.get_temperature_sensor": ("temperature", "temperature_sensor"),
    "hue.get_light_level_sensor": ("light_level", "light_level_sensor"),
    "hue.get_grouped_light_level_sensor": (
        "grouped_light_level",
        "grouped_light_level_sensor",
    ),
    "hue.get_contact_sensor": ("contact", "contact_sensor"),
    "hue.get_tamper_sensor": ("tamper", "tamper_sensor"),
    "hue.get_button": ("button", "button"),
    "hue.get_bell_button": ("bell_button", "bell_button"),
    "hue.get_rotary": ("relative_rotary", "rotary"),
    "hue.get_convenience_area_motion": (
        "convenience_area_motion",
        "convenience_area_motion",
    ),
    "hue.get_security_area_motion": ("security_area_motion", "security_area_motion"),
    "hue.get_motion_area": ("motion_area_configuration", "motion_area"),
    "hue.get_motion_area_candidate": ("motion_area_candidate", "motion_area_candidate"),
    "hue.get_speaker": ("speaker", "speaker"),
    "hue.get_service_group": ("service_group", "service_group"),
    "hue.get_zigbee_connectivity": ("zigbee_connectivity", "zigbee_connectivity"),
    "hue.get_zgp_connectivity": ("zgp_connectivity", "zgp_connectivity"),
    "hue.get_wifi_connectivity": ("wifi_connectivity", "wifi_connectivity"),
    "hue.get_zigbee_device_discovery": (
        "zigbee_device_discovery",
        "zigbee_device_discovery",
    ),
    "hue.get_behavior_script": ("behavior_script", "behavior_script"),
    "hue.get_behavior_instance": ("behavior_instance", "behavior_instance"),
    "hue.get_geofence_client": ("geofence_client", "geofence_client"),
    "hue.get_geolocation": ("geolocation", "geolocation"),
    "hue.get_entertainment": ("entertainment", "entertainment"),
    "hue.get_entertainment_configuration": (
        "entertainment_configuration",
        "entertainment_configuration",
    ),
    "hue.get_homekit": ("homekit", "homekit"),
    "hue.get_matter": ("matter", "matter"),
    "hue.get_matter_fabric": ("matter_fabric", "matter_fabric"),
}


class HueAdapter:
    def __init__(self):
        self._http_factory = lambda base_url, session=None: HTTPClient(
            base_url=base_url, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "hue.get_bridge", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "hue.list_lights": self._list_lights,
            "hue.get_light": self._get_light,
            "hue.set_light_state": self._set_light_state,
            "hue.list_groups": self._list_groups,
            "hue.set_group_state": self._set_group_state,
            "hue.list_rooms": self._list_rooms,
            "hue.list_zones": self._list_zones,
            "hue.list_scenes": self._list_scenes,
            "hue.activate_scene": self._activate_scene,
            "hue.list_devices": self._list_devices,
            "hue.list_resources": self._list_resources,
            "hue.get_bridge": self._get_bridge,
            "hue.create_room": self._create_room,
            "hue.update_room": self._update_room,
            "hue.delete_room": self._delete_room,
            "hue.create_zone": self._create_zone,
            "hue.update_zone": self._update_zone,
            "hue.delete_zone": self._delete_zone,
            "hue.create_scene": self._create_scene,
            "hue.update_scene": self._update_scene,
            "hue.delete_scene": self._delete_scene,
            "hue.create_smart_scene": self._create_smart_scene,
            "hue.update_smart_scene": self._update_smart_scene,
            "hue.activate_smart_scene": self._activate_smart_scene,
            "hue.delete_smart_scene": self._delete_smart_scene,
            "hue.update_device": self._update_device,
            "hue.set_device_usertest": self._set_device_usertest,
            "hue.set_light_powerup": self._set_light_powerup,
            "hue.update_service_group": self._update_service_group,
            "hue.identify_device": self._identify_device,
            "hue.delete_device": self._delete_device,
            "hue.install_software_update": self._install_software_update,
            "hue.update_button": self._update_button,
            "hue.create_behavior_instance": self._create_behavior_instance,
            "hue.update_behavior_instance": self._update_behavior_instance,
            "hue.delete_behavior_instance": self._delete_behavior_instance,
            "hue.create_geofence_client": self._create_geofence_client,
            "hue.update_geofence_client": self._update_geofence_client,
            "hue.delete_geofence_client": self._delete_geofence_client,
            "hue.update_geolocation": self._update_geolocation,
            "hue.search_zigbee_devices": self._search_zigbee_devices,
            "hue.set_zigbee_channel": self._set_zigbee_channel,
            "hue.reset_homekit": self._reset_homekit,
            "hue.reset_matter": self._reset_matter,
            "hue.delete_matter_fabric": self._delete_matter_fabric,
        }
        if capability in _LIST_RESOURCES:
            resource, key = _LIST_RESOURCES[capability]
            return {key: self._get(credentials, resource).get("data", [])}
        if capability in _GET_RESOURCES:
            resource, key = _GET_RESOURCES[capability]
            payload = self._get(credentials, resource, _rid(params))
            data = payload.get("data", [])
            return {key: data[0] if data else {}}
        if capability in _ENABLE_RESOURCES:
            return self._update_enabled(
                _ENABLE_RESOURCES[capability], params, credentials
            )
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- Transport ------------------------------------------------------------

    def _client(self, credentials: dict) -> tuple[HTTPClient, dict]:
        """Return (http, headers) for cloud transport."""
        access_token = credentials.get("access_token")
        app_key = credentials.get("application_key")

        if not access_token:
            raise ExecutionError(
                BAD_REQUEST,
                "missing credentials: access_token is required (cloud transport)",
            )
        if not app_key:
            raise ExecutionError(
                BAD_REQUEST,
                "missing credentials: application_key is required",
            )

        http = self._http_factory(CLOUD_BASE)
        headers = {
            "Authorization": f"Bearer {access_token}",
            "hue-application-key": app_key,
            "Accept": "application/json",
        }
        return http, headers

    def _get(self, credentials: dict, resource: str, rid: str | None = None) -> dict:
        http, headers = self._client(credentials)
        suffix = f"/{rid}" if rid else ""
        return http.get_json(f"{CLOUD_PATH_PREFIX}/{resource}{suffix}", headers=headers)

    def _put(self, credentials: dict, resource: str, rid: str, body: dict) -> dict:
        http, headers = self._client(credentials)
        resp = http.request(
            "PUT",
            f"{CLOUD_PATH_PREFIX}/{resource}/{rid}",
            headers=headers,
            json=body,
        )
        return resp.json() if resp.content else {}

    def _post(self, credentials: dict, resource: str, body: dict) -> dict:
        http, headers = self._client(credentials)
        # Hue has no idempotency key, so a retried create can make a duplicate.
        http.max_retries = 0
        resp = http.request(
            "POST", f"{CLOUD_PATH_PREFIX}/{resource}", headers=headers, json=body
        )
        return resp.json() if resp.content else {}

    def _delete(self, credentials: dict, resource: str, rid: str) -> dict:
        http, headers = self._client(credentials)
        resp = http.request(
            "DELETE", f"{CLOUD_PATH_PREFIX}/{resource}/{rid}", headers=headers
        )
        return resp.json() if resp.content else {}

    def _write(
        self, credentials: dict, method: str, resource: str, body=None, rid=None
    ) -> dict:
        if method == "POST":
            payload = self._post(credentials, resource, body)
        elif method == "PUT":
            payload = self._put(credentials, resource, rid, body)
        else:
            payload = self._delete(credentials, resource, rid)
        return {"result": payload.get("data", []), "errors": payload.get("errors", [])}

    # -- State builder shared by light + group --------------------------------

    @staticmethod
    def _build_state(
        params: dict,
        extra: dict | None = None,
        unsupported: tuple = (),
        target: str = "a light",
    ) -> dict:
        for name in unsupported:
            if params.get(name) is not None:
                raise ExecutionError(
                    BAD_REQUEST, f"{name} is not supported for {target}"
                )
        body: dict[str, Any] = dict(extra or {})

        if "on" in params and params["on"] is not None:
            on_val = params["on"]
            if isinstance(on_val, bool):
                body["on"] = {"on": on_val}
            elif isinstance(on_val, dict) and "on" in on_val:
                body["on"] = {"on": bool(on_val["on"])}
            else:
                raise ExecutionError(BAD_REQUEST, "on must be a boolean or {on: bool}")

        if params.get("brightness") is not None:
            brightness = float(params["brightness"])
            if not 0 <= brightness <= 100:
                raise ExecutionError(
                    BAD_REQUEST, "brightness must be between 0 and 100"
                )
            body["dimming"] = {"brightness": brightness}
        elif isinstance(params.get("dimming"), dict):
            body["dimming"] = params["dimming"]

        if isinstance(params.get("color"), dict):
            color = params["color"]
            xy = color.get("xy") if isinstance(color.get("xy"), dict) else color
            if not (isinstance(xy, dict) and "x" in xy and "y" in xy):
                raise ExecutionError(
                    BAD_REQUEST,
                    "color must be {xy: {x, y}} with CIE 1931 chromaticity",
                )
            body["color"] = {"xy": {"x": float(xy["x"]), "y": float(xy["y"])}}

        if params.get("mirek") is not None:
            body["color_temperature"] = {"mirek": int(params["mirek"])}
        elif isinstance(params.get("color_temperature"), dict):
            body["color_temperature"] = params["color_temperature"]

        if params.get("transition_ms") is not None:
            body.setdefault("dynamics", {})["duration"] = int(params["transition_ms"])

        if params.get("brightness_step"):
            step = float(params["brightness_step"])
            if not -100 <= step <= 100:
                raise ExecutionError(
                    BAD_REQUEST, "brightness_step must be between -100 and 100"
                )
            body["dimming_delta"] = {
                "action": "up" if step > 0 else "down",
                "brightness_delta": abs(step),
            }

        if params.get("mirek_step"):
            step = int(params["mirek_step"])
            body["color_temperature_delta"] = {
                "action": "up" if step > 0 else "down",
                "mirek_delta": abs(step),
            }

        if params.get("effect") is not None:
            body["effects"] = {"effect": params["effect"]}

        if params.get("alert") is not None and _bool(params, "alert"):
            body["alert"] = {"action": "breathe"}

        if params.get("signal") is not None:
            body["signaling"] = _signaling(params)
        elif params.get("signal_colors") is not None:
            raise ExecutionError(BAD_REQUEST, "signal_colors needs signal to be set")

        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "set_state requires at least one of: on, brightness, color, mirek, "
                "brightness_step, mirek_step, effect, alert, signal",
            )
        return body

    @staticmethod
    def _gradient(params: dict) -> dict:
        if params.get("gradient_points") is None:
            return {}
        points = []
        for point in _list_param(params, "gradient_points"):
            if not (isinstance(point, dict) and "x" in point and "y" in point):
                raise ExecutionError(BAD_REQUEST, "each gradient point must be {x, y}")
            points.append(
                {"color": {"xy": {"x": float(point["x"]), "y": float(point["y"])}}}
            )
        if not 2 <= len(points) <= 5:
            raise ExecutionError(BAD_REQUEST, "gradient_points needs 2 to 5 points")
        gradient: dict[str, Any] = {"points": points}
        if params.get("gradient_mode") is not None:
            gradient["mode"] = _enum(params, "gradient_mode", _GRADIENT_MODES)
        return {"gradient": gradient}

    def _light_extras(self, params: dict) -> dict:
        extra = self._gradient(params)
        if params.get("timed_effect") is not None:
            timed: dict[str, Any] = {
                "effect": _enum(params, "timed_effect", _TIMED_EFFECTS)
            }
            if params.get("timed_effect_duration_ms") is not None:
                timed["duration"] = int(params["timed_effect_duration_ms"])
            elif timed["effect"] != "no_effect":
                raise ExecutionError(
                    BAD_REQUEST, "timed_effect_duration_ms is required for this effect"
                )
            extra["timed_effects"] = timed
        if params.get("effect_speed") is not None:
            speed = float(params["effect_speed"])
            if not 0 <= speed <= 1:
                raise ExecutionError(
                    BAD_REQUEST, "effect_speed must be between 0 and 1"
                )
            extra["effects_v2"] = {
                "action": {
                    "effect": _required(params, "effect"),
                    "parameters": {"speed": speed},
                }
            }
        return extra

    # -- Lights ---------------------------------------------------------------

    def _list_lights(self, params: dict, credentials: dict) -> dict:
        payload = self._get(credentials, "light")
        return {"lights": payload.get("data", [])}

    def _get_light(self, params: dict, credentials: dict) -> dict:
        rid = _rid(params)
        payload = self._get(credentials, "light", rid)
        data = payload.get("data", [])
        return {"light": data[0] if data else {}}

    def _set_light_state(self, params: dict, credentials: dict) -> dict:
        rid = _rid(params)
        extra = self._light_extras(params)
        body = self._build_state(params, extra)
        if "effects_v2" in body:
            body.pop("effects", None)
        payload = self._put(credentials, "light", rid, body)
        return {"result": payload.get("data", []), "errors": payload.get("errors", [])}

    def _set_light_powerup(self, params: dict, credentials: dict) -> dict:
        rid = _rid(params)
        preset = _enum(params, "preset", _POWERUP_PRESETS)
        powerup: dict[str, Any] = {"preset": preset}
        custom_fields = ("on_mode", "dimming_mode", "color_mode")
        if preset != "custom":
            if any(params.get(f) is not None for f in custom_fields):
                raise ExecutionError(
                    BAD_REQUEST,
                    "on_mode, dimming_mode and color_mode need preset custom",
                )
        else:
            powerup.update(self._powerup_custom(params))
        body = {"powerup": powerup}
        return self._write(credentials, "PUT", "light", body, rid)

    @staticmethod
    def _powerup_custom(params: dict) -> dict:
        out: dict[str, Any] = {}
        on_mode = _enum(params, "on_mode", ("on", "toggle", "previous"))
        out["on"] = {"mode": on_mode}
        if on_mode == "on":
            on_val = params.get("on")
            if not isinstance(on_val, bool):
                raise ExecutionError(BAD_REQUEST, "on is required when on_mode is on")
            out["on"]["on"] = {"on": on_val}
        if params.get("dimming_mode") is not None:
            mode = _enum(params, "dimming_mode", ("dimming", "previous"))
            out["dimming"] = {"mode": mode}
            if mode == "dimming":
                brightness = float(_required(params, "brightness"))
                if not 0 <= brightness <= 100:
                    raise ExecutionError(
                        BAD_REQUEST, "brightness must be between 0 and 100"
                    )
                out["dimming"]["dimming"] = {"brightness": brightness}
        if params.get("color_mode") is not None:
            mode = _enum(
                params, "color_mode", ("color_temperature", "color", "previous")
            )
            out["color"] = {"mode": mode}
            if mode == "color_temperature":
                out["color"]["color_temperature"] = {
                    "mirek": int(_required(params, "mirek"))
                }
            elif mode == "color":
                xy = _required(params, "color").get("xy") or {}
                if not ("x" in xy and "y" in xy):
                    raise ExecutionError(BAD_REQUEST, "color must be {xy: {x, y}}")
                out["color"]["color"] = {
                    "xy": {"x": float(xy["x"]), "y": float(xy["y"])}
                }
        return out

    # -- Groups (grouped_light) -----------------------------------------------

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        payload = self._get(credentials, "grouped_light")
        return {"groups": payload.get("data", [])}

    def _set_group_state(self, params: dict, credentials: dict) -> dict:
        rid = _rid(params)
        body = self._build_state(
            params, unsupported=_GROUP_UNSUPPORTED, target="a group"
        )
        payload = self._put(credentials, "grouped_light", rid, body)
        return {"result": payload.get("data", []), "errors": payload.get("errors", [])}

    # -- Rooms / Zones / Scenes / Devices -------------------------------------

    def _list_rooms(self, params: dict, credentials: dict) -> dict:
        payload = self._get(credentials, "room")
        return {"rooms": payload.get("data", [])}

    def _list_zones(self, params: dict, credentials: dict) -> dict:
        payload = self._get(credentials, "zone")
        return {"zones": payload.get("data", [])}

    def _list_scenes(self, params: dict, credentials: dict) -> dict:
        payload = self._get(credentials, "scene")
        return {"scenes": payload.get("data", [])}

    def _activate_scene(self, params: dict, credentials: dict) -> dict:
        rid = _rid(params)
        action = params.get("action", "active")
        body = {"recall": {"action": action}}
        if params.get("duration_ms") is not None:
            body["recall"]["duration"] = int(params["duration_ms"])
        payload = self._put(credentials, "scene", rid, body)
        return {"result": payload.get("data", []), "errors": payload.get("errors", [])}

    def _list_devices(self, params: dict, credentials: dict) -> dict:
        payload = self._get(credentials, "device")
        return {"devices": payload.get("data", [])}

    # -- Room / zone management ----------------------------------------------

    @staticmethod
    def _group_body(params: dict, child_param: str, child_rtype: str) -> dict:
        body: dict[str, Any] = {}
        metadata = {k: params[k] for k in ("name", "archetype") if params.get(k)}
        if metadata:
            body["metadata"] = metadata
        if params.get(child_param) is not None:
            body["children"] = [
                {"rid": _valid_rid(c, child_param), "rtype": child_rtype}
                for c in _list_param(params, child_param)
            ]
        return body

    def _create_group(self, params, credentials, resource, child_param, rtype):
        _required(params, "name")
        _required(params, "archetype")
        body = self._group_body(params, child_param, rtype)
        body.setdefault("children", [])
        return self._write(credentials, "POST", resource, body)

    def _update_group(self, params, credentials, resource, child_param, rtype):
        rid = _rid(params)
        body = self._group_body(params, child_param, rtype)
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                f"update requires at least one of: name, archetype, {child_param}",
            )
        return self._write(credentials, "PUT", resource, body, rid)

    def _create_room(self, params: dict, credentials: dict) -> dict:
        return self._create_group(params, credentials, "room", "device_rids", "device")

    def _update_room(self, params: dict, credentials: dict) -> dict:
        return self._update_group(params, credentials, "room", "device_rids", "device")

    def _delete_room(self, params: dict, credentials: dict) -> dict:
        return self._write(credentials, "DELETE", "room", rid=_rid(params))

    def _create_zone(self, params: dict, credentials: dict) -> dict:
        return self._create_group(params, credentials, "zone", "light_rids", "light")

    def _update_zone(self, params: dict, credentials: dict) -> dict:
        return self._update_group(params, credentials, "zone", "light_rids", "light")

    def _delete_zone(self, params: dict, credentials: dict) -> dict:
        return self._write(credentials, "DELETE", "zone", rid=_rid(params))

    # -- Scene management -----------------------------------------------------

    def _scene_actions(self, params: dict) -> list[dict]:
        actions = []
        for item in _list_param(params, "actions"):
            if not isinstance(item, dict):
                raise ExecutionError(BAD_REQUEST, "each action must be an object")
            actions.append(
                {
                    "target": {"rid": _rid(item, "light_rid"), "rtype": "light"},
                    "action": self._build_state(
                        item,
                        self._gradient(item),
                        unsupported=_SCENE_ACTION_UNSUPPORTED,
                        target="a scene action",
                    ),
                }
            )
        return actions

    def _scene_body(self, params: dict) -> dict:
        body: dict[str, Any] = {}
        if params.get("name"):
            body["metadata"] = {"name": params["name"]}
        if params.get("actions") is not None:
            body["actions"] = self._scene_actions(params)
        if params.get("speed") is not None:
            speed = float(params["speed"])
            if not 0 <= speed <= 1:
                raise ExecutionError(BAD_REQUEST, "speed must be between 0 and 1")
            body["speed"] = speed
        if params.get("auto_dynamic") is not None:
            body["auto_dynamic"] = _bool(params, "auto_dynamic")
        palette = self._scene_palette(params)
        if palette:
            body["palette"] = palette
        return body

    @staticmethod
    def _scene_palette(params: dict) -> dict:
        palette: dict[str, Any] = {}
        colors = []
        for entry in _list_param(params, "palette_colors"):
            if not (isinstance(entry, dict) and "x" in entry and "y" in entry):
                raise ExecutionError(BAD_REQUEST, "each palette color must be {x, y}")
            item: dict[str, Any] = {
                "color": {"xy": {"x": float(entry["x"]), "y": float(entry["y"])}}
            }
            if entry.get("brightness") is not None:
                item["dimming"] = {"brightness": float(entry["brightness"])}
            colors.append(item)
        if len(colors) > 9:
            raise ExecutionError(BAD_REQUEST, "palette_colors allows at most 9 colors")
        if colors:
            palette["color"] = colors
        if params.get("palette_mirek") is not None:
            temp: dict[str, Any] = {
                "color_temperature": {"mirek": int(params["palette_mirek"])}
            }
            if params.get("palette_brightness") is not None:
                temp["dimming"] = {"brightness": float(params["palette_brightness"])}
            palette["color_temperature"] = [temp]
        if params.get("palette_brightness") is not None:
            palette["dimming"] = [{"brightness": float(params["palette_brightness"])}]
        effects = _list_param(params, "palette_effects")
        if len(effects) > 3:
            raise ExecutionError(
                BAD_REQUEST, "palette_effects allows at most 3 effects"
            )
        if effects:
            palette["effects"] = [{"effect": e} for e in effects]
        return palette

    def _create_scene(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        _required(params, "actions")
        body = {
            "type": "scene",
            **self._scene_body(params),
            "group": _group_ref(params),
        }
        return self._write(credentials, "POST", "scene", body)

    def _update_scene(self, params: dict, credentials: dict) -> dict:
        rid = _rid(params)
        body = self._scene_body(params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update requires at least one of: name, actions, speed, auto_dynamic, "
                "palette_colors, palette_mirek, palette_brightness, palette_effects",
            )
        return self._write(credentials, "PUT", "scene", body, rid)

    def _delete_scene(self, params: dict, credentials: dict) -> dict:
        return self._write(credentials, "DELETE", "scene", rid=_rid(params))

    # -- Smart scenes ---------------------------------------------------------

    @staticmethod
    def _week_timeslots(params: dict) -> list[dict]:
        days = []
        for day in _list_param(params, "week_timeslots"):
            if not isinstance(day, dict):
                raise ExecutionError(
                    BAD_REQUEST, "each week_timeslots entry is an object"
                )
            slots = []
            for slot in _list_param(day, "timeslots"):
                if not isinstance(slot, dict):
                    raise ExecutionError(BAD_REQUEST, "each timeslot must be an object")
                kind = slot.get("start_kind", "time")
                start: dict[str, Any] = {"kind": kind}
                if kind == "time":
                    start["time"] = {
                        "hour": int(_required(slot, "hour")),
                        "minute": int(slot.get("minute") or 0),
                        "second": int(slot.get("second") or 0),
                    }
                slots.append(
                    {
                        "start_time": start,
                        "target": {"rid": _rid(slot, "scene_rid"), "rtype": "scene"},
                    }
                )
            days.append(
                {"timeslots": slots, "recurrence": _list_param(day, "recurrence")}
            )
        return days

    def _smart_scene_body(self, params: dict) -> dict:
        body: dict[str, Any] = {}
        if params.get("name"):
            body["metadata"] = {"name": params["name"]}
        if params.get("week_timeslots") is not None:
            body["week_timeslots"] = self._week_timeslots(params)
        if params.get("transition_duration_ms") is not None:
            body["transition_duration"] = int(params["transition_duration_ms"])
        return body

    def _create_smart_scene(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        _required(params, "week_timeslots")
        body = {
            "type": "smart_scene",
            **self._smart_scene_body(params),
            "group": _group_ref(params),
        }
        if params.get("activate") is not None and _bool(params, "activate"):
            body["recall"] = {"action": "activate"}
        return self._write(credentials, "POST", "smart_scene", body)

    def _update_smart_scene(self, params: dict, credentials: dict) -> dict:
        rid = _rid(params)
        body = self._smart_scene_body(params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update requires at least one of: name, week_timeslots, "
                "transition_duration_ms",
            )
        return self._write(credentials, "PUT", "smart_scene", body, rid)

    def _activate_smart_scene(self, params: dict, credentials: dict) -> dict:
        rid = _rid(params)
        action = params.get("action") or "activate"
        if action not in ("activate", "deactivate"):
            raise ExecutionError(BAD_REQUEST, "action must be activate or deactivate")
        body = {"recall": {"action": action}}
        return self._write(credentials, "PUT", "smart_scene", body, rid)

    def _delete_smart_scene(self, params: dict, credentials: dict) -> dict:
        return self._write(credentials, "DELETE", "smart_scene", rid=_rid(params))

    # -- Devices ---------------------------------------------------------------

    def _update_device(self, params: dict, credentials: dict) -> dict:
        rid = _rid(params)
        metadata = {k: params[k] for k in ("name", "archetype") if params.get(k)}
        if not metadata:
            raise ExecutionError(
                BAD_REQUEST, "update requires at least one of: name, archetype"
            )
        return self._write(credentials, "PUT", "device", {"metadata": metadata}, rid)

    def _identify_device(self, params: dict, credentials: dict) -> dict:
        body = {"identify": {"action": "identify"}}
        return self._write(credentials, "PUT", "device", body, _rid(params))

    def _set_device_usertest(self, params: dict, credentials: dict) -> dict:
        rid = _rid(params)
        enabled = _required(params, "enabled")
        if not isinstance(enabled, bool):
            raise ExecutionError(BAD_REQUEST, "enabled must be a boolean")
        body = {"usertest": {"usertest": enabled}}
        return self._write(credentials, "PUT", "device", body, rid)

    def _delete_device(self, params: dict, credentials: dict) -> dict:
        return self._write(credentials, "DELETE", "device", rid=_rid(params))

    def _install_software_update(self, params: dict, credentials: dict) -> dict:
        body = {"install": {"install_state": "install"}}
        return self._write(
            credentials, "PUT", "device_software_update", body, _rid(params)
        )

    # -- Sensors ---------------------------------------------------------------

    def _update_enabled(self, resource: str, params: dict, credentials: dict) -> dict:
        rid = _rid(params)
        body: dict[str, Any] = {}
        if params.get("enabled") is not None:
            if not isinstance(params["enabled"], bool):
                raise ExecutionError(BAD_REQUEST, "enabled must be a boolean")
            body["enabled"] = params["enabled"]
        if resource == "motion" and params.get("sensitivity") is not None:
            body["sensitivity"] = {"sensitivity": int(params["sensitivity"])}
        if not body:
            raise ExecutionError(BAD_REQUEST, "update requires a field to change")
        return self._write(credentials, "PUT", resource, body, rid)

    def _update_button(self, params: dict, credentials: dict) -> dict:
        rid = _rid(params)
        interval = int(_required(params, "repeat_interval_ms"))
        body = {"button": {"repeat_interval": interval}}
        return self._write(credentials, "PUT", "button", body, rid)

    def _update_service_group(self, params: dict, credentials: dict) -> dict:
        rid = _rid(params)
        _required(params, "services")
        services = []
        for item in _list_param(params, "services"):
            if not isinstance(item, dict):
                raise ExecutionError(BAD_REQUEST, "each service must be {rid, rtype}")
            rtype = item.get("rtype")
            if not isinstance(rtype, str) or not _RTYPE_RE.match(rtype):
                raise ExecutionError(BAD_REQUEST, "rtype must be a Hue resource type")
            services.append({"rid": _rid(item), "rtype": rtype})
        body = {"services": services}
        return self._write(credentials, "PUT", "service_group", body, rid)

    # -- Automations -----------------------------------------------------------

    @staticmethod
    def _behavior_body(params: dict) -> dict:
        body: dict[str, Any] = {}
        if params.get("name"):
            body["metadata"] = {"name": params["name"]}
        if params.get("enabled") is not None:
            body["enabled"] = _bool(params, "enabled")
        if params.get("configuration") is not None:
            if not isinstance(params["configuration"], dict):
                raise ExecutionError(BAD_REQUEST, "configuration must be an object")
            body["configuration"] = params["configuration"]
        return body

    def _create_behavior_instance(self, params: dict, credentials: dict) -> dict:
        _required(params, "configuration")
        body = {
            "type": "behavior_instance",
            "script_id": _rid(params, "script_id"),
            "enabled": True,
            **self._behavior_body(params),
        }
        return self._write(credentials, "POST", "behavior_instance", body)

    def _update_behavior_instance(self, params: dict, credentials: dict) -> dict:
        rid = _rid(params)
        body = self._behavior_body(params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update requires at least one of: name, enabled, configuration",
            )
        return self._write(credentials, "PUT", "behavior_instance", body, rid)

    def _delete_behavior_instance(self, params: dict, credentials: dict) -> dict:
        return self._write(credentials, "DELETE", "behavior_instance", rid=_rid(params))

    # -- Geofencing / location -----------------------------------------------

    def _create_geofence_client(self, params: dict, credentials: dict) -> dict:
        body = {"type": "geofence_client", "name": _required(params, "name")}
        if params.get("is_at_home") is not None:
            body["is_at_home"] = _bool(params, "is_at_home")
        return self._write(credentials, "POST", "geofence_client", body)

    def _update_geofence_client(self, params: dict, credentials: dict) -> dict:
        rid = _rid(params)
        body: dict[str, Any] = {}
        if params.get("name"):
            body["name"] = params["name"]
        if params.get("is_at_home") is not None:
            body["is_at_home"] = _bool(params, "is_at_home")
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update requires at least one of: name, is_at_home"
            )
        return self._write(credentials, "PUT", "geofence_client", body, rid)

    def _delete_geofence_client(self, params: dict, credentials: dict) -> dict:
        return self._write(credentials, "DELETE", "geofence_client", rid=_rid(params))

    def _update_geolocation(self, params: dict, credentials: dict) -> dict:
        rid = _rid(params)
        latitude = float(_required(params, "latitude"))
        longitude = float(_required(params, "longitude"))
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ExecutionError(BAD_REQUEST, "latitude or longitude out of range")
        body = {"latitude": latitude, "longitude": longitude}
        return self._write(credentials, "PUT", "geolocation", body, rid)

    # -- Zigbee / HomeKit / Matter -------------------------------------------

    def _search_zigbee_devices(self, params: dict, credentials: dict) -> dict:
        body = {"action": {"action_type": "search"}}
        return self._write(
            credentials, "PUT", "zigbee_device_discovery", body, _rid(params)
        )

    def _set_zigbee_channel(self, params: dict, credentials: dict) -> dict:
        rid = _rid(params)
        channel = _required(params, "channel")
        if channel not in _ZIGBEE_CHANNELS:
            raise ExecutionError(
                BAD_REQUEST, f"channel must be one of: {', '.join(_ZIGBEE_CHANNELS)}"
            )
        body = {"channel": {"value": channel}}
        return self._write(credentials, "PUT", "zigbee_connectivity", body, rid)

    def _reset_homekit(self, params: dict, credentials: dict) -> dict:
        body = {"action": "homekit_reset"}
        return self._write(credentials, "PUT", "homekit", body, _rid(params))

    def _reset_matter(self, params: dict, credentials: dict) -> dict:
        body = {"action": "matter_reset"}
        return self._write(credentials, "PUT", "matter", body, _rid(params))

    def _delete_matter_fabric(self, params: dict, credentials: dict) -> dict:
        return self._write(credentials, "DELETE", "matter_fabric", rid=_rid(params))

    # -- Bridge / inventory ---------------------------------------------------

    def _list_resources(self, params: dict, credentials: dict) -> dict:
        http, headers = self._client(credentials)
        payload = http.get_json(CLOUD_PATH_PREFIX, headers=headers)
        return {"resources": payload.get("data", [])}

    def _get_bridge(self, params: dict, credentials: dict) -> dict:
        data = self._get(credentials, "bridge").get("data", [])
        return {"bridge": data[0] if data else {}}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _list_param(params: dict, name: str) -> list:
    value = params.get(name)
    if value is None:
        return []
    if not isinstance(value, list):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an array")
    return value


def _bool(params: dict, name: str) -> bool:
    value = params[name]
    if not isinstance(value, bool):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a boolean")
    return value


def _signaling(params: dict) -> dict:
    signal = params["signal"]
    signaling: dict[str, Any] = {"signal": signal}
    if params.get("signal_duration_ms") is not None:
        signaling["duration"] = int(params["signal_duration_ms"])
    colors = []
    for point in _list_param(params, "signal_colors"):
        if not (isinstance(point, dict) and "x" in point and "y" in point):
            raise ExecutionError(BAD_REQUEST, "each signal color must be {x, y}")
        colors.append({"xy": {"x": float(point["x"]), "y": float(point["y"])}})
    needed = _SIGNAL_COLOR_COUNTS.get(signal)
    if needed is None and colors:
        raise ExecutionError(
            BAD_REQUEST, "signal_colors only applies to on_off_color and alternating"
        )
    if needed is not None and len(colors) != needed:
        raise ExecutionError(
            BAD_REQUEST, f"signal {signal} needs exactly {needed} signal_colors"
        )
    if colors:
        signaling["color"] = colors
    return signaling


def _enum(params: dict, name: str, allowed: tuple) -> str:
    value = _required(params, name)
    if value not in allowed:
        raise ExecutionError(
            BAD_REQUEST, f"{name} must be one of: {', '.join(allowed)}"
        )
    return value


def _group_ref(params: dict) -> dict:
    group_type = _required(params, "group_type")
    if group_type not in ("room", "zone"):
        raise ExecutionError(BAD_REQUEST, "group_type must be room or zone")
    return {"rid": _rid(params, "group_rid"), "rtype": group_type}


def _rid(params: dict, name: str = "rid") -> str:
    return _valid_rid(_required(params, name), name)


def _valid_rid(value: Any, name: str) -> str:
    if not isinstance(value, str) or not _RID_RE.match(value):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a Hue resource id")
    return value
