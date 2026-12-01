# Home Assistant Connector Spec

**Provider ID:** `home_assistant`
**Category:** `CategoryOther`
**Auth flow:** `FlowConnectServer`
**Mission-fit (V/E/M):** 5 / 5 / 5 = 15 (smart home, ranked.md L83)
**Status:** Spec draft — 2026-05-29

## Summary

Talk to a user's self-hosted Home Assistant via its REST API. Operators supply the URL of their HA instance (likely a Nabu Casa Remote URL or a Tailscale/Cloudflare Tunnel proxy) plus a Long-Lived Access Token (LLAT) minted from their HA user profile. The connector reads state, lists entities/services/areas, calls services (the canonical way to control devices in HA), checks health and config, and reads/writes the calendar. Auth header on every call is `Authorization: Bearer <llat>`.

## Provider config

```go
"home_assistant": {
    ID:          "home_assistant",
    DisplayName: "Home Assistant",
    Description: "Read state and call services on your Home Assistant instance via its REST API",
    Category:    CategoryOther,
    AuthFlow:    FlowConnectServer,
    APIKeyFields: []FieldSpec{
        {
            Name:     "instance_url",
            Label:    "Instance URL",
            HelpText: "Base URL of your Home Assistant, reachable from this server. E.g. https://homeassistant.example.com or https://abc123.ui.nabu.casa. Include the scheme and port if non-standard.",
        },
        {
            Name:     "long_lived_access_token",
            Label:    "Long-Lived Access Token",
            HelpText: "Generate at <your HA URL>/profile → 'Long-Lived Access Tokens' → 'Create Token'. The token is shown once and never expires; revoke from the same page.",
            DocURL:   "https://www.home-assistant.io/docs/authentication/#your-account-profile",
            Secret:   true,
            Multiline: true,
        },
    },
},
```

## Auth setup (operator notes)

1. In Home Assistant, click your username at the bottom of the left sidebar to open **Profile**.
2. Scroll to **Long-Lived Access Tokens** → **Create Token**, give it a name (e.g. "Constellation").
3. Copy the token (it's a JWT; the only chance to see it). Paste into the Constellation Connect form.
4. Provide the instance URL — the URL you yourself use to reach HA from outside your LAN. Common options: Nabu Casa Cloud (`https://<id>.ui.nabu.casa`), Tailscale/WireGuard hostname, Cloudflare Tunnel, or a public domain with TLS.
5. The adapter sends `Authorization: Bearer <token>` on every call. Tokens do not expire automatically; revocation is dashboard-only.

## Capabilities

URL convention: `{instance_url}/api/...`. Entity identifiers (`entity_id`) follow the `domain.object_id` shape (`light.kitchen`, `switch.front_porch`, `media_player.living_room`, …). Service identifiers are `(domain, service)` tuples (e.g. `light.turn_on`, `climate.set_temperature`).

### `home_assistant.api_status`
- **Description:** Confirm the REST API is alive (returns `{"message":"API running."}`).
- **HTTP:** `GET {instance_url}/api/`
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "message": "API running." }`.

### `home_assistant.get_config`
- **Description:** HA instance configuration (location, components, version).
- **HTTP:** `GET {instance_url}/api/config`
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "latitude": N, "longitude": N, "elevation": N, "unit_system": {...}, "location_name": "...", "time_zone": "America/...", "components": ["light", "switch", ...], "version": "2026.5.0", "config_dir": "/config", "whitelist_external_dirs": [...] }`.

### `home_assistant.list_states`
- **Description:** All entities with current state.
- **HTTP:** `GET {instance_url}/api/states`
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "states": [{"entity_id": "light.kitchen", "state": "on", "attributes": {"brightness": 200, "rgb_color": [255, 200, 100]}, "last_changed": "...", "last_updated": "...", "context": {...}}] }`.

### `home_assistant.list_entities`
- **Description:** Convenience: list of entity IDs (a projection of `list_states`). Used as the resolver source for entity dropdowns.
- **HTTP:** `GET {instance_url}/api/states` (adapter projects)
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "domain": {"type": "string", "description": "Filter by domain (light, switch, sensor, ...)."}
    }
  }
  ```
- **Returns:** `{ "entities": [{"entity_id": "...", "friendly_name": "...", "domain": "..."}] }`.

### `home_assistant.get_state`
- **Description:** State of one entity.
- **HTTP:** `GET {instance_url}/api/states/{entity_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["entity_id"],
    "properties": {
      "entity_id": {
        "type": "string",
        "x-enum-from": "home_assistant.list_entities",
        "x-enum-value-path": "$.entities[*].entity_id",
        "x-enum-label-path": "$.entities[*].friendly_name"
      }
    }
  }
  ```
- **Returns:** Single state object.

### `home_assistant.set_state`
- **Description:** Force-set an entity's state (creates the entity if missing). Rarely used; prefer `call_service`.
- **HTTP:** `POST {instance_url}/api/states/{entity_id}` body `{"state": "...", "attributes": {...}}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["entity_id", "state"],
    "properties": {
      "entity_id": {
        "type": "string",
        "x-enum-from": "home_assistant.list_entities",
        "x-enum-value-path": "$.entities[*].entity_id",
        "x-enum-label-path": "$.entities[*].friendly_name"
      },
      "state": {"type": "string"},
      "attributes": {"type": "object"}
    }
  }
  ```
- **Returns:** Updated state object.

### `home_assistant.list_services`
- **Description:** All services on the instance (the API for controlling things).
- **HTTP:** `GET {instance_url}/api/services`
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "domains": [{"domain": "light", "services": {"turn_on": {"name": "Turn on", "description": "...", "fields": {...}, "target": {...}}, "turn_off": {...}, "toggle": {...}}}] }`.

### `home_assistant.call_service`
- **Description:** Call a service (the canonical way to control devices).
- **HTTP:** `POST {instance_url}/api/services/{domain}/{service}` body `{"entity_id": "...", "...": "..."}` (or `{"target": {"entity_id": "..."}, "service_data": {...}}` for newer HA)
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["domain", "service"],
    "properties": {
      "domain": {
        "type": "string",
        "description": "Service domain (e.g. light, switch, climate, media_player).",
        "x-enum-from": "home_assistant.list_services",
        "x-enum-value-path": "$.domains[*].domain",
        "x-enum-label-path": "$.domains[*].domain"
      },
      "service": {"type": "string", "description": "Service name within the domain (e.g. turn_on, set_temperature)."},
      "target": {
        "type": "object",
        "description": "Target spec.",
        "properties": {
          "entity_id": {
            "oneOf": [
              {"type": "string"},
              {"type": "array", "items": {"type": "string"}}
            ]
          },
          "device_id": {"type": "string"},
          "area_id": {"type": "string"}
        }
      },
      "service_data": {"type": "object", "description": "Service-specific parameters (e.g. {brightness: 200, rgb_color: [255,0,0]} for light.turn_on)."}
    }
  }
  ```
- **Returns:** `{ "changed_states": [{"entity_id": "...", "state": "...", "attributes": {...}}] }`.

### `home_assistant.list_areas`
- **Description:** Areas defined in HA (rooms/zones).
- **HTTP:** HA doesn't expose `/api/areas` over REST in older versions. The supported path is the websocket API `area_registry/list` or, in 2024+, `GET {instance_url}/api/config/area_registry/list`. Adapter prefers REST; falls back to websocket if available.
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "areas": [{"area_id": "...", "name": "Kitchen", "floor_id": "...", "icon": "...", "labels": [...]}] }`.

### `home_assistant.list_devices`
- **Description:** Devices in the device registry (physical hardware groupings of entities).
- **HTTP:** Websocket `device_registry/list`, or `GET {instance_url}/api/config/device_registry/list` on newer HA.
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "devices": [{"id": "...", "name": "...", "manufacturer": "...", "model": "...", "area_id": "...", "entities": [...], "via_device_id": "..."}] }`.

### `home_assistant.get_history`
- **Description:** State history for one or more entities over a time range.
- **HTTP:** `GET {instance_url}/api/history/period/{start}?end_time={end}&filter_entity_id={entity_ids}&minimal_response&no_attributes`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["entity_ids", "start"],
    "properties": {
      "entity_ids": {
        "type": "array",
        "items": {"type": "string"},
        "minItems": 1
      },
      "start": {"type": "string", "format": "date-time"},
      "end": {"type": "string", "format": "date-time"},
      "minimal_response": {"type": "boolean", "default": true},
      "no_attributes": {"type": "boolean", "default": true}
    }
  }
  ```
- **Returns:** `{ "series": [[{"entity_id": "...", "state": "...", "last_changed": "..."}]] }`.

### `home_assistant.get_logbook`
- **Description:** Human-readable log of recent events.
- **HTTP:** `GET {instance_url}/api/logbook/{start}?end_time={end}&entity={entity_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["start"],
    "properties": {
      "start": {"type": "string", "format": "date-time"},
      "end": {"type": "string", "format": "date-time"},
      "entity_id": {
        "type": "string",
        "x-enum-from": "home_assistant.list_entities",
        "x-enum-value-path": "$.entities[*].entity_id",
        "x-enum-label-path": "$.entities[*].friendly_name"
      }
    }
  }
  ```
- **Returns:** `{ "items": [{"when": "...", "name": "...", "message": "...", "entity_id": "...", "domain": "..."}] }`.

### `home_assistant.list_events`
- **Description:** Event bus events the instance knows about.
- **HTTP:** `GET {instance_url}/api/events`
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "events": [{"event": "state_changed", "listener_count": N}, ...] }`.

### `home_assistant.fire_event`
- **Description:** Fire a custom event onto HA's event bus.
- **HTTP:** `POST {instance_url}/api/events/{event_type}` body `{...event_data}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["event_type"],
    "properties": {
      "event_type": {"type": "string"},
      "event_data": {"type": "object"}
    }
  }
  ```
- **Returns:** `{ "message": "Event fired." }`.

### `home_assistant.render_template`
- **Description:** Evaluate a Jinja template against the current state.
- **HTTP:** `POST {instance_url}/api/template` body `{"template": "{{ states('light.kitchen') }}"}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["template"],
    "properties": {
      "template": {"type": "string"}
    }
  }
  ```
- **Returns:** Rendered string.

### `home_assistant.check_config`
- **Description:** Validate the YAML configuration without restarting.
- **HTTP:** `POST {instance_url}/api/config/core/check_config`
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "result": "valid|invalid", "errors": "..." }`.

### `home_assistant.reload_core_config`
- **Description:** Reload core (no restart).
- **HTTP:** `POST {instance_url}/api/services/homeassistant/reload_core_config`
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "changed_states": [] }`.

### `home_assistant.restart`
- **Description:** Restart Home Assistant.
- **HTTP:** `POST {instance_url}/api/services/homeassistant/restart` body `{}`
- **Parameter schema:** `{ "type": "object", "properties": {"confirm": {"type": "boolean", "const": true}}, "required": ["confirm"]}`
- **Returns:** `{ "changed_states": [] }`. Adapter notes: the connection will drop. Treat read-back failures within 30s as benign.

### `home_assistant.list_calendars`
- **Description:** HA calendars (from the `calendar` integration).
- **HTTP:** `GET {instance_url}/api/calendars`
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "calendars": [{"entity_id": "calendar.family", "name": "Family"}] }`.

### `home_assistant.list_calendar_events`
- **Description:** Events from a calendar.
- **HTTP:** `GET {instance_url}/api/calendars/{entity_id}?start={start}&end={end}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["entity_id", "start", "end"],
    "properties": {
      "entity_id": {
        "type": "string",
        "x-enum-from": "home_assistant.list_calendars",
        "x-enum-value-path": "$.calendars[*].entity_id",
        "x-enum-label-path": "$.calendars[*].name"
      },
      "start": {"type": "string", "format": "date-time"},
      "end": {"type": "string", "format": "date-time"}
    }
  }
  ```
- **Returns:** `{ "events": [{"summary": "...", "start": {...}, "end": {...}, "description": "...", "location": "..."}] }`.

### `home_assistant.list_scenes`
- **Description:** Convenience: list_states filtered to `domain=scene`. Source for `scene_entity_id` resolver.
- **HTTP:** `GET {instance_url}/api/states` (adapter filters to `scene.*`).
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "scenes": [{"entity_id": "scene.movie_night", "friendly_name": "Movie Night"}] }`.

### `home_assistant.activate_scene`
- **Description:** Activate a scene. Wraps `call_service(scene.turn_on, {entity_id})`.
- **HTTP:** `POST {instance_url}/api/services/scene/turn_on`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["entity_id"],
    "properties": {
      "entity_id": {
        "type": "string",
        "x-enum-from": "home_assistant.list_scenes",
        "x-enum-value-path": "$.scenes[*].entity_id",
        "x-enum-label-path": "$.scenes[*].friendly_name"
      }
    }
  }
  ```
- **Returns:** `{ "changed_states": [...] }`.

### `home_assistant.list_automations`
- **Description:** Convenience: list_states filtered to `domain=automation`.
- **HTTP:** `GET {instance_url}/api/states` (adapter filters to `automation.*`).
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "automations": [{"entity_id": "automation.morning_lights", "friendly_name": "Morning Lights", "state": "on", "last_triggered": "..."}] }`.

### `home_assistant.trigger_automation`
- **Description:** Run an automation now, regardless of its trigger conditions. Wraps `call_service(automation.trigger, {entity_id})`.
- **HTTP:** `POST {instance_url}/api/services/automation/trigger`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["entity_id"],
    "properties": {
      "entity_id": {
        "type": "string",
        "x-enum-from": "home_assistant.list_automations",
        "x-enum-value-path": "$.automations[*].entity_id",
        "x-enum-label-path": "$.automations[*].friendly_name"
      },
      "skip_condition": {"type": "boolean", "default": true}
    }
  }
  ```
- **Returns:** `{ "changed_states": [...] }`.

### `home_assistant.list_scripts`
- **Description:** Convenience: list_states filtered to `domain=script`.
- **HTTP:** `GET {instance_url}/api/states` (adapter filters to `script.*`).
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "scripts": [{"entity_id": "script.bedtime", "friendly_name": "Bedtime"}] }`.

### `home_assistant.run_script`
- **Description:** Run a script. Wraps `call_service(script.turn_on, {entity_id, variables})`.
- **HTTP:** `POST {instance_url}/api/services/script/turn_on`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["entity_id"],
    "properties": {
      "entity_id": {
        "type": "string",
        "x-enum-from": "home_assistant.list_scripts",
        "x-enum-value-path": "$.scripts[*].entity_id",
        "x-enum-label-path": "$.scripts[*].friendly_name"
      },
      "variables": {"type": "object", "description": "Script-defined variables passed at runtime."}
    }
  }
  ```
- **Returns:** `{ "changed_states": [...] }`.

### `home_assistant.get_error_log`
- **Description:** Tail of HA's error log.
- **HTTP:** `GET {instance_url}/api/error_log`
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** Plain text log content (capped).

### Extended REST and service coverage

Endpoints from the [REST API reference](https://contributors.home-assistant.io/core/internals/rest-api/) and the HTTP views that integrations register. "admin" means the LLAT must belong to an administrator. Destructive capabilities are marked D.

| Capability | HTTP | Key params | Returns |
|---|---|---|---|
| `get_core_state` | `GET /api/core/state` | none | `{state, recorder_state}` |
| `list_components` | `GET /api/components` | none | `{components: [...]}` |
| `delete_state` (D, admin) | `DELETE /api/states/{entity_id}` | `entity_id` | `{message}` |
| `handle_intent` (D) | `POST /api/intent/handle` | `name`, `data`, `language` | intent response |
| `process_conversation` (D) | `POST /api/conversation/process` | `text`, `language`, `conversation_id`, `agent_id` | conversation result |
| `get_tts_url` (D) | `POST /api/tts_get_url` | `engine_id`, `message`, `language`, `cache`, `options` | `{url, path}` |
| `trigger_webhook` (D) | `POST /api/webhook/{webhook_id}` | `webhook_id`, `payload` | upstream body or `{}` |
| `list_shopping_list_items` | `GET /api/shopping_list` | none | `{items: [...]}` |
| `add_shopping_list_item` (D) | `POST /api/shopping_list/item` | `name` | item |
| `update_shopping_list_item` (D) | `POST /api/shopping_list/item/{item_id}` | `item_id`, `name`, `complete` | item |
| `clear_completed_shopping_list_items` (D) | `POST /api/shopping_list/clear_completed` | none | `{message}` |
| `list_todo_lists` | `GET /api/states` (projected to `todo.*`) | none | `{todo_lists: [{entity_id, friendly_name, state}]}` |
| `list_todo_items` | `POST /api/services/todo/get_items?return_response` | `entity_id`, `status` | `{entity_id, items}` |
| `add_todo_item` (D) | `POST /api/services/todo/add_item` | `entity_id`, `item`, `due_date`, `due_datetime`, `description` | `{changed_states}` |
| `update_todo_item` (D) | `POST /api/services/todo/update_item` | `entity_id`, `item`, `rename`, `status`, due fields, `description` | `{changed_states}` |
| `remove_todo_item` (D) | `POST /api/services/todo/remove_item` | `entity_id`, `items` | `{changed_states}` |
| `remove_completed_todo_items` (D) | `POST /api/services/todo/remove_completed_items` | `entity_id` | `{changed_states}` |
| `get_weather_forecast` | `POST /api/services/weather/get_forecasts?return_response` | `entity_id`, `type` | `{entity_id, type, forecast}` |
| `create_calendar_event` (D) | `POST /api/services/calendar/create_event` | `entity_id`, `summary`, `start_date_time`+`end_date_time` or `start_date`+`end_date`, `description`, `location` | `{changed_states}` |
| `send_notification` (D) | `POST /api/services/notify/{service}` | `service`, `message`, `title`, `target`, `data` | `{changed_states}` |
| `list_config_entries` | `GET /api/config/config_entries/entry` | `domain`, `type` | `{entries: [...]}` |
| `reload_config_entry` (D, admin) | `POST /api/config/config_entries/entry/{entry_id}/reload` | `entry_id` | `{require_restart}` |
| `delete_config_entry` (D, admin) | `DELETE /api/config/config_entries/entry/{entry_id}` | `entry_id` | `{require_restart}` |
| `list_config_flow_handlers` | `GET /api/config/config_entries/flow_handlers` | `type` (`integration` or `helper`) | `{handlers: [...]}` |
| `start_config_flow` (D, admin) | `POST /api/config/config_entries/flow` | `handler`, `entry_id` (reconfigure an existing entry) | flow step |
| `get_config_flow` (admin) | `GET /api/config/config_entries/flow/{flow_id}` | `flow_id` | flow step |
| `submit_config_flow_step` (D, admin) | `POST /api/config/config_entries/flow/{flow_id}` | `flow_id`, `user_input` | next step or result |
| `abort_config_flow` (D, admin) | `DELETE /api/config/config_entries/flow/{flow_id}` | `flow_id` | `{message}` |
| `start_options_flow` (D, admin) | `POST /api/config/config_entries/options/flow` | `entry_id` | flow step |
| `get_options_flow` (admin) | `GET /api/config/config_entries/options/flow/{flow_id}` | `flow_id` | flow step |
| `submit_options_flow_step` (D, admin) | `POST /api/config/config_entries/options/flow/{flow_id}` | `flow_id`, `user_input` | next step or result |
| `abort_options_flow` (D, admin) | `DELETE /api/config/config_entries/options/flow/{flow_id}` | `flow_id` | `{message}` |
| `start_subentry_flow` (D, admin) | `POST /api/config/config_entries/subentries/flow` | `entry_id`, `subentry_type`, `subentry_id` | flow step |
| `get_subentry_flow` (admin) | `GET /api/config/config_entries/subentries/flow/{flow_id}` | `flow_id` | flow step |
| `submit_subentry_flow_step` (D, admin) | `POST /api/config/config_entries/subentries/flow/{flow_id}` | `flow_id`, `user_input` | next step or result |
| `abort_subentry_flow` (D, admin) | `DELETE /api/config/config_entries/subentries/flow/{flow_id}` | `flow_id` | `{message}` |
| `start_repair_flow` (D, admin) | `POST /api/repairs/issues/fix` | `handler`, `issue_id` | flow step |
| `get_repair_flow` (admin) | `GET /api/repairs/issues/fix/{flow_id}` | `flow_id` | flow step |
| `submit_repair_flow_step` (D, admin) | `POST /api/repairs/issues/fix/{flow_id}` | `flow_id`, `user_input` | next step or result |
| `abort_repair_flow` (D, admin) | `DELETE /api/repairs/issues/fix/{flow_id}` | `flow_id` | `{message}` |
| `get_diagnostics` (admin) | `GET /api/diagnostics/config_entry/{entry_id}[/device/{device_id}]` | `entry_id`, `device_id` | diagnostics JSON |
| `get_automation_config` (admin) | `GET /api/config/automation/config/{automation_id}` | `automation_id` | `{automation_id, config}` |
| `save_automation_config` (D, admin) | `POST /api/config/automation/config/{automation_id}` | `automation_id`, `config` | `{result: "ok"}` |
| `delete_automation_config` (D, admin) | `DELETE /api/config/automation/config/{automation_id}` | `automation_id` | `{result: "ok"}` |
| `get_script_config` (admin) | `GET /api/config/script/config/{script_id}` | `script_id` | `{script_id, config}` |
| `save_script_config` (D, admin) | `POST /api/config/script/config/{script_id}` | `script_id`, `config` | `{result: "ok"}` |
| `delete_script_config` (D, admin) | `DELETE /api/config/script/config/{script_id}` | `script_id` | `{result: "ok"}` |
| `get_scene_config` (admin) | `GET /api/config/scene/config/{scene_id}` | `scene_id` | `{scene_id, config}` |
| `save_scene_config` (D, admin) | `POST /api/config/scene/config/{scene_id}` | `scene_id`, `config` | `{result: "ok"}` |
| `delete_scene_config` (D, admin) | `DELETE /api/config/scene/config/{scene_id}` | `scene_id` | `{result: "ok"}` |

Additive optional params on existing capabilities: `set_state.force_update`, `call_service.return_response` (adds `?return_response`, response gains `service_response`), `get_history.significant_changes_only` / `skip_initial_state`, `get_logbook.period` / `context_id` (HA rejects `context_id` together with `entity_id`, so the adapter returns `BAD_REQUEST` for that combination). `list_automations` and `list_scenes` now include the config `id` attribute when present, which drives the config editor resolvers.

Excluded: `GET /api/stream` (server-sent events), `/api/websocket`, `/api/camera_proxy*`, `/api/image_proxy`, `/api/media_player_proxy`, `/api/tts_proxy` (binary or streaming), `/api/hassio/*` (Supervisor-only, mostly websocket), `/api/backup/*` (large binary), auth/onboarding/cloud/mobile_app endpoints (other auth or device registration), and websocket-only registries (entity, floor, label), calendar event update/delete, sub-entry list/update/delete, and repairs issue listing/ignore.

## Verify method

**Probe:** `home_assistant.get_config` (`GET {instance_url}/api/config`) with no params, run once through `probe_verify`. It is read-only and needs a valid token. No other capability is tried.

**Credentials exercised:** the stored Long-Lived Access Token in `Authorization: Bearer` AND the stored `instance_url` (verify is the most useful check that the URL actually resolves to a reachable HA instance).

**Status mapping:**
- 200 gives `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect" (LLATs don't expire by default, so a 401 usually means the operator revoked it).
- 429 → `RATE_LIMITED` (transient; HA doesn't enforce server-side, but the adapter throttles to ~10 req/s).
- 5xx → `UPSTREAM_ERROR` (transient).
- DNS / TLS / connection-refused / timeout → `NETWORK_ERROR` with the `instance_url` surfaced in the message — most operator issues are mistyped URLs or instances unreachable from the connector host (Nabu Casa not configured, Tailscale Funnel down, etc.).

## Provider notes

- **Bearer LLAT:** `Authorization: Bearer <jwt>`. Long-Lived tokens are HA-signed JWTs with no expiry by default.
- **Instance URL discipline:** The adapter MUST treat `instance_url` as opaque, strip a trailing slash, and refuse non-HTTP(S) schemes. SSRF risk if mis-configured against an internal address — surface a clear warning in helper text (operators commonly use `http://homeassistant.local:8123` for LAN, `https://abc.ui.nabu.casa` for cloud).
- **Service vs state:** Setting `state` directly works but bypasses automations. Use `call_service` for actual control. Spec exposes both because some integrations (notifications, scripts) only respond to `call_service`.
- **Registry endpoints over REST:** The areas and devices registries weren't part of HA's REST API in older versions; they're websocket-only. From the 2024.4 release HA added `/api/config/area_registry/list` and `/api/config/device_registry/list`. Adapter detects via 404 fallback to websocket commands at `/api/websocket` if needed.
- **Websocket fallback:** Some capabilities (`list_areas`, `list_devices`) may need to open a websocket, send `auth`, send the command, and close. The adapter manages a short-lived websocket per such call rather than keep one open. If complexity grows, lift this to a persistent websocket per instance.
- **Rate limits:** None enforced server-side, but HA is single-process; flooding causes UI lag. Adapter throttles to ~10 req/s per instance.
- **Errors:** HA returns `{"message": "..."}` with 4xx/5xx. Adapter maps:
  - 401 → `INVALID_TOKEN`
  - 400 → `BAD_REQUEST`
  - 404 → `NOT_FOUND`
  - 405 (method on a state that's `not_writable`) → `BAD_REQUEST`
  - 500 → `UPSTREAM_ERROR` retryable
- **Retried POSTs can duplicate:** the shared HTTPClient retries every method on 5xx and network errors, and HA has no idempotency keys. A timeout on `call_service`, `fire_event`, `send_notification`, `create_calendar_event`, `add_shopping_list_item`, `trigger_webhook` or a flow step can apply the action twice.
- **TLS to self-hosted:** Operators often expose HA via self-signed certs or odd CA chains. Adapter MUST not skip TLS verification by default. Add an `allow_insecure_tls` field later if operators ask, with a giant warning.
- **Nabu Casa Cloud quirk:** Nabu Casa Cloud URLs (`*.ui.nabu.casa`) work the same as direct exposure. Latency is higher (~200ms baseline) — adjust the call timeout accordingly.
- **JWT inspection:** Adapter can decode the LLAT to surface its name and `iat` for the Connect modal preview, but the verify call must still happen to confirm the token is active.

