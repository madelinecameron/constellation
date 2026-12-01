"""Philips Hue connector capability declarations.

Cloud-only transport (Hue Remote API at ``https://api.meethue.com``). Auth is
``FlowGenericOAuth2`` — the wrapper handles ``access_token`` minting; the
adapter additionally requires ``application_key`` (the bridge "username"
generated during onboarding).

The Hue Remote API does not expose per-resource OAuth scopes — a token grants
full access to the linked bridge. ``required_scopes`` and ``scope_options``
are therefore left empty everywhere; capability-level deny is the
permissioning lever (notably ``set_light_state``, ``set_group_state``, and
``activate_scene``).
"""


def _light_rid_prop():
    return {
        "type": "string",
        "description": "Hue light resource id (UUID v4)",
        "x-enum-from": "hue.list_lights",
        "x-enum-value-path": "$.lights[*].id",
        "x-enum-label-path": "$.lights[*].metadata.name",
    }


def _group_rid_prop():
    return {
        "type": "string",
        "description": "Hue grouped_light resource id (UUID v4)",
        "x-enum-from": "hue.list_groups",
        "x-enum-value-path": "$.groups[*].id",
        "x-enum-label-path": "$.groups[*].id",
    }


def _scene_rid_prop():
    return {
        "type": "string",
        "description": "Hue scene resource id (UUID v4)",
        "x-enum-from": "hue.list_scenes",
        "x-enum-value-path": "$.scenes[*].id",
        "x-enum-label-path": "$.scenes[*].metadata.name",
    }


def _rid_prop(list_cap: str, list_key: str, noun: str, label: str = "id") -> dict:
    return {
        "type": "string",
        "description": f"Hue {noun} id, from {list_cap}",
        "x-enum-from": list_cap,
        "x-enum-value-path": f"$.{list_key}[*].id",
        "x-enum-label-path": f"$.{list_key}[*].{label}",
    }


def _list_cap(capability_id: str, description: str) -> dict:
    return {
        "capability_id": capability_id,
        "provider": "hue",
        "description": description,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    }


def _get_cap(capability_id: str, description: str, rid_prop: dict) -> dict:
    return {
        "capability_id": capability_id,
        "provider": "hue",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "properties": {"rid": rid_prop},
            "required": ["rid"],
        },
        "required_scopes": [],
    }


def _room_rid_prop():
    return _rid_prop("hue.list_rooms", "rooms", "room", "metadata.name")


def _zone_rid_prop():
    return _rid_prop("hue.list_zones", "zones", "zone", "metadata.name")


def _device_rid_prop():
    return _rid_prop("hue.list_devices", "devices", "device", "metadata.name")


def _smart_scene_rid_prop():
    return _rid_prop(
        "hue.list_smart_scenes", "smart_scenes", "smart scene", "metadata.name"
    )


_STATE_PROPS = {
    "on": {
        "type": "boolean",
        "description": "True to turn on, false to turn off",
    },
    "brightness": {
        "type": "number",
        "minimum": 0,
        "maximum": 100,
        "description": "Brightness percentage 0-100",
    },
    "color": {
        "type": "object",
        "description": "CIE 1931 xy chromaticity. Shape: {xy: {x: 0..1, y: 0..1}}.",
        "properties": {
            "xy": {
                "type": "object",
                "properties": {
                    "x": {"type": "number", "minimum": 0, "maximum": 1},
                    "y": {"type": "number", "minimum": 0, "maximum": 1},
                },
                "required": ["x", "y"],
            },
        },
    },
    "mirek": {
        "type": "integer",
        "minimum": 153,
        "maximum": 500,
        "description": "Color temperature in mireds (153=6500K cool, 500=2000K warm)",
    },
    "transition_ms": {
        "type": "integer",
        "minimum": 0,
        "description": "Optional transition duration in milliseconds",
    },
}

_ALERT_PROPS = {
    "brightness_step": {
        "type": "number",
        "minimum": -100,
        "maximum": 100,
        "description": "Relative brightness change in percent; negative dims, positive brightens",
    },
    "mirek_step": {
        "type": "integer",
        "minimum": -347,
        "maximum": 347,
        "description": "Relative color temperature change in mireds; positive is warmer",
    },
    "alert": {
        "type": "boolean",
        "description": "True to play one breathe cycle to identify the light",
    },
    "signal": {
        "type": "string",
        "enum": ["no_signal", "on_off", "on_off_color", "alternating"],
        "description": "Signal pattern to play; no_signal stops an active signal",
    },
    "signal_duration_ms": {
        "type": "integer",
        "minimum": 0,
        "maximum": 65534000,
        "description": "How long the signal plays, in milliseconds (1 second steps)",
    },
    "signal_colors": {
        "type": "array",
        "minItems": 1,
        "maxItems": 2,
        "items": {
            "type": "object",
            "properties": {
                "x": {"type": "number", "minimum": 0, "maximum": 1},
                "y": {"type": "number", "minimum": 0, "maximum": 1},
            },
            "required": ["x", "y"],
        },
        "description": "CIE xy signal colors: 1 for on_off_color, 2 for alternating",
    },
}

_EFFECTS = [
    "prism",
    "opal",
    "glisten",
    "sparkle",
    "fire",
    "candle",
    "underwater",
    "cosmos",
    "sunbeam",
    "enchant",
    "no_effect",
]

_EFFECT_PROP = {
    "effect": {
        "type": "string",
        "enum": _EFFECTS,
        "description": "Light effect to run; no_effect stops it. See supported effects on the light",
    },
}

_XY_POINT = {
    "type": "object",
    "properties": {
        "x": {"type": "number", "minimum": 0, "maximum": 1},
        "y": {"type": "number", "minimum": 0, "maximum": 1},
    },
    "required": ["x", "y"],
}

_GRADIENT_PROPS = {
    "gradient_points": {
        "type": "array",
        "minItems": 2,
        "maxItems": 5,
        "items": _XY_POINT,
        "description": "Gradient colors as CIE xy points, 2 to 5, for gradient lights only",
    },
    "gradient_mode": {
        "type": "string",
        "enum": [
            "interpolated_palette",
            "interpolated_palette_mirrored",
            "random_pixelated",
        ],
        "description": "How the gradient points are spread; see mode_values on the light",
    },
}

_LIGHT_EXTRA_PROPS = {
    **_GRADIENT_PROPS,
    "timed_effect": {
        "type": "string",
        "enum": ["sunrise", "sunset", "no_effect"],
        "description": "Timed effect to run; no_effect stops it",
    },
    "timed_effect_duration_ms": {
        "type": "integer",
        "minimum": 0,
        "maximum": 21600000,
        "description": "Timed effect length in milliseconds; required unless timed_effect is no_effect",
    },
    "effect_speed": {
        "type": "number",
        "minimum": 0,
        "maximum": 1,
        "description": "Effect speed from 0 (slowest) to 1 (fastest); needs effect to be set",
    },
}

_ARCHETYPES = [
    "living_room",
    "kitchen",
    "dining",
    "bedroom",
    "kids_bedroom",
    "bathroom",
    "nursery",
    "recreation",
    "office",
    "gym",
    "hallway",
    "toilet",
    "front_door",
    "garage",
    "terrace",
    "garden",
    "driveway",
    "carport",
    "home",
    "downstairs",
    "upstairs",
    "top_floor",
    "attic",
    "guest_room",
    "staircase",
    "lounge",
    "man_cave",
    "computer",
    "studio",
    "music",
    "tv",
    "reading",
    "closet",
    "storage",
    "laundry_room",
    "balcony",
    "porch",
    "barbecue",
    "pool",
    "other",
]


def _group_props(
    kind: str, child_param: str, child_desc: str, child_prop: dict
) -> dict:
    return {
        "name": {
            "type": "string",
            "minLength": 1,
            "maxLength": 32,
            "description": f"Display name for the {kind}",
        },
        "archetype": {
            "type": "string",
            "enum": _ARCHETYPES,
            "description": f"{kind.capitalize()} type, used for the icon in the Hue app",
        },
        child_param: {
            "type": "array",
            "items": child_prop,
            "description": child_desc,
        },
    }


_ROOM_PROPS = _group_props(
    "room",
    "device_rids",
    "Device ids from hue.list_devices; replaces the room's device list",
    _device_rid_prop(),
)
_ZONE_PROPS = _group_props(
    "zone",
    "light_rids",
    "Light ids from hue.list_lights; replaces the zone's light list",
    _light_rid_prop(),
)

_SCENE_ACTION_ITEM = {
    "type": "object",
    "properties": {
        "light_rid": {
            **_light_rid_prop(),
            "description": "Light id from hue.list_lights",
        },
        "on": _STATE_PROPS["on"],
        "brightness": _STATE_PROPS["brightness"],
        "color": _STATE_PROPS["color"],
        "mirek": _STATE_PROPS["mirek"],
        "effect": _EFFECT_PROP["effect"],
        "transition_ms": _STATE_PROPS["transition_ms"],
        **_GRADIENT_PROPS,
    },
    "required": ["light_rid"],
}

_SCENE_PROPS = {
    "name": {
        "type": "string",
        "minLength": 1,
        "maxLength": 32,
        "description": "Display name for the scene",
    },
    "actions": {
        "type": "array",
        "items": _SCENE_ACTION_ITEM,
        "description": "Per-light target state; replaces all scene actions when given",
    },
    "speed": {
        "type": "number",
        "minimum": 0,
        "maximum": 1,
        "description": "Dynamic scene speed from 0 (slowest) to 1 (fastest)",
    },
    "auto_dynamic": {
        "type": "boolean",
        "description": "True to start the scene in dynamic mode when recalled",
    },
    "palette_colors": {
        "type": "array",
        "maxItems": 9,
        "items": {
            **_XY_POINT,
            "properties": {
                **_XY_POINT["properties"],
                "brightness": {"type": "number", "minimum": 0, "maximum": 100},
            },
        },
        "description": "Dynamic palette colors as CIE xy points with optional brightness, up to 9",
    },
    "palette_mirek": {
        "type": "integer",
        "minimum": 153,
        "maximum": 500,
        "description": "Dynamic palette color temperature in mireds",
    },
    "palette_brightness": {
        "type": "number",
        "minimum": 0,
        "maximum": 100,
        "description": "Dynamic palette brightness percentage 0-100",
    },
    "palette_effects": {
        "type": "array",
        "maxItems": 3,
        "items": {"type": "string", "enum": _EFFECTS},
        "description": "Effects to cycle through in the dynamic palette, up to 3",
    },
}

_GROUP_REF_PROPS = {
    "group_rid": {
        "type": "string",
        "description": "Room id from hue.list_rooms or zone id from hue.list_zones",
    },
    "group_type": {
        "type": "string",
        "enum": ["room", "zone"],
        "description": "Whether group_rid is a room or a zone",
    },
}

_WEEKDAYS = [
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]

_SMART_SCENE_PROPS = {
    "name": {
        "type": "string",
        "minLength": 1,
        "maxLength": 32,
        "description": "Display name for the smart scene",
    },
    "week_timeslots": {
        "type": "array",
        "description": "Schedule per set of weekdays; replaces the whole schedule when given",
        "items": {
            "type": "object",
            "properties": {
                "recurrence": {
                    "type": "array",
                    "items": {"type": "string", "enum": _WEEKDAYS},
                    "description": "Weekdays this set of timeslots applies to",
                },
                "timeslots": {
                    "type": "array",
                    "description": "Ordered timeslots; each starts a scene",
                    "items": {
                        "type": "object",
                        "properties": {
                            "start_kind": {
                                "type": "string",
                                "enum": ["time", "sunset"],
                                "default": "time",
                                "description": "Start at a clock time or at sunset",
                            },
                            "hour": {
                                "type": "integer",
                                "minimum": 0,
                                "maximum": 23,
                                "description": "Start hour, required when start_kind is time",
                            },
                            "minute": {
                                "type": "integer",
                                "minimum": 0,
                                "maximum": 59,
                                "description": "Start minute",
                            },
                            "second": {
                                "type": "integer",
                                "minimum": 0,
                                "maximum": 59,
                                "description": "Start second",
                            },
                            "scene_rid": {
                                **_scene_rid_prop(),
                                "description": "Scene id from hue.list_scenes to run in this slot",
                            },
                        },
                        "required": ["scene_rid"],
                    },
                },
            },
            "required": ["recurrence", "timeslots"],
        },
    },
    "transition_duration_ms": {
        "type": "integer",
        "minimum": 0,
        "description": "Transition time between timeslots in milliseconds",
    },
}


def _write_cap(
    capability_id: str, description: str, properties: dict, required: list[str]
) -> dict:
    return {
        "capability_id": capability_id,
        "provider": "hue",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "properties": properties,
            "required": required,
        },
        "required_scopes": [],
    }


CAPABILITIES = [
    {
        "capability_id": "hue.list_lights",
        "provider": "hue",
        "description": "List all lights known to the bridge",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "hue.get_light",
        "provider": "hue",
        "description": "Get a single light by rid",
        "parameter_schema": {
            "type": "object",
            "properties": {"rid": _light_rid_prop()},
            "required": ["rid"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hue.set_light_state",
        "provider": "hue",
        "description": (
            "Set on/off, brightness, color (xy), or color temperature on a single light, "
            "step brightness or warmth, run effects, gradients, sunrise or sunset, "
            "or play an alert or signal"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rid": _light_rid_prop(),
                **_STATE_PROPS,
                **_ALERT_PROPS,
                **_EFFECT_PROP,
                **_LIGHT_EXTRA_PROPS,
            },
            "required": ["rid"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hue.list_groups",
        "provider": "hue",
        "description": "List grouped_light resources (room/zone aggregates)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "hue.set_group_state",
        "provider": "hue",
        "description": (
            "Set state on every light in a group. Same as set_light_state except "
            "effects, gradients, and timed effects, which are light-only"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rid": _group_rid_prop(),
                **_STATE_PROPS,
                **_ALERT_PROPS,
            },
            "required": ["rid"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hue.list_rooms",
        "provider": "hue",
        "description": "List rooms (each owns a grouped_light)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "hue.list_zones",
        "provider": "hue",
        "description": "List zones (each owns a grouped_light)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "hue.list_scenes",
        "provider": "hue",
        "description": "List scenes",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "hue.activate_scene",
        "provider": "hue",
        "description": "Recall (activate) a scene",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rid": _scene_rid_prop(),
                "action": {
                    "type": "string",
                    "enum": ["active", "dynamic_palette", "static"],
                    "default": "active",
                    "description": "Recall action (defaults to 'active').",
                },
                "duration_ms": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Optional transition duration in milliseconds",
                },
            },
            "required": ["rid"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hue.list_devices",
        "provider": "hue",
        "description": "List physical devices known to the bridge",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
]

_READ_CAPABILITIES = [
    _list_cap(
        "hue.list_resources", "List every resource on the bridge, all types at once"
    ),
    {
        "capability_id": "hue.get_bridge",
        "provider": "hue",
        "description": "Get the bridge resource (bridge_id, time zone)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    _get_cap(
        "hue.get_group",
        "Read the combined on, brightness, and color state of one room or zone",
        _group_rid_prop(),
    ),
    _get_cap(
        "hue.get_room",
        "Read one room's name, type, devices, and grouped light",
        _room_rid_prop(),
    ),
    _get_cap(
        "hue.get_zone",
        "Read one zone's name, type, lights, and grouped light",
        _zone_rid_prop(),
    ),
    _get_cap(
        "hue.get_scene",
        "Read one scene's per-light states, palette, and speed",
        _scene_rid_prop(),
    ),
    _get_cap(
        "hue.get_device",
        "Read one device's name, product data, and the services it offers",
        _device_rid_prop(),
    ),
    _list_cap(
        "hue.list_smart_scenes", "List smart scenes (time-based scene schedules)"
    ),
    _get_cap(
        "hue.get_smart_scene",
        "Read one smart scene's weekly schedule and whether it is active",
        _smart_scene_rid_prop(),
    ),
    _list_cap(
        "hue.list_bridge_homes",
        "List the bridge home, which holds every room and zone on the bridge",
    ),
    _get_cap(
        "hue.get_bridge_home",
        "Read the bridge home with its rooms, zones, and grouped light",
        _rid_prop("hue.list_bridge_homes", "bridge_homes", "bridge home"),
    ),
]

# (list capability, list key, get capability, noun, list description, get description)
_RESOURCE_READS = [
    (
        "hue.list_device_power",
        "device_power",
        "hue.get_device_power",
        "device power",
        "List battery state for battery-powered devices",
        "Read one device's battery level and battery state",
    ),
    (
        "hue.list_software_updates",
        "software_updates",
        "hue.get_software_update",
        "software update",
        "List device firmware update status",
        "Read one device's firmware update state, such as ready or installing",
    ),
    (
        "hue.list_motion_sensors",
        "motion_sensors",
        "hue.get_motion_sensor",
        "motion sensor",
        "List motion sensors with their presence state and sensitivity",
        "Read one motion sensor's presence state and sensitivity",
    ),
    (
        "hue.list_camera_motion_sensors",
        "camera_motion_sensors",
        "hue.get_camera_motion_sensor",
        "camera motion sensor",
        "List camera motion sensors (Hue Secure cameras)",
        "Read one camera motion sensor's motion state and settings",
    ),
    (
        "hue.list_grouped_motion_sensors",
        "grouped_motion_sensors",
        "hue.get_grouped_motion_sensor",
        "grouped motion sensor",
        "List grouped motion aggregates for rooms and zones",
        "Read combined motion state for one room or zone",
    ),
    (
        "hue.list_temperature_sensors",
        "temperature_sensors",
        "hue.get_temperature_sensor",
        "temperature sensor",
        "List temperature sensors with their current reading in Celsius",
        "Read one temperature sensor's current reading in Celsius",
    ),
    (
        "hue.list_light_level_sensors",
        "light_level_sensors",
        "hue.get_light_level_sensor",
        "light level sensor",
        "List ambient light level sensors",
        "Read one light level sensor's ambient light reading",
    ),
    (
        "hue.list_grouped_light_level_sensors",
        "grouped_light_level_sensors",
        "hue.get_grouped_light_level_sensor",
        "grouped light level sensor",
        "List grouped light level aggregates for rooms and zones",
        "Read combined light level for one room or zone",
    ),
    (
        "hue.list_contact_sensors",
        "contact_sensors",
        "hue.get_contact_sensor",
        "contact sensor",
        "List door and window contact sensors",
        "Read whether one door or window contact sensor is open or closed",
    ),
    (
        "hue.list_tamper_sensors",
        "tamper_sensors",
        "hue.get_tamper_sensor",
        "tamper sensor",
        "List tamper sensors and whether each one reports being tampered with",
        "Read one tamper sensor's tamper reports",
    ),
    (
        "hue.list_buttons",
        "buttons",
        "hue.get_button",
        "button",
        "List switch buttons and their last event",
        "Read one switch button's last event and repeat interval",
    ),
    (
        "hue.list_bell_buttons",
        "bell_buttons",
        "hue.get_bell_button",
        "bell button",
        "List doorbell buttons",
        "Read one doorbell button's name and last press",
    ),
    (
        "hue.list_rotaries",
        "rotaries",
        "hue.get_rotary",
        "rotary",
        "List relative rotary controls (dials) and their last event",
        "Read one dial's last rotation event",
    ),
    (
        "hue.list_convenience_area_motion",
        "convenience_area_motion",
        "hue.get_convenience_area_motion",
        "convenience area motion",
        "List convenience area motion services (MotionAware areas)",
        "Read convenience motion state and sensitivity for one MotionAware area",
    ),
    (
        "hue.list_security_area_motion",
        "security_area_motion",
        "hue.get_security_area_motion",
        "security area motion",
        "List security area motion services (MotionAware areas)",
        "Read security motion state and sensitivity for one MotionAware area",
    ),
    (
        "hue.list_motion_areas",
        "motion_areas",
        "hue.get_motion_area",
        "motion area",
        "List MotionAware motion area configurations",
        "Read one MotionAware area's name, lights, and enabled state",
    ),
    (
        "hue.list_motion_area_candidates",
        "motion_area_candidates",
        "hue.get_motion_area_candidate",
        "motion area candidate",
        "List motion sensors that can join a MotionAware motion area",
        "Read which motion sensors can join one MotionAware area",
    ),
    (
        "hue.list_speakers",
        "speakers",
        "hue.get_speaker",
        "speaker",
        "List speakers (Hue Secure chimes and sirens)",
        "Read which alert sounds one Hue Secure chime or siren supports",
    ),
    (
        "hue.list_service_groups",
        "service_groups",
        "hue.get_service_group",
        "service group",
        "List service groups and the sensor services each one bundles",
        "Read one service group's name and the services it bundles",
    ),
    (
        "hue.list_zigbee_connectivity",
        "zigbee_connectivity",
        "hue.get_zigbee_connectivity",
        "zigbee connectivity",
        "List Zigbee connectivity status per device",
        "Read one device's Zigbee link status, MAC address, and channel",
    ),
    (
        "hue.list_zgp_connectivity",
        "zgp_connectivity",
        "hue.get_zgp_connectivity",
        "ZGP connectivity",
        "List Zigbee Green Power connectivity status per device",
        "Read one Zigbee Green Power device's link status",
    ),
    (
        "hue.list_wifi_connectivity",
        "wifi_connectivity",
        "hue.get_wifi_connectivity",
        "wifi connectivity",
        "List Wi-Fi connectivity status per device",
        "Read one device's Wi-Fi status, MAC address, and signal strength",
    ),
    (
        "hue.list_zigbee_device_discovery",
        "zigbee_device_discovery",
        "hue.get_zigbee_device_discovery",
        "zigbee device discovery",
        "List Zigbee device discovery services and search status",
        "Read whether a Zigbee device search is running",
    ),
    (
        "hue.list_behavior_scripts",
        "behavior_scripts",
        "hue.get_behavior_script",
        "behavior script",
        "List automation behavior scripts available on the bridge",
        "Read one behavior script's description and configuration schema",
    ),
    (
        "hue.list_behavior_instances",
        "behavior_instances",
        "hue.get_behavior_instance",
        "behavior instance",
        "List automation behavior instances",
        "Read one automation's configuration, status, and enabled state",
    ),
    (
        "hue.list_geofence_clients",
        "geofence_clients",
        "hue.get_geofence_client",
        "geofence client",
        "List geofence clients and their home or away state",
        "Read one geofence client's name and home or away state",
    ),
    (
        "hue.list_geolocations",
        "geolocations",
        "hue.get_geolocation",
        "geolocation",
        "List geolocation resources (bridge location status)",
        "Read whether the bridge location is set and today's sun times",
    ),
    (
        "hue.list_entertainment",
        "entertainment",
        "hue.get_entertainment",
        "entertainment",
        "List entertainment services (streaming capable lights)",
        "Read one light's entertainment streaming capabilities",
    ),
    (
        "hue.list_entertainment_configurations",
        "entertainment_configurations",
        "hue.get_entertainment_configuration",
        "entertainment configuration",
        "List entertainment areas",
        "Read one entertainment area's lights, positions, and status",
    ),
    (
        "hue.list_homekit",
        "homekit",
        "hue.get_homekit",
        "HomeKit",
        "List HomeKit pairing status",
        "Read the bridge's HomeKit pairing status",
    ),
    (
        "hue.list_matter",
        "matter",
        "hue.get_matter",
        "Matter",
        "List Matter status",
        "Read the bridge's Matter setup state and maximum fabric count",
    ),
    (
        "hue.list_matter_fabrics",
        "matter_fabrics",
        "hue.get_matter_fabric",
        "Matter fabric",
        "List Matter fabrics the bridge is paired to",
        "Read one Matter fabric's vendor and status",
    ),
]

_READ_LABELS = {
    "hue.list_service_groups": "metadata.name",
    "hue.list_behavior_scripts": "metadata.name",
    "hue.list_behavior_instances": "metadata.name",
    "hue.list_entertainment_configurations": "metadata.name",
    "hue.list_geofence_clients": "name",
}

for _list_id, _key, _get_id, _noun, _desc, _get_desc in _RESOURCE_READS:
    _READ_CAPABILITIES.append(_list_cap(_list_id, _desc))
    _READ_CAPABILITIES.append(
        _get_cap(
            _get_id,
            _get_desc,
            _rid_prop(_list_id, _key, _noun, _READ_LABELS.get(_list_id, "id")),
        )
    )

CAPABILITIES.extend(_READ_CAPABILITIES)

CAPABILITIES.extend(
    [
        _write_cap(
            "hue.create_room",
            "Create a room from a set of devices",
            _ROOM_PROPS,
            ["name", "archetype"],
        ),
        _write_cap(
            "hue.update_room",
            "Rename a room, change its type, or replace its devices",
            {"rid": _room_rid_prop(), **_ROOM_PROPS},
            ["rid"],
        ),
        _write_cap(
            "hue.delete_room",
            "Delete a room; its devices stay paired and become unassigned",
            {"rid": _room_rid_prop()},
            ["rid"],
        ),
        _write_cap(
            "hue.create_zone",
            "Create a zone from a set of lights",
            _ZONE_PROPS,
            ["name", "archetype"],
        ),
        _write_cap(
            "hue.update_zone",
            "Rename a zone, change its type, or replace its lights",
            {"rid": _zone_rid_prop(), **_ZONE_PROPS},
            ["rid"],
        ),
        _write_cap(
            "hue.delete_zone",
            "Delete a zone; its lights stay in their rooms",
            {"rid": _zone_rid_prop()},
            ["rid"],
        ),
        _write_cap(
            "hue.create_scene",
            "Create a scene for a room or zone with per-light states",
            {**_SCENE_PROPS, **_GROUP_REF_PROPS},
            ["name", "actions", "group_rid", "group_type"],
        ),
        _write_cap(
            "hue.update_scene",
            "Rename a scene or change its light states, palette, speed, or auto_dynamic flag",
            {"rid": _scene_rid_prop(), **_SCENE_PROPS},
            ["rid"],
        ),
        _write_cap(
            "hue.delete_scene",
            "Delete a scene from the bridge; this cannot be undone",
            {"rid": _scene_rid_prop()},
            ["rid"],
        ),
        _write_cap(
            "hue.create_smart_scene",
            "Create a smart scene that switches scenes on a weekly schedule",
            {
                **_SMART_SCENE_PROPS,
                **_GROUP_REF_PROPS,
                "activate": {
                    "type": "boolean",
                    "description": "True to activate the smart scene right after creating it",
                },
            },
            ["name", "week_timeslots", "group_rid", "group_type"],
        ),
        _write_cap(
            "hue.update_smart_scene",
            "Rename a smart scene or replace its schedule",
            {"rid": _smart_scene_rid_prop(), **_SMART_SCENE_PROPS},
            ["rid"],
        ),
        _write_cap(
            "hue.activate_smart_scene",
            "Activate or deactivate a smart scene",
            {
                "rid": _smart_scene_rid_prop(),
                "action": {
                    "type": "string",
                    "enum": ["activate", "deactivate"],
                    "default": "activate",
                    "description": "activate to start the schedule, deactivate to stop it",
                },
            },
            ["rid"],
        ),
        _write_cap(
            "hue.delete_smart_scene",
            "Delete a smart scene schedule; the scenes it switches between are kept",
            {"rid": _smart_scene_rid_prop()},
            ["rid"],
        ),
    ]
)


_DEVICE_ARCHETYPES = [
    "bridge_v2",
    "unknown_archetype",
    "classic_bulb",
    "sultan_bulb",
    "flood_bulb",
    "spot_bulb",
    "candle_bulb",
    "luster_bulb",
    "pendant_round",
    "pendant_long",
    "ceiling_round",
    "ceiling_square",
    "floor_shade",
    "floor_lantern",
    "table_shade",
    "recessed_ceiling",
    "recessed_floor",
    "single_spot",
    "double_spot",
    "table_wash",
    "wall_lantern",
    "wall_shade",
    "flexible_lamp",
    "ground_spot",
    "wall_spot",
    "plug",
    "hue_go",
    "hue_lightstrip",
    "hue_iris",
    "hue_bloom",
    "bollard",
    "wall_washer",
    "hue_play",
    "vintage_bulb",
    "vintage_candle_bulb",
    "ellipse_bulb",
    "triangle_bulb",
    "small_globe_bulb",
    "large_globe_bulb",
    "edison_bulb",
    "christmas_tree",
    "string_light",
    "hue_centris",
    "hue_lightstrip_tv",
    "hue_lightstrip_pc",
    "hue_tube",
    "hue_signe",
    "pendant_spot",
    "ceiling_horizontal",
    "ceiling_tube",
]

_ENABLED_PROP = {
    "enabled": {
        "type": "boolean",
        "description": "True to enable the sensor, false to disable it",
    },
}

# (capability, list capability, list key, noun, description)
_ENABLE_CAPS = [
    (
        "hue.update_motion_sensor",
        "hue.list_motion_sensors",
        "motion_sensors",
        "motion sensor",
        "Enable or disable a motion sensor, or change its sensitivity",
    ),
    (
        "hue.update_camera_motion_sensor",
        "hue.list_camera_motion_sensors",
        "camera_motion_sensors",
        "camera motion sensor",
        "Enable or disable a camera motion sensor",
    ),
    (
        "hue.update_grouped_motion_sensor",
        "hue.list_grouped_motion_sensors",
        "grouped_motion_sensors",
        "grouped motion sensor",
        "Enable or disable motion sensing for a room or zone",
    ),
    (
        "hue.update_temperature_sensor",
        "hue.list_temperature_sensors",
        "temperature_sensors",
        "temperature sensor",
        "Enable or disable a temperature sensor",
    ),
    (
        "hue.update_light_level_sensor",
        "hue.list_light_level_sensors",
        "light_level_sensors",
        "light level sensor",
        "Enable or disable a light level sensor",
    ),
    (
        "hue.update_grouped_light_level_sensor",
        "hue.list_grouped_light_level_sensors",
        "grouped_light_level_sensors",
        "grouped light level sensor",
        "Enable or disable light level sensing for a room or zone",
    ),
    (
        "hue.update_contact_sensor",
        "hue.list_contact_sensors",
        "contact_sensors",
        "contact sensor",
        "Enable or disable a contact sensor",
    ),
    (
        "hue.update_convenience_area_motion",
        "hue.list_convenience_area_motion",
        "convenience_area_motion",
        "convenience area motion",
        "Enable or disable convenience motion for a MotionAware area",
    ),
    (
        "hue.update_security_area_motion",
        "hue.list_security_area_motion",
        "security_area_motion",
        "security area motion",
        "Enable or disable security motion for a MotionAware area",
    ),
    (
        "hue.update_motion_area",
        "hue.list_motion_areas",
        "motion_areas",
        "motion area",
        "Enable or disable a MotionAware motion area",
    ),
]


def _enable_caps() -> list[dict]:
    caps = []
    for cap_id, list_cap, list_key, noun, desc in _ENABLE_CAPS:
        props = {"rid": _rid_prop(list_cap, list_key, noun), **_ENABLED_PROP}
        if cap_id == "hue.update_motion_sensor":
            props["sensitivity"] = {
                "type": "integer",
                "minimum": 0,
                "description": "Sensitivity level, up to sensitivity_max from hue.get_motion_sensor",
            }
        caps.append(_write_cap(cap_id, desc, props, ["rid"]))
    return caps


CAPABILITIES.extend(
    [
        _write_cap(
            "hue.update_device",
            "Rename a device or change its product archetype",
            {
                "rid": _device_rid_prop(),
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 32,
                    "description": "New display name for the device",
                },
                "archetype": {
                    "type": "string",
                    "enum": _DEVICE_ARCHETYPES,
                    "description": "Product archetype, used for the icon in the Hue app",
                },
            },
            ["rid"],
        ),
        _write_cap(
            "hue.set_device_usertest",
            "Turn user test mode on or off so a device reports changes faster for 120 seconds",
            {
                "rid": _device_rid_prop(),
                "enabled": {
                    "type": "boolean",
                    "description": "True to start or extend test mode, false to stop it",
                },
            },
            ["rid", "enabled"],
        ),
        _write_cap(
            "hue.set_light_powerup",
            "Set what a light does when power returns after a cut",
            {
                "rid": _light_rid_prop(),
                "preset": {
                    "type": "string",
                    "enum": ["safety", "powerfail", "last_on_state", "custom"],
                    "description": "Power-on preset; custom uses the mode fields below",
                },
                "on_mode": {
                    "type": "string",
                    "enum": ["on", "toggle", "previous"],
                    "description": "On/off behaviour after power up; required for custom",
                },
                "on": {
                    "type": "boolean",
                    "description": "On state to use when on_mode is on",
                },
                "dimming_mode": {
                    "type": "string",
                    "enum": ["dimming", "previous"],
                    "description": "Brightness behaviour after power up, for custom only",
                },
                "brightness": {
                    **_STATE_PROPS["brightness"],
                    "description": "Brightness percentage to use when dimming_mode is dimming",
                },
                "color_mode": {
                    "type": "string",
                    "enum": ["color_temperature", "color", "previous"],
                    "description": "Color behaviour after power up, for custom only",
                },
                "mirek": {
                    **_STATE_PROPS["mirek"],
                    "description": "Color temperature in mireds when color_mode is color_temperature",
                },
                "color": {
                    **_STATE_PROPS["color"],
                    "description": "CIE xy color as {xy: {x, y}} when color_mode is color",
                },
            },
            ["rid", "preset"],
        ),
        _write_cap(
            "hue.update_service_group",
            "Replace the list of services in a service group",
            {
                "rid": _rid_prop(
                    "hue.list_service_groups",
                    "service_groups",
                    "service group",
                    "metadata.name",
                ),
                "services": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "rid": {
                                "type": "string",
                                "description": "Service id, from hue.list_resources",
                            },
                            "rtype": {
                                "type": "string",
                                "description": "Service type such as motion or contact, from hue.list_resources",
                            },
                        },
                        "required": ["rid", "rtype"],
                    },
                    "description": "Services to keep in the group; replaces the current list",
                },
            },
            ["rid", "services"],
        ),
        _write_cap(
            "hue.identify_device",
            "Make a device blink or breathe so it can be found",
            {"rid": _device_rid_prop()},
            ["rid"],
        ),
        _write_cap(
            "hue.delete_device",
            "Remove a device from the bridge; it must be paired again to come back",
            {"rid": _device_rid_prop()},
            ["rid"],
        ),
        _write_cap(
            "hue.install_software_update",
            "Install a ready firmware update on a device",
            {
                "rid": _rid_prop(
                    "hue.list_software_updates", "software_updates", "software update"
                )
            },
            ["rid"],
        ),
        _write_cap(
            "hue.update_button",
            "Change how often a held button repeats its event",
            {
                "rid": _rid_prop("hue.list_buttons", "buttons", "button"),
                "repeat_interval_ms": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Repeat interval for long press events, in milliseconds",
                },
            },
            ["rid", "repeat_interval_ms"],
        ),
        *_enable_caps(),
    ]
)


def _behavior_instance_rid_prop():
    return _rid_prop(
        "hue.list_behavior_instances",
        "behavior_instances",
        "behavior instance",
        "metadata.name",
    )


def _geofence_rid_prop():
    return _rid_prop(
        "hue.list_geofence_clients", "geofence_clients", "geofence client", "name"
    )


_BEHAVIOR_PROPS = {
    "name": {
        "type": "string",
        "minLength": 1,
        "maxLength": 32,
        "description": "Display name for the automation",
    },
    "enabled": {
        "type": "boolean",
        "description": "True to run the automation, false to pause it",
    },
    "configuration": {
        "type": "object",
        "description": "Settings matching configuration_schema from hue.get_behavior_script",
    },
}

_GEOFENCE_PROPS = {
    "name": {
        "type": "string",
        "minLength": 1,
        "maxLength": 32,
        "description": "Display name for the geofence client, such as a phone name",
    },
    "is_at_home": {
        "type": "boolean",
        "description": "True if this client is at home, false if away",
    },
}

CAPABILITIES.extend(
    [
        _write_cap(
            "hue.create_behavior_instance",
            "Create an automation from a behavior script",
            {
                "script_id": _rid_prop(
                    "hue.list_behavior_scripts",
                    "behavior_scripts",
                    "behavior script",
                    "metadata.name",
                ),
                **_BEHAVIOR_PROPS,
            },
            ["script_id", "configuration"],
        ),
        _write_cap(
            "hue.update_behavior_instance",
            "Rename, enable, disable, or reconfigure an automation",
            {"rid": _behavior_instance_rid_prop(), **_BEHAVIOR_PROPS},
            ["rid"],
        ),
        _write_cap(
            "hue.delete_behavior_instance",
            "Delete an automation",
            {"rid": _behavior_instance_rid_prop()},
            ["rid"],
        ),
        _write_cap(
            "hue.create_geofence_client",
            "Register a geofence client used for home and away automations",
            _GEOFENCE_PROPS,
            ["name"],
        ),
        _write_cap(
            "hue.update_geofence_client",
            "Rename a geofence client or report it home or away",
            {"rid": _geofence_rid_prop(), **_GEOFENCE_PROPS},
            ["rid"],
        ),
        _write_cap(
            "hue.delete_geofence_client",
            "Delete a geofence client so it no longer counts for home and away automations",
            {"rid": _geofence_rid_prop()},
            ["rid"],
        ),
        _write_cap(
            "hue.update_geolocation",
            "Set the bridge location used for sunrise and sunset times",
            {
                "rid": _rid_prop(
                    "hue.list_geolocations", "geolocations", "geolocation"
                ),
                "latitude": {
                    "type": "number",
                    "minimum": -90,
                    "maximum": 90,
                    "description": "Latitude in decimal degrees",
                },
                "longitude": {
                    "type": "number",
                    "minimum": -180,
                    "maximum": 180,
                    "description": "Longitude in decimal degrees",
                },
            },
            ["rid", "latitude", "longitude"],
        ),
        _write_cap(
            "hue.search_zigbee_devices",
            "Start a Zigbee search so the bridge can pair new devices",
            {
                "rid": _rid_prop(
                    "hue.list_zigbee_device_discovery",
                    "zigbee_device_discovery",
                    "zigbee device discovery",
                )
            },
            ["rid"],
        ),
        _write_cap(
            "hue.set_zigbee_channel",
            "Move the bridge Zigbee network to another channel",
            {
                "rid": _rid_prop(
                    "hue.list_zigbee_connectivity",
                    "zigbee_connectivity",
                    "zigbee connectivity",
                ),
                "channel": {
                    "type": "string",
                    "enum": ["channel_11", "channel_15", "channel_20", "channel_25"],
                    "description": "Target Zigbee channel",
                },
            },
            ["rid", "channel"],
        ),
        _write_cap(
            "hue.reset_homekit",
            "Reset HomeKit pairing on the bridge, removing all HomeKit controllers",
            {"rid": _rid_prop("hue.list_homekit", "homekit", "HomeKit")},
            ["rid"],
        ),
        _write_cap(
            "hue.reset_matter",
            "Reset Matter on the bridge, removing all Matter fabrics",
            {"rid": _rid_prop("hue.list_matter", "matter", "Matter")},
            ["rid"],
        ),
        _write_cap(
            "hue.delete_matter_fabric",
            "Remove one Matter fabric (controller) from the bridge",
            {
                "rid": _rid_prop(
                    "hue.list_matter_fabrics", "matter_fabrics", "Matter fabric"
                )
            },
            ["rid"],
        ),
    ]
)

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
