"""Samsung SmartThings connector capability declarations.

PATs (FlowAPIKey) have a fixed scope set chosen at creation time. The provider
config in the backend lists the available scopes in help text; we leave
``required_scopes`` empty here because there is no per-capability OAuth
contract to negotiate — capability-level deny is the permissioning lever
(notably ``execute_device_command``, ``execute_scene``, ``execute_rule``).
"""


def _location_id_prop():
    return {
        "type": "string",
        "description": "SmartThings location (home) UUID",
        "x-enum-from": "smartthings.list_locations",
        "x-enum-value-path": "$.items[*].locationId",
        "x-enum-label-path": "$.items[*].name",
    }


def _device_id_prop():
    return {
        "type": "string",
        "description": "SmartThings device UUID",
        "x-enum-from": "smartthings.list_devices",
        "x-enum-value-path": "$.items[*].deviceId",
        "x-enum-label-path": "$.items[*].label",
    }


def _scene_id_prop():
    return {
        "type": "string",
        "description": "SmartThings scene UUID",
        "x-enum-from": "smartthings.list_scenes",
        "x-enum-value-path": "$.items[*].sceneId",
        "x-enum-label-path": "$.items[*].sceneName",
    }


def _room_id_prop():
    return {
        "type": "string",
        "description": "Room UUID from list_rooms for the chosen location",
        "x-enum-from": "smartthings.list_rooms",
        "x-enum-from-args": {"location_id": "$param:location_id"},
        "x-enum-value-path": "$.items[*].roomId",
        "x-enum-label-path": "$.items[*].name",
        "x-enum-depends-on": ["location_id"],
    }


def _mode_id_prop():
    return {
        "type": "string",
        "description": "Mode UUID from list_modes for the chosen location",
        "x-enum-from": "smartthings.list_modes",
        "x-enum-from-args": {"location_id": "$param:location_id"},
        "x-enum-value-path": "$.items[*].id",
        "x-enum-label-path": "$.items[*].label",
        "x-enum-depends-on": ["location_id"],
    }


def _rule_id_prop():
    return {
        "type": "string",
        "description": "Rule UUID from list_rules for the chosen location",
        "x-enum-from": "smartthings.list_rules",
        "x-enum-from-args": {"location_id": "$param:location_id"},
        "x-enum-value-path": "$.items[*].id",
        "x-enum-label-path": "$.items[*].name",
        "x-enum-depends-on": ["location_id"],
    }


def _installed_app_id_prop():
    return {
        "type": "string",
        "description": "Installed SmartApp UUID from list_installed_apps",
        "x-enum-from": "smartthings.list_installed_apps",
        "x-enum-value-path": "$.items[*].installedAppId",
        "x-enum-label-path": "$.items[*].displayName",
    }


def _device_profile_id_prop():
    return {
        "type": "string",
        "description": "Device profile UUID from list_device_profiles",
        "x-enum-from": "smartthings.list_device_profiles",
        "x-enum-value-path": "$.items[*].id",
        "x-enum-label-path": "$.items[*].name",
    }


def _driver_id_prop():
    return {
        "type": "string",
        "description": "Edge driver UUID from list_drivers",
        "x-enum-from": "smartthings.list_drivers",
        "x-enum-value-path": "$.items[*].driverId",
        "x-enum-label-path": "$.items[*].name",
    }


def _channel_id_prop():
    return {
        "type": "string",
        "description": "Driver channel UUID from list_channels",
        "x-enum-from": "smartthings.list_channels",
        "x-enum-value-path": "$.items[*].channelId",
        "x-enum-label-path": "$.items[*].name",
    }


def _hub_id_prop():
    return {
        "type": "string",
        "description": "Hub device UUID from list_devices filtered to device_type HUB",
        "x-enum-from": "smartthings.list_devices",
        "x-enum-value-path": "$.items[*].deviceId",
        "x-enum-label-path": "$.items[*].label",
    }


def _capability_ref_props():
    return {
        "capability_id": {
            "type": "string",
            "description": "Capability id from list_capabilities, e.g. switch or ns.myCapability",
        },
        "version": {
            "type": "integer",
            "default": 1,
            "minimum": 1,
            "description": "Capability version from list_capability_versions",
        },
    }


def _smart_app_id_prop():
    return {
        "type": "string",
        "description": "SmartApp id or app name from list_smart_apps",
        "x-enum-from": "smartthings.list_smart_apps",
        "x-enum-value-path": "$.items[*].appId",
        "x-enum-label-path": "$.items[*].displayName",
    }


def _preference_id_prop():
    return {
        "type": "string",
        "description": "Custom preference id from list_custom_preferences",
        "x-enum-from": "smartthings.list_custom_preferences",
        "x-enum-value-path": "$.items[*].preferenceId",
        "x-enum-label-path": "$.items[*].title",
    }


def _locale_prop():
    return {
        "type": "string",
        "description": "BCP 47 locale tag, e.g. en or ko-KR",
    }


def _smart_app_body_props():
    return {
        "display_name": {
            "type": "string",
            "maxLength": 75,
            "description": "Name shown to users in the SmartThings app",
        },
        "description": {
            "type": "string",
            "maxLength": 250,
            "description": "Short description shown to users",
        },
        "app_type": {
            "type": "string",
            "enum": ["API_ONLY", "WEBHOOK_SMART_APP", "LAMBDA_SMART_APP"],
            "description": "How the app is hosted",
        },
        "classifications": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "string",
                "enum": [
                    "AUTOMATION",
                    "SERVICE",
                    "DEVICE",
                    "CONNECTED_SERVICE",
                    "HIDDEN",
                    "LABS",
                ],
            },
            "description": "Where the app is listed in the SmartThings app",
        },
        "single_instance": {
            "type": "boolean",
            "description": "Allow only one install of the app per account",
        },
        "icon_image_url": {
            "type": "string",
            "description": "HTTPS URL of the app icon",
        },
        "target_url": {
            "type": "string",
            "description": "HTTPS URL that receives events for API_ONLY or webhook apps",
        },
        "lambda_functions": {
            "type": "array",
            "items": {"type": "string"},
            "description": "AWS Lambda ARNs for LAMBDA_SMART_APP apps",
        },
        "privacy_policy_url": {
            "type": "string",
            "description": "HTTPS URL of the privacy policy for API_ONLY apps",
        },
    }


def _preference_body_props():
    return {
        "name": {
            "type": "string",
            "pattern": "^[a-zA-Z0-9][a-zA-Z0-9 ]{1,35}$",
            "description": "Alphanumeric English name; it is prefixed with your namespace",
        },
        "title": {
            "type": "string",
            "description": "Short label shown to users",
        },
        "description": {
            "type": "string",
            "description": "Longer help text shown to users",
        },
        "preference_type": {
            "type": "string",
            "enum": ["integer", "number", "boolean", "string", "enumeration"],
            "description": "Value type of the preference",
        },
        "definition": {
            "type": "object",
            "description": "Type definition, e.g. minimum, maximum, default or options",
        },
        "required": {
            "type": "boolean",
            "description": "Whether users must set a value",
        },
    }


def _localization_body_props():
    return {
        "locale": _locale_prop(),
        "label": {"type": "string", "description": "Translated label"},
        "description": {"type": "string", "description": "Translated description"},
    }


def _capability_localization_props():
    return {
        **_capability_ref_props(),
        **_localization_body_props(),
        "attributes": {
            "type": "object",
            "description": "Translations keyed by attribute name, see get_capability_localization",
        },
        "commands": {
            "type": "object",
            "description": "Translations keyed by command name, see get_capability_localization",
        },
    }


def _capability_presentation_props():
    return {
        **_capability_ref_props(),
        "dashboard": {
            "type": "object",
            "description": "Dashboard states, actions and panel items",
        },
        "detail_view": {
            "type": "array",
            "items": {"type": "object"},
            "description": "Detail view controls, see get_capability_presentation",
        },
        "automation": {
            "type": "object",
            "description": "Automation conditions and actions",
        },
        "presentation_settings": {
            "type": "object",
            "description": "Extra settings such as temperatureConversions",
        },
    }


def _presentation_ref_props():
    return {
        "presentation_id": {
            "type": "string",
            "description": "Presentation id (vid) from get_device or get_device_profile",
        },
        "manufacturer_name": {
            "type": "string",
            "description": "Manufacturer name (mnmn) that goes with the presentation id",
        },
    }


def _location_body_props():
    return {
        "latitude": {
            "type": "number",
            "minimum": -90,
            "maximum": 90,
            "description": "Latitude of the home in degrees",
        },
        "longitude": {
            "type": "number",
            "minimum": -180,
            "maximum": 180,
            "description": "Longitude of the home in degrees",
        },
        "region_radius": {
            "type": "integer",
            "minimum": 20,
            "maximum": 500000,
            "description": "Geofence radius around the home in meters",
        },
        "temperature_scale": {
            "type": "string",
            "enum": ["F", "C"],
            "description": "Temperature unit shown for this location",
        },
        "time_zone_id": {
            "type": "string",
            "description": "IANA time zone id, e.g. America/New_York",
        },
        "locale": {
            "type": "string",
            "description": "IETF language tag for the location, e.g. en-US",
        },
    }


def _virtual_device_props():
    return {
        "name": {"type": "string", "description": "Display name for the new device"},
        "location_id": _location_id_prop(),
        "room_id": _room_id_prop(),
        "execution_target": {
            "type": "string",
            "enum": ["CLOUD", "LOCAL"],
            "description": "Run the device in the cloud or locally on a hub",
        },
        "hub_id": {
            **_hub_id_prop(),
            "description": "Hub device UUID for LOCAL execution, from list_devices",
        },
        "driver_id": {
            **_driver_id_prop(),
            "description": "Edge driver UUID for LOCAL execution, from list_drivers",
        },
        "channel_id": {
            **_channel_id_prop(),
            "description": "Channel UUID holding the driver for LOCAL execution",
        },
    }


def _device_profile_body_props():
    return {
        "components": {
            "type": "array",
            "minItems": 1,
            "description": "Components with their capability lists; see get_device_profile",
            "items": {
                "type": "object",
                "properties": {
                    "id": {
                        "type": "string",
                        "description": "Component id, e.g. main",
                    },
                    "capabilities": {
                        "type": "array",
                        "description": "Capabilities as objects with id and version",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {
                                    "type": "string",
                                    "description": "Capability id, e.g. switch",
                                },
                                "version": {
                                    "type": "integer",
                                    "description": "Capability version, usually 1",
                                },
                            },
                            "required": ["id"],
                        },
                    },
                    "categories": {
                        "type": "array",
                        "description": "Category objects with a name, e.g. Light",
                        "items": {"type": "object"},
                    },
                },
                "required": ["id", "capabilities"],
            },
        },
        "metadata": {
            "type": "object",
            "description": "Profile metadata such as deviceType and ocfDeviceType",
        },
        "preferences": {
            "type": "array",
            "items": {"type": "object"},
            "description": "Device preference definitions or preferenceId references",
        },
        "presentation_id": {
            "type": "string",
            "description": "Device presentation id (vid) to attach to the profile",
        },
    }


def _rule_body_props():
    return {
        "name": {"type": "string", "description": "Display name for the rule"},
        "actions": {
            "type": "array",
            "minItems": 1,
            "items": {"type": "object"},
            "description": "Rule actions in SmartThings Rules API JSON, e.g. if/every/command blocks",
        },
        "time_zone_id": {
            "type": "string",
            "description": "IANA time zone for time conditions, e.g. Europe/Berlin",
        },
    }


CAPABILITIES = [
    {
        "capability_id": "smartthings.list_locations",
        "provider": "smartthings",
        "description": "List locations (homes) on the SmartThings account",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "smartthings.get_location",
        "provider": "smartthings",
        "description": "Get details of one SmartThings location",
        "parameter_schema": {
            "type": "object",
            "properties": {"location_id": _location_id_prop()},
            "required": ["location_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.list_rooms",
        "provider": "smartthings",
        "description": "List rooms within a SmartThings location",
        "parameter_schema": {
            "type": "object",
            "properties": {"location_id": _location_id_prop()},
            "required": ["location_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.list_devices",
        "provider": "smartthings",
        "description": (
            "List SmartThings devices, optionally filtered by location, "
            "capability, or device type"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
                "capability": {
                    "type": "string",
                    "description": (
                        "SmartThings capability id to filter on, e.g. switch, "
                        "switchLevel, lock, thermostat"
                    ),
                },
                "device_type": {
                    "type": "string",
                    "enum": [
                        "OCF",
                        "VIPER",
                        "HUB",
                        "ENDPOINT_APP",
                        "VIDEO",
                        "LAN",
                        "ZIGBEE",
                        "ZWAVE",
                        "MATTER",
                    ],
                },
                "device_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only return these device UUIDs, from list_devices",
                },
                "include_status": {
                    "type": "boolean",
                    "description": "Include current attribute state for each device",
                },
                "include_health": {
                    "type": "boolean",
                    "description": "Include online or offline state for each device",
                },
                "include_hidden_devices": {
                    "type": "boolean",
                    "description": "Also return devices hidden in the SmartThings app",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_device",
        "provider": "smartthings",
        "description": "Get full detail of one device, including components and capabilities",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _device_id_prop()},
            "required": ["device_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_device_status",
        "provider": "smartthings",
        "description": "Current state of every component, capability, and attribute on a device",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _device_id_prop()},
            "required": ["device_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_component_status",
        "provider": "smartthings",
        "description": "Current state of a single component on a device",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _device_id_prop(),
                "component_id": {
                    "type": "string",
                    "default": "main",
                    "description": (
                        "Component id within the device. Defaults to 'main'; "
                        "multi-component devices (power strips, multi-button "
                        "remotes) expose more — see get_device for the list."
                    ),
                },
            },
            "required": ["device_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_capability_status",
        "provider": "smartthings",
        "description": "Current state of one capability on one component of a device",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _device_id_prop(),
                "component_id": {
                    "type": "string",
                    "default": "main",
                    "description": "Component id within the device (defaults to 'main')",
                },
                "capability_id": {
                    "type": "string",
                    "description": (
                        "SmartThings capability id, e.g. switch, lock, "
                        "switchLevel, thermostatCoolingSetpoint"
                    ),
                },
            },
            "required": ["device_id", "capability_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.execute_device_command",
        "provider": "smartthings",
        "description": (
            "Send one or more commands to a device (destructive — actuates "
            "physical hardware)"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _device_id_prop(),
                "commands": {
                    "type": "array",
                    "minItems": 1,
                    "description": (
                        "Commands executed in order. SmartThings returns "
                        "ACCEPTED immediately; use get_device_status to "
                        "confirm side effects."
                    ),
                    "items": {
                        "type": "object",
                        "properties": {
                            "component": {
                                "type": "string",
                                "default": "main",
                                "description": (
                                    "Component id on the device (defaults to 'main')"
                                ),
                            },
                            "capability": {
                                "type": "string",
                                "description": (
                                    "SmartThings capability id, e.g. switch, "
                                    "switchLevel, colorControl"
                                ),
                            },
                            "command": {
                                "type": "string",
                                "description": (
                                    "Command name, e.g. on, off, setLevel, setColor"
                                ),
                            },
                            "arguments": {
                                "type": "array",
                                "items": {},
                                "description": (
                                    "Positional arguments — shape depends on the "
                                    "command (e.g. [80] for setLevel, "
                                    '[{"hue": 50, "saturation": 100}] for '
                                    "setColor)."
                                ),
                            },
                        },
                        "required": ["capability", "command"],
                    },
                },
            },
            "required": ["device_id", "commands"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.list_scenes",
        "provider": "smartthings",
        "description": "List scenes the user has created in SmartThings",
        "parameter_schema": {
            "type": "object",
            "properties": {"location_id": _location_id_prop()},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.execute_scene",
        "provider": "smartthings",
        "description": "Run a SmartThings scene (destructive — actuates every device the scene controls)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scene_id": _scene_id_prop(),
            },
            "required": ["scene_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.get_device_health",
        "provider": "smartthings",
        "description": "Online/offline state for a device",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _device_id_prop()},
            "required": ["device_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.list_capabilities",
        "provider": "smartthings",
        "description": (
            "Catalog of public SmartThings capabilities (provider-global "
            "registry — useful for discovering available commands)"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": {"type": "integer", "minimum": 0, "default": 0},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_capability",
        "provider": "smartthings",
        "description": "Schema of one SmartThings capability — its attributes and command signatures",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "capability_id": {
                    "type": "string",
                    "description": "SmartThings capability id, e.g. switch, switchLevel",
                },
                "version": {"type": "integer", "default": 1, "minimum": 1},
            },
            "required": ["capability_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.list_device_history",
        "provider": "smartthings",
        "description": (
            "Recent state-change events for a device. Requires the SmartThings "
            "History API (Plus/Pro tier in supported regions)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _device_id_prop(),
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 20,
                },
                "oldest_event_time": {"type": "string", "format": "date-time"},
            },
            "required": ["device_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.list_rules",
        "provider": "smartthings",
        "description": "List SmartThings Rules (server-side automations) for a location",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
                "max": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Maximum number of rules to return",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of rules to skip, for paging",
                },
            },
            "required": ["location_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.execute_rule",
        "provider": "smartthings",
        "description": "Trigger a SmartThings Rule on demand (destructive — runs the rule's actions)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rule_id": {
                    "type": "string",
                    "description": "SmartThings Rule UUID",
                    "x-enum-from": "smartthings.list_rules",
                    "x-enum-from-args": {"location_id": "$param:location_id"},
                    "x-enum-value-path": "$.items[*].id",
                    "x-enum-label-path": "$.items[*].name",
                    "x-enum-depends-on": ["location_id"],
                },
                "location_id": _location_id_prop(),
            },
            "required": ["rule_id", "location_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.create_location",
        "provider": "smartthings",
        "description": "Create a new SmartThings location (home)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 100,
                    "description": "Display name for the location",
                },
                "country_code": {
                    "type": "string",
                    "pattern": "^[A-Z]{3}$",
                    "description": "ISO 3166-1 alpha-3 country code, e.g. USA",
                },
                **_location_body_props(),
            },
            "required": ["name", "country_code"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.update_location",
        "provider": "smartthings",
        "description": "Rename a location or change its geolocation, time zone or units",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 100,
                    "description": "Location name; send the current name to keep it",
                },
                **_location_body_props(),
            },
            "required": ["location_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.delete_location",
        "provider": "smartthings",
        "description": "Delete a location and everything in it (devices, rooms, scenes, rules)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
            },
            "required": ["location_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.get_room",
        "provider": "smartthings",
        "description": "Get one room in a SmartThings location",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
                "room_id": _room_id_prop(),
            },
            "required": ["location_id", "room_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.create_room",
        "provider": "smartthings",
        "description": "Create a room in a SmartThings location",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
                "name": {"type": "string", "description": "Room name, e.g. Kitchen"},
            },
            "required": ["location_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.update_room",
        "provider": "smartthings",
        "description": "Rename a room in a SmartThings location",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
                "room_id": _room_id_prop(),
                "name": {"type": "string", "description": "New room name"},
            },
            "required": ["location_id", "room_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.delete_room",
        "provider": "smartthings",
        "description": "Delete a room; its devices stay in the location without a room",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
                "room_id": _room_id_prop(),
            },
            "required": ["location_id", "room_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.list_modes",
        "provider": "smartthings",
        "description": "List location modes such as Home, Away and Night",
        "parameter_schema": {
            "type": "object",
            "properties": {"location_id": _location_id_prop()},
            "required": ["location_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_mode",
        "provider": "smartthings",
        "description": "Get one location mode",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
                "mode_id": _mode_id_prop(),
            },
            "required": ["location_id", "mode_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_current_mode",
        "provider": "smartthings",
        "description": "Get the mode a location is currently in",
        "parameter_schema": {
            "type": "object",
            "properties": {"location_id": _location_id_prop()},
            "required": ["location_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.set_current_mode",
        "provider": "smartthings",
        "description": "Switch a location to another mode; automations tied to modes will run",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
                "mode_id": _mode_id_prop(),
            },
            "required": ["location_id", "mode_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.create_mode",
        "provider": "smartthings",
        "description": "Create a new location mode",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
                "label": {
                    "type": "string",
                    "maxLength": 25,
                    "description": "Mode name shown in the app, e.g. Vacation",
                },
            },
            "required": ["location_id", "label"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.update_mode",
        "provider": "smartthings",
        "description": "Rename a location mode",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
                "mode_id": _mode_id_prop(),
                "label": {
                    "type": "string",
                    "maxLength": 25,
                    "description": "New mode name shown in the app",
                },
            },
            "required": ["location_id", "mode_id", "label"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.delete_mode",
        "provider": "smartthings",
        "description": "Delete a location mode",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
                "mode_id": _mode_id_prop(),
                "confirmation_request_id": {
                    "type": "string",
                    "description": "requestId from a 409 reply, sent to confirm deleting a mode in use",
                },
            },
            "required": ["location_id", "mode_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.update_device",
        "provider": "smartthings",
        "description": "Rename a device or move it to another room",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _device_id_prop(),
                "label": {
                    "type": "string",
                    "description": "New display label for the device",
                },
                "location_id": {
                    **_location_id_prop(),
                    "description": "Location of the device; used to pick room_id",
                },
                "room_id": _room_id_prop(),
            },
            "required": ["device_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.delete_device",
        "provider": "smartthings",
        "description": "Remove a device from the SmartThings account",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _device_id_prop()},
            "required": ["device_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.get_device_preferences",
        "provider": "smartthings",
        "description": "Current preference values set on a device",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _device_id_prop()},
            "required": ["device_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_device_presentation",
        "provider": "smartthings",
        "description": "How the SmartThings app renders a device: dashboard, detail and automation views",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _device_id_prop()},
            "required": ["device_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.list_virtual_devices",
        "provider": "smartthings",
        "description": "List virtual (software only) devices, optionally in one location",
        "parameter_schema": {
            "type": "object",
            "properties": {"location_id": _location_id_prop()},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.create_virtual_device",
        "provider": "smartthings",
        "description": "Create a virtual device from a standard prototype such as VIRTUAL_SWITCH",
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_virtual_device_props(),
                "prototype": {
                    "type": "string",
                    "description": "Prototype name, e.g. VIRTUAL_SWITCH, VIRTUAL_DIMMER_SWITCH",
                },
            },
            "required": ["name", "location_id", "prototype"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.create_virtual_device_from_profile",
        "provider": "smartthings",
        "description": "Create a virtual device from an existing device profile",
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_virtual_device_props(),
                "device_profile_id": _device_profile_id_prop(),
            },
            "required": ["name", "location_id", "device_profile_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.create_virtual_device_events",
        "provider": "smartthings",
        "description": "Push attribute state changes to a virtual device, e.g. switch on",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": {
                    "type": "string",
                    "description": "Virtual device UUID from list_virtual_devices",
                    "x-enum-from": "smartthings.list_virtual_devices",
                    "x-enum-value-path": "$.items[*].deviceId",
                    "x-enum-label-path": "$.items[*].label",
                },
                "events": {
                    "type": "array",
                    "minItems": 1,
                    "description": "Attribute events applied in order",
                    "items": {
                        "type": "object",
                        "properties": {
                            "component": {
                                "type": "string",
                                "default": "main",
                                "description": "Component id on the device (defaults to main)",
                            },
                            "capability": {
                                "type": "string",
                                "description": "Capability id, e.g. switch",
                            },
                            "attribute": {
                                "type": "string",
                                "description": "Attribute name, e.g. switch",
                            },
                            "value": {
                                "description": "New attribute value, e.g. on or 72",
                            },
                            "unit": {
                                "type": "string",
                                "description": "Unit for numeric values, e.g. F or %",
                            },
                        },
                        "required": ["capability", "attribute", "value"],
                    },
                },
            },
            "required": ["device_id", "events"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.list_namespaced_capabilities",
        "provider": "smartthings",
        "description": "List custom capabilities in one of your capability namespaces",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "namespace": {
                    "type": "string",
                    "description": "Capability namespace, the prefix before the dot in a custom capability id",
                },
            },
            "required": ["namespace"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.list_capability_versions",
        "provider": "smartthings",
        "description": "List the published versions of one capability",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "capability_id": _capability_ref_props()["capability_id"],
            },
            "required": ["capability_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_capability_presentation",
        "provider": "smartthings",
        "description": "App presentation for one capability version: dashboard, detail and automation UI",
        "parameter_schema": {
            "type": "object",
            "properties": _capability_ref_props(),
            "required": ["capability_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.list_capability_localizations",
        "provider": "smartthings",
        "description": "List locales a capability version has translations for",
        "parameter_schema": {
            "type": "object",
            "properties": _capability_ref_props(),
            "required": ["capability_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_capability_localization",
        "provider": "smartthings",
        "description": "Translated labels for a capability version in one locale",
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_capability_ref_props(),
                "locale": {
                    "type": "string",
                    "description": "Locale tag from list_capability_localizations, e.g. en or ko",
                },
            },
            "required": ["capability_id", "locale"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_rule",
        "provider": "smartthings",
        "description": "Get the full definition of one SmartThings Rule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
                "rule_id": _rule_id_prop(),
            },
            "required": ["location_id", "rule_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.create_rule",
        "provider": "smartthings",
        "description": "Create a SmartThings Rule (server side automation) in a location",
        "parameter_schema": {
            "type": "object",
            "properties": {"location_id": _location_id_prop(), **_rule_body_props()},
            "required": ["location_id", "name", "actions"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.update_rule",
        "provider": "smartthings",
        "description": "Replace the name and actions of an existing SmartThings Rule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
                "rule_id": _rule_id_prop(),
                **_rule_body_props(),
            },
            "required": ["location_id", "rule_id", "name", "actions"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.delete_rule",
        "provider": "smartthings",
        "description": "Delete a SmartThings Rule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
                "rule_id": _rule_id_prop(),
            },
            "required": ["location_id", "rule_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.list_installed_apps",
        "provider": "smartthings",
        "description": "List SmartApps installed on the account, with optional filters",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
                "status": {
                    "type": "string",
                    "enum": ["PENDING", "AUTHORIZED", "REVOKED", "DISABLED"],
                    "description": "Only return installs in this state",
                },
                "app_type": {
                    "type": "string",
                    "enum": ["LAMBDA_SMART_APP", "WEBHOOK_SMART_APP"],
                    "description": "Only return installs of this SmartApp type",
                },
                "device_id": {
                    **_device_id_prop(),
                    "description": "Only return installs that use this device",
                },
                "mode_id": {
                    "type": "string",
                    "description": "Only return installs that use this mode UUID, from list_modes",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_installed_app",
        "provider": "smartthings",
        "description": "Get one installed SmartApp",
        "parameter_schema": {
            "type": "object",
            "properties": {"installed_app_id": _installed_app_id_prop()},
            "required": ["installed_app_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.delete_installed_app",
        "provider": "smartthings",
        "description": "Uninstall a SmartApp from its location",
        "parameter_schema": {
            "type": "object",
            "properties": {"installed_app_id": _installed_app_id_prop()},
            "required": ["installed_app_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.list_installed_app_configs",
        "provider": "smartthings",
        "description": "List configuration versions of an installed SmartApp",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "installed_app_id": _installed_app_id_prop(),
                "status": {
                    "type": "string",
                    "enum": ["STAGED", "DONE", "AUTHORIZED", "REVOKED"],
                    "description": "Only return configurations in this state",
                },
            },
            "required": ["installed_app_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_installed_app_config",
        "provider": "smartthings",
        "description": "Get the settings chosen for one configuration of an installed SmartApp",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "installed_app_id": _installed_app_id_prop(),
                "configuration_id": {
                    "type": "string",
                    "description": "Configuration UUID from list_installed_app_configs",
                    "x-enum-from": "smartthings.list_installed_app_configs",
                    "x-enum-from-args": {"installed_app_id": "$param:installed_app_id"},
                    "x-enum-value-path": "$.items[*].configurationId",
                    "x-enum-label-path": "$.items[*].configurationStatus",
                    "x-enum-depends-on": ["installed_app_id"],
                },
            },
            "required": ["installed_app_id", "configuration_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.list_device_profiles",
        "provider": "smartthings",
        "description": "List device profiles owned by the account",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_device_profile",
        "provider": "smartthings",
        "description": "Get one device profile with its components and capabilities",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_profile_id": _device_profile_id_prop()},
            "required": ["device_profile_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.create_device_profile",
        "provider": "smartthings",
        "description": "Create a device profile describing a device's components and capabilities",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Profile name, unique in the account",
                },
                **_device_profile_body_props(),
            },
            "required": ["name", "components"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.update_device_profile",
        "provider": "smartthings",
        "description": "Replace the components and settings of a device profile",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_profile_id": _device_profile_id_prop(),
                **_device_profile_body_props(),
            },
            "required": ["device_profile_id", "components"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.delete_device_profile",
        "provider": "smartthings",
        "description": "Delete a device profile",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_profile_id": _device_profile_id_prop()},
            "required": ["device_profile_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.list_drivers",
        "provider": "smartthings",
        "description": "List Edge drivers the account has uploaded",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.list_default_drivers",
        "provider": "smartthings",
        "description": "List the SmartThings default Edge drivers available to every hub",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_driver",
        "provider": "smartthings",
        "description": "Get one Edge driver, including its fingerprints and permissions",
        "parameter_schema": {
            "type": "object",
            "properties": {"driver_id": _driver_id_prop()},
            "required": ["driver_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_driver_revision",
        "provider": "smartthings",
        "description": "Get one specific version of an Edge driver",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "driver_id": _driver_id_prop(),
                "version": {
                    "type": "string",
                    "description": "Driver version string from get_driver or list_channel_drivers",
                },
            },
            "required": ["driver_id", "version"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.delete_driver",
        "provider": "smartthings",
        "description": "Delete an Edge driver the account uploaded",
        "parameter_schema": {
            "type": "object",
            "properties": {"driver_id": _driver_id_prop()},
            "required": ["driver_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.list_channels",
        "provider": "smartthings",
        "description": "List Edge driver distribution channels the account can see",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hub_id": {
                    **_hub_id_prop(),
                    "description": "Only return channels this hub is enrolled in, from list_devices",
                },
                "include_read_only": {
                    "type": "boolean",
                    "default": False,
                    "description": "Also return channels you can read but not edit",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_channel",
        "provider": "smartthings",
        "description": "Get one Edge driver channel",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _channel_id_prop()},
            "required": ["channel_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.create_channel",
        "provider": "smartthings",
        "description": "Create an Edge driver distribution channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Channel name shown to hub owners",
                },
                "description": {
                    "type": "string",
                    "description": "Short channel description",
                },
                "terms_of_service_url": {
                    "type": "string",
                    "description": "URL of your terms of service for the channel",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.update_channel",
        "provider": "smartthings",
        "description": "Change the name, description or terms URL of a driver channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _channel_id_prop(),
                "name": {"type": "string", "description": "New channel name"},
                "description": {
                    "type": "string",
                    "description": "New channel description",
                },
                "terms_of_service_url": {
                    "type": "string",
                    "description": "New terms of service URL",
                },
            },
            "required": ["channel_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.delete_channel",
        "provider": "smartthings",
        "description": "Delete an Edge driver channel",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _channel_id_prop()},
            "required": ["channel_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.list_channel_drivers",
        "provider": "smartthings",
        "description": "List Edge drivers published to a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _channel_id_prop()},
            "required": ["channel_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_channel_driver",
        "provider": "smartthings",
        "description": "Get the version of one driver published to a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _channel_id_prop(),
                "driver_id": _driver_id_prop(),
            },
            "required": ["channel_id", "driver_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.assign_channel_driver",
        "provider": "smartthings",
        "description": "Publish a driver version to a channel so enrolled hubs can install it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _channel_id_prop(),
                "driver_id": _driver_id_prop(),
                "version": {
                    "type": "string",
                    "description": "Driver version string from get_driver",
                },
            },
            "required": ["channel_id", "driver_id", "version"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.update_channel_driver",
        "provider": "smartthings",
        "description": "Change which version of a driver a channel publishes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _channel_id_prop(),
                "driver_id": _driver_id_prop(),
                "version": {
                    "type": "string",
                    "description": "Driver version string from get_driver",
                },
            },
            "required": ["channel_id", "driver_id", "version"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.remove_channel_driver",
        "provider": "smartthings",
        "description": "Unpublish a driver from a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _channel_id_prop(),
                "driver_id": _driver_id_prop(),
            },
            "required": ["channel_id", "driver_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.enroll_hub",
        "provider": "smartthings",
        "description": "Enroll a hub in a driver channel so it can install the channel's drivers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _channel_id_prop(),
                "hub_id": _hub_id_prop(),
            },
            "required": ["channel_id", "hub_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.unenroll_hub",
        "provider": "smartthings",
        "description": "Remove a hub from a driver channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": {
                    **_channel_id_prop(),
                    "x-enum-from": "smartthings.list_hub_channels",
                    "x-enum-from-args": {"hub_id": "$param:hub_id"},
                    "x-enum-depends-on": ["hub_id"],
                    "description": "Driver channel UUID from list_hub_channels for the chosen hub",
                },
                "hub_id": _hub_id_prop(),
            },
            "required": ["channel_id", "hub_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.get_hub",
        "provider": "smartthings",
        "description": "Get hub details such as firmware version and network addresses",
        "parameter_schema": {
            "type": "object",
            "properties": {"hub_id": _hub_id_prop()},
            "required": ["hub_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_hub_characteristics",
        "provider": "smartthings",
        "description": "Get hub radio and platform characteristics (Zigbee, Z-Wave, Matter, etc.)",
        "parameter_schema": {
            "type": "object",
            "properties": {"hub_id": _hub_id_prop()},
            "required": ["hub_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.list_hub_channels",
        "provider": "smartthings",
        "description": "List driver channels a hub is enrolled in",
        "parameter_schema": {
            "type": "object",
            "properties": {"hub_id": _hub_id_prop()},
            "required": ["hub_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.list_hub_drivers",
        "provider": "smartthings",
        "description": "List Edge drivers installed on a hub",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hub_id": _hub_id_prop(),
                "device_id": {
                    **_device_id_prop(),
                    "description": "Only return drivers that can run this device, from list_devices",
                },
            },
            "required": ["hub_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_hub_driver",
        "provider": "smartthings",
        "description": "Get one Edge driver installed on a hub",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hub_id": _hub_id_prop(),
                "driver_id": {
                    **_driver_id_prop(),
                    "x-enum-from": "smartthings.list_hub_drivers",
                    "x-enum-from-args": {"hub_id": "$param:hub_id"},
                    "x-enum-depends-on": ["hub_id"],
                    "description": "Driver UUID from list_hub_drivers for the chosen hub",
                },
            },
            "required": ["hub_id", "driver_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.install_hub_driver",
        "provider": "smartthings",
        "description": "Install an Edge driver from a channel onto a hub",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hub_id": _hub_id_prop(),
                "driver_id": _driver_id_prop(),
                "channel_id": _channel_id_prop(),
            },
            "required": ["hub_id", "driver_id", "channel_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.uninstall_hub_driver",
        "provider": "smartthings",
        "description": "Uninstall an Edge driver from a hub",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hub_id": _hub_id_prop(),
                "driver_id": {
                    **_driver_id_prop(),
                    "x-enum-from": "smartthings.list_hub_drivers",
                    "x-enum-from-args": {"hub_id": "$param:hub_id"},
                    "x-enum-depends-on": ["hub_id"],
                    "description": "Driver UUID from list_hub_drivers for the chosen hub",
                },
            },
            "required": ["hub_id", "driver_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.switch_device_driver",
        "provider": "smartthings",
        "description": "Move a hub connected device onto a different installed Edge driver",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hub_id": _hub_id_prop(),
                "device_id": _device_id_prop(),
                "driver_id": {
                    **_driver_id_prop(),
                    "x-enum-from": "smartthings.list_hub_drivers",
                    "x-enum-from-args": {
                        "hub_id": "$param:hub_id",
                        "device_id": "$param:device_id",
                    },
                    "x-enum-depends-on": ["hub_id", "device_id"],
                    "description": "Driver UUID from list_hub_drivers that supports the device",
                },
                "force_update": {
                    "type": "boolean",
                    "default": False,
                    "description": "Switch even if the driver is not marked as matching the device",
                },
            },
            "required": ["hub_id", "device_id", "driver_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.list_location_history",
        "provider": "smartthings",
        "description": (
            "Device events across a location, newest first. Requires SmartThings "
            "History API access."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _location_id_prop(),
                "device_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only return events for these device UUIDs, from list_devices",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "description": "Maximum number of events to return",
                },
                "oldest_first": {
                    "type": "boolean",
                    "description": "Return the oldest events first",
                },
                "before_epoch": {
                    "type": "integer",
                    "description": "Paging cursor: epoch ms from a previous result's next field",
                },
                "before_hash": {
                    "type": "integer",
                    "description": "Paging cursor: hash from a previous result's next field",
                },
                "after_epoch": {
                    "type": "integer",
                    "description": "Paging cursor: epoch ms from a previous result's next field",
                },
                "after_hash": {
                    "type": "integer",
                    "description": "Paging cursor: hash from a previous result's next field",
                },
            },
            "required": ["location_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.list_smart_apps",
        "provider": "smartthings",
        "description": "List SmartApps the account has registered as a developer",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_type": {
                    "type": "string",
                    "enum": ["LAMBDA_SMART_APP", "WEBHOOK_SMART_APP"],
                    "description": "Only return apps of this hosting type",
                },
                "classification": {
                    "type": "string",
                    "enum": ["AUTOMATION", "SERVICE", "DEVICE", "CONNECTED_SERVICE"],
                    "description": "Only return apps listed under this classification",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_smart_app",
        "provider": "smartthings",
        "description": "Get one registered SmartApp",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _smart_app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.create_smart_app",
        "provider": "smartthings",
        "description": "Register a new SmartApp; the OAuth client secret is not returned",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_name": {
                    "type": "string",
                    "description": "Globally unique app name: letters, digits, dashes, dots",
                },
                **_smart_app_body_props(),
                "principal_type": {
                    "type": "string",
                    "enum": ["LOCATION", "USER_LEVEL"],
                    "description": "Who the app acts as once installed; defaults to LOCATION",
                },
                "oauth_client_name": {
                    "type": "string",
                    "description": "Name for the app's OAuth client",
                },
                "oauth_scopes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "SmartThings scopes the app requests, e.g. r:devices:*",
                },
                "redirect_uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "OAuth redirect URIs for API_ONLY apps",
                },
            },
            "required": [
                "app_name",
                "display_name",
                "description",
                "app_type",
                "classifications",
            ],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.update_smart_app",
        "provider": "smartthings",
        "description": "Replace the settings of a registered SmartApp",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _smart_app_id_prop(),
                **_smart_app_body_props(),
                "signature_type": {
                    "type": "string",
                    "enum": ["APP_RSA", "ST_PADLOCK"],
                    "description": "How webhook requests are signed; webhook apps only",
                },
                "require_confirmation": {
                    "type": "boolean",
                    "description": "Use the CONFIRMATION lifecycle instead of PING; webhook apps only",
                },
            },
            "required": [
                "app_id",
                "display_name",
                "description",
                "app_type",
                "classifications",
            ],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.delete_smart_app",
        "provider": "smartthings",
        "description": "Delete a registered SmartApp",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _smart_app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.get_smart_app_oauth",
        "provider": "smartthings",
        "description": "Get the OAuth client name, scopes and redirect URIs of a SmartApp",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _smart_app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.update_smart_app_oauth",
        "provider": "smartthings",
        "description": "Replace the OAuth client name, scopes and redirect URIs of a SmartApp",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _smart_app_id_prop(),
                "client_name": {
                    "type": "string",
                    "description": "Name for the app's OAuth client",
                },
                "scopes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "SmartThings scopes the app requests, e.g. r:devices:*",
                },
                "redirect_uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "OAuth redirect URIs for API_ONLY apps",
                },
            },
            "required": ["app_id", "client_name", "scopes", "redirect_uris"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.get_smart_app_tags",
        "provider": "smartthings",
        "description": "Get the user tags set on a SmartApp",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _smart_app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.replace_smart_app_tags",
        "provider": "smartthings",
        "description": "Replace all user tags on a SmartApp",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _smart_app_id_prop(),
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag names mapped to values; tags not listed are removed",
                },
            },
            "required": ["app_id", "tags"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.update_smart_app_tags",
        "provider": "smartthings",
        "description": "Add, change or remove individual user tags on a SmartApp",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _smart_app_id_prop(),
                "upserts": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag names mapped to the values to add or change",
                },
                "removals": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag names to remove, from get_smart_app_tags",
                },
            },
            "required": ["app_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.register_smart_app",
        "provider": "smartthings",
        "description": "Send a new confirmation request to a SmartApp's target URL",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _smart_app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.update_smart_app_signature_type",
        "provider": "smartthings",
        "description": "Change how SmartThings signs requests sent to a webhook SmartApp",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _smart_app_id_prop(),
                "signature_type": {
                    "type": "string",
                    "enum": ["APP_RSA", "ST_PADLOCK"],
                    "description": "APP_RSA uses the app key pair; ST_PADLOCK uses SmartThings certificates",
                },
            },
            "required": ["app_id", "signature_type"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.list_custom_preferences",
        "provider": "smartthings",
        "description": "List custom device preferences the account has defined",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "namespace": {
                    "type": "string",
                    "description": "Only return preferences in this namespace",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Maximum number of preferences to return",
                },
                "start_key": {
                    "type": "string",
                    "description": "Paging cursor: next_start_key from a previous result",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_custom_preference",
        "provider": "smartthings",
        "description": "Get one custom device preference definition",
        "parameter_schema": {
            "type": "object",
            "properties": {"preference_id": _preference_id_prop()},
            "required": ["preference_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.create_custom_preference",
        "provider": "smartthings",
        "description": "Define a custom device preference that device profiles can reference",
        "parameter_schema": {
            "type": "object",
            "properties": _preference_body_props(),
            "required": ["name", "title", "preference_type", "definition"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.update_custom_preference",
        "provider": "smartthings",
        "description": "Replace the definition of a custom device preference",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "preference_id": _preference_id_prop(),
                **_preference_body_props(),
            },
            "required": [
                "preference_id",
                "name",
                "title",
                "preference_type",
                "definition",
            ],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.list_custom_preference_localizations",
        "provider": "smartthings",
        "description": "List locales a custom device preference has translations for",
        "parameter_schema": {
            "type": "object",
            "properties": {"preference_id": _preference_id_prop()},
            "required": ["preference_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_custom_preference_localization",
        "provider": "smartthings",
        "description": "Translated label and options for a custom preference in one locale",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "preference_id": _preference_id_prop(),
                "locale": _locale_prop(),
            },
            "required": ["preference_id", "locale"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.create_custom_preference_localization",
        "provider": "smartthings",
        "description": "Add a translation of a custom device preference",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "preference_id": _preference_id_prop(),
                **_localization_body_props(),
                "options": {
                    "type": "object",
                    "description": "Translated labels keyed by enumeration option name",
                },
            },
            "required": ["preference_id", "locale", "label"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.update_custom_preference_localization",
        "provider": "smartthings",
        "description": "Replace a translation of a custom device preference",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "preference_id": _preference_id_prop(),
                **_localization_body_props(),
                "options": {
                    "type": "object",
                    "description": "Translated labels keyed by enumeration option name",
                },
            },
            "required": ["preference_id", "locale", "label"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.create_capability",
        "provider": "smartthings",
        "description": "Create a custom capability in one of your namespaces",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Alphanumeric English capability name, e.g. Fan Speed",
                },
                "namespace": {
                    "type": "string",
                    "description": "Namespace to create it in; defaults to your first namespace",
                },
                "attributes": {
                    "type": "object",
                    "description": "Attribute definitions keyed by lower camel case name",
                },
                "commands": {
                    "type": "object",
                    "description": "Command definitions keyed by lower camel case name",
                },
                "ephemeral": {
                    "type": "boolean",
                    "description": "Mark the capability as a short lived test capability",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.update_capability",
        "provider": "smartthings",
        "description": "Replace the attributes and commands of a custom capability version",
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_capability_ref_props(),
                "attributes": {
                    "type": "object",
                    "description": "Attribute definitions keyed by lower camel case name",
                },
                "commands": {
                    "type": "object",
                    "description": "Command definitions keyed by lower camel case name",
                },
            },
            "required": ["capability_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.delete_capability",
        "provider": "smartthings",
        "description": "Delete a version of a custom capability",
        "parameter_schema": {
            "type": "object",
            "properties": _capability_ref_props(),
            "required": ["capability_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.create_capability_localization",
        "provider": "smartthings",
        "description": "Add a translation of a custom capability version",
        "parameter_schema": {
            "type": "object",
            "properties": _capability_localization_props(),
            "required": ["capability_id", "locale"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.update_capability_localization",
        "provider": "smartthings",
        "description": "Replace a translation of a custom capability version",
        "parameter_schema": {
            "type": "object",
            "properties": _capability_localization_props(),
            "required": ["capability_id", "locale"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.merge_capability_localization",
        "provider": "smartthings",
        "description": "Change only the given fields of a custom capability translation",
        "parameter_schema": {
            "type": "object",
            "properties": _capability_localization_props(),
            "required": ["capability_id", "locale"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.create_capability_presentation",
        "provider": "smartthings",
        "description": "Set how the SmartThings app shows a custom capability version",
        "parameter_schema": {
            "type": "object",
            "properties": _capability_presentation_props(),
            "required": ["capability_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.update_capability_presentation",
        "provider": "smartthings",
        "description": "Replace how the SmartThings app shows a custom capability version",
        "parameter_schema": {
            "type": "object",
            "properties": _capability_presentation_props(),
            "required": ["capability_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "smartthings.get_presentation",
        "provider": "smartthings",
        "description": "Get a device presentation by its presentation id and manufacturer",
        "parameter_schema": {
            "type": "object",
            "properties": _presentation_ref_props(),
            "required": ["presentation_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.get_device_config",
        "provider": "smartthings",
        "description": "Get the device configuration a presentation was generated from",
        "parameter_schema": {
            "type": "object",
            "properties": _presentation_ref_props(),
            "required": ["presentation_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "smartthings.create_device_config",
        "provider": "smartthings",
        "description": "Create a device configuration and get a presentation id for profiles",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_profile_id": {
                    **_device_profile_id_prop(),
                    "description": "Device profile UUID to base the configuration on",
                },
                "config_type": {
                    "type": "string",
                    "enum": ["profile", "dth"],
                    "default": "profile",
                    "description": "Configuration type; use profile for Edge and cloud devices",
                },
                "icon_url": {
                    "type": "string",
                    "description": "Icon name or URL for the device",
                },
                "dashboard": {
                    "type": "object",
                    "description": "Dashboard states and actions, see get_device_config",
                },
                "detail_view": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Detail view entries with component, capability and version",
                },
                "automation": {
                    "type": "object",
                    "description": "Automation conditions and actions",
                },
            },
        },
        "required_scopes": [],
        "destructive": True,
    },
]
