"""Tesla Fleet API capability declarations."""

# Tesla Fleet API OAuth scopes. ``openid`` and ``offline_access`` are
# foundational; the rest are documented at
# developer.tesla.com/docs/fleet-api/authentication/overview.
SCOPE_OPENID = "openid"
SCOPE_OFFLINE = "offline_access"
SCOPE_USER_DATA = "user_data"
SCOPE_VEHICLE_DEVICE_DATA = "vehicle_device_data"
SCOPE_VEHICLE_LOCATION = "vehicle_location"
SCOPE_VEHICLE_CMDS = "vehicle_cmds"
SCOPE_VEHICLE_CHARGING_CMDS = "vehicle_charging_cmds"
SCOPE_ENERGY_DEVICE_DATA = "energy_device_data"
SCOPE_ENERGY_CMDS = "energy_cmds"

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_OPENID,
        "label": "Identify your Tesla account (required)",
        "capabilities": [
            "tesla.list_vehicles",
            "tesla.get_vehicle",
            "tesla.get_user_profile",
            "tesla.list_products",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_OFFLINE,
        "label": "Keep your Tesla connection alive (required for refresh tokens)",
        "capabilities": [
            "tesla.list_vehicles",
            "tesla.get_vehicle",
            "tesla.get_user_profile",
            "tesla.list_products",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_VEHICLE_DEVICE_DATA,
        "label": "Read vehicle status (charge, climate, drive, upgrades) and remove Fleet Telemetry config",
        "capabilities": [
            "tesla.list_vehicles",
            "tesla.get_vehicle",
            "tesla.get_vehicle_data",
            "tesla.get_charge_state",
            "tesla.get_climate_state",
            "tesla.get_drive_state",
            "tesla.get_eligible_upgrades",
            "tesla.get_nearby_superchargers",
            "tesla.get_service_data",
            "tesla.get_vehicle_data_cached",
            "tesla.get_fleet_status",
            "tesla.get_fleet_telemetry_config",
            "tesla.get_fleet_telemetry_errors",
            "tesla.delete_fleet_telemetry_config",
            "tesla.get_mobile_enabled",
            "tesla.get_recent_alerts",
            "tesla.get_release_notes",
            "tesla.list_drivers",
            "tesla.list_invitations",
            "tesla.get_eligible_subscriptions",
            "tesla.get_vehicle_options",
            "tesla.get_warranty_details",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_VEHICLE_LOCATION,
        "label": "Read vehicle location",
        "capabilities": ["tesla.get_location"],
        "default": False,
    },
    {
        "scope": SCOPE_USER_DATA,
        "label": "Read your Tesla account profile and product list",
        "capabilities": [
            "tesla.get_user_profile",
            "tesla.list_products",
            "tesla.get_user_feature_config",
            "tesla.get_user_orders",
            "tesla.get_user_region",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_VEHICLE_CHARGING_CMDS,
        "label": "Control charging (start/stop, charge limit, schedules)",
        "capabilities": [
            "tesla.charge_start",
            "tesla.charge_stop",
            "tesla.set_charge_limit",
            "tesla.set_charging_amps",
            "tesla.add_charge_schedule",
            "tesla.remove_charge_schedule",
            "tesla.charge_max_range",
            "tesla.charge_standard",
            "tesla.charge_port_door_open",
            "tesla.charge_port_door_close",
            "tesla.list_charging_history",
            "tesla.get_charging_invoice",
            "tesla.set_scheduled_charging",
            "tesla.set_scheduled_departure",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_VEHICLE_CMDS,
        "label": "Send vehicle commands (lock, climate, doors, navigation, media)",
        "capabilities": [
            "tesla.wake_up",
            "tesla.lock",
            "tesla.unlock",
            "tesla.actuate_trunk",
            "tesla.honk_horn",
            "tesla.flash_lights",
            "tesla.climate_start",
            "tesla.climate_stop",
            "tesla.set_temps",
            "tesla.heated_seat_request",
            "tesla.add_precondition_schedule",
            "tesla.remove_precondition_schedule",
            "tesla.window_control",
            "tesla.sunroof_control",
            "tesla.set_valet_mode",
            "tesla.reset_valet_pin",
            "tesla.set_sentry_mode",
            "tesla.adjust_volume",
            "tesla.media_next_track",
            "tesla.media_prev_track",
            "tesla.media_toggle_playback",
            "tesla.set_navigation_destination",
            "tesla.set_navigation_gps",
            "tesla.set_navigation_route",
            "tesla.set_navigation_waypoints",
            "tesla.set_navigation_supercharger",
            "tesla.send_signed_command",
            "tesla.remote_start_drive",
            "tesla.trigger_homelink",
            "tesla.set_vehicle_name",
            "tesla.seat_cooler_request",
            "tesla.steering_wheel_heater_request",
            "tesla.steering_wheel_heat_level_request",
            "tesla.auto_seat_climate_request",
            "tesla.auto_steering_wheel_heat_climate_request",
            "tesla.set_climate_keeper_mode",
            "tesla.set_bioweapon_mode",
            "tesla.set_cabin_overheat_protection",
            "tesla.set_cop_temp",
            "tesla.set_preconditioning_max",
            "tesla.set_pin_to_drive",
            "tesla.reset_pin_to_drive_pin",
            "tesla.clear_pin_to_drive_admin",
            "tesla.set_guest_mode",
            "tesla.erase_user_data",
            "tesla.upcoming_calendar_entries",
            "tesla.media_volume_down",
            "tesla.media_next_fav",
            "tesla.media_prev_fav",
            "tesla.remote_boombox",
            "tesla.schedule_software_update",
            "tesla.cancel_software_update",
            "tesla.speed_limit_set_limit",
            "tesla.speed_limit_activate",
            "tesla.speed_limit_deactivate",
            "tesla.speed_limit_clear_pin",
            "tesla.speed_limit_clear_pin_admin",
            "tesla.remove_driver",
            "tesla.create_invitation",
            "tesla.revoke_invitation",
            "tesla.redeem_invitation",
            "tesla.open_tonneau",
            "tesla.close_tonneau",
            "tesla.stop_tonneau",
            "tesla.set_low_power_mode",
            "tesla.keep_accessory_power_mode",
            "tesla.media_volume_up",
            "tesla.parental_controls_activate",
            "tesla.parental_controls_deactivate",
            "tesla.parental_controls_enable_setting",
            "tesla.parental_controls_set_speed_limit",
            "tesla.parental_controls_clear_pin_admin",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_ENERGY_DEVICE_DATA,
        "label": "Read Powerwall / Solar live status and history",
        "capabilities": [
            "tesla.energy_live_status",
            "tesla.energy_history",
            "tesla.energy_backup_history",
            "tesla.energy_charge_history",
            "tesla.energy_site_info",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_ENERGY_CMDS,
        "label": "Control Powerwall / Solar (backup reserve, operation mode, storm mode)",
        "capabilities": [
            "tesla.set_backup_reserve",
            "tesla.set_operation_mode",
            "tesla.set_storm_mode",
            "tesla.set_grid_import_export",
            "tesla.set_off_grid_vehicle_charging_reserve",
            "tesla.set_time_of_use_settings",
        ],
        "default": False,
    },
]


# Common parameter fragments ------------------------------------------------

PARENTAL_CONTROLS_SETTINGS = (
    "SpeedLimit",
    "Acceleration",
    "SafetyFeatures",
    "Curfew",
    "BrowserBlocked",
    "TheaterBlocked",
    "ArcadeBlocked",
)

_VEHICLE_TAG_PARAM = {
    "vehicle_tag": {
        "type": "string",
        "description": "Vehicle VIN or numeric id from list_vehicles",
        # Per-account vehicle allowlist. Operators pick a specific vehicle
        # from their connected Tesla account; without this binding the policy
        # editor renders a free-text VIN field.
        "x-enum-from": "tesla.list_vehicles",
        "x-enum-value-path": "$.vehicles[*].vin",
        "x-enum-label-path": "$.vehicles[*].display_name",
    }
}
_VEHICLE_TAG_REQUIRED = ["vehicle_tag"]


# Energy-site identifier shared across the 5 energy capabilities. Resolves
# through list_products, filtering for items that have an energy_site_id.
_SITE_ID_PROP = {
    "type": "string",
    "description": "Energy site (Powerwall / Solar) id from list_products",
    "x-enum-from": "tesla.list_products",
    "x-enum-value-path": "$.products[?(@.energy_site_id)].energy_site_id",
    "x-enum-label-path": "$.products[?(@.energy_site_id)].site_name",
}


def _read(
    capability_id: str,
    description: str,
    *,
    parameter_schema: dict = None,
) -> dict:
    return {
        "capability_id": capability_id,
        "provider": "tesla",
        "description": description,
        "parameter_schema": parameter_schema
        or {
            "type": "object",
            "properties": _VEHICLE_TAG_PARAM,
            "required": _VEHICLE_TAG_REQUIRED,
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    }


def _cmd(
    capability_id: str,
    description: str,
    *,
    extra_props: dict = None,
    extra_required: list = None,
    destructive: bool = False,
    confirm_action: str = None,
) -> dict:
    props = dict(_VEHICLE_TAG_PARAM)
    required = list(_VEHICLE_TAG_REQUIRED)
    if extra_props:
        props.update(extra_props)
    if extra_required:
        required.extend(extra_required)
    cap = {
        "capability_id": capability_id,
        "provider": "tesla",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "properties": props,
            "required": required,
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    }
    if destructive:
        cap["destructive"] = True
    if confirm_action:
        cap["confirm_action"] = confirm_action
    return cap


CAPABILITIES = [
    # ---- Reads: vehicle_device_data --------------------------------------
    {
        "capability_id": "tesla.list_vehicles",
        "provider": "tesla",
        "description": "List vehicles linked to the connected Tesla account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Page number to fetch, starting at 1",
                },
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Vehicles per page; Tesla defaults to 100",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    _read("tesla.get_vehicle", "Get a single vehicle"),
    _read(
        "tesla.get_vehicle_data",
        "Fetch vehicle_data; pass `endpoints` to limit the payload",
        parameter_schema={
            "type": "object",
            "properties": {
                **_VEHICLE_TAG_PARAM,
                "endpoints": {
                    "type": "string",
                    "description": "Semicolon-separated list (e.g. 'charge_state;climate_state')",
                },
            },
            "required": _VEHICLE_TAG_REQUIRED,
        },
    ),
    _read("tesla.get_charge_state", "Get charge_state subset of vehicle_data"),
    _read("tesla.get_climate_state", "Get climate_state subset of vehicle_data"),
    _read("tesla.get_drive_state", "Get drive_state subset of vehicle_data"),
    _read("tesla.get_eligible_upgrades", "List eligible OTA / paid upgrades"),
    _read(
        "tesla.get_nearby_superchargers",
        "List nearby Supercharger and destination charging sites",
    ),
    _read("tesla.get_service_data", "Get vehicle service appointment data"),
    # ---- Reads: vehicle_location -----------------------------------------
    _read(
        "tesla.get_location",
        "Get location_data subset of vehicle_data (requires vehicle_location scope)",
    ),
    # ---- Reads: user_data ------------------------------------------------
    {
        "capability_id": "tesla.get_user_profile",
        "provider": "tesla",
        "description": "Get the connected user's Tesla account profile",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "tesla.list_products",
        "provider": "tesla",
        "description": "List products (vehicles + energy sites) on the account",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    # ---- Writes: charging ------------------------------------------------
    _cmd("tesla.charge_start", "Start charging"),
    _cmd(
        "tesla.charge_stop",
        "Stop charging",
        destructive=True,
    ),
    _cmd(
        "tesla.set_charge_limit",
        "Set the SoC charge limit",
        extra_props={"percent": {"type": "integer", "minimum": 50, "maximum": 100}},
        extra_required=["percent"],
    ),
    _cmd(
        "tesla.set_charging_amps",
        "Set the requested charging current in amps",
        extra_props={"charging_amps": {"type": "integer", "minimum": 0, "maximum": 80}},
        extra_required=["charging_amps"],
    ),
    _cmd(
        "tesla.add_charge_schedule",
        "Create a charging schedule",
        extra_props={
            "time": {
                "type": "integer",
                "description": "Minutes after midnight (0-1439)",
                "minimum": 0,
                "maximum": 1439,
            },
            "days": {
                "type": "string",
                "description": (
                    "Days the schedule applies to. Tesla accepts named groups "
                    "(`All`, `Weekdays`, `Weekends`) or a comma-separated list of "
                    "day names (`Sunday,Monday,...`)."
                ),
                "enum": [
                    "All",
                    "Weekdays",
                    "Weekends",
                    "Sunday",
                    "Monday",
                    "Tuesday",
                    "Wednesday",
                    "Thursday",
                    "Friday",
                    "Saturday",
                ],
            },
            "charging_state": {
                "type": "string",
                "description": "Schedule mode",
                "enum": ["Charging", "ChargingScheduled"],
            },
            "lat": {"type": "number"},
            "lon": {"type": "number"},
            "one_time": {"type": "boolean"},
            "enabled": {"type": "boolean"},
            "start_enabled": {"type": "boolean"},
            "end_enabled": {"type": "boolean"},
        },
        extra_required=["time", "days", "charging_state"],
    ),
    _cmd(
        "tesla.remove_charge_schedule",
        "Remove a charging schedule",
        extra_props={"id": {"type": "string"}},
        extra_required=["id"],
    ),
    # ---- Writes: vehicle commands ---------------------------------------
    _cmd("tesla.wake_up", "Wake the vehicle from sleep (exempt from signing)"),
    _cmd("tesla.lock", "Lock all doors", destructive=True),
    _cmd(
        "tesla.unlock",
        "Unlock all doors",
        destructive=True,
    ),
    _cmd(
        "tesla.actuate_trunk",
        "Open or close a trunk",
        extra_props={"which_trunk": {"type": "string", "enum": ["front", "rear"]}},
        extra_required=["which_trunk"],
        destructive=True,
    ),
    _cmd("tesla.honk_horn", "Honk the horn"),
    _cmd("tesla.flash_lights", "Flash the headlights"),
    _cmd("tesla.climate_start", "Turn on HVAC"),
    _cmd(
        "tesla.climate_stop",
        "Turn off HVAC",
        destructive=True,
    ),
    _cmd(
        "tesla.set_temps",
        "Set HVAC driver and passenger setpoints",
        extra_props={
            "driver_temp": {"type": "number"},
            "passenger_temp": {"type": "number"},
        },
        extra_required=["driver_temp", "passenger_temp"],
    ),
    _cmd(
        "tesla.heated_seat_request",
        "Set a heated-seat level",
        extra_props={
            "heater": {
                "type": "integer",
                "description": "0=front-L, 1=front-R, 2=rear-L, 4=rear-C, 5=rear-R",
                "enum": [0, 1, 2, 4, 5],
            },
            "level": {"type": "integer", "minimum": 0, "maximum": 3},
        },
        extra_required=["heater", "level"],
    ),
    _cmd(
        "tesla.add_precondition_schedule",
        "Create a preconditioning schedule",
    ),
    _cmd(
        "tesla.remove_precondition_schedule",
        "Remove a preconditioning schedule",
        extra_props={"id": {"type": "string"}},
        extra_required=["id"],
    ),
    _cmd(
        "tesla.window_control",
        "Vent or close all windows",
        extra_props={
            "command": {"type": "string", "enum": ["vent", "close"]},
            "lat": {"type": "number"},
            "lon": {"type": "number"},
        },
        extra_required=["command"],
        destructive=True,
    ),
    _cmd(
        "tesla.sunroof_control",
        "Vent, close, or stop the panoramic sunroof (older Model S)",
        extra_props={
            "state": {
                "type": "string",
                "enum": ["vent", "close", "stop"],
                "description": "Vent opens it a little, close shuts it, stop halts it mid-travel",
            }
        },
        extra_required=["state"],
        destructive=True,
    ),
    _cmd(
        "tesla.set_valet_mode",
        "Toggle valet mode (restricts speed, locks personal data)",
        extra_props={
            "on": {"type": "boolean"},
            "password": {
                "type": "string",
                "description": "Optional 4-digit PIN to lock/unlock valet mode",
                "pattern": "^[0-9]{4}$",
            },
        },
        extra_required=["on"],
        destructive=True,
    ),
    _cmd(
        "tesla.reset_valet_pin",
        "Reset the valet-mode PIN",
        destructive=True,
    ),
    _cmd(
        "tesla.set_sentry_mode",
        "Toggle Sentry mode",
        extra_props={"on": {"type": "boolean"}},
        extra_required=["on"],
    ),
    _cmd(
        "tesla.adjust_volume",
        "Set the media volume",
        extra_props={"volume": {"type": "number", "minimum": 0, "maximum": 11}},
        extra_required=["volume"],
    ),
    _cmd("tesla.media_next_track", "Skip to the next media track"),
    _cmd("tesla.media_prev_track", "Skip to the previous media track"),
    _cmd("tesla.media_toggle_playback", "Toggle media playback"),
    _cmd(
        "tesla.set_navigation_destination",
        "Send a free-text navigation destination",
        extra_props={"destination": {"type": "string"}},
        extra_required=["destination"],
    ),
    _cmd(
        "tesla.set_navigation_gps",
        "Send a GPS navigation destination",
        extra_props={
            "gps_destination": {"type": "string", "description": "lat,lon"},
            "order": {"type": "integer"},
        },
        extra_required=["gps_destination"],
    ),
    _cmd(
        "tesla.set_navigation_route",
        "Send a multi-stop navigation route",
        extra_props={
            "waypoints": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "destination": {"type": "string"},
                        "order": {"type": "integer"},
                    },
                },
            }
        },
        extra_required=["waypoints"],
    ),
    _cmd(
        "tesla.set_navigation_waypoints",
        "Send a multi-stop route as Google Place IDs (needs Vehicle Command protocol)",
        extra_props={
            "waypoints": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Google Place IDs in stop order",
            }
        },
        extra_required=["waypoints"],
    ),
    _cmd(
        "tesla.send_signed_command",
        "Send a pre-signed Vehicle Command protobuf to the car",
        extra_props={
            "routable_message": {
                "type": "string",
                "description": "Base64 RoutableMessage, signed by the caller",
            }
        },
        extra_required=["routable_message"],
        destructive=True,
    ),
    # ---- Energy reads ----------------------------------------------------
    {
        "capability_id": "tesla.energy_live_status",
        "provider": "tesla",
        "description": "Get live Powerwall / Solar status for an energy site",
        "parameter_schema": {
            "type": "object",
            "properties": {"site_id": _SITE_ID_PROP},
            "required": ["site_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "tesla.energy_history",
        "provider": "tesla",
        "description": "Get historical energy data for an energy site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _SITE_ID_PROP,
                "kind": {
                    "type": "string",
                    "enum": ["energy", "power", "self_consumption"],
                    "default": "energy",
                },
                "period": {
                    "type": "string",
                    "enum": ["day", "week", "month", "year", "lifetime"],
                },
                "start_date": {"type": "string", "format": "date"},
                "end_date": {"type": "string", "format": "date"},
                "time_zone": {
                    "type": "string",
                    "description": "IANA timezone (e.g. America/Los_Angeles)",
                },
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    # ---- Energy writes ---------------------------------------------------
    {
        "capability_id": "tesla.set_backup_reserve",
        "provider": "tesla",
        "description": "Set the backup-reserve percent on a Powerwall site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _SITE_ID_PROP,
                "backup_reserve_percent": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100,
                },
            },
            "required": ["site_id", "backup_reserve_percent"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "tesla.set_operation_mode",
        "provider": "tesla",
        "description": "Set the operation mode (self_consumption, autonomous, backup)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _SITE_ID_PROP,
                "default_real_mode": {
                    "type": "string",
                    "enum": ["self_consumption", "autonomous", "backup"],
                },
            },
            "required": ["site_id", "default_real_mode"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "tesla.set_storm_mode",
        "provider": "tesla",
        "description": "Toggle storm watch on a Powerwall site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _SITE_ID_PROP,
                "enabled": {"type": "boolean"},
            },
            "required": ["site_id", "enabled"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "tesla.set_grid_import_export",
        "provider": "tesla",
        "description": "Allow/disallow grid charging and export rules on a solar/Powerwall site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _SITE_ID_PROP,
                "disallow_charge_from_grid_with_solar_installed": {
                    "type": "boolean",
                    "description": "Block charging the battery from the grid when solar is installed",
                },
                "customer_preferred_export_rule": {
                    "type": "string",
                    "description": "Export rule for surplus generation",
                    "enum": ["pv_only", "battery_ok", "never"],
                },
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "tesla.set_off_grid_vehicle_charging_reserve",
        "provider": "tesla",
        "description": "Set off-grid EV charging reserve percent on a Powerwall site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _SITE_ID_PROP,
                "off_grid_vehicle_charging_reserve_percent": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100,
                },
            },
            "required": ["site_id", "off_grid_vehicle_charging_reserve_percent"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "tesla.set_time_of_use_settings",
        "provider": "tesla",
        "description": "Update Time-of-Use tariff on an energy site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _SITE_ID_PROP,
                "tariff_content_v2": {
                    "type": "object",
                    "description": "Tesla tou_settings.tariff_content_v2 object",
                },
            },
            "required": ["site_id", "tariff_content_v2"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "tesla.energy_backup_history",
        "provider": "tesla",
        "description": "Backup (off-grid) event history for an energy site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _SITE_ID_PROP,
                "period": {
                    "type": "string",
                    "enum": ["day", "week", "month", "year", "lifetime"],
                },
                "start_date": {"type": "string", "format": "date"},
                "end_date": {"type": "string", "format": "date"},
                "time_zone": {"type": "string"},
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "tesla.energy_charge_history",
        "provider": "tesla",
        "description": "Wall-connector charging history for an energy site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _SITE_ID_PROP,
                "start_date": {"type": "string", "format": "date"},
                "end_date": {"type": "string", "format": "date"},
                "time_zone": {"type": "string"},
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "tesla.energy_site_info",
        "provider": "tesla",
        "description": "Site assets, settings, and features for an energy site",
        "parameter_schema": {
            "type": "object",
            "properties": {"site_id": _SITE_ID_PROP},
            "required": ["site_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    # ---- Reads: user_data extras -----------------------------------------
    {
        "capability_id": "tesla.get_user_feature_config",
        "provider": "tesla",
        "description": "Per-user feature flags from the Tesla account",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "tesla.get_user_orders",
        "provider": "tesla",
        "description": "Active orders on the Tesla account",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "tesla.get_user_region",
        "provider": "tesla",
        "description": "Region and regional Fleet API base URL for the connected user",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    # ---- Reads: vehicle metadata -----------------------------------------
    _read(
        "tesla.get_mobile_enabled", "Whether mobile access is enabled on the vehicle"
    ),
    _read("tesla.get_recent_alerts", "Recent vehicle alerts"),
    _read(
        "tesla.get_release_notes",
        "Firmware release notes for the vehicle",
        parameter_schema={
            "type": "object",
            "properties": {
                **_VEHICLE_TAG_PARAM,
                "staged": {
                    "type": "boolean",
                    "description": "Include staged (pending) release notes",
                },
                "language": {
                    "type": "string",
                    "description": "Two-letter language code (e.g. en, de, fr)",
                },
            },
            "required": _VEHICLE_TAG_REQUIRED,
        },
    ),
    _read("tesla.list_drivers", "List allowed drivers and key holders (owner only)"),
    _read(
        "tesla.list_invitations",
        "List active share invites (paginated, max 25 per page)",
        parameter_schema={
            "type": "object",
            "properties": {
                **_VEHICLE_TAG_PARAM,
                "page": {"type": "integer", "minimum": 1},
                "per_page": {"type": "integer", "minimum": 1, "maximum": 25},
            },
            "required": _VEHICLE_TAG_REQUIRED,
        },
    ),
    _read("tesla.get_eligible_subscriptions", "Eligible vehicle subscriptions"),
    _read("tesla.get_vehicle_options", "Factory option details for the vehicle"),
    {
        "capability_id": "tesla.get_warranty_details",
        "provider": "tesla",
        "description": "Warranty info for the connected user's vehicles",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    # ---- Reads: charging history ----------------------------------------
    {
        "capability_id": "tesla.list_charging_history",
        "provider": "tesla",
        "description": "Paginated charging session history (Superchargers + home wall connectors)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vin": {
                    "type": "string",
                    "description": "Filter to a single VIN (optional)",
                },
                "startTime": {"type": "string", "description": "ISO 8601 start"},
                "endTime": {"type": "string", "description": "ISO 8601 end"},
                "sortBy": {"type": "string"},
                "sortOrder": {"type": "string", "enum": ["asc", "desc"]},
                "pageNo": {"type": "integer", "minimum": 1},
                "pageSize": {"type": "integer", "minimum": 1, "maximum": 100},
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "tesla.get_charging_invoice",
        "provider": "tesla",
        "description": "Download a charging-session invoice PDF as base64 (up to 3 MB)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invoice_id": {
                    "type": "string",
                    "description": "Invoice contentId from a list_charging_history session",
                },
            },
            "required": ["invoice_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    # ---- Writes: charging extras -----------------------------------------
    _cmd("tesla.charge_max_range", "Switch to max-range charging mode"),
    _cmd("tesla.charge_standard", "Switch to standard charging mode"),
    _cmd("tesla.charge_port_door_open", "Open the charge port door"),
    _cmd(
        "tesla.charge_port_door_close",
        "Close the charge port door",
        destructive=True,
        confirm_action="close the charge port door",
    ),
    # ---- Writes: vehicle command extras ----------------------------------
    _cmd(
        "tesla.remote_start_drive",
        "Remote-start the vehicle for keyless driving",
        destructive=True,
        confirm_action="remote-start the vehicle",
    ),
    _cmd(
        "tesla.trigger_homelink",
        "Trigger nearest HomeLink device (gate/garage)",
        extra_props={
            "lat": {"type": "number"},
            "lon": {"type": "number"},
            "token": {
                "type": "string",
                "description": "Optional HomeLink token from vehicle pairing",
            },
        },
        extra_required=["lat", "lon"],
    ),
    _cmd(
        "tesla.set_vehicle_name",
        "Rename the vehicle",
        extra_props={"vehicle_name": {"type": "string", "minLength": 1}},
        extra_required=["vehicle_name"],
    ),
    # ---- Writes: climate extras ------------------------------------------
    _cmd(
        "tesla.seat_cooler_request",
        "Set a ventilated seat cooling level",
        extra_props={
            "seat_position": {
                "type": "integer",
                "description": "0=front-L, 1=front-R",
                "enum": [0, 1],
            },
            "seat_cooler_level": {"type": "integer", "minimum": 0, "maximum": 3},
        },
        extra_required=["seat_position", "seat_cooler_level"],
    ),
    _cmd(
        "tesla.steering_wheel_heater_request",
        "Turn the heated steering wheel on or off",
        extra_props={"on": {"type": "boolean"}},
        extra_required=["on"],
    ),
    _cmd(
        "tesla.steering_wheel_heat_level_request",
        "Set steering-wheel heat level (0=off, 1-3 increasing)",
        extra_props={"level": {"type": "integer", "minimum": 0, "maximum": 3}},
        extra_required=["level"],
    ),
    _cmd(
        "tesla.auto_seat_climate_request",
        "Toggle auto seat heat/cool (requires preconditioning or climate keeper)",
        extra_props={
            "auto_seat_position": {
                "type": "integer",
                "enum": [1, 2],
                "description": "1=driver, 2=passenger",
            },
            "auto_climate_on": {"type": "boolean"},
        },
        extra_required=["auto_seat_position", "auto_climate_on"],
    ),
    _cmd(
        "tesla.auto_steering_wheel_heat_climate_request",
        "Toggle auto steering-wheel heat",
        extra_props={"on": {"type": "boolean"}},
        extra_required=["on"],
    ),
    _cmd(
        "tesla.set_climate_keeper_mode",
        "Set Climate Keeper mode (Off, Keep, Dog, Camp)",
        extra_props={
            "climate_keeper_mode": {
                "type": "integer",
                "enum": [0, 1, 2, 3],
                "description": "0=off, 1=keep, 2=dog, 3=camp",
            }
        },
        extra_required=["climate_keeper_mode"],
    ),
    _cmd(
        "tesla.set_bioweapon_mode",
        "Toggle Bioweapon Defense Mode",
        extra_props={
            "on": {"type": "boolean"},
            "manual_override": {"type": "boolean"},
        },
        extra_required=["on"],
    ),
    _cmd(
        "tesla.set_cabin_overheat_protection",
        "Toggle Cabin Overheat Protection",
        extra_props={
            "on": {"type": "boolean"},
            "fan_only": {"type": "boolean"},
        },
        extra_required=["on"],
    ),
    _cmd(
        "tesla.set_cop_temp",
        "Cabin Overheat Protection target temp (0=Low, 1=Medium, 2=High)",
        extra_props={
            "cop_temp": {"type": "integer", "enum": [0, 1, 2]},
        },
        extra_required=["cop_temp"],
    ),
    _cmd(
        "tesla.set_preconditioning_max",
        "Override preconditioning to maximum",
        extra_props={
            "on": {"type": "boolean"},
            "manual_override": {"type": "boolean"},
        },
        extra_required=["on"],
    ),
    # ---- Writes: PIN to Drive --------------------------------------------
    _cmd(
        "tesla.set_pin_to_drive",
        "Enable/disable PIN to Drive (fleet manager / owner only)",
        extra_props={
            "on": {"type": "boolean"},
            "pin": {"type": "string", "pattern": "^[0-9]{4}$"},
        },
        extra_required=["on", "pin"],
        destructive=True,
        confirm_action="change PIN to Drive",
    ),
    _cmd(
        "tesla.reset_pin_to_drive_pin",
        "Remove the PIN to Drive (fleet manager / owner only)",
        destructive=True,
        confirm_action="remove PIN to Drive",
    ),
    _cmd(
        "tesla.clear_pin_to_drive_admin",
        "Admin clear of PIN to Drive (FW 2023.44+, fleet manager / owner only)",
        destructive=True,
        confirm_action="admin-clear PIN to Drive",
    ),
    # ---- Writes: guest mode / data ---------------------------------------
    _cmd(
        "tesla.set_guest_mode",
        "Enable or disable Guest Mode",
        extra_props={"enable": {"type": "boolean"}},
        extra_required=["enable"],
    ),
    _cmd(
        "tesla.erase_user_data",
        "Erase user data from the in-vehicle UI (requires Guest Mode + parked)",
        extra_props={
            "reason": {
                "type": "string",
                "description": "Audit reason for the erase",
            }
        },
        destructive=True,
        confirm_action="erase user data on the vehicle",
    ),
    _cmd(
        "tesla.upcoming_calendar_entries",
        "Push upcoming calendar entries to the vehicle",
        extra_props={
            "calendar_data": {
                "description": "Calendar payload Tesla expects (string or object)",
            }
        },
        extra_required=["calendar_data"],
    ),
    # ---- Writes: media extras --------------------------------------------
    _cmd("tesla.media_volume_down", "Lower the media volume one step"),
    _cmd("tesla.media_next_fav", "Skip to the next favorite track"),
    _cmd("tesla.media_prev_fav", "Skip to the previous favorite track"),
    _cmd(
        "tesla.remote_boombox",
        "Play a sound through the external speaker (0=random, 2000=locate ping)",
        extra_props={"sound": {"type": "integer", "minimum": 0}},
    ),
    # ---- Writes: navigation extras ---------------------------------------
    _cmd(
        "tesla.set_navigation_supercharger",
        "Navigate to a Supercharger by site id",
        extra_props={
            "id": {
                "type": "string",
                "description": "Supercharger id from get_nearby_superchargers",
                "x-enum-from": "tesla.get_nearby_superchargers",
                "x-enum-value-path": "$.sites[*].id",
                "x-enum-label-path": "$.sites[*].name",
            },
            "order": {"type": "integer", "minimum": 0},
        },
        extra_required=["id"],
    ),
    # ---- Writes: software updates ----------------------------------------
    _cmd(
        "tesla.schedule_software_update",
        "Schedule an OTA install offset seconds from now",
        extra_props={
            "offset_sec": {
                "type": "integer",
                "minimum": 0,
                "description": "Delay before install starts, in seconds",
            }
        },
        extra_required=["offset_sec"],
    ),
    _cmd("tesla.cancel_software_update", "Cancel a pending OTA install countdown"),
    # ---- Writes: speed limit ---------------------------------------------
    _cmd(
        "tesla.speed_limit_set_limit",
        "Set the Speed Limit Mode limit in mph",
        extra_props={
            "limit_mph": {"type": "number", "minimum": 50, "maximum": 90},
        },
        extra_required=["limit_mph"],
    ),
    _cmd(
        "tesla.speed_limit_activate",
        "Activate Speed Limit Mode with a 4-digit PIN",
        extra_props={"pin": {"type": "string", "pattern": "^[0-9]{4}$"}},
        extra_required=["pin"],
    ),
    _cmd(
        "tesla.speed_limit_deactivate",
        "Deactivate Speed Limit Mode",
        extra_props={"pin": {"type": "string", "pattern": "^[0-9]{4}$"}},
        extra_required=["pin"],
    ),
    _cmd(
        "tesla.speed_limit_clear_pin",
        "Clear the Speed Limit PIN (requires current PIN)",
        extra_props={"pin": {"type": "string", "pattern": "^[0-9]{4}$"}},
        extra_required=["pin"],
        destructive=True,
        confirm_action="clear the Speed Limit PIN",
    ),
    _cmd(
        "tesla.speed_limit_clear_pin_admin",
        "Admin clear of Speed Limit PIN (FW 2023.38+, fleet manager / owner only)",
        destructive=True,
        confirm_action="admin-clear the Speed Limit PIN",
    ),
    # ---- Writes: drivers / invitations -----------------------------------
    _cmd(
        "tesla.remove_driver",
        "Remove a driver's access to the vehicle",
        extra_props={
            "share_user_id": {
                "type": "integer",
                "description": "Driver share_user_id from list_drivers",
                "x-enum-from": "tesla.list_drivers",
                "x-enum-value-path": "$.drivers[*].share_user_id",
                "x-enum-label-path": "$.drivers[*].driver_name",
            }
        },
        extra_required=["share_user_id"],
        destructive=True,
        confirm_action="remove a driver",
    ),
    _cmd(
        "tesla.create_invitation",
        "Generate a single-use 24h share invite for a driver",
    ),
    _cmd(
        "tesla.revoke_invitation",
        "Revoke an active share invite",
        extra_props={
            "invitation_id": {
                "type": "string",
                "x-enum-from": "tesla.list_invitations",
                "x-enum-value-path": "$.invitations[*].id",
                "x-enum-label-path": "$.invitations[*].owner_email",
            }
        },
        extra_required=["invitation_id"],
        destructive=True,
        confirm_action="revoke an invitation",
    ),
    {
        "capability_id": "tesla.redeem_invitation",
        "provider": "tesla",
        "description": "Redeem a share invitation code received from another Tesla owner",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "code": {
                    "type": "string",
                    "description": "Invitation code from the share email/link",
                }
            },
            "required": ["code"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    # ---- Reads: cached data, fleet status, telemetry config --------------
    _read(
        "tesla.get_vehicle_data_cached",
        "Last vehicle data Tesla has on file, without waking the car (no drive or location data)",
    ),
    {
        "capability_id": "tesla.get_fleet_status",
        "provider": "tesla",
        "description": "Virtual-key pairing, firmware, and telemetry support for one or more vehicles",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vins": {
                    "type": "array",
                    "minItems": 1,
                    "description": "VINs to check, from list_vehicles",
                    "items": {
                        "type": "string",
                        "x-enum-from": "tesla.list_vehicles",
                        "x-enum-value-path": "$.vehicles[*].vin",
                        "x-enum-label-path": "$.vehicles[*].display_name",
                    },
                }
            },
            "required": ["vins"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    _read(
        "tesla.get_fleet_telemetry_config",
        "Fleet Telemetry streaming config on the vehicle and whether it has synced",
    ),
    _read(
        "tesla.get_fleet_telemetry_errors",
        "Recent Fleet Telemetry errors the vehicle reported",
    ),
    # ---- Writes: Fleet Telemetry config (vehicle_device_data scope) -------
    _cmd(
        "tesla.delete_fleet_telemetry_config",
        "Remove the Fleet Telemetry streaming config from the vehicle",
        destructive=True,
        confirm_action="remove the Fleet Telemetry config from the vehicle",
    ),
    # ---- Writes: legacy scheduled charging / departure -------------------
    _cmd(
        "tesla.set_scheduled_charging",
        "Set or clear the legacy scheduled charging time (prefer add_charge_schedule on FW 2024.26+)",
        extra_props={
            "enable": {
                "type": "boolean",
                "description": "True to set the scheduled charging time, false to clear it",
            },
            "time": {
                "type": "integer",
                "minimum": 0,
                "maximum": 1439,
                "description": "Start time in minutes after midnight, vehicle local time",
            },
        },
        extra_required=["enable"],
    ),
    _cmd(
        "tesla.set_scheduled_departure",
        "Set or clear the legacy scheduled departure (prefer add_precondition_schedule on FW 2024.26+)",
        extra_props={
            "enable": {
                "type": "boolean",
                "description": "True to set the departure schedule, false to clear it",
            },
            "departure_time": {
                "type": "integer",
                "minimum": 0,
                "maximum": 1439,
                "description": "Departure time in minutes after midnight, vehicle local time",
            },
            "end_off_peak_time": {
                "type": "integer",
                "minimum": 0,
                "maximum": 1439,
                "description": "End of off-peak rates in minutes after midnight, vehicle local time",
            },
            "preconditioning_enabled": {
                "type": "boolean",
                "description": "Precondition the cabin before departure",
            },
            "preconditioning_weekdays_only": {
                "type": "boolean",
                "description": "Only precondition on weekdays",
            },
            "off_peak_charging_enabled": {
                "type": "boolean",
                "description": "Delay charging to off-peak hours",
            },
            "off_peak_charging_weekdays_only": {
                "type": "boolean",
                "description": "Only use off-peak charging on weekdays",
            },
        },
        extra_required=["enable"],
    ),
    # ---- Writes: Cybertruck tonneau / power modes ------------------------
    _cmd(
        "tesla.open_tonneau",
        "Open the Cybertruck tonneau cover",
        destructive=True,
    ),
    _cmd(
        "tesla.close_tonneau",
        "Close the Cybertruck tonneau cover",
        destructive=True,
    ),
    _cmd(
        "tesla.stop_tonneau",
        "Stop the Cybertruck tonneau cover mid-travel",
    ),
    _cmd(
        "tesla.set_low_power_mode",
        "Turn low power mode on or off",
        extra_props={
            "enable": {
                "type": "boolean",
                "description": "True to turn low power mode on, false to turn it off",
            }
        },
        extra_required=["enable"],
    ),
    _cmd(
        "tesla.keep_accessory_power_mode",
        "Keep accessory power on after leaving the vehicle",
        extra_props={
            "enable": {
                "type": "boolean",
                "description": "True to keep accessory power on, false to let it turn off",
            }
        },
        extra_required=["enable"],
    ),
    _cmd(
        "tesla.media_volume_up",
        "Raise the media volume one step",
    ),
    # ---- Writes: parental controls ---------------------------------------
    _cmd(
        "tesla.parental_controls_activate",
        "Activate Parental Controls with a 4-digit PIN",
        extra_props={
            "pin": {
                "type": "string",
                "pattern": "^[0-9]{4}$",
                "description": "4-digit PIN; reuse the existing PIN if one was set before",
            }
        },
        extra_required=["pin"],
    ),
    _cmd(
        "tesla.parental_controls_deactivate",
        "Deactivate Parental Controls",
        extra_props={
            "pin": {
                "type": "string",
                "pattern": "^[0-9]{4}$",
                "description": "Current 4-digit Parental Controls PIN",
            }
        },
        extra_required=["pin"],
    ),
    _cmd(
        "tesla.parental_controls_enable_setting",
        "Turn one Parental Controls setting on or off (only while Parental Controls is inactive)",
        extra_props={
            "setting": {
                "type": "string",
                "enum": list(PARENTAL_CONTROLS_SETTINGS),
                "description": "Which restriction to turn on or off (e.g. Curfew)",
            },
            "enable": {
                "type": "boolean",
                "description": "True to turn the setting on, false to turn it off",
            },
        },
        extra_required=["setting", "enable"],
    ),
    _cmd(
        "tesla.parental_controls_set_speed_limit",
        "Set the Parental Controls speed limit in mph (only while Parental Controls is inactive)",
        extra_props={
            "limit_mph": {
                "type": "number",
                "minimum": 0,
                "description": "Top speed allowed while Parental Controls is on, in mph (e.g. 65)",
            }
        },
        extra_required=["limit_mph"],
    ),
    _cmd(
        "tesla.parental_controls_clear_pin_admin",
        "Admin clear of the Parental Controls PIN (fleet manager / owner only)",
        destructive=True,
        confirm_action="admin-clear the Parental Controls PIN",
    ),
]
