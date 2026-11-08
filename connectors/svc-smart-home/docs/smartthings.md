# SmartThings Connector Spec

**Provider ID:** `smartthings`
**Category:** `CategoryOther`
**Auth flow:** `FlowAPIKey`
**Mission-fit (V/E/M):** 5 / 5 / 5 = 15 (smart home, ranked.md L82)
**Status:** Spec draft — 2026-05-29

## Summary

Control a Samsung SmartThings account: list devices, send device commands (lights, locks, thermostats, switches…), read device status and current state, manage scenes, list rooms and locations. Auth is a Personal Access Token (PAT) created at account.smartthings.com/tokens with scopes for what the agent should be allowed to do. All capabilities target `https://api.smartthings.com/v1/`.

## Provider config

```go
"smartthings": {
    ID:          "smartthings",
    DisplayName: "Samsung SmartThings",
    Description: "Read and control SmartThings devices, scenes, locations, and rooms",
    Category:    CategoryOther,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {
            Name:     "personal_access_token",
            Label:    "Personal Access Token",
            HelpText: "Create at account.smartthings.com/tokens. Grant only the scopes the agent should use — at minimum r:devices:* (read devices) and x:devices:* (execute commands). Full set: r:locations:*, w:locations:*, x:locations:*, r:devices:*, w:devices:*, x:devices:*, r:scenes:*, x:scenes:*, r:rules:*, w:rules:*, x:rules:*, r:installedapps:*, l:installedapps, w:installedapps:*, r:deviceprofiles, w:deviceprofiles, r:drivers:*, w:drivers:*, r:channels:*, w:channels:*, r:hubs:*, w:hubs:*, r:customcapability, w:customcapability, r:customcapabilities:*, w:customcapabilities:*, r:smartapps, w:smartapps.",
            DocURL:   "https://account.smartthings.com/tokens",
            Secret:   true,
        },
    },
},
```

## Auth setup (operator notes)

1. Sign in at account.smartthings.com/tokens → **Generate new token**.
2. Pick scopes; minimum useful set: `r:devices:*`, `x:devices:*`, `r:locations:*`, `r:scenes:*`, `x:scenes:*`. For full control add `w:devices:*` and `w:locations:*`.
3. PATs do not expire automatically (lifetime = until manually revoked or account-recovery events).
4. Adapter sends `Authorization: Bearer <token>` on every call.
5. OAuth flow also exists (SmartThings SmartApp registration) for multi-user deployments; deferred to v2.

## Capabilities

Identifier conventions: `device_id` and `location_id` are UUIDs; `scene_id` likewise; `room_id` UUID, scoped to a location. `component_id` defaults to `main` (devices have multiple components — a multi-button remote has `main`, `button1`, `button2`, etc.).

### `smartthings.list_locations`
- **Description:** List locations (homes) on the account.
- **HTTP:** `GET https://api.smartthings.com/v1/locations`
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "items": [{"locationId": "...", "name": "Home", "countryCode": "US", "timeZoneId": "America/New_York", "temperatureScale": "F", "regionRadius": N}] }`.

### `smartthings.get_location`
- **Description:** Detail of one location.
- **HTTP:** `GET https://api.smartthings.com/v1/locations/{location_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["location_id"],
    "properties": {
      "location_id": {
        "type": "string",
        "x-enum-from": "smartthings.list_locations",
        "x-enum-value-path": "$.items[*].locationId",
        "x-enum-label-path": "$.items[*].name"
      }
    }
  }
  ```
- **Returns:** Full location object including latitude/longitude (often coarse).

### `smartthings.list_rooms`
- **Description:** Rooms within a location.
- **HTTP:** `GET https://api.smartthings.com/v1/locations/{location_id}/rooms`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["location_id"],
    "properties": {
      "location_id": {
        "type": "string",
        "x-enum-from": "smartthings.list_locations",
        "x-enum-value-path": "$.items[*].locationId",
        "x-enum-label-path": "$.items[*].name"
      }
    }
  }
  ```
- **Returns:** `{ "items": [{"roomId": "...", "locationId": "...", "name": "Kitchen"}] }`.

### `smartthings.list_devices`
- **Description:** List devices, optionally filtered by location, capability, or device type.
- **HTTP:** `GET https://api.smartthings.com/v1/devices?locationId={location_id}&capability={capability}&deviceId={device_id}&type={device_type}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "location_id": {
        "type": "string",
        "x-enum-from": "smartthings.list_locations",
        "x-enum-value-path": "$.items[*].locationId",
        "x-enum-label-path": "$.items[*].name"
      },
      "capability": {"type": "string", "description": "SmartThings capability ID (e.g. switch, switchLevel, lock, thermostat)."},
      "device_type": {"type": "string", "enum": ["OCF", "VIPER", "HUB", "ENDPOINT_APP", "VIDEO", "LAN", "ZIGBEE", "ZWAVE", "MATTER"]}
    }
  }
  ```
- **Returns:** `{ "items": [{"deviceId": "...", "name": "Living Room Lamp", "label": "Living Room Lamp", "manufacturerName": "...", "presentationId": "...", "deviceTypeName": "...", "components": [{"id": "main", "capabilities": [{"id": "switch", "version": 1}, ...]}], "locationId": "...", "roomId": "...", "type": "OCF"}] }`.

### `smartthings.get_device`
- **Description:** Full detail of one device including components and capabilities.
- **HTTP:** `GET https://api.smartthings.com/v1/devices/{device_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["device_id"],
    "properties": {
      "device_id": {
        "type": "string",
        "x-enum-from": "smartthings.list_devices",
        "x-enum-value-path": "$.items[*].deviceId",
        "x-enum-label-path": "$.items[*].label"
      }
    }
  }
  ```
- **Returns:** Device object.

### `smartthings.get_device_status`
- **Description:** Current state of all components/capabilities/attributes on a device.
- **HTTP:** `GET https://api.smartthings.com/v1/devices/{device_id}/status`
- **Parameter schema:** Same as `get_device`.
- **Returns:** `{ "components": {"main": {"switch": {"switch": {"value": "on", "timestamp": "..."}}, "switchLevel": {"level": {"value": 80, "unit": "%"}}}} }`.

### `smartthings.get_component_status`
- **Description:** State of a single component on a device.
- **HTTP:** `GET https://api.smartthings.com/v1/devices/{device_id}/components/{component_id}/status`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["device_id"],
    "properties": {
      "device_id": {
        "type": "string",
        "x-enum-from": "smartthings.list_devices",
        "x-enum-value-path": "$.items[*].deviceId",
        "x-enum-label-path": "$.items[*].label"
      },
      "component_id": {"type": "string", "default": "main"}
    }
  }
  ```
- **Returns:** `{ "<capability>": {"<attribute>": {"value": "...", "unit": "...", "timestamp": "..."}} }`.

### `smartthings.get_capability_status`
- **Description:** State of a single capability on a component.
- **HTTP:** `GET https://api.smartthings.com/v1/devices/{device_id}/components/{component_id}/capabilities/{capability_id}/status`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["device_id", "capability_id"],
    "properties": {
      "device_id": {
        "type": "string",
        "x-enum-from": "smartthings.list_devices",
        "x-enum-value-path": "$.items[*].deviceId",
        "x-enum-label-path": "$.items[*].label"
      },
      "component_id": {"type": "string", "default": "main"},
      "capability_id": {"type": "string", "description": "e.g. switch, lock, switchLevel, thermostatCoolingSetpoint."}
    }
  }
  ```
- **Returns:** `{ "<attribute>": {"value": "...", "unit": "...", "timestamp": "..."} }`.

### `smartthings.execute_device_command`
- **Description:** Send one or more commands to a device.
- **HTTP:** `POST https://api.smartthings.com/v1/devices/{device_id}/commands` body `{"commands": [{"component": "main", "capability": "switch", "command": "on", "arguments": []}]}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["device_id", "commands"],
    "properties": {
      "device_id": {
        "type": "string",
        "x-enum-from": "smartthings.list_devices",
        "x-enum-value-path": "$.items[*].deviceId",
        "x-enum-label-path": "$.items[*].label"
      },
      "commands": {
        "type": "array",
        "minItems": 1,
        "items": {
          "type": "object",
          "required": ["capability", "command"],
          "properties": {
            "component": {"type": "string", "default": "main"},
            "capability": {"type": "string", "description": "e.g. switch, switchLevel, colorControl, thermostatCoolingSetpoint."},
            "command": {"type": "string", "description": "e.g. on, off, setLevel, setColor."},
            "arguments": {"type": "array", "items": {}, "description": "Positional args; depends on the command (e.g. [80] for setLevel, [{\"hue\": 50, \"saturation\": 100}] for setColor)."}
          }
        }
      }
    }
  }
  ```
- **Returns:** `{ "results": [{"id": "...", "status": "ACCEPTED|COMPLETED|FAILED"}] }`.

### `smartthings.list_scenes`
- **Description:** List scenes the user has created.
- **HTTP:** `GET https://api.smartthings.com/v1/scenes?locationId={location_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "location_id": {
        "type": "string",
        "x-enum-from": "smartthings.list_locations",
        "x-enum-value-path": "$.items[*].locationId",
        "x-enum-label-path": "$.items[*].name"
      }
    }
  }
  ```
- **Returns:** `{ "items": [{"sceneId": "...", "sceneName": "Good Night", "sceneIcon": "...", "sceneColor": "...", "locationId": "...", "createdBy": "...", "lastUpdatedDate": "..."}] }`.

### `smartthings.execute_scene`
- **Description:** Run a scene.
- **HTTP:** `POST https://api.smartthings.com/v1/scenes/{scene_id}/execute`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["scene_id"],
    "properties": {
      "scene_id": {
        "type": "string",
        "x-enum-from": "smartthings.list_scenes",
        "x-enum-value-path": "$.items[*].sceneId",
        "x-enum-label-path": "$.items[*].sceneName"
      }
    }
  }
  ```
- **Returns:** `{ "status": "success" }`.

### `smartthings.get_device_health`
- **Description:** Online/offline state for a device.
- **HTTP:** `GET https://api.smartthings.com/v1/devices/{device_id}/health`
- **Parameter schema:** Same as `get_device`.
- **Returns:** `{ "deviceId": "...", "state": "ONLINE|OFFLINE", "lastUpdatedDate": "..."}`.

### `smartthings.list_capabilities`
- **Description:** Catalog of public SmartThings capabilities (provider-global; useful for the agent to discover commands).
- **HTTP:** `GET https://api.smartthings.com/v1/capabilities?page={page}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "page": {"type": "integer", "minimum": 0, "default": 0}
    }
  }
  ```
- **Returns:** `{ "items": [{"id": "switch", "version": 1, "status": "live"}], "_links": {...} }`.

### `smartthings.get_capability`
- **Description:** Schema of a capability — its attributes and command signatures.
- **HTTP:** `GET https://api.smartthings.com/v1/capabilities/{capability_id}/{version}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["capability_id"],
    "properties": {
      "capability_id": {"type": "string"},
      "version": {"type": "integer", "default": 1}
    }
  }
  ```
- **Returns:** Capability schema with `attributes` and `commands`.

### `smartthings.list_device_history`
- **Description:** Recent events (state changes) for a device. *Requires SmartThings History API access (paid/Plus tier on some regions).*
- **HTTP:** `GET https://api.smartthings.com/v1/history/devices/{device_id}/events?limit={limit}&oldestEventTime={oldest_event_time}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["device_id"],
    "properties": {
      "device_id": {
        "type": "string",
        "x-enum-from": "smartthings.list_devices",
        "x-enum-value-path": "$.items[*].deviceId",
        "x-enum-label-path": "$.items[*].label"
      },
      "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 20},
      "oldest_event_time": {"type": "string", "format": "date-time"}
    }
  }
  ```
- **Returns:** `{ "items": [{"deviceId": "...", "component": "main", "capability": "switch", "attribute": "switch", "value": "on", "time": "..."}] }`.

### `smartthings.list_rules`
- **Description:** SmartThings Rules (server-side automations).
- **HTTP:** `GET https://api.smartthings.com/v1/rules?locationId={location_id}`
- **Parameter schema:** Same `location_id` enum as `list_rooms`.
- **Returns:** `{ "items": [{"id": "...", "name": "...", "actions": [...], "locationId": "..."}] }`.

### `smartthings.execute_rule`
- **Description:** Trigger a Rule on demand.
- **HTTP:** `POST https://api.smartthings.com/v1/rules/execute/{rule_id}?locationId={location_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["rule_id", "location_id"],
    "properties": {
      "rule_id": {
        "type": "string",
        "x-enum-from": "smartthings.list_rules",
        "x-enum-from-args": {"location_id": "$param:location_id"},
        "x-enum-value-path": "$.items[*].id",
        "x-enum-label-path": "$.items[*].name",
        "x-enum-depends-on": ["location_id"]
      },
      "location_id": {
        "type": "string",
        "x-enum-from": "smartthings.list_locations",
        "x-enum-value-path": "$.items[*].locationId",
        "x-enum-label-path": "$.items[*].name"
      }
    }
  }
  ```
- **Returns:** `{ "executionId": "..." }`.

### Extended capabilities

These cover the rest of the SmartThings public API that a PAT can reach. Full
parameter schemas live in `connector-smartthings/capabilities.py`. Every id
param uses `x-enum-from` against the matching list capability. Path segments
are URL-encoded and `.`/`..` are rejected. Deletes with an empty 204 body
return `{"deleted": true}`. `required_scopes` stays empty (PAT scopes are set
at mint time); the column below is the PAT scope SmartThings checks.

| Capability | HTTP | PAT scope | Destructive | Description |
|---|---|---|---|---|
| `smartthings.create_location` | `POST /locations` | `w:locations:*` | yes | Create a new SmartThings location (home) |
| `smartthings.update_location` | `PUT /locations/{id}` | `w:locations:*` | yes | Rename a location or change its geolocation, time zone or units |
| `smartthings.delete_location` | `DELETE /locations/{id}` | `w:locations:*` | yes | Delete a location and everything in it (devices, rooms, scenes, rules) |
| `smartthings.get_room` | `GET /locations/{id}/rooms/{room}` | `r:locations:*` | no | Get one room in a SmartThings location |
| `smartthings.create_room` | `POST /locations/{id}/rooms` | `w:locations:*` | yes | Create a room in a SmartThings location |
| `smartthings.update_room` | `PUT /locations/{id}/rooms/{room}` | `w:locations:*` | yes | Rename a room in a SmartThings location |
| `smartthings.delete_room` | `DELETE /locations/{id}/rooms/{room}` | `w:locations:*` | yes | Delete a room; its devices stay in the location without a room |
| `smartthings.list_modes` | `GET /locations/{id}/modes` | `r:locations:*` | no | List location modes such as Home, Away and Night |
| `smartthings.get_mode` | `GET /locations/{id}/modes/{mode}` | `r:locations:*` | no | Get one location mode |
| `smartthings.get_current_mode` | `GET /locations/{id}/modes/current` | `r:locations:*` | no | Get the mode a location is currently in |
| `smartthings.set_current_mode` | `PUT /locations/{id}/modes/current` | `x:locations:*` | yes | Switch a location to another mode; automations tied to modes will run |
| `smartthings.create_mode` | `POST /locations/{id}/modes` | `w:locations:*` | yes | Create a new location mode |
| `smartthings.update_mode` | `PUT /locations/{id}/modes/{mode}` | `w:locations:*` | yes | Rename a location mode |
| `smartthings.delete_mode` | `DELETE /locations/{id}/modes/{mode}` | `w:locations:*` | yes | Delete a location mode |
| `smartthings.update_device` | `PUT /devices/{id}` | `w:devices:*` | yes | Rename a device or move it to another room |
| `smartthings.delete_device` | `DELETE /devices/{id}` | `w:devices:*` | yes | Remove a device from the SmartThings account |
| `smartthings.get_device_preferences` | `GET /devices/{id}/preferences` | `r:devices:*` | no | Current preference values set on a device |
| `smartthings.get_device_presentation` | `GET /presentation?deviceId={id}` | `r:devices:*` | no | How the SmartThings app renders a device: dashboard, detail and automation views |
| `smartthings.list_virtual_devices` | `GET /virtualdevices` | `r:devices:*` | no | List virtual (software only) devices, optionally in one location |
| `smartthings.create_virtual_device` | `POST /virtualdevices/prototypes` | `w:devices:*` | yes | Create a virtual device from a standard prototype such as VIRTUAL_SWITCH |
| `smartthings.create_virtual_device_from_profile` | `POST /virtualdevices` | `w:devices:*` | yes | Create a virtual device from an existing device profile |
| `smartthings.create_virtual_device_events` | `POST /virtualdevices/{id}/events` | `x:devices:*` | yes | Push attribute state changes to a virtual device, e.g. switch on |
| `smartthings.list_namespaced_capabilities` | `GET /capabilities/namespaces/{ns}` | `r:customcapability` | no | List custom capabilities in one of your capability namespaces |
| `smartthings.list_capability_versions` | `GET /capabilities/{id}` | `none` | no | List the published versions of one capability |
| `smartthings.get_capability_presentation` | `GET /capabilities/{id}/{version}/presentation` | `r:customcapability` | no | App presentation for one capability version: dashboard, detail and automation UI |
| `smartthings.list_capability_localizations` | `GET /capabilities/{id}/{version}/i18n` | `none` | no | List locales a capability version has translations for |
| `smartthings.get_capability_localization` | `GET /capabilities/{id}/{version}/i18n/{locale}` | `none` | no | Translated labels for a capability version in one locale |
| `smartthings.get_rule` | `GET /rules/{id}` | `r:rules:*` | no | Get the full definition of one SmartThings Rule |
| `smartthings.create_rule` | `POST /rules` | `w:rules:*` | yes | Create a SmartThings Rule (server side automation) in a location |
| `smartthings.update_rule` | `PUT /rules/{id}` | `w:rules:*` | yes | Replace the name and actions of an existing SmartThings Rule |
| `smartthings.delete_rule` | `DELETE /rules/{id}` | `w:rules:*` | yes | Delete a SmartThings Rule |
| `smartthings.list_installed_apps` | `GET /installedapps` | `l:installedapps` | no | List SmartApps installed on the account, with optional filters |
| `smartthings.get_installed_app` | `GET /installedapps/{id}` | `r:installedapps:*` | no | Get one installed SmartApp |
| `smartthings.delete_installed_app` | `DELETE /installedapps/{id}` | `w:installedapps:*` | yes | Uninstall a SmartApp from its location |
| `smartthings.list_installed_app_configs` | `GET /installedapps/{id}/configs` | `r:installedapps:*` | no | List configuration versions of an installed SmartApp |
| `smartthings.get_installed_app_config` | `GET /installedapps/{id}/configs/{cfg}` | `r:installedapps:*` | no | Get the settings chosen for one configuration of an installed SmartApp |
| `smartthings.list_device_profiles` | `GET /deviceprofiles` | `r:deviceprofiles` | no | List device profiles owned by the account |
| `smartthings.get_device_profile` | `GET /deviceprofiles/{id}` | `r:deviceprofiles` | no | Get one device profile with its components and capabilities |
| `smartthings.create_device_profile` | `POST /deviceprofiles` | `w:deviceprofiles` | yes | Create a device profile describing a device's components and capabilities |
| `smartthings.update_device_profile` | `PUT /deviceprofiles/{id}` | `w:deviceprofiles` | yes | Replace the components and settings of a device profile |
| `smartthings.delete_device_profile` | `DELETE /deviceprofiles/{id}` | `w:deviceprofiles` | yes | Delete a device profile |
| `smartthings.list_drivers` | `GET /drivers` | `r:drivers:*` | no | List Edge drivers the account has uploaded |
| `smartthings.list_default_drivers` | `GET /drivers/default` | `r:drivers:*` | no | List the SmartThings default Edge drivers available to every hub |
| `smartthings.get_driver` | `GET /drivers/{id}` | `r:drivers:*` | no | Get one Edge driver, including its fingerprints and permissions |
| `smartthings.get_driver_revision` | `GET /drivers/{id}/versions/{version}` | `r:drivers:*` | no | Get one specific version of an Edge driver |
| `smartthings.delete_driver` | `DELETE /drivers/{id}` | `w:drivers:*` | yes | Delete an Edge driver the account uploaded |
| `smartthings.list_channels` | `GET /distchannels` | `r:channels:*` | no | List Edge driver distribution channels the account can see |
| `smartthings.get_channel` | `GET /distchannels/{id}` | `r:channels:*` | no | Get one Edge driver channel |
| `smartthings.create_channel` | `POST /distchannels` | `w:channels:*` | yes | Create an Edge driver distribution channel |
| `smartthings.update_channel` | `PUT /distchannels/{id}` | `w:channels:*` | yes | Change the name, description or terms URL of a driver channel |
| `smartthings.delete_channel` | `DELETE /distchannels/{id}` | `w:channels:*` | yes | Delete an Edge driver channel |
| `smartthings.list_channel_drivers` | `GET /distchannels/{id}/drivers` | `r:channels:*` | no | List Edge drivers published to a channel |
| `smartthings.get_channel_driver` | `GET /distchannels/{id}/drivers/{driver}` | `r:channels:*` | no | Get the version of one driver published to a channel |
| `smartthings.assign_channel_driver` | `POST /distchannels/{id}/drivers` | `w:channels:*` | yes | Publish a driver version to a channel so enrolled hubs can install it |
| `smartthings.update_channel_driver` | `PUT /distchannels/{id}/drivers/{driver}` | `w:channels:*` | yes | Change which version of a driver a channel publishes |
| `smartthings.remove_channel_driver` | `DELETE /distchannels/{id}/drivers/{driver}` | `w:channels:*` | yes | Unpublish a driver from a channel |
| `smartthings.enroll_hub` | `POST /distchannels/{id}/hubs/{hub}` | `w:channels:*` | yes | Enroll a hub in a driver channel so it can install the channel's drivers |
| `smartthings.unenroll_hub` | `DELETE /distchannels/{id}/hubs/{hub}` | `w:channels:*` | yes | Remove a hub from a driver channel |
| `smartthings.get_hub` | `GET /hubdevices/{hub}` | `r:hubs:*` | no | Get hub details such as firmware version and network addresses |
| `smartthings.get_hub_characteristics` | `GET /hubdevices/{hub}/characteristics` | `r:hubs:*` | no | Get hub radio and platform characteristics (Zigbee, Z-Wave, Matter, etc.) |
| `smartthings.list_hub_channels` | `GET /hubdevices/{hub}/channels` | `r:channels:*` | no | List driver channels a hub is enrolled in |
| `smartthings.list_hub_drivers` | `GET /hubdevices/{hub}/drivers` | `r:drivers:*` | no | List Edge drivers installed on a hub |
| `smartthings.get_hub_driver` | `GET /hubdevices/{hub}/drivers/{driver}` | `r:devices:*` | no | Get one Edge driver installed on a hub |
| `smartthings.install_hub_driver` | `PUT /hubdevices/{hub}/drivers/{driver}` | `w:hubs:*` | yes | Install an Edge driver from a channel onto a hub |
| `smartthings.uninstall_hub_driver` | `DELETE /hubdevices/{hub}/drivers/{driver}` | `w:hubs:*` | yes | Uninstall an Edge driver from a hub |
| `smartthings.switch_device_driver` | `PATCH /hubdevices/{hub}/childdevice/{device}` | `w:devices:*` | yes | Move a hub connected device onto a different installed Edge driver |
| `smartthings.list_location_history` | `GET /history/devices?locationId={id}` | `r:devices:*` | no | Device events across a location; returns `next` paging cursor when more exist |
| `smartthings.list_smart_apps` | `GET /apps` | `r:smartapps` | no | List SmartApps the account has registered as a developer |
| `smartthings.get_smart_app` | `GET /apps/{app}` | `r:smartapps` | no | Get one registered SmartApp |
| `smartthings.create_smart_app` | `POST /apps` | `w:smartapps` | yes | Register a new SmartApp; `oauthClientSecret` is dropped from the response |
| `smartthings.update_smart_app` | `PUT /apps/{app}` | `w:smartapps` | yes | Replace the settings of a registered SmartApp |
| `smartthings.delete_smart_app` | `DELETE /apps/{app}` | `w:smartapps` | yes | Delete a registered SmartApp |
| `smartthings.get_smart_app_oauth` | `GET /apps/{app}/oauth` | `r:smartapps` | no | Get the OAuth client name, scopes and redirect URIs of a SmartApp |
| `smartthings.update_smart_app_oauth` | `PUT /apps/{app}/oauth` | `w:smartapps` | yes | Replace the OAuth client name, scopes and redirect URIs of a SmartApp |
| `smartthings.get_smart_app_tags` | `GET /apps/{app}/tags` | `r:smartapps` | no | Get the user tags set on a SmartApp |
| `smartthings.replace_smart_app_tags` | `PUT /apps/{app}/tags` | `w:smartapps` | yes | Replace all user tags on a SmartApp |
| `smartthings.update_smart_app_tags` | `PATCH /apps/{app}/tags` | `w:smartapps` | yes | Add, change or remove individual user tags on a SmartApp |
| `smartthings.register_smart_app` | `PUT /apps/{app}/register` | `w:smartapps` | yes | Send a new confirmation request to a SmartApp's target URL |
| `smartthings.update_smart_app_signature_type` | `PUT /apps/{app}/signature-type` | `w:smartapps` | yes | Change how SmartThings signs requests sent to a webhook SmartApp |
| `smartthings.list_custom_preferences` | `GET /devicepreferences` | `r:customcapabilities:*` | no | List custom device preferences; returns `next_start_key` when more exist |
| `smartthings.get_custom_preference` | `GET /devicepreferences/{id}` | `r:customcapabilities:*` | no | Get one custom device preference definition |
| `smartthings.create_custom_preference` | `POST /devicepreferences` | `w:customcapabilities:*` | yes | Define a custom device preference that device profiles can reference |
| `smartthings.update_custom_preference` | `PUT /devicepreferences/{id}` | `w:customcapabilities:*` | yes | Replace the definition of a custom device preference |
| `smartthings.list_custom_preference_localizations` | `GET /devicepreferences/{id}/i18n` | `none` | no | List locales a custom device preference has translations for |
| `smartthings.get_custom_preference_localization` | `GET /devicepreferences/{id}/i18n/{locale}` | `none` | no | Translated label and options for a custom preference in one locale |
| `smartthings.create_custom_preference_localization` | `POST /devicepreferences/{id}/i18n` | `w:customcapabilities:*` | yes | Add a translation of a custom device preference |
| `smartthings.update_custom_preference_localization` | `PUT /devicepreferences/{id}/i18n/{locale}` | `w:customcapabilities:*` | yes | Replace a translation of a custom device preference |
| `smartthings.create_capability` | `POST /capabilities` | `w:customcapability` | yes | Create a custom capability in one of your namespaces |
| `smartthings.update_capability` | `PUT /capabilities/{id}/{version}` | `w:customcapability` | yes | Replace the attributes and commands of a custom capability version |
| `smartthings.delete_capability` | `DELETE /capabilities/{id}/{version}` | `w:customcapability` | yes | Delete a version of a custom capability |
| `smartthings.create_capability_localization` | `POST /capabilities/{id}/{version}/i18n` | `w:customcapability` | yes | Add a translation of a custom capability version |
| `smartthings.update_capability_localization` | `PUT /capabilities/{id}/{version}/i18n/{locale}` | `w:customcapability` | yes | Replace a translation of a custom capability version |
| `smartthings.merge_capability_localization` | `PATCH /capabilities/{id}/{version}/i18n/{locale}` | `w:customcapability` | yes | Change only the given fields of a custom capability translation |
| `smartthings.create_capability_presentation` | `POST /capabilities/{id}/{version}/presentation` | `w:customcapability` | yes | Set how the SmartThings app shows a custom capability version |
| `smartthings.update_capability_presentation` | `PUT /capabilities/{id}/{version}/presentation` | `w:customcapability` | yes | Replace how the SmartThings app shows a custom capability version |
| `smartthings.get_presentation` | `GET /presentation?presentationId={vid}` | `r:deviceprofiles` | no | Get a device presentation by its presentation id and manufacturer |
| `smartthings.get_device_config` | `GET /presentation/deviceconfig` | `r:deviceprofiles` | no | Get the device configuration a presentation was generated from |
| `smartthings.create_device_config` | `POST /presentation/deviceconfig` | `w:deviceprofiles` | yes | Create a device configuration and get a presentation id for profiles |

`list_devices` also takes `device_ids`, `include_status`, `include_health` and
`include_hidden_devices`; `list_rules` takes `max` and `offset` for paging
and returns `next_offset` when more rules exist.

List capabilities backed by paged endpoints (`list_modes`,
`list_virtual_devices`, `list_namespaced_capabilities`,
`list_capability_versions`, `list_installed_apps`,
`list_installed_app_configs`, `list_device_profiles`, `list_drivers`,
`list_channels`, `list_channel_drivers`, `list_smart_apps`,
`list_custom_preference_localizations`) follow `_links.next` and return every
item. They stop after 20 pages and add `"truncated": true` when more remain.
Next links that point off `api.smartthings.com/v1` are not followed.

`get_device_preferences` sends `Accept: application/vnd.smartthings+json;v=20170916`,
the media type the SmartThings SDK uses for that endpoint.

Not covered, and why:

- `POST /devices`, `POST /devices/{id}/events`, `PUT /devices/{id}/profile`, installed-app subscriptions, schedules, aliases and `POST /notification`: need a SmartApp installed-app token, not a PAT.
- `DELETE /rules` (all), `DELETE /devicepreferences/{id}`, `/presentation/types/...`, `/apps/ui/generate`, `/apps/{id}/install-metadata`, `/services/*` (coordinate, TTS), `/invites/schemaApp*`, `DELETE /hubdevices/eui/{eui}`: need `mobile` or `service` tokens.
- `POST /drivers/package`: binary driver zip upload.
- `POST /apps/{id}/oauth/generate`, `POST /schema/oauth/stclient/credentials`: mint client secrets.
- `/schema/apps*`, `/schema/installedapps*`: ST Schema cloud connector partner workspace.
- `X-ST-Organization` header on authoring calls: the PAT's default organization is used.
- `GET`/`PUT /apps/{id}/settings`: free-form developer secret store.
- `PATCH /locations/{id}`: subset of `update_location`.

## Verify method

**Probe:** `smartthings.list_locations` (`GET https://api.smartthings.com/v1/locations`). `verify()` runs it once with no fallback. An empty location list is still 200.

**Credentials exercised:** the stored Personal Access Token in `Authorization: Bearer`.

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` with hint "token is missing `r:locations:*` scope". SmartThings PAT scopes are chosen at creation and immutable — the operator must mint a new PAT with the right boxes checked.
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Bearer PAT:** `Authorization: Bearer <token>`. No `Content-Type` required on GET; POST commands need `application/json`.
- **Scopes are coarse + sticky:** PAT scopes are chosen at creation time and cannot be changed; minting a new PAT is the only way to expand permissions. Surface this clearly in helper text.
- **Capability vocabulary:** SmartThings capabilities are a closed registry (`switch`, `switchLevel`, `colorControl`, `colorTemperature`, `lock`, `thermostat`, `thermostatCoolingSetpoint`, `thermostatHeatingSetpoint`, `thermostatMode`, `motionSensor`, `contactSensor`, `presenceSensor`, `battery`, `powerMeter`, `energyMeter`, …). Adapter does not enforce — backend trusts the caller. Hue connector spec lists similar idea.
- **Multi-component devices:** Power strips, multi-button remotes, etc. expose multiple components. `main` is the default; ask devices for their list via `get_device`.
- **Command shape:** `{"commands": [{"component": "main", "capability": "switchLevel", "command": "setLevel", "arguments": [80]}]}`. Multiple commands can be batched; SmartThings executes them in order.
- **Asynchronous command results:** Commands return `ACCEPTED` immediately; actual hub execution can take seconds. Use `get_device_status` to confirm side effects. No webhook in this connector v1.
- **Rate limits:** 350 requests per minute per token; 50 requests per minute per device. 429 returns `Retry-After`. Adapter returns `ErrRateLimited`.
- **Errors:** SmartThings returns errors as `{"requestId": "...", "error": {"code": "ConstraintViolationError", "message": "..."}}`. Adapter maps `UnauthorizedError` → `INVALID_TOKEN`, `ForbiddenError` → `INVALID_TOKEN` (scope), `NotFoundError` → `NOT_FOUND`, `TooManyRequestsError` → `RATE_LIMITED`.
- **History API:** `/v1/history/devices/...` is gated to Plus/Pro plans in some regions and may 404 elsewhere. Treat 404 as `BAD_REQUEST` with a hint to upgrade.
- **OAuth path (future v2):** SmartApp OAuth uses a `client_id`/`client_secret` plus refresh tokens scoped by location. The capability surface is the same; only auth differs.

